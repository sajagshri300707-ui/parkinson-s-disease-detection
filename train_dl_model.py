"""
Train Deep Learning Model for Spiral and Wave using EfficientNetB0 + CBAM.
Implements Grouped 5-Fold Cross-Validation and Two-Phase Fine-Tuning.
"""
import os, glob, re
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, models, applications, optimizers, callbacks
from sklearn.model_selection import GroupKFold
from sklearn.metrics import accuracy_score, confusion_matrix, roc_auc_score

print(f"TensorFlow Version: {tf.__version__}")

BASE_DIR = os.path.join(os.path.dirname(__file__), 'archive')
IMG_SIZE = (224, 224)
BATCH_SIZE = 8

def get_files_and_labels(modality):
    """
    Combines training and testing folders for the specified modality (spiral or wave).
    Returns lists of filepaths, labels (0: healthy, 1: parkinson), and subject IDs.
    """
    filepaths = []
    labels = []
    subject_ids = []
    
    for split in ['training', 'testing']:
        for class_name, label in [('healthy', 0), ('parkinson', 1)]:
            pattern = os.path.join(BASE_DIR, modality, split, class_name, '*.png')
            files = glob.glob(pattern)
            for f in files:
                filepaths.append(f)
                labels.append(label)
                # Extract subject ID (e.g., 'V01HE' from 'V01HE02.png')
                basename = os.path.basename(f)
                match = re.match(r'([a-zA-Z0-9]+?HE|[a-zA-Z0-9]+?PE)', basename, re.IGNORECASE)
                if match:
                    subj = match.group(1).upper()
                else:
                    subj = basename[:5].upper() 
                subject_ids.append(subj)
                
    return np.array(filepaths), np.array(labels), np.array(subject_ids)

def cbam_block(x, ratio=8):
    """Convolutional Block Attention Module (CBAM)"""
    # Channel Attention
    channels = x.shape[-1]
    shared_layer_one = layers.Dense(channels // ratio, activation='relu', kernel_initializer='he_normal', use_bias=True, bias_initializer='zeros')
    shared_layer_two = layers.Dense(channels, kernel_initializer='he_normal', use_bias=True, bias_initializer='zeros')
    
    avg_pool = layers.GlobalAveragePooling2D()(x)
    avg_pool = layers.Reshape((1, 1, channels))(avg_pool)
    avg_pool = shared_layer_two(shared_layer_one(avg_pool))
    
    max_pool = layers.GlobalMaxPooling2D()(x)
    max_pool = layers.Reshape((1, 1, channels))(max_pool)
    max_pool = shared_layer_two(shared_layer_one(max_pool))
    
    cbam_feature = layers.Add()([avg_pool, max_pool])
    cbam_feature = layers.Activation('sigmoid')(cbam_feature)
    
    x = layers.Multiply()([x, cbam_feature])
    
    # Spatial Attention
    avg_pool_sp = layers.Lambda(lambda x: tf.reduce_mean(x, axis=3, keepdims=True))(x)
    max_pool_sp = layers.Lambda(lambda x: tf.reduce_max(x, axis=3, keepdims=True))(x)
    concat = layers.Concatenate(axis=3)([avg_pool_sp, max_pool_sp])
    cbam_feature_sp = layers.Conv2D(filters=1, kernel_size=7, strides=1, padding='same', activation='sigmoid', kernel_initializer='he_normal', use_bias=False)(concat)
    
    x = layers.Multiply()([x, cbam_feature_sp])
    return x

def build_model():
    base_model = applications.EfficientNetB0(weights='imagenet', include_top=False, input_shape=(*IMG_SIZE, 3))
    
    # Freeze all layers of the backbone initially
    base_model.trainable = False
    
    inputs = tf.keras.Input(shape=(*IMG_SIZE, 3))
    # EfficientNetB0 preprocessing
    x = applications.efficientnet.preprocess_input(inputs)
    x = base_model(x, training=False)
    
    # Add CBAM
    x = cbam_block(x)
    
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.5)(x)
    outputs = layers.Dense(1, activation='sigmoid')(x)
    
    model = models.Model(inputs, outputs)
    return model, base_model

def get_dataset(filepaths, labels, augment=False, shuffle=False):
    def load_img(path, label):
        img = tf.io.read_file(path)
        img = tf.image.decode_png(img, channels=3)
        img = tf.image.resize(img, IMG_SIZE)
        return img, label

    ds = tf.data.Dataset.from_tensor_slices((filepaths, labels))
    ds = ds.map(load_img, num_parallel_calls=tf.data.AUTOTUNE)
    if augment:
        def py_aug(img, label):
            img = tf.image.random_flip_left_right(img)
            img = tf.image.random_flip_up_down(img)
            img = tf.image.random_brightness(img, 0.2)
            # Use random crop to simulate slight translation/zoom
            img = tf.image.random_crop(img, size=[int(IMG_SIZE[0]*0.9), int(IMG_SIZE[1]*0.9), 3])
            img = tf.image.resize(img, IMG_SIZE)
            return img, label
        ds = ds.map(py_aug, num_parallel_calls=tf.data.AUTOTUNE)
    
    if shuffle:
        ds = ds.shuffle(buffer_size=100)
    
    ds = ds.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)
    return ds

def evaluate_metrics(y_true, y_pred_prob):
    y_pred = (y_pred_prob > 0.5).astype(int)
    acc = accuracy_score(y_true, y_pred)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0,1]).ravel()
    sens = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    spec = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    try:
        auc = roc_auc_score(y_true, y_pred_prob)
    except ValueError:
        auc = 0.5
    return acc, sens, spec, auc

def train_final_model(modality, X_files, y):
    print(f"\n--- Training Final Model on 100% Data for {modality.upper()} ---")
    model, base_model = build_model()
    train_ds = get_dataset(X_files, y, augment=True, shuffle=True)
    
    model.compile(optimizer=optimizers.Adam(1e-3), loss='binary_crossentropy', metrics=['accuracy'])
    model.fit(train_ds, epochs=15, verbose=1)
    
    base_model.trainable = True
    for layer in base_model.layers[:-20]: 
        layer.trainable = False
        
    model.compile(optimizer=optimizers.Adam(1e-5), loss='binary_crossentropy', metrics=['accuracy'])
    model.fit(train_ds, epochs=15, verbose=1)
    
    model.save(f'{modality}_dl_model.h5')
    print(f"Saved {modality}_dl_model.h5")

def run_grouped_kfold(modality, n_splits=5):
    print(f"\n{'='*60}\nRunning Grouped {n_splits}-Fold CV for {modality.upper()}\n{'='*60}")
    X_files, y, groups = get_files_and_labels(modality)
    
    if len(X_files) == 0:
        print(f"No files found for {modality}.")
        return
        
    gkf = GroupKFold(n_splits=n_splits)
    
    accuracies, sensitivities, specificities, aucs = [], [], [], []
    
    for fold, (train_idx, test_idx) in enumerate(gkf.split(X_files, y, groups)):
        print(f"\n--- Fold {fold+1}/{n_splits} ---")
        
        train_files, val_files = X_files[train_idx], X_files[test_idx]
        train_y, val_y = y[train_idx], y[test_idx]
        
        train_ds = get_dataset(train_files, train_y, augment=True, shuffle=True)
        val_ds = get_dataset(val_files, val_y, augment=False, shuffle=False)
        
        model, base_model = build_model()
        
        model.compile(optimizer=optimizers.Adam(1e-3), loss='binary_crossentropy', metrics=['accuracy'])
        model.fit(train_ds, validation_data=val_ds, epochs=10, verbose=0)
        
        base_model.trainable = True
        for layer in base_model.layers[:-20]:
            layer.trainable = False
            
        model.compile(optimizer=optimizers.Adam(1e-5), loss='binary_crossentropy', metrics=['accuracy'])
        model.fit(train_ds, validation_data=val_ds, epochs=10, verbose=0)
        
        y_pred_prob = model.predict(val_ds).flatten()
        acc, sens, spec, auc = evaluate_metrics(val_y, y_pred_prob)
        
        print(f"Acc: {acc:.4f} | Sens: {sens:.4f} | Spec: {spec:.4f} | AUC: {auc:.4f}")
        accuracies.append(acc)
        sensitivities.append(sens)
        specificities.append(spec)
        aucs.append(auc)
        
    print(f"\nFinal {n_splits}-Fold CV Results for {modality.upper()}:")
    print(f"Accuracy:    {np.mean(accuracies):.4f} ± {np.std(accuracies):.4f}")
    print(f"Sensitivity: {np.mean(sensitivities):.4f} ± {np.std(sensitivities):.4f}")
    print(f"Specificity: {np.mean(specificities):.4f} ± {np.std(specificities):.4f}")
    print(f"AUC:         {np.mean(aucs):.4f} ± {np.std(aucs):.4f}")
    
    train_final_model(modality, X_files, y)

if __name__ == '__main__':
    run_grouped_kfold('spiral')
    run_grouped_kfold('wave')

"""
Train Deep Learning Model for Spiral and Wave using EfficientNetB0.
Implements Adaptive Preprocessing, Grouped 5-Fold Cross-Validation, and Weight Saving.
"""
import os, glob, re
import numpy as np
import cv2
import tensorflow as tf
from tensorflow.keras import layers, models, applications, optimizers, callbacks
from sklearn.model_selection import GroupKFold
from sklearn.metrics import accuracy_score, confusion_matrix, roc_auc_score

print(f"TensorFlow Version: {tf.__version__}")

BASE_DIR = os.path.join(os.path.dirname(__file__), 'archive')
IMG_SIZE = (224, 224)
BATCH_SIZE = 8

def normalize_drawing(img_bgr):
    """
    Adaptive Preprocessing Pipeline to eliminate domain shift.
    Identical to backend/core/predict_drawing.py
    """
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    proc = cv2.resize(gray, (256, 256))
    
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (51, 51))
    blackhat = cv2.morphologyEx(proc, cv2.MORPH_BLACKHAT, kernel)
    
    norm = cv2.normalize(blackhat, None, 0, 255, cv2.NORM_MINMAX)
    final = 255 - norm
    
    final = cv2.resize(final, (224, 224))
    final_rgb = cv2.cvtColor(final, cv2.COLOR_GRAY2RGB)
    return final_rgb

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

def build_model():
    """
    Build EfficientNetB0 model with frozen backbone.
    Only the classification head (1281 parameters) is trainable:
    - GlobalAveragePooling2D: 0 params
    - Dropout: 0 params  
    - Dense(1): 1280 weights + 1 bias = 1281 trainable params
    """
    base_model = applications.EfficientNetB0(
        weights='imagenet', 
        include_top=False, 
        input_shape=(*IMG_SIZE, 3)
    )
    
    # Freeze all layers of the backbone (transfer learning with frozen features)
    base_model.trainable = False
    
    # Verify frozen backbone
    print(f"EfficientNetB0 backbone layers: {len(base_model.layers)}")
    print(f"Backbone trainable: {base_model.trainable}")
    
    inputs = tf.keras.Input(shape=(*IMG_SIZE, 3))
    x = applications.efficientnet.preprocess_input(inputs)
    
    # Extract features with frozen backbone
    x = base_model(x, training=False)
    
    # Classification head (only trainable part)
    x = layers.GlobalAveragePooling2D(name='gap')(x)  # Output: 1280 features
    x = layers.Dropout(0.5, name='dropout')(x)
    outputs = layers.Dense(1, activation='sigmoid', name='classifier')(x)  # 1280*1 + 1 = 1281 params
    
    model = models.Model(inputs, outputs, name='EfficientNetB0_Frozen')
    
    # Print parameter summary
    total_params = model.count_params()
    trainable_params = sum([tf.size(w).numpy() for w in model.trainable_weights])
    non_trainable_params = total_params - trainable_params
    
    print(f"\n{'='*60}")
    print(f"Model Architecture Summary:")
    print(f"{'='*60}")
    print(f"Total parameters:        {total_params:,}")
    print(f"Trainable parameters:    {trainable_params:,}")
    print(f"Non-trainable parameters: {non_trainable_params:,}")
    print(f"{'='*60}\n")
    
    return model, base_model

def get_dataset(filepaths, labels, augment=False, shuffle=False):
    def load_img(path, label):
        def _load_and_preprocess(p):
            p = p.decode('utf-8')
            img_bgr = cv2.imread(p)
            if img_bgr is None:
                return np.zeros((224, 224, 3), dtype=np.float32)
            norm_img = normalize_drawing(img_bgr)
            return norm_img.astype(np.float32)

        img = tf.numpy_function(_load_and_preprocess, [path], tf.float32)
        img.set_shape((*IMG_SIZE, 3))
        return img, label

    ds = tf.data.Dataset.from_tensor_slices((filepaths, labels))
    ds = ds.map(load_img, num_parallel_calls=tf.data.AUTOTUNE)
    if augment:
        def py_aug(img, label):
            img = tf.image.random_flip_left_right(img)
            img = tf.image.random_flip_up_down(img)
            img = tf.image.random_brightness(img, 0.2)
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
    model, _ = build_model()
    train_ds = get_dataset(X_files, y, augment=True, shuffle=True)
    
    model.compile(optimizer=optimizers.Adam(1e-3), loss='binary_crossentropy', metrics=['accuracy'])
    model.fit(train_ds, epochs=20, verbose=1)
    
    model.save_weights(f'{modality}_dl_model.weights.h5')
    print(f"Saved {modality}_dl_model.weights.h5")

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
        
        model, _ = build_model()
        
        model.compile(optimizer=optimizers.Adam(1e-3), loss='binary_crossentropy', metrics=['accuracy'])
        model.fit(train_ds, validation_data=val_ds, epochs=15, verbose=0)
        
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
    # Display model architecture first
    print("\n" + "="*60)
    print("FROZEN BACKBONE ARCHITECTURE VERIFICATION")
    print("="*60)
    test_model, _ = build_model()
    test_model.summary()
    
    print("\nLayer-by-layer trainability:")
    for i, layer in enumerate(test_model.layers):
        print(f"  [{i}] {layer.name:30s} | Trainable: {layer.trainable} | Params: {layer.count_params():,}")
    
    # Run cross-validation and training
    run_grouped_kfold('spiral')
    run_grouped_kfold('wave')

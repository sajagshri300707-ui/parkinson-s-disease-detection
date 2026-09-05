"""
Train Deep Learning Model for Spiral and Wave using EfficientNetB0.
Implements Adaptive Preprocessing, Grouped 5-Fold Cross-Validation, and Weight Saving.
"""
import os, glob, re
import numpy as np
import cv2
import tensorflow as tf
from tensorflow.keras import layers, models, applications, optimizers, callbacks
from sklearn.model_selection import GroupKFold, StratifiedGroupKFold
from sklearn.metrics import accuracy_score, confusion_matrix, roc_auc_score

print(f"TensorFlow Version: {tf.__version__}")

BASE_DIR = r'C:\Users\SAJAG\Downloads\Parkinsons disease detection\archive'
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
                
    subject_ids = np.array(subject_ids)
    print("\n[Verification] Subject mapping (first 10):")
    for f, g, label in zip(filepaths[:10], subject_ids[:10], labels[:10]):
        print(f"  {os.path.basename(f)} -> {g} | label: {label}")
        
    return np.array(filepaths), np.array(labels), subject_ids

def build_model(unfreeze_layers=20):
    base_model = applications.EfficientNetB0(weights='imagenet', include_top=False, input_shape=(*IMG_SIZE, 3))
    
    # Unfreeze the top layers for fine-tuning
    base_model.trainable = True
    for layer in base_model.layers[:-unfreeze_layers]:
        layer.trainable = False
    
    inputs = tf.keras.Input(shape=(*IMG_SIZE, 3))
    x = applications.efficientnet.preprocess_input(inputs)
    x = base_model(x, training=False)
    
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.5)(x)
    outputs = layers.Dense(1, activation='sigmoid', kernel_regularizer=tf.keras.regularizers.l2(1e-4))(x)
    
    model = models.Model(inputs, outputs)
    return model, base_model

def get_dataset(filepaths, labels, augment=False, shuffle=False):
    def load_img(path, label):
        def _load_and_preprocess(p, do_aug):
            p = p.decode('utf-8')
            img_bgr = cv2.imread(p)
            if img_bgr is None:
                return np.zeros((224, 224, 3), dtype=np.float32)
                
            if do_aug:
                import random
                # Random rotation (-8 to 8 degrees) and scaling (0.95 to 1.05)
                if random.random() < 0.5:
                    h, w = img_bgr.shape[:2]
                    angle = random.uniform(-8, 8)
                    scale = random.uniform(0.95, 1.05)
                    M = cv2.getRotationMatrix2D((w/2, h/2), angle, scale)
                    # Translation (-5% to 5%)
                    M[0, 2] += random.uniform(-0.05, 0.05) * w
                    M[1, 2] += random.uniform(-0.05, 0.05) * h
                    img_bgr = cv2.warpAffine(img_bgr, M, (w, h), borderValue=(255,255,255))
                # Mild blur
                if random.random() < 0.2:
                    img_bgr = cv2.GaussianBlur(img_bgr, (3, 3), 0)
                # Gaussian noise
                if random.random() < 0.2:
                    noise = np.random.normal(0, 5, img_bgr.shape).astype(np.float32)
                    img_bgr = np.clip(img_bgr.astype(np.float32) + noise, 0, 255).astype(np.uint8)
                    
            norm_img = normalize_drawing(img_bgr)
            return norm_img.astype(np.float32)

        img = tf.numpy_function(_load_and_preprocess, [path, augment], tf.float32)
        img.set_shape((*IMG_SIZE, 3))
        return img, label

    ds = tf.data.Dataset.from_tensor_slices((filepaths, labels))
    ds = ds.map(load_img, num_parallel_calls=tf.data.AUTOTUNE)
    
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

def train_final_model(modality, X_files, y, epochs):
    unfreeze_layers = 40 if modality == 'wave' else 20
    print(f"\n--- Training Final Model on 100% Data for {modality.upper()} ({epochs} epochs, {unfreeze_layers} unfrozen) ---")
    model, _ = build_model(unfreeze_layers=unfreeze_layers)
    train_ds = get_dataset(X_files, y, augment=True, shuffle=True)
    
    model.compile(optimizer=optimizers.Adam(1e-5), loss='binary_crossentropy', metrics=['accuracy'])
    model.fit(train_ds, epochs=epochs, verbose=1)
    
    model.save_weights(f'{modality}_dl_model.weights.h5')
    print(f"Saved {modality}_dl_model.weights.h5")

def run_grouped_kfold(modality, n_splits=5):
    print(f"\n{'='*60}\nRunning Stratified Subject-Level {n_splits}-Fold CV for {modality.upper()}\n{'='*60}")
    print("NOTE: Original dataset training/testing partitions are pooled for this robust subject-level evaluation.")
    X_files, y, groups = get_files_and_labels(modality)
    
    if len(X_files) == 0:
        print(f"No files found for {modality}.")
        return
        
    gkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=42)
    
    accuracies, sensitivities, specificities, aucs = [], [], [], []
    best_epochs, best_val_losses = [], []
    
    for fold, (train_idx, test_idx) in enumerate(gkf.split(X_files, y, groups)):
        print(f"\n--- Fold {fold+1}/{n_splits} ---")
        
        train_files, val_files = X_files[train_idx], X_files[test_idx]
        train_y, val_y = y[train_idx], y[test_idx]
        
        train_ds = get_dataset(train_files, train_y, augment=True, shuffle=True)
        val_ds = get_dataset(val_files, val_y, augment=False, shuffle=False)
        
        epochs = 50 if modality == 'wave' else 25
        unfreeze_layers = 40 if modality == 'wave' else 20
        
        model, _ = build_model(unfreeze_layers=unfreeze_layers)
        
        model.compile(optimizer=optimizers.Adam(1e-5), loss='binary_crossentropy', metrics=['accuracy'])
        history = model.fit(train_ds, validation_data=val_ds, epochs=epochs, verbose=0)
        
        val_losses = history.history['val_loss']
        best_epoch = np.argmin(val_losses) + 1
        best_val_loss = np.min(val_losses)
        best_epochs.append(best_epoch)
        best_val_losses.append(best_val_loss)
        
        y_pred_prob = model.predict(val_ds).flatten()
        acc, sens, spec, auc = evaluate_metrics(val_y, y_pred_prob)
        
        print(f"Acc: {acc:.4f} | Sens: {sens:.4f} | Spec: {spec:.4f} | AUC: {auc:.4f} | Best Epoch: {best_epoch} (Loss: {best_val_loss:.4f})")
        accuracies.append(acc)
        sensitivities.append(sens)
        specificities.append(spec)
        aucs.append(auc)
        
    print(f"\nFinal Stratified Subject-Level {n_splits}-Fold CV Results for {modality.upper()}:")
    print(f"Accuracy:    {np.mean(accuracies):.4f} ± {np.std(accuracies):.4f}")
    print(f"Sensitivity: {np.mean(sensitivities):.4f} ± {np.std(sensitivities):.4f}")
    print(f"Specificity: {np.mean(specificities):.4f} ± {np.std(specificities):.4f}")
    print(f"AUC:         {np.mean(aucs):.4f} ± {np.std(aucs):.4f}")
    
    median_epoch = int(np.median(best_epochs))
    print(f"Median Best Epoch across folds: {median_epoch}")
    
    train_final_model(modality, X_files, y, median_epoch)

if __name__ == '__main__':
    # run_grouped_kfold('spiral') # Spiral is already optimized
    run_grouped_kfold('wave')

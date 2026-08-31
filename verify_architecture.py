"""
Quick verification script to check the frozen backbone architecture.
Shows that only 1281 parameters are trainable.
"""
import tensorflow as tf
from tensorflow.keras import layers, models, applications

IMG_SIZE = (224, 224)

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
    print(f"\nEfficientNetB0 backbone layers: {len(base_model.layers)}")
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
    
    return model, base_model

if __name__ == '__main__':
    print("="*70)
    print("FROZEN EFFICIENTNET BACKBONE ARCHITECTURE VERIFICATION")
    print("="*70)
    
    model, backbone = build_model()
    
    # Get parameter counts
    total_params = model.count_params()
    trainable_params = sum([tf.size(w).numpy() for w in model.trainable_weights])
    non_trainable_params = total_params - trainable_params
    
    print(f"\n{'='*70}")
    print(f"MODEL PARAMETER SUMMARY:")
    print(f"{'='*70}")
    print(f"Total parameters:         {total_params:,}")
    print(f"Trainable parameters:     {trainable_params:,}")
    print(f"Non-trainable parameters: {non_trainable_params:,}")
    print(f"{'='*70}\n")
    
    # Verify it's exactly 1281
    assert trainable_params == 1281, f"Expected 1281 trainable params, got {trainable_params}"
    print("✓ SUCCESS: Exactly 1281 trainable parameters confirmed!")
    
    print("\n" + "="*70)
    print("FULL MODEL SUMMARY:")
    print("="*70)
    model.summary()
    
    print("\n" + "="*70)
    print("LAYER-BY-LAYER TRAINABILITY:")
    print("="*70)
    for i, layer in enumerate(model.layers):
        params = layer.count_params()
        trainable_status = "✓ TRAINABLE" if layer.trainable else "✗ FROZEN"
        print(f"[{i:2d}] {layer.name:30s} | {trainable_status:15s} | Params: {params:,}")
    
    print("\n" + "="*70)
    print("TRAINABLE WEIGHTS BREAKDOWN:")
    print("="*70)
    for weight in model.trainable_weights:
        print(f"  {weight.name:40s} | Shape: {weight.shape} | Elements: {tf.size(weight).numpy():,}")
    
    print("\n" + "="*70)
    print("✓ Architecture verified successfully!")
    print("✓ Frozen backbone: EfficientNetB0 (pretrained on ImageNet)")
    print("✓ Trainable head: GAP → Dropout(0.5) → Dense(1, sigmoid)")
    print("✓ Total trainable parameters: 1,281")
    print("="*70)

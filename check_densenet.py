"""Check what the DenseNet model was trained on and its architecture"""
import json, os

# Check notebook
print("=== NOTEBOOK CELLS MENTIONING DENSENET / MODEL SAVE ===")
with open('Parkinsons_Detection.ipynb','r',encoding='utf-8') as f:
    nb = json.load(f)

for i, cell in enumerate(nb['cells']):
    src = ''.join(cell['source'])
    keywords = ['densenet','dense_net','custom_dense','.h5','model.save',
                'val_acc','val_accuracy','test_acc','history','compile','fit(']
    if any(k in src.lower() for k in keywords):
        print(f'\n--- Cell {i} ({cell["cell_type"]}) ---')
        print(src[:800])

# Check if keras/tensorflow available and load model
print("\n\n=== DENSENET MODEL INFO ===")
try:
    import tensorflow as tf
    model = tf.keras.models.load_model('archive/custom_densenet_model.h5')
    print("Model loaded successfully")
    model.summary()
except ImportError:
    print("TensorFlow not installed - cannot inspect model")
except Exception as e:
    print(f"Error loading: {e}")

# Check what dataset it was likely trained on
print("\n=== DATASET STRUCTURE ===")
for root, dirs, files in os.walk('archive/Dataset'):
    level = root.replace('archive/Dataset', '').count(os.sep)
    indent = ' ' * 2 * level
    print(f'{indent}{os.path.basename(root)}/')
    if level >= 2:
        print(f'{indent}  {len(files)} files')
        break
    for d in dirs:
        pass

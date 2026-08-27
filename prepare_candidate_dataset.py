import os
import json
import shutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_LAKE_DIR = os.path.join(BASE_DIR, "data_lake")
INDEX_FILE = os.path.join(DATA_LAKE_DIR, "dataset_index.jsonl")
CANDIDATE_DIR = os.path.join(DATA_LAKE_DIR, "candidate_dataset")

def prepare_candidate_dataset():
    if not os.path.exists(INDEX_FILE):
        print("No dataset index found. No data collected yet.")
        return

    eligible_count = 0
    hard_examples = 0
    
    # Clean previous candidate dir if it exists
    if os.path.exists(CANDIDATE_DIR):
        shutil.rmtree(CANDIDATE_DIR)
        
    os.makedirs(os.path.join(CANDIDATE_DIR, "healthy"), exist_ok=True)
    os.makedirs(os.path.join(CANDIDATE_DIR, "parkinson"), exist_ok=True)

    with open(INDEX_FILE, "r") as f:
        for line in f:
            if not line.strip():
                continue
            entry = json.loads(line)
            
            if entry.get("training_eligible"):
                eligible_count += 1
                
                # Check for hard examples (model predicted one thing, user said another)
                model_pred = entry.get("model_prediction")
                user_lbl = entry.get("user_label")
                if model_pred and user_lbl and model_pred != user_lbl:
                    hard_examples += 1
                    
                # Copy to candidate folder for training
                src_image = entry.get("image_path")
                if os.path.exists(src_image):
                    dst_folder = os.path.join(CANDIDATE_DIR, user_lbl)
                    dst_image = os.path.join(dst_folder, os.path.basename(src_image))
                    shutil.copy2(src_image, dst_image)

    print("========================================")
    print(" Candidate Dataset Preparation Complete")
    print("========================================")
    print(f" Total Eligible Samples: {eligible_count}")
    print(f" Hard Examples Found:    {hard_examples} (High Value!)")
    print(f" Output Directory:       {CANDIDATE_DIR}")
    print("========================================")
    print("These samples are now ready for controlled offline retraining.")

if __name__ == "__main__":
    prepare_candidate_dataset()

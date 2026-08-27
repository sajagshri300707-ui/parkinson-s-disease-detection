import os
import json
import uuid
from datetime import datetime, timezone
import aiofiles

# Use a data_lake folder in the project root
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_LAKE_DIR = os.path.join(BASE_DIR, "data_lake")
IMAGES_DIR = os.path.join(DATA_LAKE_DIR, "images")
INDEX_FILE = os.path.join(DATA_LAKE_DIR, "dataset_index.jsonl")

# Ensure directories exist
os.makedirs(IMAGES_DIR, exist_ok=True)

async def save_unlabeled_prediction(file_bytes: bytes, draw_type: str, prediction_result: dict, ext: str) -> str:
    """
    Saves the uploaded image and creates an 'unlabeled' entry in the dataset index.
    Returns the generated UUID.
    """
    sample_id = str(uuid.uuid4())
    filename = f"{sample_id}.{ext}"
    image_path = os.path.join(IMAGES_DIR, filename)
    
    # Save the raw image
    async with aiofiles.open(image_path, "wb") as f:
        await f.write(file_bytes)
        
    # Create the dataset entry
    entry = {
        "uuid": sample_id,
        "image_path": image_path,
        "draw_type": draw_type,
        "model_prediction": prediction_result.get("label"),
        "model_probability": prediction_result.get("raw_prob"),
        "user_label": None,
        "label_source": None,
        "status": "unlabeled",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "training_eligible": False
    }
    
    # Append to JSONL
    async with aiofiles.open(INDEX_FILE, "a") as f:
        await f.write(json.dumps(entry) + "\n")
        
    return sample_id

async def update_user_feedback(sample_id: str, user_label: str) -> bool:
    """
    Updates an existing entry in the dataset index with the user's ground truth label.
    user_label should be 'healthy', 'parkinson', or 'unknown'.
    """
    if not os.path.exists(INDEX_FILE):
        return False
        
    updated = False
    lines = []
    
    # We read all lines and write back (inefficient for massive files, but fine for prototype)
    async with aiofiles.open(INDEX_FILE, "r") as f:
        async for line in f:
            if not line.strip():
                continue
            entry = json.loads(line)
            if entry.get("uuid") == sample_id:
                entry["user_label"] = user_label
                entry["label_source"] = "user_reported"
                entry["status"] = "labeled"
                
                # Only healthy/parkinson are eligible for training, unknown is ignored
                if user_label in ["healthy", "parkinson"]:
                    entry["training_eligible"] = True
                else:
                    entry["training_eligible"] = False
                    
                updated = True
            lines.append(json.dumps(entry) + "\n")
            
    if updated:
        async with aiofiles.open(INDEX_FILE, "w") as f:
            for line in lines:
                await f.write(line)
                
    return updated

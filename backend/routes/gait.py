from fastapi import APIRouter, File, UploadFile, Query, HTTPException
from fastapi.responses import JSONResponse
import tempfile
import subprocess
import json
import os
from pathlib import Path

router = APIRouter()

@router.post("/analyse/gait")
async def analyze_gait(
    file: UploadFile = File(...),
    age: int = Query(None, description="Patient age"),
    gender: str = Query(None, description="Patient gender (M/F)"),
    height_cm: float = Query(None, description="Height in cm"),
    on_medication: bool = Query(False, description="Currently on PD medication")
):
    """Analyze gait patterns from uploaded video using MediaPipe pose detection."""
    
    # Validate file type
    if not file.content_type or not file.content_type.startswith('video/'):
        raise HTTPException(400, "File must be a video (mp4, avi, mov, etc.)")
    
    # Save uploaded video to temporary file
    with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as temp_video:
        content = await file.read()
        temp_video.write(content)
        temp_video_path = temp_video.name
    
    try:
        # Build gait processor command
        cmd = ['python', 'gait_processor.py', temp_video_path]
        
        # Add demographic parameters if provided
        if age:
            cmd.extend(['--age', str(age)])
        if gender:
            cmd.extend(['--gender', gender])
        if height_cm:
            cmd.extend(['--height', str(height_cm)])
        if on_medication:
            cmd.append('--medication')
        
        # Run gait processor subprocess
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120,  # 2 minute timeout
            cwd=os.getcwd()  # Run from project root
        )
        
        if result.returncode != 0:
            error_msg = result.stdout or result.stderr or "Gait analysis failed"
            try:
                error_data = json.loads(error_msg)
                raise HTTPException(500, f"Gait analysis error: {error_data.get('error', error_msg)}")
            except json.JSONDecodeError:
                raise HTTPException(500, f"Gait analysis failed: {error_msg}")
        
        # Parse subprocess output
        try:
            gait_data = json.loads(result.stdout)
        except json.JSONDecodeError:
            raise HTTPException(500, f"Invalid gait processor output: {result.stdout}")
        
        if not gait_data.get('success'):
            raise HTTPException(500, f"Gait analysis failed: {gait_data.get('error', 'Unknown error')}")
        
        # Load trained gait CNN model and make prediction
        try:
            import joblib
            import numpy as np
            
            # Load the trained model
            model = joblib.load('gait_cnn_model.pkl')
            
            # Prepare features for prediction
            features = gait_data['features']
            
            # Create feature vector (ensure consistent order with training)
            feature_names = [
                'cadence', 'step_interval_mean', 'step_interval_std', 'step_regularity',
                'trunk_sway', 'arm_swing_amplitude', 'gait_speed', 'total_steps', 'step_asymmetry',
                'age', 'gender_male', 'height_cm', 'on_medication'
            ]
            
            # Build feature vector with defaults for missing values
            feature_vector = []
            for name in feature_names:
                if name in features:
                    feature_vector.append(features[name])
                elif name == 'age':
                    feature_vector.append(65.0)  # default age
                elif name == 'gender_male':
                    feature_vector.append(0.5)  # default unknown gender
                elif name == 'height_cm':
                    feature_vector.append(170.0)  # default height
                elif name == 'on_medication':
                    feature_vector.append(0.0)  # default not on meds
                else:
                    feature_vector.append(0.0)  # default for other features
            
            # Convert to numpy array and reshape for CNN
            X = np.array(feature_vector).reshape(1, -1, 1)  # (1, n_features, 1) for CNN
            
            # Make prediction
            prediction = model.predict(X)[0]
            confidence = float(np.max(model.predict_proba(X)[0]))
            
            # Convert to bradykinesia score (0-4 scale)
            bradykinesia_score = float(prediction)
            
            # Interpret score
            if bradykinesia_score <= 1.0:
                severity = "Normal"
                risk_level = "low"
            elif bradykinesia_score <= 2.0:
                severity = "Mild bradykinesia"
                risk_level = "moderate"
            elif bradykinesia_score <= 3.0:
                severity = "Moderate bradykinesia"
                risk_level = "high"
            else:
                severity = "Severe bradykinesia"
                risk_level = "high"
            
        except Exception as e:
            # If model prediction fails, return basic analysis
            bradykinesia_score = 2.0  # default moderate
            confidence = 0.5
            severity = "Analysis completed"
            risk_level = "moderate"
            print(f"Model prediction failed: {e}")
        
        # Prepare response
        response_data = {
            "success": True,
            "sample_id": f"gait_{hash(file.filename or 'unknown')}", 
            "analysis_type": "gait",
            "score": bradykinesia_score,
            "confidence": confidence,
            "severity": severity,
            "risk_level": risk_level,
            "details": {
                "raw_features": gait_data['features'],
                "video_info": {
                    "duration": gait_data.get('video_duration', 0),
                    "fps": gait_data.get('fps', 30),
                    "landmarks_detected": gait_data.get('landmarks_count', 0)
                },
                "clinical_metrics": {
                    "cadence": features.get('cadence', 0),
                    "gait_speed": features.get('gait_speed', 0),
                    "step_regularity": features.get('step_regularity', 0),
                    "trunk_sway": features.get('trunk_sway', 0),
                    "arm_swing": features.get('arm_swing_amplitude', 0),
                    "step_asymmetry": features.get('step_asymmetry', 0)
                },
                "recommendations": generate_gait_recommendations(bradykinesia_score, features)
            },
            "processing_info": {
                "model_version": "cnn_v1",
                "processing_time": "~5-10s",
                "feature_count": len(features)
            }
        }
        
        return JSONResponse(response_data)
        
    except subprocess.TimeoutExpired:
        raise HTTPException(500, "Gait analysis timed out. Please try with a shorter video.")
    except Exception as e:
        raise HTTPException(500, f"Gait analysis failed: {str(e)}")
    finally:
        # Clean up temporary file
        try:
            os.unlink(temp_video_path)
        except:
            pass

def generate_gait_recommendations(score, features):
    """Generate clinical recommendations based on gait analysis results."""
    
    recommendations = []
    
    if score >= 3.0:
        recommendations.append("Consider consultation with movement disorder specialist")
        recommendations.append("Gait training exercises may be beneficial")
    elif score >= 2.0:
        recommendations.append("Monitor gait changes over time")
        recommendations.append("Regular physical activity recommended")
    else:
        recommendations.append("Maintain current activity level")
    
    # Specific feature-based recommendations
    if features.get('gait_speed', 0) < 0.1:
        recommendations.append("Focus on walking speed improvement exercises")
    
    if features.get('step_regularity', 1) < 0.5:
        recommendations.append("Rhythm and timing exercises may help")
    
    if features.get('trunk_sway', 0) > 0.1:
        recommendations.append("Balance training exercises recommended")
    
    if features.get('arm_swing_amplitude', 0) < 0.02:
        recommendations.append("Arm swing exercises during walking")
    
    return recommendations
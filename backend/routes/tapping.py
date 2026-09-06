from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional
import numpy as np

router = APIRouter()

class TappingData(BaseModel):
    """Finger tapping test data structure."""
    timestamps: List[float]  # timestamps of taps in seconds
    coordinates: Optional[List[List[float]]] = None  # [[x1,y1], [x2,y2], ...] if available
    hand: str = "right"  # which hand was used
    age: Optional[int] = None
    gender: Optional[str] = None
    on_medication: Optional[bool] = False

@router.post("/analyse/tapping")
async def analyze_tapping(data: TappingData):
    """Analyze finger tapping test data for bradykinesia detection."""
    
    if not data.timestamps or len(data.timestamps) < 3:
        raise HTTPException(400, "Need at least 3 tapping events for analysis")
    
    if len(data.timestamps) > 1000:
        raise HTTPException(400, "Too many tapping events (max 1000)")
    
    try:
        # Extract temporal features
        timestamps = np.array(data.timestamps)
        intervals = np.diff(timestamps)  # time between consecutive taps
        
        if len(intervals) == 0:
            raise HTTPException(400, "Invalid timestamp sequence")
        
        # Core bradykinesia features
        features = extract_tapping_features(timestamps, data.coordinates, data)
        
        # Simple rule-based scoring (in production, would use trained ML model)
        bradykinesia_score = compute_bradykinesia_score(features)
        
        # Determine severity and risk
        if bradykinesia_score <= 1.0:
            severity = "Normal tapping"
            risk_level = "low"
            confidence = 0.85
        elif bradykinesia_score <= 2.0:
            severity = "Mild bradykinesia"
            risk_level = "moderate" 
            confidence = 0.75
        elif bradykinesia_score <= 3.0:
            severity = "Moderate bradykinesia"
            risk_level = "high"
            confidence = 0.80
        else:
            severity = "Severe bradykinesia"
            risk_level = "high"
            confidence = 0.90
        
        response_data = {
            "success": True,
            "sample_id": f"tapping_{hash(str(data.timestamps))}", 
            "analysis_type": "tapping",
            "score": float(bradykinesia_score),
            "confidence": confidence,
            "severity": severity,
            "risk_level": risk_level,
            "details": {
                "raw_features": features,
                "test_info": {
                    "duration": float(timestamps[-1] - timestamps[0]),
                    "total_taps": len(timestamps),
                    "hand_used": data.hand,
                    "average_frequency": len(timestamps) / (timestamps[-1] - timestamps[0]) if timestamps[-1] > timestamps[0] else 0
                },
                "clinical_metrics": {
                    "tap_frequency": features["frequency"],
                    "rhythm_consistency": features["rhythm_regularity"], 
                    "amplitude_decline": features.get("amplitude_decline", 0),
                    "hesitation_ratio": features.get("hesitation_ratio", 0),
                    "fatigue_index": features.get("fatigue_index", 0)
                },
                "recommendations": generate_tapping_recommendations(bradykinesia_score, features)
            },
            "processing_info": {
                "model_version": "rule_based_v1",
                "processing_time": "<1s",
                "feature_count": len(features)
            }
        }
        
        return JSONResponse(response_data)
        
    except Exception as e:
        raise HTTPException(500, f"Tapping analysis failed: {str(e)}")

def extract_tapping_features(timestamps, coordinates=None, metadata=None):
    """Extract clinical features from finger tapping data."""
    
    features = {}
    intervals = np.diff(timestamps)
    
    # Temporal features
    features["frequency"] = len(timestamps) / (timestamps[-1] - timestamps[0]) if timestamps[-1] > timestamps[0] else 0
    features["interval_mean"] = float(np.mean(intervals))
    features["interval_std"] = float(np.std(intervals))
    features["rhythm_regularity"] = float(1.0 / (1.0 + np.std(intervals))) if np.std(intervals) > 0 else 1.0
    
    # Bradykinesia-specific features
    
    # 1. Progressive slowing (bradykinesia hallmark)
    if len(intervals) >= 5:
        # Compare first half vs second half frequency
        mid = len(intervals) // 2
        early_freq = mid / (timestamps[mid] - timestamps[0])
        late_freq = (len(intervals) - mid) / (timestamps[-1] - timestamps[mid])
        features["frequency_decline"] = float(max(0, early_freq - late_freq))
    else:
        features["frequency_decline"] = 0.0
    
    # 2. Hesitation detection (long pauses)
    mean_interval = np.mean(intervals)
    hesitations = intervals > (mean_interval * 2.5)  # pauses >2.5x normal
    features["hesitation_ratio"] = float(np.sum(hesitations) / len(intervals))
    
    # 3. Fatigue index (increasing intervals over time)
    if len(intervals) >= 4:
        # Linear trend in interval duration
        x = np.arange(len(intervals))
        slope = np.polyfit(x, intervals, 1)[0]  # positive slope = getting slower
        features["fatigue_index"] = float(max(0, slope))
    else:
        features["fatigue_index"] = 0.0
    
    # 4. Amplitude analysis (if coordinates provided)
    if coordinates and len(coordinates) == len(timestamps):
        coords = np.array(coordinates)
        
        # Distance between consecutive taps
        distances = np.sqrt(np.sum(np.diff(coords, axis=0)**2, axis=1))
        
        if len(distances) > 0:
            features["amplitude_mean"] = float(np.mean(distances))
            features["amplitude_std"] = float(np.std(distances))
            
            # Progressive amplitude reduction (another bradykinesia sign)
            if len(distances) >= 5:
                mid = len(distances) // 2
                early_amp = np.mean(distances[:mid])
                late_amp = np.mean(distances[mid:])
                features["amplitude_decline"] = float(max(0, early_amp - late_amp))
            else:
                features["amplitude_decline"] = 0.0
        else:
            features["amplitude_mean"] = 0.0
            features["amplitude_std"] = 0.0
            features["amplitude_decline"] = 0.0
    else:
        # No spatial data available
        features["amplitude_mean"] = 0.0
        features["amplitude_std"] = 0.0 
        features["amplitude_decline"] = 0.0
    
    # Add demographic features if available
    if metadata:
        if metadata.age:
            features["age"] = float(metadata.age)
        if metadata.gender:
            features["gender_male"] = 1.0 if metadata.gender.lower() in ['m', 'male'] else 0.0
        if metadata.on_medication is not None:
            features["on_medication"] = 1.0 if metadata.on_medication else 0.0
    
    return features

def compute_bradykinesia_score(features):
    """Compute bradykinesia score (0-4) based on extracted features."""
    
    score = 0.0
    
    # Frequency scoring (normal: 4-6 Hz)
    freq = features["frequency"]
    if freq < 2.0:
        score += 2.0  # Very slow
    elif freq < 3.5:
        score += 1.0  # Moderately slow
    # Normal range: no penalty
    
    # Rhythm irregularity scoring
    regularity = features["rhythm_regularity"]
    if regularity < 0.3:
        score += 1.5  # Very irregular
    elif regularity < 0.6:
        score += 0.5  # Moderately irregular
    
    # Progressive slowing (key bradykinesia sign)
    decline = features["frequency_decline"]
    if decline > 1.0:
        score += 1.5  # Significant slowing
    elif decline > 0.5:
        score += 0.8  # Moderate slowing
    
    # Hesitation/freezing
    hesitation = features["hesitation_ratio"]
    if hesitation > 0.3:
        score += 1.0  # Frequent hesitations
    elif hesitation > 0.15:
        score += 0.5  # Some hesitations
    
    # Amplitude reduction (if available)
    amp_decline = features.get("amplitude_decline", 0)
    if amp_decline > 0:
        score += min(1.0, amp_decline * 2)  # Progressive amplitude loss
    
    # Fatigue effect
    fatigue = features.get("fatigue_index", 0)
    if fatigue > 0.01:
        score += min(0.5, fatigue * 50)  # Getting progressively slower
    
    # Cap at 4.0 (maximum severity)
    return min(4.0, score)

def generate_tapping_recommendations(score, features):
    """Generate recommendations based on tapping analysis."""
    
    recommendations = []
    
    if score >= 3.0:
        recommendations.append("Consider neurological evaluation for movement disorders")
        recommendations.append("Daily finger dexterity exercises recommended")
    elif score >= 2.0:
        recommendations.append("Monitor symptoms and consider follow-up assessment")
        recommendations.append("Hand and finger exercises may be beneficial")
    elif score >= 1.0:
        recommendations.append("Maintain regular hand exercise routine")
    else:
        recommendations.append("Normal finger tapping performance")
    
    # Feature-specific recommendations
    if features["frequency"] < 3.0:
        recommendations.append("Practice rapid alternating movements")
    
    if features["rhythm_regularity"] < 0.5:
        recommendations.append("Focus on rhythm and timing exercises")
    
    if features["frequency_decline"] > 0.5:
        recommendations.append("Work on maintaining consistent speed throughout tasks")
    
    if features.get("amplitude_decline", 0) > 0:
        recommendations.append("Practice maintaining full range of motion during repetitive tasks")
    
    return recommendations
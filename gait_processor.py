#!/usr/bin/env python3
"""
Standalone gait analysis processor using MediaPipe.
Runs in isolated subprocess to avoid protobuf conflicts.

Usage: python gait_processor.py video.mp4 [--age 65] [--gender M] [--height 170] [--medication]
"""

import argparse
import sys
import json
import cv2
import numpy as np
from pathlib import Path

try:
    import mediapipe as mp
except ImportError as e:
    print(json.dumps({
        "error": f"MediaPipe not available: {e}",
        "success": False
    }))
    sys.exit(1)

def extract_gait_features(video_path, demographics=None):
    """Extract gait features from video using MediaPipe Pose."""
    
    mp_pose = mp.solutions.pose
    mp_drawing = mp.solutions.drawing_utils
    
    # Initialize pose detection
    pose = mp_pose.Pose(
        static_image_mode=False,
        model_complexity=1,
        enable_segmentation=False,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5
    )
    
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError(f"Could not open video: {video_path}")
    
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frame_count = 0
    landmarks_sequence = []
    
    while cap.read()[0]:
        ret, frame = cap.read()
        if not ret:
            break
            
        frame_count += 1
        
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Process frame
        results = pose.process(rgb_frame)
        
        if results.pose_landmarks:
            # Extract key landmarks (hip, knee, ankle, foot)
            landmarks = results.pose_landmarks.landmark
            
            # Key pose landmarks for gait analysis
            frame_data = {
                'timestamp': frame_count / fps,
                'left_hip': [landmarks[23].x, landmarks[23].y, landmarks[23].z],
                'right_hip': [landmarks[24].x, landmarks[24].y, landmarks[24].z],
                'left_knee': [landmarks[25].x, landmarks[25].y, landmarks[25].z],
                'right_knee': [landmarks[26].x, landmarks[26].y, landmarks[26].z],
                'left_ankle': [landmarks[27].x, landmarks[27].y, landmarks[27].z],
                'right_ankle': [landmarks[28].x, landmarks[28].y, landmarks[28].z],
                'left_foot': [landmarks[31].x, landmarks[31].y, landmarks[31].z],
                'right_foot': [landmarks[32].x, landmarks[32].y, landmarks[32].z],
                'nose': [landmarks[0].x, landmarks[0].y, landmarks[0].z],
                'left_shoulder': [landmarks[11].x, landmarks[11].y, landmarks[11].z],
                'right_shoulder': [landmarks[12].x, landmarks[12].y, landmarks[12].z],
            }
            landmarks_sequence.append(frame_data)
    
    cap.release()
    pose.close()
    
    if len(landmarks_sequence) < 10:
        raise ValueError("Insufficient pose data detected. Please ensure person is clearly visible in video.")
    
    # Compute gait features
    features = compute_gait_features(landmarks_sequence, demographics)
    
    return {
        "success": True,
        "features": features,
        "landmarks_count": len(landmarks_sequence),
        "video_duration": frame_count / fps,
        "fps": fps
    }

def compute_gait_features(landmarks_sequence, demographics=None):
    """Compute clinical gait features from pose landmarks."""
    
    features = {}
    
    # Convert to numpy arrays for easier processing
    timestamps = np.array([frame['timestamp'] for frame in landmarks_sequence])
    
    # Extract step cycle features
    left_ankle_y = np.array([frame['left_ankle'][1] for frame in landmarks_sequence])
    right_ankle_y = np.array([frame['right_ankle'][1] for frame in landmarks_sequence])
    
    # Step detection (heel strikes = local minima in ankle height)
    left_steps = detect_steps(left_ankle_y, timestamps)
    right_steps = detect_steps(right_ankle_y, timestamps)
    
    # Gait speed estimation
    hip_positions = np.array([(
        (frame['left_hip'][0] + frame['right_hip'][0]) / 2,
        (frame['left_hip'][1] + frame['right_hip'][1]) / 2
    ) for frame in landmarks_sequence])
    
    # Horizontal displacement (assuming person walks roughly left-to-right or right-to-left)
    hip_displacement = np.diff(hip_positions[:, 0])  # x-direction movement
    total_displacement = np.sum(np.abs(hip_displacement))
    gait_speed = total_displacement / (timestamps[-1] - timestamps[0]) if len(timestamps) > 1 else 0
    
    # Step timing features
    step_times = left_steps + right_steps
    step_times.sort()
    
    if len(step_times) >= 2:
        step_intervals = np.diff(step_times)
        features['cadence'] = len(step_times) / (timestamps[-1] - timestamps[0]) * 60  # steps/minute
        features['step_interval_mean'] = float(np.mean(step_intervals))
        features['step_interval_std'] = float(np.std(step_intervals))
        features['step_regularity'] = float(1.0 / (1.0 + np.std(step_intervals)))  # inverse coefficient of variation
    else:
        features['cadence'] = 0
        features['step_interval_mean'] = 0
        features['step_interval_std'] = 0
        features['step_regularity'] = 0
    
    # Postural stability
    trunk_sway = compute_trunk_sway(landmarks_sequence)
    features['trunk_sway'] = trunk_sway
    
    # Arm swing
    arm_swing = compute_arm_swing(landmarks_sequence)
    features['arm_swing_amplitude'] = arm_swing
    
    # Gait speed
    features['gait_speed'] = float(gait_speed)
    
    # Step count
    features['total_steps'] = len(step_times)
    
    # Asymmetry (left vs right step timing)
    if len(left_steps) > 0 and len(right_steps) > 0:
        left_intervals = np.diff(left_steps) if len(left_steps) > 1 else [0]
        right_intervals = np.diff(right_steps) if len(right_steps) > 1 else [0]
        features['step_asymmetry'] = float(abs(np.mean(left_intervals) - np.mean(right_intervals)))
    else:
        features['step_asymmetry'] = 0
    
    # Add demographic features if provided
    if demographics:
        if 'age' in demographics:
            features['age'] = float(demographics['age'])
        if 'gender' in demographics:
            features['gender_male'] = 1.0 if demographics['gender'].lower() in ['m', 'male'] else 0.0
        if 'height_cm' in demographics:
            features['height_cm'] = float(demographics['height_cm'])
        if 'on_medication' in demographics:
            features['on_medication'] = 1.0 if demographics['on_medication'] else 0.0
    
    return features

def detect_steps(ankle_y, timestamps, min_height_diff=0.02):
    """Detect step events from ankle height trajectory."""
    from scipy.signal import find_peaks
    
    # Find local minima (heel strikes)
    # Invert signal to find minima as maxima
    inverted = -ankle_y
    peaks, _ = find_peaks(inverted, height=-1+min_height_diff, distance=10)
    
    # Convert peak indices to timestamps
    step_times = [timestamps[i] for i in peaks if i < len(timestamps)]
    return step_times

def compute_trunk_sway(landmarks_sequence):
    """Compute trunk sway as shoulder midpoint deviation."""
    shoulder_midpoints = np.array([
        ((frame['left_shoulder'][0] + frame['right_shoulder'][0]) / 2,
         (frame['left_shoulder'][1] + frame['right_shoulder'][1]) / 2)
        for frame in landmarks_sequence
    ])
    
    # Lateral sway (x-direction variability)
    lateral_sway = np.std(shoulder_midpoints[:, 0])
    
    # Vertical sway (y-direction variability)
    vertical_sway = np.std(shoulder_midpoints[:, 1])
    
    return float(lateral_sway + vertical_sway)

def compute_arm_swing(landmarks_sequence):
    """Compute arm swing amplitude from shoulder positions."""
    left_shoulder_x = np.array([frame['left_shoulder'][0] for frame in landmarks_sequence])
    right_shoulder_x = np.array([frame['right_shoulder'][0] for frame in landmarks_sequence])
    
    # Arm swing as variation in shoulder positions relative to trunk
    trunk_x = (left_shoulder_x + right_shoulder_x) / 2
    
    left_swing = np.std(left_shoulder_x - trunk_x)
    right_swing = np.std(right_shoulder_x - trunk_x)
    
    return float((left_swing + right_swing) / 2)

def main():
    parser = argparse.ArgumentParser(description='Gait analysis using MediaPipe')
    parser.add_argument('video', help='Path to video file')
    parser.add_argument('--age', type=int, help='Patient age')
    parser.add_argument('--gender', choices=['M', 'F', 'male', 'female'], help='Patient gender')
    parser.add_argument('--height', type=float, help='Height in cm')
    parser.add_argument('--medication', action='store_true', help='Currently on PD medication')
    
    args = parser.parse_args()
    
    # Prepare demographics
    demographics = {}
    if args.age:
        demographics['age'] = args.age
    if args.gender:
        demographics['gender'] = args.gender
    if args.height:
        demographics['height_cm'] = args.height
    if args.medication:
        demographics['on_medication'] = True
    
    try:
        video_path = Path(args.video)
        if not video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        result = extract_gait_features(video_path, demographics)
        print(json.dumps(result, indent=2))
        
    except Exception as e:
        print(json.dumps({
            "error": str(e),
            "success": False
        }))
        sys.exit(1)

if __name__ == '__main__':
    main()
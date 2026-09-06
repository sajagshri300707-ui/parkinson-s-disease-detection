"""
Create a simple test audio file for voice analysis testing.
"""
import numpy as np
import wave
import os

def create_test_audio():
    # Audio parameters
    duration = 3.0  # seconds
    sample_rate = 22050
    frequency = 440  # A4 note
    
    # Generate a simple sine wave
    t = np.linspace(0, duration, int(sample_rate * duration))
    audio_data = np.sin(2 * np.pi * frequency * t)
    
    # Add some variation to make it more realistic
    noise = np.random.normal(0, 0.1, len(audio_data))
    audio_data = audio_data + noise
    
    # Normalize and convert to 16-bit integer
    audio_data = np.clip(audio_data, -1.0, 1.0)
    audio_data = (audio_data * 32767).astype(np.int16)
    
    # Save as WAV file
    output_path = "test_data/test_audio.wav"
    os.makedirs("test_data", exist_ok=True)
    
    with wave.open(output_path, 'w') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 2 bytes per sample (16-bit)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_data.tobytes())
    
    print(f"✅ Created test audio file: {output_path}")
    print(f"   Duration: {duration}s, Sample Rate: {sample_rate}Hz")

if __name__ == "__main__":
    create_test_audio()
"""
Create a simple test spiral image for drawing analysis testing.
"""
import numpy as np
from PIL import Image, ImageDraw
import math
import os

def create_spiral_image():
    # Image parameters
    width, height = 400, 400
    center_x, center_y = width // 2, height // 2
    
    # Create white background
    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)
    
    # Draw a simple spiral
    points = []
    for i in range(1000):
        t = i * 0.02  # Parameter
        r = t * 3     # Radius grows with t
        x = center_x + r * math.cos(t)
        y = center_y + r * math.sin(t)
        
        if 0 <= x < width and 0 <= y < height:
            points.append((x, y))
        
        if r > min(width, height) // 2:
            break
    
    # Draw the spiral as connected lines
    if len(points) > 1:
        for i in range(len(points) - 1):
            draw.line([points[i], points[i + 1]], fill='black', width=3)
    
    # Save the image
    output_path = "test_data/test_spiral.png"
    os.makedirs("test_data", exist_ok=True)
    img.save(output_path)
    
    print(f"✅ Created test spiral image: {output_path}")
    print(f"   Size: {width}x{height}px")

def create_wave_image():
    # Image parameters
    width, height = 400, 200
    
    # Create white background
    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)
    
    # Draw a simple wave
    points = []
    for x in range(width):
        y = height // 2 + 50 * math.sin(x * 0.02)
        points.append((x, y))
    
    # Draw the wave as connected lines
    for i in range(len(points) - 1):
        draw.line([points[i], points[i + 1]], fill='black', width=3)
    
    # Save the image
    output_path = "test_data/test_wave.png"
    img.save(output_path)
    
    print(f"✅ Created test wave image: {output_path}")
    print(f"   Size: {width}x{height}px")

if __name__ == "__main__":
    create_spiral_image()
    create_wave_image()
#!/usr/bin/env python3
"""Test the write_video_safe function directly"""
import cv2
import numpy as np
import os
from Tracker import write_video_safe

def test_write_video_safe():
    """Test write_video_safe function"""
    
    # Create test frames (simple colored frames)
    frames = []
    for i in range(10):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        # Add text to verify frame order
        cv2.putText(frame, f"Frame {i}", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        # Add a moving circle
        x = 100 + i * 20
        cv2.circle(frame, (x, 240), 30, (0, 0, 255), -1)
        frames.append(frame)
    
    print(f"Created {len(frames)} test frames")
    
    # Test writing to different formats
    test_cases = [
        "/tmp/test_output.mp4",
        "/tmp/test_output.avi",
    ]
    
    for output_path in test_cases:
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            print(f"\nTesting write to: {output_path}")
            result_path = write_video_safe(frames, 24, output_path)
            
            if os.path.exists(result_path):
                size = os.path.getsize(result_path)
                print(f"✓ Successfully wrote {size} bytes to {result_path}")
                
                # Verify we can read it back
                cap = cv2.VideoCapture(result_path)
                if cap.isOpened():
                    frame_count = 0
                    while True:
                        ret, frame = cap.read()
                        if not ret:
                            break
                        frame_count += 1
                    cap.release()
                    print(f"✓ Successfully read back {frame_count} frames")
                else:
                    print(f"✗ Failed to open output file for reading")
            else:
                print(f"✗ Output file not created: {result_path}")
                
        except Exception as e:
            print(f"✗ Error: {e}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    test_write_video_safe()

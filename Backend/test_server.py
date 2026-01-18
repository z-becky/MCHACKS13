"""
Test script for the Flask server
Tests video processing with the Echo model
"""
import requests
import os

# Server URL
BASE_URL = "http://localhost:5000"

def test_health():
    """Test health check endpoint"""
    print("Testing health check...")
    response = requests.get(f"{BASE_URL}/api/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}\n")

def test_models():
    """Test get models endpoint"""
    print("Testing get models...")
    response = requests.get(f"{BASE_URL}/api/models")
    print(f"Status: {response.status_code}")
    print(f"Available models: {response.json()}\n")

def test_process_video(video_path, model_name='echo', frame_interval=5):
    """Test video processing endpoint"""
    print(f"Testing video processing with {model_name} model...")
    print(f"Video: {video_path}")
    
    if not os.path.exists(video_path):
        print(f"Error: Video file not found: {video_path}\n")
        return
    
    with open(video_path, 'rb') as video_file:
        files = {'video': video_file}
        data = {
            'model': model_name,
            'frame_interval': frame_interval
        }
        
        print(f"Sending request... (this may take a while)")
        response = requests.post(f"{BASE_URL}/api/process-video", files=files, data=data)
        
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"Success: {result['success']}")
            print(f"Model used: {result['model_used']}")
            print(f"Frames processed: {result['frames_processed']}")
            print(f"Total detections: {sum(len(r['detections']) for r in result['results'])}")
            
            # Show first few detections
            if result['results']:
                print(f"\nFirst frame detections:")
                for detection in result['results'][0]['detections'][:5]:
                    print(f"  - {detection['class_name']}: {detection['confidence']:.2f}")
        else:
            print(f"Error: {response.json()}\n")

if __name__ == "__main__":
    print("=" * 60)
    print("Flask Server Test Script")
    print("=" * 60 + "\n")
    
    # Test 1: Health check
    try:
        test_health()
    except requests.exceptions.ConnectionError:
        print("Error: Cannot connect to server. Make sure the Flask server is running!")
        print("Run: python app.py\n")
        exit(1)
    
    # Test 2: Get available models
    test_models()
    
    # Test 3: Process an Echo video
    video_path = "Dataset/Dataset/Echo/echo1.mp4"
    if os.path.exists(video_path):
        test_process_video(video_path, model_name='echo', frame_interval=10)
    else:
        print(f"Skipping video test - file not found: {video_path}")
    
    print("\n" + "=" * 60)
    print("Tests completed!")
    print("=" * 60)

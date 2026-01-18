import requests
import os

# Server URL
SERVER_URL = "http://localhost:5000"

def test_health():
    """Test if server is running"""
    print("Testing health endpoint...")
    response = requests.get(f"{SERVER_URL}/api/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}\n")

def test_models():
    """Test available models endpoint"""
    print("Testing models endpoint...")
    response = requests.get(f"{SERVER_URL}/api/models")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}\n")

def test_process_video(video_path, model='default', output_name='output_video.mp4'):
    """
    Test video processing endpoint
    Args:
        video_path: Path to input video file
        model: Model name to use (echo, intrapartum, lapchole, pocus, or default)
        output_name: Name for the output video file
    """
    if not os.path.exists(video_path):
        print(f"Error: Video file '{video_path}' not found!")
        return
    
    print(f"Processing video: {video_path}")
    print(f"Using model: {model}")
    
    # Prepare the request
    with open(video_path, 'rb') as video_file:
        files = {'video': video_file}
        data = {'model': model}
        
        # Send request
        print("Sending request to server...")
        response = requests.post(
            f"{SERVER_URL}/api/process-video",
            files=files,
            data=data
        )
    
    # Check response
    if response.status_code == 200:
        # Save the returned video
        with open(output_name, 'wb') as output_file:
            output_file.write(response.content)
        print(f"✓ Success! Annotated video saved as: {output_name}")
    else:
        print(f"✗ Error: {response.status_code}")
        try:
            print(f"Response: {response.json()}")
        except:
            print(f"Response: {response.text}")

if __name__ == "__main__":
    print("="*50)
    print("Flask Video Processing API Test Client")
    print("="*50 + "\n")
    
    # Test 1: Health check
    try:
        test_health()
    except Exception as e:
        print(f"Health check failed: {e}")
        print("Make sure the server is running!\n")
    
    # Test 2: Get models
    try:
        test_models()
    except Exception as e:
        print(f"Models check failed: {e}\n")
    
    # Test 3: Process video
    # Replace with your actual video path
    video_path = input("Enter path to test video file (or press Enter to skip): ").strip()
    
    if video_path and os.path.exists(video_path):
        model = input("Enter model name (echo/intrapartum/lapchole/pocus/default) [default]: ").strip() or 'default'
        output_name = input("Enter output filename [annotated_output.mp4]: ").strip() or 'annotated_output.mp4'
        
        try:
            test_process_video(video_path, model, output_name)
        except Exception as e:
            print(f"Video processing failed: {e}")
    else:
        print("Skipping video processing test")
    
    print("\n" + "="*50)
    print("Testing complete!")
    print("="*50)

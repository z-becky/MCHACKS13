import requests
import os

# Server URL
SERVER_URL = "http://localhost:5000"

def process_video(video_path, model='echo', output_name='annotated_echo1.mp4'):
    """
    Process video with the API
    """
    if not os.path.exists(video_path):
        print(f"Error: Video file '{video_path}' not found!")
        return False
    
    print(f"Processing video: {video_path}")
    print(f"Using model: {model}")
    
    try:
        # Open and send the video file
        with open(video_path, 'rb') as video_file:
            files = {'video': video_file}
            data = {'model': model}
            
            print("Sending request to server...")
            response = requests.post(
                f"{SERVER_URL}/api/process-video",
                files=files,
                data=data,
                timeout=300
            )
        
        # Check response
        if response.status_code == 200:
            # Save the returned video
            with open(output_name, 'wb') as output_file:
                output_file.write(response.content)
            print(f"✓ Success! Annotated video saved as: {output_name}")
            print(f"File size: {os.path.getsize(output_name) / (1024*1024):.2f} MB")
            return True
        else:
            print(f"✗ Error: {response.status_code}")
            try:
                print(f"Response: {response.json()}")
            except:
                print(f"Response: {response.text}")
            return False
    
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    print("="*60)
    print("Testing Echo1 Video Processing")
    print("="*60 + "\n")
    
    video_path = r"Dataset\Dataset\Echo\echo1.mp4"
    process_video(video_path, model='echo', output_name='annotated_echo1.mp4')
    
    print("\n" + "="*60)

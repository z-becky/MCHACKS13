from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import cv2
import os
from pathlib import Path
import tempfile
import shutil
import io

# Set matplotlib to use non-interactive backend before importing ultralytics
import matplotlib
matplotlib.use('Agg')

from ultralytics import YOLO
from moviepy.video.io.ImageSequenceClip import ImageSequenceClip

app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = 'uploads'
FRAMES_FOLDER = 'frames'
MODELS_FOLDER = 'models'
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv'}

# Create necessary directories
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(FRAMES_FOLDER, exist_ok=True)
os.makedirs(MODELS_FOLDER, exist_ok=True)

# Available models - you can place your custom .pt files in the models folder
AVAILABLE_MODELS = {
    'echo': 'Echo.pt',
    'intrapartum': 'Intrapartum.pt',
    'lapchole': 'Lapchole.pt',
    'pocus': 'POCUS.pt',
    'default': 'yolo11n.pt'  # Default YOLOv11n model
}


def allowed_file(filename):
    """Check if the uploaded file has an allowed extension"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def extract_frames(video_path, output_folder, frame_interval=1):
    """
    Extract frames from video
    Args:
        video_path: Path to the video file
        output_folder: Folder to save extracted frames
        frame_interval: Extract every nth frame (1 = all frames)
    Returns:
        List of frame paths
    """
    cap = cv2.VideoCapture(video_path)
    frame_paths = []
    frame_count = 0
    saved_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        if frame_count % frame_interval == 0:
            frame_filename = f"frame_{saved_count:06d}.jpg"
            frame_path = os.path.join(output_folder, frame_filename)
            cv2.imwrite(frame_path, frame)
            frame_paths.append(frame_path)
            saved_count += 1
        
        frame_count += 1
    
    cap.release()
    return frame_paths


def process_frames_with_yolo(frame_paths, model_path):
    """
    Process extracted frames with YOLO model
    Args:
        frame_paths: List of paths to frame images
        model_path: Path to YOLO model
    Returns:
        Detection results
    """
    model = YOLO(model_path)
    results = []
    
    for frame_path in frame_paths:
        # Run inference
        result = model(frame_path)
        
        # Extract detection information
        detections = []
        for r in result:
            boxes = r.boxes
            for box in boxes:
                detection = {
                    'class': int(box.cls[0]),
                    'class_name': r.names[int(box.cls[0])],
                    'confidence': float(box.conf[0]),
                    'bbox': box.xyxy[0].tolist()  # [x1, y1, x2, y2]
                }
                detections.append(detection)
        
        results.append({
            'frame': os.path.basename(frame_path),
            'detections': detections
        })
    
    return results


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'message': 'Flask server is running'})


@app.route('/api/models', methods=['GET'])
def get_models():
    """Get list of available models"""
    return jsonify({'models': list(AVAILABLE_MODELS.keys())})


@app.route('/api/process-video', methods=['POST'])
def process_video():
    """
    Main endpoint to process video with YOLO detection
    Expects:
        - video: Video file
        - model: Model name (echo, model2, model3, model4, or default)
        - frame_interval: (optional) Extract every nth frame, default=1
        - return_video: (optional) If true, return annotated video; if false, return JSON (default: true)
    """
    try:
        # Check if video file is present
        if 'video' not in request.files:
            return jsonify({'error': 'No video file provided'}), 400
        
        video_file = request.files['video']
        
        if video_file.filename == '':
            return jsonify({'error': 'No video file selected'}), 400
        
        if not allowed_file(video_file.filename):
            return jsonify({'error': 'Invalid file type. Allowed: mp4, avi, mov, mkv'}), 400
        
        # Get model selection
        model_name = request.form.get('model', 'default')
        if model_name not in AVAILABLE_MODELS:
            return jsonify({'error': f'Invalid model. Available models: {list(AVAILABLE_MODELS.keys())}'}), 400
        
        # Get frame interval
        frame_interval = int(request.form.get('frame_interval', 1))
        
        # Check if user wants video or JSON response
        return_video = request.form.get('return_video', 'true').lower() == 'true'
        
        # Create temporary directory for this processing session
        temp_dir = tempfile.mkdtemp()
        video_path = os.path.join(temp_dir, video_file.filename)
        output_video_path = os.path.join(temp_dir, 'detected_output.mp4')
        
        try:
            # Save uploaded video
            video_file.save(video_path)
            
            # Get model path
            model_filename = AVAILABLE_MODELS[model_name]
            model_path = os.path.join(MODELS_FOLDER, model_filename)
            
            # Check if custom model exists, otherwise use default YOLOv11n
            if not os.path.exists(model_path):
                print(f"Model {model_filename} not found, using default YOLOv11n")
                model_path = 'yolo11n.pt'  # Will download automatically if not present
            
            # Load model
            model = YOLO(model_path)
            
            if return_video:
                # Process video and return annotated video
                cap = cv2.VideoCapture(video_path)
                fps = cap.get(cv2.CAP_PROP_FPS) or 25
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                
                annotated_frames = []
                frame_count = 0
                processed_count = 0
                
                try:
                    while True:
                        ret, frame = cap.read()
                        if not ret:
                            break
                        
                        # Process every nth frame
                        if frame_count % frame_interval == 0:
                            try:
                                # Run inference
                                results = model(frame)
                                
                                # Draw detections on frame
                                annotated_frame = frame.copy()
                                
                                for result in results:
                                    if result.boxes is not None:
                                        for box in result.boxes:
                                            # Get coordinates
                                            x1, y1, x2, y2 = box.xyxy[0].tolist()
                                            x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                                            
                                            # Get confidence
                                            conf = float(box.conf[0])
                                            
                                            # Get class name
                                            class_name = result.names[int(box.cls[0])]
                                            
                                            # Draw bounding box (green)
                                            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                                            
                                            # Draw label
                                            label = f"{class_name} {conf:.2f}"
                                            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)[0]
                                            cv2.rectangle(annotated_frame, (x1, y1 - label_size[1] - 5), 
                                                        (x1 + label_size[0], y1), (0, 255, 0), -1)
                                            cv2.putText(annotated_frame, label, (x1, y1 - 5),
                                                      cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
                                
                                # Convert BGR to RGB for moviepy
                                rgb_frame = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
                                annotated_frames.append(rgb_frame)
                                processed_count += 1
                            except Exception as frame_error:
                                print(f"Error processing frame {frame_count}: {frame_error}")
                                # Add unprocessed frame as fallback
                                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                                annotated_frames.append(rgb_frame)
                        
                        frame_count += 1
                finally:
                    cap.release()
                
                if not annotated_frames:
                    return jsonify({'error': 'No frames processed from video'}), 500
                
                print(f"Writing {len(annotated_frames)} annotated frames to video at {fps} fps...")
                
                try:
                    # Create video using moviepy
                    clip = ImageSequenceClip(annotated_frames, fps=fps)
                    clip.write_videofile(output_video_path, codec='libx264')
                    clip.close()
                except Exception as video_error:
                    print(f"Error creating video: {video_error}")
                    return jsonify({'error': f'Failed to create video: {str(video_error)}'}), 500
                
                # Verify output
                if not os.path.exists(output_video_path) or os.path.getsize(output_video_path) == 0:
                    return jsonify({'error': 'Failed to create output video - file is empty'}), 500
                
                print(f"Video created successfully: {os.path.getsize(output_video_path)} bytes")
                
                # Read and send video
                with open(output_video_path, 'rb') as f:
                    video_data = f.read()
                
                response_data = io.BytesIO(video_data)
                response_data.seek(0)
                
                return send_file(
                    response_data,
                    mimetype='video/mp4',
                    as_attachment=False,
                    download_name='detected_output.mp4'
                )
            else:
                # Extract frames and process (return JSON)
                frames_dir = os.path.join(temp_dir, 'frames')
                os.makedirs(frames_dir, exist_ok=True)
                
                print(f"Extracting frames from video...")
                frame_paths = extract_frames(video_path, frames_dir, frame_interval)
                print(f"Extracted {len(frame_paths)} frames")
                
                # Process frames with YOLO
                print(f"Processing frames with {model_name} model...")
                results = process_frames_with_yolo(frame_paths, model_path)
                
                return jsonify({
                    'success': True,
                    'model_used': model_name,
                    'frames_processed': len(frame_paths),
                    'results': results
                })
        
        finally:
            # Clean up temporary directory
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    except Exception as e:
        # Clean up on error
        if 'temp_dir' in locals():
            shutil.rmtree(temp_dir, ignore_errors=True)
        
        print(f"Error in process_video: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/upload-model', methods=['POST'])
def upload_model():
    """
    Upload a custom YOLO model (.pt file)
    Expects:
        - model_file: .pt file
        - model_name: Name to save the model as (echo, model2, model3, model4)
    """
    try:
        if 'model_file' not in request.files:
            return jsonify({'error': 'No model file provided'}), 400
        
        model_file = request.files['model_file']
        model_name = request.form.get('model_name', '')
        
        if not model_name or model_name not in ['echo', 'model2', 'model3', 'model4']:
            return jsonify({'error': 'Invalid model name. Use: echo, model2, model3, or model4'}), 400
        
        if not model_file.filename.endswith('.pt'):
            return jsonify({'error': 'Invalid file type. Must be a .pt file'}), 400
        
        # Save model file
        model_path = os.path.join(MODELS_FOLDER, f'{model_name}.pt')
        model_file.save(model_path)
        
        return jsonify({
            'success': True,
            'message': f'Model {model_name} uploaded successfully',
            'path': model_path
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/process-tracking', methods=['POST'])
def process_tracking():
    """
    Object tracking endpoint that returns an annotated video with Echo detections
    Expects:
        - video: Video file
    Returns:
        - Annotated MP4 video with bounding boxes drawn
    """
    try:
        # Check if video file is present
        if 'video' not in request.files:
            return jsonify({'error': 'No video file provided'}), 400
        
        video_file = request.files['video']
        
        if video_file.filename == '':
            return jsonify({'error': 'No video file selected'}), 400
        
        if not allowed_file(video_file.filename):
            return jsonify({'error': 'Invalid file type. Allowed: mp4, avi, mov, mkv'}), 400
        
        # Create temporary directory for this processing session
        temp_dir = tempfile.mkdtemp()
        video_path = os.path.join(temp_dir, video_file.filename)
        output_video_path = os.path.join(temp_dir, 'annotated_output.mp4')
        
        try:
            # Save uploaded video
            video_file.save(video_path)
            
            # Load Echo model
            model_path = os.path.join(MODELS_FOLDER, 'Echo.pt')
            if not os.path.exists(model_path):
                print(f"Echo.pt not found at {model_path}")
                return jsonify({'error': f'Echo.pt model not found'}), 500
            
            model = YOLO(model_path)
            
            # Read video to get properties
            cap = cv2.VideoCapture(video_path)
            fps = cap.get(cv2.CAP_PROP_FPS) or 25
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            # Process frames and collect annotated frames
            annotated_frames = []
            frame_count = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Run inference
                results = model(frame)
                
                # Draw detections on frame
                annotated_frame = frame.copy()
                
                for result in results:
                    if result.boxes is not None:
                        for box in result.boxes:
                            # Get coordinates
                            x1, y1, x2, y2 = box.xyxy[0].tolist()
                            x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                            
                            # Get confidence
                            conf = float(box.conf[0])
                            
                            # Get class name
                            class_name = result.names[int(box.cls[0])]
                            
                            # Draw bounding box (green)
                            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                            
                            # Draw label
                            label = f"{class_name} {conf:.2f}"
                            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)[0]
                            cv2.rectangle(annotated_frame, (x1, y1 - label_size[1] - 5), 
                                        (x1 + label_size[0], y1), (0, 255, 0), -1)
                            cv2.putText(annotated_frame, label, (x1, y1 - 5),
                                      cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
                
                # Convert BGR to RGB for moviepy
                rgb_frame = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
                annotated_frames.append(rgb_frame)
                frame_count += 1
            
            cap.release()
            
            if not annotated_frames:
                return jsonify({'error': 'No frames processed from video'}), 500
            
            print(f"Writing {len(annotated_frames)} annotated frames to video...")
            
            # Create video using moviepy
            clip = ImageSequenceClip(annotated_frames, fps=fps)
            clip.write_videofile(output_video_path, codec='libx264')
            clip.close()
            
            # Verify output
            if not os.path.exists(output_video_path) or os.path.getsize(output_video_path) == 0:
                return jsonify({'error': 'Failed to create output video'}), 500
            
            # Read and send video
            with open(output_video_path, 'rb') as f:
                video_data = f.read()
            
            response_data = io.BytesIO(video_data)
            response_data.seek(0)
            
            return send_file(
                response_data,
                mimetype='video/mp4',
                as_attachment=False,
                download_name='annotated_output.mp4'
            )
        
        finally:
            # Clean up temporary directory
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    except Exception as e:
        print(f"Error in process_tracking: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

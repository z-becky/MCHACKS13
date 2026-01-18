import io
import os
import shutil
import tempfile
import logging
import json

import cv2
import numpy as np
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS

from Tracker import process_video_with_overlay

app = Flask(__name__)
CORS(app)

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# ONLY folder created: JSONannotations
ANNOTATIONS_DIR = 'JSONannotations'
if not os.path.exists(ANNOTATIONS_DIR):
    os.makedirs(ANNOTATIONS_DIR)

@app.route('/track-video', methods=['POST'])
def track_video():
    logger.info('=== Track video request received ===')
    if 'video' not in request.files or 'overlay' not in request.files:
        return jsonify({'error': 'Missing files'}), 400

    video_file = request.files['video']
    overlay_file = request.files['overlay']
    annotation_str = request.form.get('annotations')

    if video_file.filename == '' or overlay_file.filename == '':
        return jsonify({'error': 'Missing filenames'}), 400

    # Save JSON data to the permanent JSONannotations folder
    if annotation_str:
        try:
            annotation_data = json.loads(annotation_str)
            json_filename = f"{os.path.splitext(video_file.filename)[0]}_coords.json"
            save_path = os.path.join(ANNOTATIONS_DIR, json_filename)
            with open(save_path, 'w') as f:
                json.dump(annotation_data, f, indent=4)
        except Exception as e:
            logger.error(f'JSON save failed: {str(e)}')

    # Temporary directory for video processing (deleted automatically after)
    temp_dir = tempfile.mkdtemp()
    input_path = os.path.join(temp_dir, video_file.filename)
    output_path = os.path.join(temp_dir, 'tracked_output.mp4')

    try:
        # We save here ONLY because Tracker needs a file path to read
        video_file.save(input_path)

        # Process overlay
        overlay_bytes = overlay_file.read()
        overlay_np = np.frombuffer(overlay_bytes, np.uint8)
        overlay_bgr = cv2.imdecode(overlay_np, cv2.IMREAD_COLOR)

        if overlay_bgr is None:
            return jsonify({'error': 'Failed to decode overlay'}), 400

        # Run the tracker
        actual_output_path = process_video_with_overlay(input_path, overlay_bgr, output_path, draw_points=False)

        # Read the result into memory so we can send it back
        with open(actual_output_path, 'rb') as f:
            data = f.read()

        response_data = io.BytesIO(data)
        response_data.seek(0)

        mimetype = 'video/x-msvideo' if actual_output_path.endswith('.avi') else 'video/mp4'

        return send_file(
            response_data,
            mimetype=mimetype,
            as_attachment=False,
            download_name=os.path.basename(actual_output_path),
        )

    except Exception as exc:
        logger.error(f'Error: {str(exc)}')
        return jsonify({'error': str(exc)}), 500
    finally:
        # THIS LINE deletes the video files from your local storage immediately
        shutil.rmtree(temp_dir, ignore_errors=True)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)

import io
import os
import shutil
import tempfile
import logging

import cv2
import numpy as np
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS

from Tracker import process_video_with_overlay

app = Flask(__name__)
CORS(app)

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


@app.route('/track-video', methods=['POST'])
def track_video():
    logger.info('=== Track video request received ===')
    if 'video' not in request.files:
        return jsonify({'error': 'No video file provided'}), 400
    if 'overlay' not in request.files:
        logger.warning('No overlay provided in request')
        return jsonify({'error': 'No overlay provided'}), 400

    video_file = request.files['video']
    overlay_file = request.files['overlay']
    if video_file.filename == '' or overlay_file.filename == '':
        return jsonify({'error': 'Missing filenames for video or overlay'}), 400

    logger.info(f'Video: {video_file.filename}, Overlay: {overlay_file.filename}')

    temp_dir = tempfile.mkdtemp()
    input_path = os.path.join(temp_dir, video_file.filename)
    # Start with mp4, but write_video_safe may create .avi instead
    output_path = os.path.join(temp_dir, 'tracked_output.mp4')

    try:
        logger.info(f'Saving video to {input_path}')
        video_file.save(input_path)
        logger.info(f'Video file size: {os.path.getsize(input_path)} bytes')

        logger.info('Decoding overlay image...')
        overlay_bytes = overlay_file.read()
        logger.info(f'Overlay bytes size: {len(overlay_bytes)}')
        overlay_np = np.frombuffer(overlay_bytes, np.uint8)
        overlay_bgr = cv2.imdecode(overlay_np, cv2.IMREAD_COLOR)
        if overlay_bgr is None:
            logger.error('Failed to decode overlay image')
            return jsonify({'error': 'Failed to decode overlay image'}), 400
        logger.info(f'Overlay shape: {overlay_bgr.shape}')
        
        # Check if overlay is empty (all black)
        overlay_has_content = np.sum(overlay_bgr) > 1000
        if not overlay_has_content:
            logger.warning('Overlay appears to be empty/blank, returning original video')
            # Return the original video without processing
            with open(input_path, 'rb') as f:
                data = f.read()
            response_data = io.BytesIO(data)
            response_data.seek(0)
            return send_file(
                response_data,
                mimetype='video/mp4',
                as_attachment=False,
                download_name='tracked_output.mp4',
            )

        logger.info('Starting video processing with overlay...')
        actual_output_path = process_video_with_overlay(input_path, overlay_bgr, output_path, draw_points=False)
        logger.info(f'Video processing complete. Output: {actual_output_path}, Size: {os.path.getsize(actual_output_path)} bytes')

        # Read and verify output
        if not os.path.exists(actual_output_path):
            raise RuntimeError("Output video file was not created")
        
        output_size = os.path.getsize(actual_output_path)
        if output_size == 0:
            raise RuntimeError("Output video file is empty")
        
        with open(actual_output_path, 'rb') as f:
            data = f.read()

        logger.info(f'Sending response with {len(data)} bytes')
        
        # Use a BytesIO object for proper streaming
        response_data = io.BytesIO(data)
        response_data.seek(0)
        
        # Determine mimetype based on actual file extension
        mimetype = 'video/x-msvideo' if actual_output_path.endswith('.avi') else 'video/mp4'
        filename = os.path.basename(actual_output_path)
        
        return send_file(
            response_data,
            mimetype=mimetype,
            as_attachment=False,
            download_name=filename,
        )
    except Exception as exc:
        logger.error(f'Error in track_video: {str(exc)}', exc_info=True)
        return jsonify({'error': str(exc)}), 500
    finally:
        logger.info(f'Cleaning up temp directory: {temp_dir}')
        shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)

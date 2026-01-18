# MCHACKS13 Backend - Video Processing with YOLOv11

Flask server for video processing and object detection using YOLOv11.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Create the models folder and add your custom models:
```bash
mkdir models
# Place your echo.pt, model2.pt, model3.pt, model4.pt files in the models folder
```

3. Run the server:
```bash
python app.py
```

The server will start on `http://localhost:5000`

## API Endpoints

### Health Check
```
GET /api/health
```

### Get Available Models
```
GET /api/models
```
Returns list of available models.

### Process Video
```
POST /api/process-video
```
**Form Data:**
- `video`: Video file (mp4, avi, mov, mkv)
- `model`: Model name (echo, model2, model3, model4, or default)
- `frame_interval`: (optional) Extract every nth frame (default: 1)

**Response:**
```json
{
  "success": true,
  "model_used": "echo",
  "frames_processed": 120,
  "results": [
    {
      "frame": "frame_000000.jpg",
      "detections": [
        {
          "class": 0,
          "class_name": "person",
          "confidence": 0.95,
          "bbox": [100, 150, 300, 450]
        }
      ]
    }
  ]
}
```

### Upload Model
```
POST /api/upload-model
```
**Form Data:**
- `model_file`: .pt model file
- `model_name`: Name (echo, model2, model3, or model4)

## Directory Structure

```
Backend/
├── app.py              # Main Flask server
├── requirements.txt    # Python dependencies
├── models/            # Custom YOLO models (.pt files)
│   ├── echo.pt
│   ├── model2.pt
│   ├── model3.pt
│   └── model4.pt
├── uploads/           # Temporary video uploads (auto-created)
└── frames/            # Temporary frame extractions (auto-created)
```

## Adding Your Custom Models

Place your trained YOLOv11 models (.pt files) in the `models/` folder:
- `echo.pt` - Your echo model
- `model2.pt`, `model3.pt`, `model4.pt` - Additional models

If a model is not found, the server will use the default YOLOv11n model.

## Testing with curl

```bash
# Process video with echo model
curl -X POST http://localhost:5000/api/process-video \
  -F "video=@test_video.mp4" \
  -F "model=echo" \
  -F "frame_interval=5"

# Upload a custom model
curl -X POST http://localhost:5000/api/upload-model \
  -F "model_file=@echo.pt" \
  -F "model_name=echo"
```

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
import cv2
import numpy as np
import json
import tempfile
import os

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/process-tracking")
async def process_tracking(video: UploadFile = File(...), points: str = Form(...)):
    initial_points = json.loads(points)

    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
        tmp.write(await video.read())
        video_path = tmp.name

    cap = cv2.VideoCapture(video_path)
    ret, first_frame = cap.read()

    # 1. Define the "Object" to track based on your circle
    pts = np.array([[p['x'], p['y']] for p in initial_points], dtype=np.int32)
    x, y, w, h = cv2.boundingRect(pts)

    # Create a template of the cell/structure you circled
    template = cv2.cvtColor(first_frame[y:y+h, x:x+w], cv2.COLOR_BGR2GRAY)

    tracked_history = []

    while True:
        ret, frame = cap.read()
        if not ret: break

        frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # 2. Search for the object's texture in the current frame
        res = cv2.matchTemplate(frame_gray, template, cv2.TM_CCOEFF_NORMED)
        _, _, _, max_loc = cv2.minMaxLoc(res)

        # Calculate the shift (delta) from the original position
        new_x, new_y = max_loc
        dx, dy = new_x - x, new_y - y

        # Move the entire annotation as one rigid object
        shifted = [[p['x'] + dx, p['y'] + dy] for p in initial_points]
        tracked_history.append(shifted)

    cap.release()
    os.unlink(video_path)
    return {"status": "success", "tracked_paths": tracked_history}

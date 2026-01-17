import cv2
import os
from tkinter import Tk
from tkinter.filedialog import askopenfilename

MAX_FILE_SIZE_MB = 500
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

# create a function to let the user select a video file
def call_capture_network():
    # Hide the root Tkinter window
    root = Tk()
    root.withdraw()
    # Open file dialog to select a video file
    video_path = askopenfilename(title="Select a video file", filetypes=[("Video files", "*.mp4")])
    return video_path

# create a function to capture video from the selected file
def capture_network():
    selected_network = call_capture_network()

    # Check if a file was selected
    if not selected_network:
        print("No video file selected.")
        return None

    # Check file size
    file_size = os.path.getsize(selected_network)
    if file_size > MAX_FILE_SIZE_BYTES:
        print("Error: Video file is larger than 500 MB.")
        return None

    capture = cv2.VideoCapture(selected_network)

    #Error handling for video capture
    if not capture.isOpened():
        print("Error: Could not open video file.")
        return None

    return capture
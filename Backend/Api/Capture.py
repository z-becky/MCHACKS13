import cv2
import os
from tkinter import Tk
from tkinter.filedialog import askopenfilename
from tkinter import messagebox

# -------------------------------
# Configuration
# -------------------------------
MAX_FILE_SIZE_MB = 500
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
SUPPORTED_FORMATS = "*.mp4"

# -------------------------------
# File Picker
# -------------------------------
def call_capture_network():
    """
    Opens a file picker dialog to select a video file.

    Returns:
        str: The path to the selected video file, or None if no file is selected.
    """
    root = Tk()
    root.withdraw()  # Hide the root window

    video_path = askopenfilename(
        title="Select a video file",
        filetypes=[("Video files", SUPPORTED_FORMATS)]
    )

    root.destroy()
    return video_path

# -------------------------------
# File Validation
# -------------------------------
def validate_video_file(file_path):
    """
    Validates the selected video file for size and existence.

    Args:
        file_path (str): Path to the video file.

    Returns:
        bool: True if the file is valid, False otherwise.
    """
    if not file_path:
        print("No video file selected.")
        return False

    if not os.path.exists(file_path):
        print(f"Error: File does not exist at {file_path}")
        return False

    if os.path.getsize(file_path) > MAX_FILE_SIZE_BYTES:
        messagebox.showerror(
            "File too large",
            f"The selected video exceeds {MAX_FILE_SIZE_MB} MB.\nPlease choose a smaller file."
        )
        return False

    return True

# -------------------------------
# Output Path Creation
# -------------------------------
def create_output_video_path(input_path):
    """
    Creates an output path for the processed video.

    Args:
        input_path (str): Path to the input video file.

    Returns:
        str: Path to the output video file.
    """
    base_dir = os.path.dirname(input_path)
    name, ext = os.path.splitext(os.path.basename(input_path))

    output_dir = os.path.join(base_dir, "processed")
    os.makedirs(output_dir, exist_ok=True)

    return os.path.join(output_dir, f"{name}_processed{ext}")

# -------------------------------
# Video Capture
# -------------------------------
def capture_network():
    """
    Captures a video file and prepares it for processing.

    Returns:
        tuple: A tuple containing the video capture object and the output path,
               or (None, None) if an error occurs.
    """
    selected_network = call_capture_network()

    if not validate_video_file(selected_network):
        return None, None

    capture = cv2.VideoCapture(selected_network)
    if not capture.isOpened():
        print("Error: Could not open video file.")
        return None, None

    output_path = create_output_video_path(selected_network)
    return capture, output_path
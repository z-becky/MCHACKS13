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
    root = Tk()
    root.withdraw()

    video_path = askopenfilename(
        title="Select a video file",
        filetypes=[("Video files", SUPPORTED_FORMATS)]
    )

    root.destroy()
    return video_path

# -------------------------------
# Output Path Creation
# -------------------------------
def create_output_video_path(input_path):
    base_dir = os.path.dirname(input_path)
    name, ext = os.path.splitext(os.path.basename(input_path))

    output_dir = os.path.join(base_dir, "processed")
    os.makedirs(output_dir, exist_ok=True)

    return os.path.join(output_dir, f"{name}_processed{ext}")

# -------------------------------
# Video Capture
# -------------------------------
def capture_network():
    selected_network = call_capture_network()

    if not selected_network:
        print("No video file selected.")
        return None, None

    if os.path.getsize(selected_network) > MAX_FILE_SIZE_BYTES:
        messagebox.showerror(
            "File too large",
            "The selected video exceeds 500 MB.\nPlease choose a smaller file."
        )
        return None, None

    capture = cv2.VideoCapture(selected_network)
    if not capture.isOpened():
        print("Error: Could not open video file.")
        return None, None

    output_path = create_output_video_path(selected_network)
    return capture, output_path

# -------------------------------
# Example Usage
# -------------------------------
if __name__ == "__main__":
    cap, output_path = capture_network()

    if cap:
        print("Video loaded successfully.")
        print("Output will be saved to:")
        print(output_path)

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            cv2.imshow("Video Preview", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

        cap.release()
      
    cv2.destroyAllWindows()

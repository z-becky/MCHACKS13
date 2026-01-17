# CV library import
import cv2

# create a function capable of capturing selected network (video library)
def call_capture_network(selected_network):
    return selected_network

def capture_network(selected_network):
    # code to capture the selected network
    capture = cv2.VideoCapture(call_capture_network(selected_network))
    return capture

# Extract frames from the captured network
def extract_frames(capture):
    frames = []
    while True:
        ret, frame = capture.read()
        if not ret:
            break
        frames.append(frame)
    return frames

# Release the capture object
cv2 = imshow(winnn=BytesWarning)
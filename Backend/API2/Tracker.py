import cv2
import numpy as np
import os
from typing import Optional
from moviepy.video.io.ImageSequenceClip import ImageSequenceClip

#variables
VIDEO_PATH = 0  # 0 for webcam, or "video.mp4" - path to video file
MAX_CORNERS = 800
QUALITY = 0.01
MIN_DIST = 8

DRAW_COLOR = (242, 171, 104)  # red in BGR
DRAW_THICKNESS = 4

# ----------------------------
# Mouse drawing state
# ----------------------------
drawing = False
last_pt = None

def on_mouse(event, x, y, flags, param):
    global drawing, last_pt
    base_overlay = param["base_overlay"]  # overlay in base-frame coordinates

    if event == cv2.EVENT_LBUTTONDOWN: # When we press left click, it will start the drawing
        drawing = True
        last_pt = (x, y)

    elif event == cv2.EVENT_MOUSEMOVE and drawing: # When we move the mouse with left button pressed, it will draw
        if last_pt is not None:
            cv2.line(base_overlay, last_pt, (x, y), DRAW_COLOR, DRAW_THICKNESS, cv2.LINE_AA)
            last_pt = (x, y)

    elif event == cv2.EVENT_LBUTTONUP: # When we release left click, it will stop the drawing
        drawing = False
        last_pt = None


def good_features(gray): # Detect good features to track in the given grayscale image // This applies somethimes for images with colours
    pts = cv2.goodFeaturesToTrack(
        gray,
        maxCorners=MAX_CORNERS,
        qualityLevel=QUALITY,
        minDistance=MIN_DIST,
        blockSize=7,
        useHarrisDetector=False
    )
    return pts


def draw_overlay_on_frame(frame, overlay_warped, alpha=0.85): # Draw above the frame the warped overlay
    """
    overlay_warped is a BGR image same size as frame, containing drawn strokes.
    We blend only where overlay is non-zero.
    """
    mask = cv2.cvtColor(overlay_warped, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(mask, 1, 255, cv2.THRESH_BINARY)

    # alpha blend
    blended = frame.copy()
    overlay_part = cv2.addWeighted(frame, 1 - alpha, overlay_warped, alpha, 0)
    blended[mask > 0] = overlay_part[mask > 0]
    return blended


def write_video_safe(frames, fps, output_path):
    """Write frames to video file using moviepy (reliable encoding)"""
    if not frames:
        raise ValueError("No frames to write")
    
    h, w = frames[0].shape[:2]
    
    # Ensure all frames are RGB and correct dimensions
    rgb_frames = []
    for frame in frames:
        # Resize if needed
        if frame.shape[:2] != (h, w):
            frame = cv2.resize(frame, (w, h))
        
        # Convert BGR to RGB for moviepy
        if len(frame.shape) == 3 and frame.shape[2] == 3:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        rgb_frames.append(frame)
    
    try:
        print(f"Writing {len(rgb_frames)} frames to {output_path} using moviepy...")
        
        # Create video clip from frames
        clip = ImageSequenceClip(rgb_frames, fps=fps)
        
        # Write video file
        clip.write_videofile(output_path, codec='libx264')
        clip.close()
        
        # Verify output
        if os.path.exists(output_path) and os.path.getsize(output_path) > 1000:
            print(f"✓ Successfully wrote {len(rgb_frames)} frames to {output_path}")
            return output_path
        else:
            raise RuntimeError(f"Output file not created or too small: {output_path}")
            
    except Exception as e:
        print(f"Error writing video with moviepy: {e}")
        raise RuntimeError(f"Failed to write video: {str(e)}")



def process_video_with_overlay(video_path: str, overlay_bgr: np.ndarray, output_path: str, draw_points: bool = False) -> str:
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Input video not found: {video_path}")

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError("Could not open video file.")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    ok, base_frame = cap.read()
    if not ok or base_frame is None:
        cap.release()
        raise RuntimeError("Could not read first frame.")

    if overlay_bgr.shape[:2] != (height, width):
        overlay_bgr = cv2.resize(overlay_bgr, (width, height), interpolation=cv2.INTER_LINEAR)

    base_gray = cv2.cvtColor(base_frame, cv2.COLOR_BGR2GRAY)
    base_overlay = overlay_bgr.copy()

    base_pts = good_features(base_gray)
    if base_pts is None or len(base_pts) < 20:
        cap.release()
        raise RuntimeError("Not enough features to track. Try a video with more texture/contrast.")

    frames = []
    frame_count = 0

    while True:
        ok, frame = cap.read()
        if not ok or frame is None:
            break

        frame = cv2.resize(frame, (width, height))
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        curr_pts, st, _ = cv2.calcOpticalFlowPyrLK(
            base_gray,
            gray,
            base_pts,
            None,
            winSize=(21, 21),
            maxLevel=3,
            criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01),
        )

        if curr_pts is None:
            curr_pts = np.empty((0, 1, 2), dtype=np.float32)
            st = np.empty((0, 1), dtype=np.uint8)

        good_base = base_pts[st.flatten() == 1]
        good_curr = curr_pts[st.flatten() == 1]

        H = None
        if len(good_base) >= 20:
            H, _ = cv2.findHomography(good_base, good_curr, cv2.RANSAC, 4.0)

        if H is not None:
            overlay_warped = cv2.warpPerspective(base_overlay, H, (frame.shape[1], frame.shape[0]))
            output = draw_overlay_on_frame(frame, overlay_warped, alpha=0.85)
        else:
            output = frame.copy()
            cv2.putText(
                output,
                "Tracking lost (not enough inliers).",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 0, 255),
                2,
            )

        if draw_points and len(good_curr) > 0:
            for p in good_curr.reshape(-1, 2)[::15]:
                cv2.circle(output, (int(p[0]), int(p[1])), 2, (0, 255, 0), -1)

        frames.append(output)
        frame_count += 1

        if len(good_base) < 40:
            base_pts_new = good_features(base_gray)
            if base_pts_new is not None and len(base_pts_new) >= 20:
                base_pts = base_pts_new

    cap.release()
    
    if not frames:
        raise RuntimeError("No frames were processed from the video")
    
    # Write using safe method that handles codec fallbacks
    return write_video_safe(frames, fps, output_path)


def process_video_file(video_path: str, output_path: str, draw_points: bool = True) -> str:
    """
    Headless variant of the tracker that reads an input video and writes an
    annotated MP4. This mirrors the logic in main() but removes GUI windows.

    Args:
        video_path: Path to the input video file.
        output_path: Where to write the annotated MP4.
        draw_points: When True, green dots are drawn at tracked feature points.

    Returns:
        The output_path that was written.
    """

    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Input video not found: {video_path}")

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError("Could not open video file.")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    ok, base_frame = cap.read()
    if not ok or base_frame is None:
        cap.release()
        raise RuntimeError("Could not read first frame.")

    base_frame = cv2.resize(base_frame, (width, height))
    base_gray = cv2.cvtColor(base_frame, cv2.COLOR_BGR2GRAY)

    base_overlay = np.zeros_like(base_frame, dtype=np.uint8)
    base_pts = good_features(base_gray)
    if base_pts is None or len(base_pts) < 20:
        cap.release()
        raise RuntimeError("Not enough features to track. Try a video with more texture/contrast.")

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    if not out.isOpened():
        cap.release()
        raise RuntimeError("Failed to open VideoWriter for output MP4.")

    while True:
        ok, frame = cap.read()
        if not ok or frame is None:
            break

        frame = cv2.resize(frame, (width, height))
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        curr_pts, st, _ = cv2.calcOpticalFlowPyrLK(
            base_gray,
            gray,
            base_pts,
            None,
            winSize=(21, 21),
            maxLevel=3,
            criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01),
        )

        if curr_pts is None:
            curr_pts = np.empty((0, 1, 2), dtype=np.float32)
            st = np.empty((0, 1), dtype=np.uint8)

        good_base = base_pts[st.flatten() == 1]
        good_curr = curr_pts[st.flatten() == 1]

        H = None
        if len(good_base) >= 20:
            H, _ = cv2.findHomography(good_base, good_curr, cv2.RANSAC, 4.0)

        if H is not None:
            overlay_warped = cv2.warpPerspective(base_overlay, H, (frame.shape[1], frame.shape[0]))
            output = draw_overlay_on_frame(frame, overlay_warped, alpha=0.85)
        else:
            output = frame.copy()
            cv2.putText(
                output,
                "Tracking lost (not enough inliers).",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 0, 255),
                2,
            )

        if draw_points and len(good_curr) > 0:
            for p in good_curr.reshape(-1, 2)[::15]:
                cv2.circle(output, (int(p[0]), int(p[1])), 2, (0, 255, 0), -1)

        out.write(output)

        if len(good_base) < 40:
            base_pts_new = good_features(base_gray)
            if base_pts_new is not None and len(base_pts_new) >= 20:
                base_pts = base_pts_new

    cap.release()
    out.release()
    return output_path


def main():
    cap = cv2.VideoCapture(VIDEO_PATH)
    if not cap.isOpened():
        raise RuntimeError("Could not open video/camera.")

    # Read first frame as the "base" surface coordinate
    ok, base_frame = cap.read()
    if not ok:
        raise RuntimeError("Could not read first frame.")

    base_frame = cv2.resize(base_frame, (0, 0), fx=1.0, fy=1.0)
    base_gray = cv2.cvtColor(base_frame, cv2.COLOR_BGR2GRAY)

    # Overlay stored in base-frame coordinates (what you draw on)
    base_overlay = np.zeros_like(base_frame, dtype=np.uint8)

    # Initial tracking points in the base frame
    base_pts = good_features(base_gray)
    if base_pts is None or len(base_pts) < 20:
        raise RuntimeError("Not enough features to track. Try better lighting/texture or a different view.")

    # Set up drawing window
    state = {"base_overlay": base_overlay}
    cv2.namedWindow("Base (Draw here)")
    cv2.setMouseCallback("Base (Draw here)", on_mouse, state)

    print("Controls:")
    print(" - Draw with LEFT mouse on 'Base (Draw here)' window.")
    print(" - Press 'r' to re-anchor base to current frame (resets overlay & tracking).")
    print(" - Press 'c' to clear drawing.")
    print(" - Press 'q' to quit.")

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        frame = cv2.resize(frame, (base_frame.shape[1], base_frame.shape[0]))
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Track base points into current frame (optical flow)
        curr_pts, st, err = cv2.calcOpticalFlowPyrLK(
            base_gray, gray, base_pts, None,
            winSize=(21, 21),
            maxLevel=3,
            criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01)
        )

        if curr_pts is None:
            curr_pts = np.empty((0, 1, 2), dtype=np.float32)
            st = np.empty((0, 1), dtype=np.uint8)

        # Keep only good tracks
        good_base = base_pts[st.flatten() == 1]
        good_curr = curr_pts[st.flatten() == 1]

        # Estimate homography from base -> current
        H = None
        if len(good_base) >= 20:
            H, inliers = cv2.findHomography(good_base, good_curr, cv2.RANSAC, 4.0)

        # Warp the overlay using H and blend onto the current frame
        if H is not None:
            overlay_warped = cv2.warpPerspective(base_overlay, H, (frame.shape[1], frame.shape[0]))
            output = draw_overlay_on_frame(frame, overlay_warped, alpha=0.85)

            # (Optional) show tracked points
            for p in good_curr.reshape(-1, 2)[::15]:
                cv2.circle(output, (int(p[0]), int(p[1])), 2, (0, 255, 0), -1)

        else:
            # If homography fails, just show frame (or last known overlay if you prefer)
            output = frame.copy()
            cv2.putText(output, "Tracking lost (not enough inliers).", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

        # Show base window for drawing
        base_preview = base_frame.copy()
        base_preview = draw_overlay_on_frame(base_preview, base_overlay, alpha=0.85)
        cv2.putText(base_preview, "Draw here (base frame)", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

        cv2.imshow("Base (Draw here)", base_preview)
        cv2.imshow("Tracked Output", output)

        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break

        # Clear overlay
        if key == ord('c'):
            base_overlay[:] = 0

        # Re-anchor base to current frame (resets overlay & points)
        if key == ord('r'):
            base_frame = frame.copy()
            base_gray = gray.copy()
            base_overlay[:] = 0
            base_pts = good_features(base_gray)
            if base_pts is None or len(base_pts) < 20:
                print("Re-anchor failed: not enough features.")
            else:
                print("Re-anchored base frame.")

        # If tracking points get too low, refresh them (still in base frame)
        # (This keeps base stable; for long videos you may want a more advanced re-detection strategy.)
        if len(good_base) < 40:
            # try to re-detect features on base frame
            base_pts_new = good_features(base_gray)
            if base_pts_new is not None and len(base_pts_new) >= 20:
                base_pts = base_pts_new

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

import cv2
import numpy as np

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

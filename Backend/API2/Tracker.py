import cv2
import numpy as np
import os

# ----------------------------
# INPUT / OUTPUT
# ----------------------------
VIDEO_PATH = "input.mp4"          # <-- put your video filename here
OUTPUT_PATH = "output_tracked.mp4" # <-- output video file

# ----------------------------
# Tracking feature settings
# ----------------------------
MAX_CORNERS = 800
QUALITY = 0.01
MIN_DIST = 8

# ----------------------------
# Drawing settings
# ----------------------------
DRAW_COLOR = (242, 171, 104)   # red (BGR)
DRAW_THICKNESS = 4
BLEND_ALPHA = 0.85

# ----------------------------
# Mouse drawing state
# ----------------------------
drawing = False
last_pt = None

def on_mouse(event, x, y, flags, param):
    """Draws into base_overlay (base-frame coordinates)."""
    global drawing, last_pt
    base_overlay = param["base_overlay"]

    if event == cv2.EVENT_LBUTTONDOWN:
        drawing = True
        last_pt = (x, y)

    elif event == cv2.EVENT_MOUSEMOVE and drawing:
        if last_pt is not None:
            cv2.line(base_overlay, last_pt, (x, y), DRAW_COLOR, DRAW_THICKNESS, cv2.LINE_AA)
            last_pt = (x, y)

    elif event == cv2.EVENT_LBUTTONUP:
        drawing = False
        last_pt = None


def good_features(gray):
    pts = cv2.goodFeaturesToTrack(
        gray,
        maxCorners=MAX_CORNERS,
        qualityLevel=QUALITY,
        minDistance=MIN_DIST,
        blockSize=7,
        useHarrisDetector=False
    )
    return pts


def draw_overlay_on_frame(frame, overlay_warped, alpha=0.85):
    """Blend overlay onto frame only where overlay has pixels."""
    mask = cv2.cvtColor(overlay_warped, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(mask, 1, 255, cv2.THRESH_BINARY)

    blended = frame.copy()
    overlay_part = cv2.addWeighted(frame, 1 - alpha, overlay_warped, alpha, 0)
    blended[mask > 0] = overlay_part[mask > 0]
    return blended


def main():
    if not os.path.exists(VIDEO_PATH):
        raise FileNotFoundError(f"Video not found: {VIDEO_PATH}")

    cap = cv2.VideoCapture(VIDEO_PATH)
    if not cap.isOpened():
        raise RuntimeError("Could not open the video file.")

    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 30  # fallback

    # Read first frame as base
    ok, base_frame = cap.read()
    if not ok:
        raise RuntimeError("Could not read first frame from video.")

    h, w = base_frame.shape[:2]
    base_gray = cv2.cvtColor(base_frame, cv2.COLOR_BGR2GRAY)

    # Overlay stored in base-frame coordinates
    base_overlay = np.zeros_like(base_frame, dtype=np.uint8)

    # Initial tracking points in base frame
    base_pts = good_features(base_gray)
    if base_pts is None or len(base_pts) < 20:
        raise RuntimeError("Not enough features to track in the first frame.")

    # Video writer
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(OUTPUT_PATH, fourcc, fps, (w, h))
    if not writer.isOpened():
        raise RuntimeError("Could not open video writer. Try a different codec/container.")

    # Windows
    state = {"base_overlay": base_overlay}
    cv2.namedWindow("Base (Draw here)")
    cv2.setMouseCallback("Base (Draw here)", on_mouse, state)
    cv2.namedWindow("Tracked Output")

    print("Controls:")
    print(" - Draw with LEFT mouse on 'Base (Draw here)' window.")
    print(" - Press 'c' to clear drawing.")
    print(" - Press 'r' to re-anchor base to CURRENT frame (resets drawing).")
    print(" - Press 'q' to quit early.")
    print(f"Saving output to: {OUTPUT_PATH}")

    base_frame_static = base_frame.copy()

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        frame = cv2.resize(frame, (w, h))
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Track points from base to current (optical flow)
        curr_pts, st, err = cv2.calcOpticalFlowPyrLK(
            base_gray, gray, base_pts, None,
            winSize=(21, 21),
            maxLevel=3,
            criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01)
        )

        if curr_pts is None or st is None:
            curr_pts = np.empty((0, 1, 2), dtype=np.float32)
            st = np.empty((0, 1), dtype=np.uint8)

        good_base = base_pts[st.flatten() == 1]
        good_curr = curr_pts[st.flatten() == 1]

        # Homography base -> current
        H = None
        if len(good_base) >= 20:
            H, inliers = cv2.findHomography(good_base, good_curr, cv2.RANSAC, 4.0)

        if H is not None:
            overlay_warped = cv2.warpPerspective(base_overlay, H, (w, h))
            output = draw_overlay_on_frame(frame, overlay_warped, alpha=BLEND_ALPHA)
        else:
            output = frame.copy()
            cv2.putText(output, "Tracking lost.", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

        # Show base preview (what you're drawing on)
        base_preview = draw_overlay_on_frame(base_frame_static.copy(), base_overlay, alpha=BLEND_ALPHA)
        cv2.putText(base_preview, "Draw here (base frame)", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

        cv2.imshow("Base (Draw here)", base_preview)
        cv2.imshow("Tracked Output", output)

        # Write output frame
        writer.write(output)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break

        if key == ord('c'):
            base_overlay[:] = 0

        if key == ord('r'):
            # Re-anchor base to current frame (reset overlay + points)
            base_frame = frame.copy()
            base_frame_static = base_frame.copy()
            base_gray = gray.copy()
            base_overlay[:] = 0
            base_pts = good_features(base_gray)
            if base_pts is None or len(base_pts) < 20:
                print("Re-anchor failed: not enough features in this frame.")
            else:
                print("Re-anchored base frame.")

        # If too few good points, refresh features on base frame
        if len(good_base) < 40:
            base_pts_new = good_features(base_gray)
            if base_pts_new is not None and len(base_pts_new) >= 20:
                base_pts = base_pts_new

    cap.release()
    writer.release()
    cv2.destroyAllWindows()
    print("Done. Output saved:", OUTPUT_PATH)


if __name__ == "__main__":
    main()

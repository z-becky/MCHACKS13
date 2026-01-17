import unittest
from unittest.mock import patch
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from Capture import (
    call_capture_network,
    validate_video_file,
    create_output_video_path,
    capture_network,
)

class TestCapture(unittest.TestCase):

    # -------------------------------
    # Test: validate_video_file
    # -------------------------------
    @patch("os.path.exists")
    @patch("os.path.getsize")
    def test_validate_video_file_valid(self, mock_getsize, mock_exists):
        mock_exists.return_value = True
        mock_getsize.return_value = 100 * 1024 * 1024  # 100 MB

        result = validate_video_file("/path/to/video.mp4")
        self.assertTrue(result)

    @patch("os.path.exists")
    def test_validate_video_file_invalid_path(self, mock_exists):
        mock_exists.return_value = False

        result = validate_video_file("/invalid/path/video.mp4")
        self.assertFalse(result)

    @patch("os.path.exists")
    @patch("os.path.getsize")
    @patch("Api.Capture.messagebox.showerror")
    def test_validate_video_file_too_large(self, mock_showerror, mock_getsize, mock_exists):
        mock_exists.return_value = True
        mock_getsize.return_value = 600 * 1024 * 1024  # 600 MB

        result = validate_video_file("/path/to/large_video.mp4")
        self.assertFalse(result)
        mock_showerror.assert_called_once()

    # -------------------------------
    # Test: capture_network
    # -------------------------------

    @patch("Api.Capture.cv2.VideoCapture")
    @patch("Api.Capture.validate_video_file")
    @patch("Api.Capture.call_capture_network")
    def test_capture_network_cannot_open_video(
        self, mock_call_capture, mock_validate, mock_videocapture
    ):
        mock_call_capture.return_value = "/path/to/video.mp4"
        mock_validate.return_value = True
        mock_videocapture.return_value.isOpened.return_value = False

        capture, output_path = capture_network()
        self.assertIsNone(capture)
        self.assertIsNone(output_path)


if __name__ == "__main__":
    unittest.main()
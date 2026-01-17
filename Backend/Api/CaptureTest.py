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
    # Test: call_capture_network
    # -------------------------------
    @patch("Api.Capture.askopenfilename")
    @patch("Api.Capture.Tk")
    def test_call_capture_network(self, mock_tk, mock_askopenfilename):
        mock_tk.return_value.withdraw.return_value = None
        mock_askopenfilename.return_value = "/path/to/video.mp4"

        result = call_capture_network()
        self.assertEqual(result, "/path/to/video.mp4")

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
    # Test: create_output_video_path
    # -------------------------------
    @patch("os.makedirs")
    def test_create_output_video_path(self, mock_makedirs):
        input_path = "/path/to/video.mp4"
        expected_output = "/path/to/processed/video_processed.mp4"

        result = create_output_video_path(input_path)
        self.assertEqual(result, expected_output)
        mock_makedirs.assert_called_once_with("/path/to/processed", exist_ok=True)

    # -------------------------------
    # Test: capture_network
    # -------------------------------
    @patch("Api.Capture.cv2.VideoCapture")
    @patch("Api.Capture.validate_video_file")
    @patch("Api.Capture.call_capture_network")
    @patch("Api.Capture.create_output_video_path")
    def test_capture_network_success(
        self, mock_create_output, mock_call_capture, mock_validate, mock_videocapture
    ):
        mock_call_capture.return_value = "/path/to/video.mp4"
        mock_validate.return_value = True
        mock_videocapture.return_value.isOpened.return_value = True
        mock_create_output.return_value = "/path/to/processed/video_processed.mp4"

        capture, output_path = capture_network()
        self.assertIsNotNone(capture)
        self.assertEqual(output_path, "/path/to/processed/video_processed.mp4")

    @patch("Api.Capture.validate_video_file")
    @patch("Api.Capture.call_capture_network")
    def test_capture_network_invalid_file(self, mock_call_capture, mock_validate):
        mock_call_capture.return_value = "/path/to/invalid_video.mp4"
        mock_validate.return_value = False

        capture, output_path = capture_network()
        self.assertIsNone(capture)
        self.assertIsNone(output_path)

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
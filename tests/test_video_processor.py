"""
video-processorスキルのテストコード (TDD)
"""
import unittest
from unittest.mock import patch
import os
import sys
import shutil

# スキルパスをPYTHONPATHに追加
SKILL_PATH = os.path.join(os.getcwd(), ".agent/skills/video-processor")
sys.path.append(SKILL_PATH)

class TestVideoProcessor(unittest.TestCase):
    def setUp(self):
        self.input_dir = "tests/test_input"
        self.output_dir = "tests/test_output"
        os.makedirs(self.input_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)

    def test_import(self):
        """VideoProcessorが正しくインポートできるか"""
        try:
            from processor import VideoProcessor
            self.assertIsNotNone(VideoProcessor)
        except ImportError:
            self.fail("VideoProcessor がインポートできません。実装が必要です。")

    @patch('subprocess.run')
    def test_process_all_files(self, mock_run):
        """フォルダ内の全ファイルに対してffmpegが正しく呼び出されるか"""
        from processor import VideoProcessor
        
        # テスト用のダミーファイル作成
        test_files = ["test1.mov", "test2.mp4", "not_a_video.txt"]
        for f_name in test_files:
            with open(os.path.join(self.input_dir, f_name), 'w') as f:
                f.write("dummy content")
        
        processor = VideoProcessor(self.input_dir, self.output_dir)
        processor.process_all()
        
        # 動画ファイルのみ（2つ）に対してffmpegが呼ばれたか確認
        # subprocess.run は各動画ファイルにつき1回ずつ、計2回呼ばれるはず
        video_call_count = sum(1 for call in mock_run.call_args_list if "ffmpeg" in call[0][0])
        self.assertEqual(video_call_count, 2, f"動画ファイルの数だけffmpegが呼ばれるべきです。実績: {video_call_count}")
        
        # フィルタ引数の確認
        last_call_args = "".join(mock_run.call_args[0][0])
        self.assertIn("setpts=PTS/1.5", last_call_args)
        self.assertIn("atempo=1.5", last_call_args)
        self.assertIn("720", last_call_args)

    @patch('subprocess.run')
    def test_same_basename_outputs_are_unique(self, mock_run):
        """同名別拡張子の動画でも出力ファイルが上書きされないこと"""
        from processor import VideoProcessor

        test_files = ["sample.mov", "sample.mp4"]
        for f_name in test_files:
            with open(os.path.join(self.input_dir, f_name), 'w') as f:
                f.write("dummy content")

        processor = VideoProcessor(self.input_dir, self.output_dir)
        processor.process_all()

        output_paths = [call[0][0][-1] for call in mock_run.call_args_list]
        self.assertEqual(len(output_paths), 2)
        self.assertEqual(len(set(output_paths)), 2)
        self.assertTrue(output_paths[0].endswith("sample_1.5x.mp4"))
        self.assertTrue(output_paths[1].endswith("sample_1.5x_2.mp4"))

    def tearDown(self):
        if os.path.exists(self.input_dir):
            shutil.rmtree(self.input_dir)
        if os.path.exists(self.output_dir):
            shutil.rmtree(self.output_dir)

if __name__ == "__main__":
    unittest.main()

# video-processor 仕様書

## 概要
`moto_movie` フォルダ内の動画ファイルを圧縮し、1.5倍速に変更して `movie_shori` フォルダに出力するスキル。

## 仕様
- **入力ディレクトリ**: `/Users/mine/000_work/Agent_Skills/moto_movie`
- **出力ディレクトリ**: `/Users/mine/000_work/Agent_Skills/movie_shori`
- **処理内容**:
    - 映像速度: 1.5倍 (`setpts=PTS/1.5`)
    - 音声速度: 1.5倍 (`atempo=1.5`)
    - 解像度: 短辺を720pxにリサイズ（アスペクト比維持）
    - コーデック: H.264 (映像), AAC (音声)
    - 形式: MP4 (.mp4)
- **依存ツール**: FFmpeg (インストール済み)

## 技術詳細
FFmpegコマンドの例:
```bash
ffmpeg -i input.mov -vf "setpts=PTS/1.5,scale='if(gt(iw,ih),-2,720):if(gt(iw,ih),720,-2)'" -af "atempo=1.5" -c:v libx264 -crf 23 -c:a aac -b:a 128k output.mp4
```

## フォルダ構成
- `.agent/skills/video-processor/SKILL.md`: スキル定義
- `.agent/skills/video-processor/processor.py`: 実装本体
- `.agent/workflows/video-processor.md`: スラッシュコマンド定義

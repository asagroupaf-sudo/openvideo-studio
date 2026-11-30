# OpenVideo Studio

An open-source, local-first video processing toolkit for creators.

[راهنمای نصب فارسی و دری](docs/quickstart-fa.md) · [Contributing](CONTRIBUTING.md)

## Features

- Trim videos by start time and duration.
- Convert videos to 1080 × 1920 portrait format with padding rather than cropping.
- Burn existing UTF-8 SRT subtitles into a video. Right-to-left rendering requires a suitable FFmpeg/libass build and installed fonts.
- Convert an entire folder of videos to portrait format.

## Requirements

Python 3.10+ and FFmpeg with libx264 and libass on PATH. FFprobe is required for the integration tests. No Python dependencies or cloud account are required.

## Desktop app

Run `python studio.py` with Tkinter installed. On Debian/Ubuntu, the optional GUI dependency is `python3-tk`. Choose an operation, select input and output paths, then click Process video. The application processes files locally.

## Quick start

```sh
python openvideo.py --help
python openvideo.py trim input.mp4 cut.mp4 --start 2 --duration 10
python openvideo.py reels input.mp4 vertical.mp4
python openvideo.py subtitles input.mp4 captioned.mp4 --srt captions.srt
python openvideo.py batch-reels ./videos ./exports
```

Outputs use H.264/AAC MP4. Video is re-encoded; this is not a lossless editing tool. Existing outputs are protected unless you pass `--overwrite`. Install suitable fonts for Persian and Dari captions. This version accepts existing subtitle files, not automatic transcription. An example Dari SRT is available at `examples/dari.srt`.

## Tests

```sh
python -m unittest discover -s tests -v
```

## Roadmap

- Automatic subtitle transcription and RTL typography controls.
- Video splitting and watermarking.
- Color adjustment and configurable export presets.
- Improved desktop interface and platform-specific installation guides.

## Contributing

Bug reports and focused pull requests with reproducible examples are welcome. Do not upload private footage or copyrighted assets you cannot redistribute.

## License

MIT.

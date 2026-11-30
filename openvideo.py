"""Local video processing tools powered by FFmpeg."""
import argparse
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

VIDEO_EXTENSIONS = {'.mp4', '.mov', '.mkv', '.webm', '.avi', '.m4v'}
REELS_FILTER = ('scale=1080:1920:force_original_aspect_ratio=decrease:'
                'force_divisible_by=2,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1')


def seconds(value):
    try:
        result = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError('expected seconds as a number') from exc
    if not math.isfinite(result) or result < 0:
        raise argparse.ArgumentTypeError('seconds must be finite and nonnegative')
    return result


def positive_seconds(value):
    result = seconds(value)
    if result == 0:
        raise argparse.ArgumentTypeError('duration must be positive')
    return result


def transcode(source, destination, options=(), *, overwrite=False, cwd=None):
    source = Path(source).expanduser().resolve(strict=True)
    destination = Path(destination).expanduser().resolve()
    if not source.is_file():
        raise ValueError(f'Not a file: {source}')
    if source == destination:
        raise ValueError('Input and output must be different files.')
    if destination.suffix.lower() != '.mp4':
        raise ValueError('Output must have an .mp4 extension.')
    if destination.exists() and not overwrite:
        raise FileExistsError(f'Output exists: {destination}')
    if not shutil.which('ffmpeg'):
        raise RuntimeError('FFmpeg is not installed or not on PATH.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Encode to a temporary file on the destination filesystem. A failed encode
    # never replaces an existing output or leaves a partial final file.
    with tempfile.TemporaryDirectory(prefix='.openvideo-', dir=destination.parent) as tmp:
        staged = Path(tmp) / 'output.mp4'
        command = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-n',
                   '-i', str(source), *options, '-map', '0:v:0', '-map', '0:a:0?',
                   '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
                   '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                   '-movflags', '+faststart', str(staged)]
        subprocess.run(command, check=True, cwd=cwd)
        if overwrite:
            staged.replace(destination)
        else:
            # Exclusive creation protects an output created during the encode.
            with destination.open('xb') as output:
                try:
                    with staged.open('rb') as inp:
                        shutil.copyfileobj(inp, output)
                except BaseException:
                    output.close()
                    destination.unlink(missing_ok=True)
                    raise
    return destination


def trim(source, destination, start, duration, *, overwrite=False):
    if not math.isfinite(start) or not math.isfinite(duration) or start < 0 or duration <= 0:
        raise ValueError('Start must be nonnegative and duration must be positive.')
    return transcode(source, destination, ['-ss', str(start), '-t', str(duration)], overwrite=overwrite)


def reels(source, destination, *, overwrite=False):
    return transcode(source, destination, ['-vf', REELS_FILTER], overwrite=overwrite)


def subtitles(source, destination, srt, *, overwrite=False):
    subtitle_file = Path(srt).expanduser().resolve(strict=True)
    if subtitle_file.suffix.lower() != '.srt':
        raise ValueError('Only UTF-8 .srt subtitle files are supported.')
    # Use a fixed relative filename so spaces, quotes and colons in user paths
    # cannot accidentally become FFmpeg filter syntax.
    with tempfile.TemporaryDirectory(prefix='openvideo-subs-') as tmp:
        (Path(tmp) / 'captions.srt').write_text(subtitle_file.read_text(encoding='utf-8-sig'), encoding='utf-8')
        return transcode(source, destination, ['-vf', 'subtitles=captions.srt'], overwrite=overwrite, cwd=tmp)


def batch_reels(source_dir, output_dir, *, overwrite=False):
    source_dir = Path(source_dir).expanduser().resolve(strict=True)
    output_dir = Path(output_dir).expanduser().resolve()
    if not source_dir.is_dir():
        raise ValueError('Batch input must be a directory.')
    if source_dir == output_dir:
        raise ValueError('Input and output directories must differ.')
    files = sorted(p for p in source_dir.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS)
    if not files:
        raise ValueError('No supported video files found.')
    failures = []
    for source in files:
        # Keep the original extension in the stem to distinguish clip.mov and clip.mp4.
        destination = output_dir / f'{source.name}.reels.mp4'
        try:
            print(reels(source, destination, overwrite=overwrite))
        except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
            failures.append((source, str(exc)))
    return failures


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    sub = root.add_subparsers(dest='action', required=True)
    for name in ('trim', 'reels', 'subtitles', 'batch-reels'):
        command = sub.add_parser(name)
        command.add_argument('source')
        command.add_argument('destination')
        command.add_argument('--overwrite', action='store_true', help='allow replacing an existing output')
        if name == 'trim':
            command.add_argument('--start', type=seconds, default=0)
            command.add_argument('--duration', type=positive_seconds, required=True)
        if name == 'subtitles':
            command.add_argument('--srt', required=True)
    return root


def main(argv=None):
    root = parser()
    args = root.parse_args(argv)
    try:
        if args.action == 'batch-reels':
            failures = batch_reels(args.source, args.destination, overwrite=args.overwrite)
            for path, error in failures:
                print(f'Failed: {path}: {error}', file=__import__('sys').stderr)
            return 1 if failures else 0
        options = {'overwrite': args.overwrite}
        if args.action == 'trim':
            result = trim(args.source, args.destination, args.start, args.duration, **options)
        elif args.action == 'subtitles':
            result = subtitles(args.source, args.destination, args.srt, **options)
        else:
            result = reels(args.source, args.destination, **options)
        print(result)
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        root.exit(1, f'Error: {exc}\n')


if __name__ == '__main__':
    raise SystemExit(main())

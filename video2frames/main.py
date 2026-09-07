from argparse import ArgumentParser
from pathlib import Path

from .split_to_frames import split_to_frames


def parse_args():
    parser = ArgumentParser()
    parser.add_argument('video', type=Path, help='path to video to process', nargs='+')
    parser.add_argument('--output-dir', '-o', type=Path, help='path to store the resulting extracted frames. Default is to use common part of video file names.')
    parser.add_argument('--strict', action='store_true')
    parser.add_argument('--method', choices=['common_frame_times', 'common_start_end'], default='common_frame_times')
    return parser.parse_args()


def main():
    args = parse_args()
    split_to_frames(
        args.video,
        args.output_dir,
        strict=args.strict,
        method=args.method,
    )


if __name__ == '__main__':
    main()

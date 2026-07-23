from pathlib import Path
from subprocess import Popen, PIPE

from tqdm import tqdm


def common_stem_inner(video_paths: list[Path]) -> str:
    stems = [p.stem for p in video_paths]
    common = stems[0][0]
    n = min(len(s) for s in stems)
    i = -1
    for i in range(n):
        c = stems[0][i]
        for stem in stems:
            if stem[i] != c:
                return common
        common += c
    return common


def common_stem(video_paths: list[Path], min_n=10):
    common_stem = common_stem_inner(video_paths)
    if len(common_stem) < min_n:
        raise ValueError('Common stem too short')
    return common_stem


def get_frame_manifest(video_paths: list[Path]) -> list[str]:
    frame_times = None
    for video_path in video_paths:
        proc = Popen(
            f'ffprobe -select_streams v -show_entries frame=pts_time,pkt_pos -of csv {str(video_path)}',
            stdout=PIPE,
            stderr=PIPE,
            shell=True,
        )
        assert proc.wait() == 0, proc.stderr.read().decode()
        assert proc.stdout is not None
        so = proc.stdout.read().decode().strip()
        this_video_frame_times = set()
        for line in so.split('\n'):
            time = line.split(',')[1]
            this_video_frame_times.add(time)
            
        if frame_times is None:
            frame_times = this_video_frame_times
        else:
            assert frame_times == this_video_frame_times

    assert frame_times is not None
    return sorted(frame_times)


def extract_frames(video_paths: list[Path], timestamps: list[str], output_dir: Path):
    output_dir.mkdir(exist_ok=True)
    for timestamp in tqdm(timestamps):
        for video_path in video_paths:
            ofn = output_dir / f'{timestamp}_{video_path.stem}.png'
            proc = Popen(
                f'ffmpeg -y -i {str(video_path)} -ss {timestamp} -frames:v 1 {ofn}',
                shell=True,
                stdout=PIPE,
                stderr=PIPE,
            )
            assert proc.wait() == 0, proc.stderr.read().decode()


def split_to_frames(video_paths: list[Path], output_dir: Path|None):
    if output_dir is None:
        output_dir = Path(common_stem(video_paths))
    manifest = get_frame_manifest(video_paths)
    print(f'Found {len(manifest)} common frames.')
    extract_frames(video_paths, manifest, output_dir)
    print(f'Exported frames to "{str(output_dir)}".')

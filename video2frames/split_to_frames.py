from pathlib import Path
from subprocess import Popen, PIPE
import numpy as np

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


def get_frame_manifest(
    video_paths: list[Path],
    strict: bool,
) -> list[str]:
    frame_times = None
    for video_path in video_paths:
        proc = Popen(
            f'ffprobe -select_streams v -show_entries frame=pts_time,pkt_pos -of csv {str(video_path)}',
            stdout=PIPE,
            stderr=PIPE,
            shell=True,
        )
        assert proc.stdout is not None
        assert proc.stderr is not None
        assert proc.wait() == 0, proc.stderr.read().decode()
        so = proc.stdout.read().decode().strip()
        this_video_frame_times = set()
        for line in so.split('\n'):
            time = line.split(',')[1]
            this_video_frame_times.add(time)
            
        if frame_times is None:
            frame_times = this_video_frame_times
        else:
            i = frame_times.intersection(this_video_frame_times)
            u = frame_times.union(this_video_frame_times)
            d = u.difference(i)
            print('Missing:')
            for t in sorted(d):
                print(f' - {t}')

            if len(d) > 3:
                raise ValueError('Too many missing frames, exiting')
            elif len(d) > 0:
                print('Some frames missing, continuing anyway.')
            else:
                frame_times = i

            if strict:
                ft_flt = sorted(float(s) for s in frame_times)
                tvft_flt = sorted(float(s) for s in this_video_frame_times)
                assert frame_times == this_video_frame_times, \
                        f'uneven frames ({ft_flt}, {tvft_flt})'

    assert frame_times is not None
    return sorted(frame_times)


def extract_frames(video_paths: list[tuple[Path, list[tuple[str, str]]]], output_dir: Path):
    output_dir.mkdir(exist_ok=True)
    for video_path, timestamps in tqdm(video_paths, unit='videos'):
        for name, timestamp in tqdm(timestamps, unit='timestamps'):
            ofn = output_dir / f'{name}_{video_path.stem}_{timestamp}.png'
            proc = Popen(
                f'ffmpeg -y -i {str(video_path)} -ss {timestamp} -frames:v 1 {ofn}',
                shell=True,
                stdout=PIPE,
                stderr=PIPE,
            )
            assert proc.stderr is not None
            assert proc.wait() == 0, proc.stderr.read().decode()


def split_by_common_frame_times(video_paths: list[Path], strict: bool) -> list[tuple[Path, list[tuple[str, str]]]]:
    manifest = get_frame_manifest(video_paths, strict)
    print(f'Found {len(manifest)} common frames.')
    ts = [(ts, ts) for ts in manifest]
    rv = [(path, ts) for path in video_paths]
    return rv


def fuzzy_intersection(a: np.ndarray, b: np.ndarray, t=1.0) -> tuple[np.ndarray, list[int], list[int]]:
    rv = []
    a_indices = []
    b_indices = []
    for i, ai in enumerate(a):
        d = np.abs(b - ai)
        j = np.argmin(d)
        if d[j] <= t:
            rv.append((b[j] + ai)*0.5)
            a_indices.append(i)
            b_indices.append(j)
    return np.array(rv), a_indices, b_indices


def split_by_common_start_end(video_paths: list[Path]) -> list[tuple[Path, list[tuple[str, str]]]]:
    manifests = [get_frame_manifest([path], False) for path in video_paths]
    pc_manifests = [
            np.array([100.0*float(ti)/float(ts[-1]) for ti in ts])
        for ts in manifests
    ]
    common_ts = pc_manifests[0]
    for pc in pc_manifests:
        common_ts, *_ = fuzzy_intersection(common_ts, pc)
        assert len(common_ts)

    rv = []
    for path, pc, mfest in zip(video_paths, pc_manifests, manifests):
        *_, indices = fuzzy_intersection(common_ts, pc)
        ts = [(f'{pc[i]:03.1f}', mfest[i]) for i in indices]
        rv.append((path, ts))

    return rv



def split_to_frames(video_paths: list[Path], output_dir: Path|None, strict: bool, method: str):
    if output_dir is None:
        output_dir = Path(common_stem(video_paths))

    if method == 'common_timestamps':
        spec = split_by_common_frame_times(video_paths, strict)
    elif method == 'common_start_end':
        spec = split_by_common_start_end(video_paths)
    else:
        raise ValueError(f'Unknown method {method}')

    extract_frames(spec, output_dir)
    print(f'Exported frames to "{str(output_dir)}".')

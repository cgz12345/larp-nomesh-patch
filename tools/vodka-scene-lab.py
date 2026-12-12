import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

FRAMES = 32


def extract(source, output):
    path = source / 'crates/larp-gpu/src/ambient.rs'
    body = re.search(r'const SOURCE: &str = r#"(.*?)"#;', path.read_text(encoding='utf-8'), re.S)
    if body is None:
        raise ValueError(f'ambient source not found: {path}')
    data = body[1].encode()
    output.write_bytes(data)
    print(f'{output}: SHA256 {hashlib.sha256(data).hexdigest()}')


def load(path, width, height):
    a = np.fromfile(path, dtype='<f4')
    if a.size != FRAMES * width * height * 4:
        raise ValueError(f'{path}: wrong frame buffer size ({a.size})')
    return a.reshape(FRAMES, height, width, 4)


def metrics(a):
    if not np.isfinite(a).all():
        raise ValueError('nonfinite frame pixel')
    rgb = a[..., :3]
    if np.min(rgb) < -1e-5:
        raise ValueError('negative frame radiance')
    y = rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)
    return {
        'frames': len(a),
        'nonfinite_pixels': 0,
        'black_fraction_by_frame': (y < 1e-4).mean(axis=(1, 2)).tolist(),
        'mean_luminance_by_frame': y.mean(axis=(1, 2)).tolist(),
        'static_luma_mean_abs_delta': np.abs(np.diff(y[:8], axis=0)).mean(axis=(1, 2)).tolist(),
        'static_rgb_p99_delta': np.quantile(np.abs(np.diff(rgb[:8], axis=0)), .99, axis=(1, 2, 3)).tolist(),
        'max_radiance': float(rgb.max()),
    }


def tone(rgb):
    mapped = np.maximum(rgb, 0) / (1 + np.maximum(rgb, 0))
    srgb = np.where(mapped <= .0031308, 12.92*mapped, 1.055*mapped**(1/2.4)-.055)
    return Image.fromarray(np.uint8(np.clip(srgb*255+.5, 0, 255)))


def report(baseline, candidate, width, height, output):
    output.mkdir(parents=True, exist_ok=True)
    a, b = (load(p, width, height) for p in (baseline, candidate))
    ma, mb = metrics(a), metrics(b)
    diff = np.abs(a[..., :3]-b[..., :3])
    result = {'baseline': ma, 'candidate': mb,
              'rgb_mae_by_frame': diff.mean(axis=(1, 2, 3)).tolist(),
              'rgb_p99_error_by_frame': np.quantile(diff, .99, axis=(1, 2, 3)).tolist()}
    (output/'scene-report.json').write_text(json.dumps(result, indent=2)+'\n')
    frames = [0, 7, 13, 19, 25, 31]
    sheet = Image.new('RGB', (3*width, 4*(height+20)), '#181b20')
    draw = ImageDraw.Draw(sheet)
    for idx, frame in enumerate(frames):
        x, y = idx%3*width, idx//3*2*(height+20)
        for j, (label, data) in enumerate((('0.8.0', a), ('candidate', b))):
            yy = y+j*(height+20)
            draw.text((x+5, yy+3), f'{label} | frame {frame:02}', fill='white')
            sheet.paste(tone(data[frame, ..., :3]), (x, yy+20))
    sheet.save(output/'scene-comparison.png')
    print(json.dumps({'baseline_max_black_fraction': max(ma['black_fraction_by_frame']),
                      'candidate_max_black_fraction': max(mb['black_fraction_by_frame']),
                      'max_rgb_mae': max(result['rgb_mae_by_frame'])}, indent=2))
    if any(x > .98 for x in mb['black_fraction_by_frame']):
        raise ValueError('candidate fixture frame is almost entirely black')


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='action', required=True)
    e = sub.add_parser('extract'); e.add_argument('source', type=Path); e.add_argument('output', type=Path)
    r = sub.add_parser('report'); r.add_argument('baseline', type=Path); r.add_argument('candidate', type=Path)
    r.add_argument('--width', type=int, default=256); r.add_argument('--height', type=int, default=144)
    r.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if a.action == 'extract': extract(a.source, a.output)
    else: report(a.baseline, a.candidate, a.width, a.height, a.out)


if __name__ == '__main__':
    main()

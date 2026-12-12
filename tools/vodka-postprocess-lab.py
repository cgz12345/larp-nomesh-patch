import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

H, W = 144, 256
CASES = ('room 0', 'room 19', 'room 31', '0.5% brightness', 'zero HDR', 'red Inf x zero', 'red NaN x zero', '3D LUT room', '3D LUT dim', '3D LUT zero', '3D LUT red Inf x zero', 'local exposure room', 'local exposure dim', 'local exposure zero')
WEIGHTS = np.array([.2125, .7154, .0721], dtype=np.float64)


def load(path, n):
    a = np.fromfile(path, dtype='<f4')
    if a.size != n*H*W*4:
        raise ValueError(f'{path}: unexpected dimensions: {a.size}')
    return a.reshape(n, H, W, 4)


def reference(hdr):
    rgb = hdr[[0, 19, 31, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], ..., :3].astype(np.float64)
    rgb[3] *= .005
    rgb[4] = 0
    rgb[5:7, ..., 0] = 0
    rgb[8] *= .005
    rgb[9] = 0
    rgb[10, ..., 0] = 0
    rgb[12] *= .005
    rgb[13] = 0
    rgb[11:] *= (.18/(1e-8+rgb[11:] @ WEIGHTS))[..., None]
    rgb = np.maximum(rgb, 0)
    c = rgb/(1+rgb)
    srgb = np.where(c < .0031308, 12.92*c, 1.055*c**(1/2.4)-.055)
    first = np.clip(.06926407665014267*np.log2(rgb[7:]+.00310505204834044)+.592205286026001, .5/33, 1-.5/33)
    second = np.log2(.18*np.exp2(14*(first-.4183773100376129))+1e-7)/14+.5950866937637329
    srgb[7:] = np.clip(second, 0, 1)
    return np.concatenate((srgb, (srgb @ WEIGHTS)[..., None]), axis=-1)


def measure(a, ref):
    result = {}
    for k, label in enumerate(CASES):
        finite = np.isfinite(a[k]).all(axis=-1)
        delta = np.abs(a[k].astype(np.float64)-ref[k])
        result[label] = {
            'nonfinite_pixels': int((~finite).sum()),
            'max_abs_error': float(delta[finite].max()) if finite.any() else None,
            'mean_abs_error': float(delta[finite].mean()) if finite.any() else None,
            'black_fraction': float((finite & (a[k, ..., :3].max(axis=-1) < 1e-4)).mean()),
            'mean_luma': float(a[k, ..., 3][finite].mean()) if finite.any() else None,
        }
    return result


def report(hdr, baseline, guarded, out):
    ref = reference(load(hdr, 32))
    a, b = load(baseline, len(CASES)), load(guarded, len(CASES))
    ma, mb = measure(a, ref), measure(b, ref)
    result = {'baseline': ma, 'guarded': mb}
    out.mkdir(parents=True, exist_ok=True)
    (out/'postprocess-report.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    sheet = Image.new('RGB', (W*3, (H+24)*len(CASES)), '#17191e')
    draw = ImageDraw.Draw(sheet)
    for i, label in enumerate(CASES):
        y = i*(H+24)
        for j, (name, data) in enumerate((('CPU reference', ref), ('Released shader', a), ('Experimental guard', b))):
            x = j*W
            draw.text((x+4, y+4), f'{label} | {name}', fill='white')
            rgb = data[i, ..., :3]
            img = np.uint8(np.nan_to_num(np.clip(rgb, 0, 1))*255+.5)
            img[~np.isfinite(rgb).all(axis=-1)] = [255, 0, 255]
            sheet.paste(Image.fromarray(img), (x, y+24))
    sheet.save(out/'postprocess-comparison.png')
    for name, data in (('baseline', ma), ('guarded', mb)):
        for label in (*CASES[:5], *CASES[7:10], *CASES[11:]):
            row = data[label]
            if row['nonfinite_pixels'] or row['max_abs_error'] > (1e-3 if label in CASES[7:] else 2e-4):
                raise ValueError(f'{name}: incorrect finite input result: {label}')
    for label in (*CASES[5:7], CASES[10]):
        row = mb[label]
        if row['nonfinite_pixels'] or row['max_abs_error'] > (1e-3 if label in CASES[7:] else 2e-4):
            print(f'Experimental guard does not establish a successful fault recovery: {label}')
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for arg in ('hdr', 'baseline', 'guarded', 'out'):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    report(a.hdr, a.baseline, a.guarded, a.out)

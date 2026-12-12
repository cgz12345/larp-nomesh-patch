import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

W, H = 256, 144


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def audit(upstream, release):
    paths = ['crates/larp-gpu/src/ambient.rs',
             'shaders/replace/7c649c422f6208e4.pixel.hlsl',
             'crates/larp-gpu/src/pipeline/host.rs',
             'crates/larp-gpu/src/pipeline/make.rs',
             'crates/larp-gpu/src/pipeline.rs',
             'crates/larp-gpu/src/shader_replace.rs']
    result = {p: {'upstream': digest(upstream/p), 'release': digest(release/p)} for p in paths}
    a = {p.relative_to(upstream/'shaders/replace').as_posix(): digest(p)
         for p in (upstream/'shaders/replace').rglob('*.hlsl')}
    b = {p.relative_to(release/'shaders/replace').as_posix(): digest(p)
         for p in (release/'shaders/replace').rglob('*.hlsl')}
    return {'key_files': result, 'replacement_hlsl': {
        'upstream_count': len(a), 'release_count': len(b),
        'identical': sum(a[k] == b[k] for k in a.keys() & b.keys()),
        'changed': sorted(k for k in a.keys() & b.keys() if a[k] != b[k]),
        'upstream_only': sorted(a.keys() - b.keys()), 'release_only': sorted(b.keys() - a.keys())
    }}


def load(path):
    a = np.fromfile(path, dtype='<f4')
    if a.size != 14*W*H*4 or not np.isfinite(a).all():
        raise ValueError(f'invalid native render {path}')
    return a.reshape(14,H,W,4)


def compare(upstream, release, base, patched, oracle, stock_same_input, out):
    out.mkdir(parents=True, exist_ok=True)
    result = audit(upstream, release)
    a, b, c, d = map(load, (base,patched,oracle,stock_same_input))
    result['native_same_hdr_max_abs_difference'] = float(np.max(np.abs(b-d)))
    weights = np.array([.2125,.7154,.0721])
    result['scene_comparison'] = {}
    sheet = Image.new('RGB',(3*W,3*(H+24)),'#17191e')
    draw = ImageDraw.Draw(sheet)
    for col,(label,data) in enumerate((('No-ray / no-GI proxy',a),('NoMesh actual fallback',b),('Analytic reflection oracle',c))):
        result['scene_comparison'][label] = []
        for row,frame in enumerate((0,19,31)):
            rgb=data[row,...,:3]
            y=rgb@weights
            result['scene_comparison'][label].append({'frame':frame,'mean_luma':float(y.mean()),'black_fraction':float((y<1e-4).mean())})
            x=col*W; yy=row*(H+24)
            draw.text((x+3,yy+4),f'{label} | {frame:02}',fill='white')
            sheet.paste(Image.fromarray(np.uint8(np.clip(rgb,0,1)*255+.5)),(x,yy+24))
    sheet.save(out/'upstream-scene-comparison.png')
    (out/'upstream-comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    if result['native_same_hdr_max_abs_difference'] > 2e-4:
        raise ValueError('upstream and release postprocess diverge with identical HDR input')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('upstream','release','base','patched','oracle','stock_same_input','out'):
        p.add_argument(key,type=Path)
    a=p.parse_args()
    compare(a.upstream,a.release,a.base,a.patched,a.oracle,a.stock_same_input,a.out)

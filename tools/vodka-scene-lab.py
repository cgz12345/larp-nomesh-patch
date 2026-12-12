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


def preview(width, height, output):
    x, y = np.meshgrid((np.arange(width)+.5)/width*2-1, (np.arange(height)+.5)/height*2-1)
    camera = np.array([0.,1.5,0.])
    lamp = np.array([3.,.8,5.])
    emission = np.array([3.,.08,.025])
    yaw = np.deg2rad(20)
    right = np.array([np.cos(yaw),0,-np.sin(yaw)])
    output.mkdir(parents=True, exist_ok=True)
    sheets = []
    highlight_counts = []
    for i in range(FRAMES):
        pitch = np.deg2rad(-10 if i<8 else -10-(i-7)*2.8 if i<20 else -43.6+(i-19)*2.8)
        forward = np.array([np.sin(yaw)*np.cos(pitch),np.sin(pitch),np.cos(yaw)*np.cos(pitch)])
        up = np.array([-np.sin(yaw)*np.sin(pitch),np.cos(pitch),-np.cos(yaw)*np.sin(pitch)])
        ray = forward+x[...,None]*.45*width/height*right-y[...,None]*.45*up
        safe = np.where(np.abs(ray)<1e-6, 1e-6, ray)
        dx,dy,dz = np.moveaxis(safe, -1, 0)
        fl = np.where(dy<-.001,-camera[1]/dy,1000.)
        wall = np.where(dz>.001,(8-camera[2])/dz,1000.)
        lm = np.where(dz>.001,(lamp[2]-camera[2])/dz,1000.)
        q = camera+ray*lm[...,None]
        src = (lm>0)&(np.linalg.norm(q[...,:2]-lamp[:2],axis=-1)<.32)&(lm<np.minimum(fl,wall))
        floor = (~src)&(fl<wall)
        z = np.where(src,lm,np.minimum(fl,wall))
        side = np.where(dx>.001,(5-camera[0])/dx,np.where(dx<-.001,(-5-camera[0])/dx,1000.))
        ceiling = np.where(dy>.001,(3.3-camera[1])/dy,1000.)
        back = np.where(dz<-.001,(-2-camera[2])/dz,1000.)
        def box(lo,hi):
            a,b = (np.array(lo)-camera)/safe,(np.array(hi)-camera)/safe
            enter,leave = np.minimum(a,b).max(-1),np.maximum(a,b).min(-1)
            return np.where((enter>.001)&(leave>=enter),enter,1000.)
        other = np.minimum.reduce([side,ceiling,back,box((-3.1,0,3),(-1,.8,5.1)),box((4.15,0,5.3),(4.65,1.9,7.6))])
        floor &= other>=z; src &= other>=z; z = np.minimum(z,other)
        pos = camera+ray*z[...,None]; px,py,pz = np.moveaxis(pos,-1,0)
        checker = np.mod(np.floor(px*1.4)*.5+np.floor(pz*1.4)*.5,1)*2
        base = np.where(floor[...,None],np.array([.11,.078,.043])*(1-checker[...,None])+np.array([.049,.035,.026])*checker[...,None],np.array([.12,.135,.152]))
        base[(py<.805)&(px>-3.11)&(px<-.99)&(pz>2.99)&(pz<5.11)] = (.028,.08,.105)
        base[(px>4.14)&(px<4.66)&(pz>5.29)&(pz<7.61)] = (.14,.072,.036)
        base *= (.15+.85/(1+np.sum((pos-lamp)**2,axis=-1)*.12))[...,None]
        window = (np.abs(pz-8)<.015)&(px>-3.5)&(px<-1.4)&(py>1.2)&(py<2.65)
        mullion = (np.abs(px+2.45)<.035)|(np.abs(py-1.925)<.035)
        base[window] = (.24,.35,.56); base[window&mullion] = (.045,.045,.04); base[src] = emission
        v = ray/np.linalg.norm(ray,axis=-1,keepdims=True)
        reflected = v*np.array([1,-1,1]); delta = lamp-pos
        direction = delta/np.maximum(np.linalg.norm(delta,axis=-1,keepdims=True),1e-8)
        strength = np.clip(np.sum(direction*reflected,axis=-1),0,1)**80*.4*floor
        highlight_counts.append(int(np.count_nonzero(strength*(emission[0]-emission[1])>.03)))
        rgb = base+strength[...,None]*emission
        if i in (0,7,13,19,25,31): sheets.append((i,tone(rgb)))
        assert np.isfinite(rgb).all() and (z>0).all()
    if min(highlight_counts)==0: raise ValueError('indoor reference highlight disappeared')
    sheet = Image.new('RGB',(width*3,(height+20)*2),'#181b20')
    draw = ImageDraw.Draw(sheet)
    for n,(frame,img) in enumerate(sheets):
        x,y = (n%3)*width,(n//3)*(height+20)
        draw.text((x+5,y+3),f'CPU scene preview | frame {frame:02}',fill='white')
        sheet.paste(img,(x,y+20))
    sheet.save(output/'room-preview.png')
    print(f'{FRAMES} CPU geometry frames, minimum analytic highlight pixels: {min(highlight_counts)} (not GPU output)')


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='action', required=True)
    e = sub.add_parser('extract'); e.add_argument('source', type=Path); e.add_argument('output', type=Path)
    v = sub.add_parser('preview'); v.add_argument('--width', type=int, default=256); v.add_argument('--height', type=int, default=144); v.add_argument('--out', type=Path, required=True)
    r = sub.add_parser('report'); r.add_argument('baseline', type=Path); r.add_argument('candidate', type=Path)
    r.add_argument('--width', type=int, default=256); r.add_argument('--height', type=int, default=144)
    r.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if a.action == 'extract': extract(a.source, a.output)
    elif a.action == 'preview': preview(a.width, a.height, a.out)
    else: report(a.baseline, a.candidate, a.width, a.height, a.out)


if __name__ == '__main__':
    main()

"""Сборка рендерера и упаковка кадров в GIF. Запуск из любого каталога."""
import argparse
import csv
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
BUILD = ROOT/'build'
EXE = BUILD/('render.exe' if os.name == 'nt' else 'render')
TARGET = ROOT/'media'/'drive.gif'


def run(*cmd):
    subprocess.run([str(arg) for arg in cmd], cwd=ROOT, check=True)


def compile_cpp():
    BUILD.mkdir(exist_ok=True)
    run(os.getenv('CXX','g++'), '-O3','-std=c++17','-Wall','-Wextra',
        'src/render.cpp','-o',EXE)


def inputs():
    with (ROOT/'data'/'timeline.csv').open(encoding='ascii') as f:
        times = [float(r['time_s']) for r in csv.DictReader(f)]
    dt = times[1]-times[0]
    if abs(times[0])>1e-7 or any(abs(t-i*dt)>1e-6 for i,t in enumerate(times)):
        raise ValueError('Expected a uniform timeline starting at t=0')
    if dt<=0 or abs(round(dt*100)-dt*100)>1e-6:
        raise ValueError('The GIF delay must be a positive multiple of 10 ms')
    return len(times),round(1000*dt)


def frame(i):
    return BUILD/'frames'/f'{i:04d}.ppm'


def encode(count,delay):
    # Общая палитра не меняется от кадра к кадру. Автомобилю даём больше образцов.
    step=max(1,count//24)
    samples=range(0,count,step)
    strip=Image.new('RGB',(224,180*len(samples)))
    for k,i in enumerate(samples):
        with Image.open(frame(i)) as im:
            w,h=im.size
            strip.paste(im.resize((224,126)),(0,180*k))
            strip.paste(im.crop((w//4,h//3,3*w//4,2*h//3)).resize((224,54)),(0,180*k+126))
    palette=strip.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
    frames=[]
    for i in range(count):
        with Image.open(frame(i)) as im:
            frames.append(im.quantize(palette=palette,dither=Image.Dither.NONE))
    TARGET.parent.mkdir(exist_ok=True)
    tmp=BUILD/'drive.gif'
    frames[0].save(tmp,save_all=True,append_images=frames[1:],loop=0,
                   duration=delay,optimize=False,disposal=1)
    with Image.open(tmp) as gif:
        if gif.n_frames!=count or gif.info['loop']!=0:
            raise ValueError('Wrong frame count or loop')
        for i in range(count):
            gif.seek(i)
            gif.load()
            if gif.info['duration']!=delay:
                raise ValueError('Unexpected GIF delay')
    tmp.replace(TARGET)
    print(f'{TARGET.name}: {count} frames, {w} x {h}, {delay} ms, {TARGET.stat().st_size/1e6:.2f} MB')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuild-data',action='store_true',help='Regenerate both OBJ, MTL and CSV')
    parser.add_argument('--frame',type=int,help='Render one numbered PNG to build/')
    parser.add_argument('--jobs',type=int,default=min(6,os.cpu_count() or 1))
    parser.add_argument('--width',type=int,default=896,help='Multiple of 16. Aspect ratio is 16:9')
    parser.add_argument('--ssaa',type=int,choices=(1,2,3,4),default=2)
    args=parser.parse_args()
    if args.width%16 or not 160<=args.width<=4096 or args.jobs<1:
        parser.error('Invalid --width or --jobs')
    if args.rebuild_data:
        run(sys.executable,'tools/models.py')
        run(sys.executable,'tools/timeline.py')
    n,delay=inputs()
    compile_cpp()
    def render(start,end):
        run(EXE,start,end,args.width,args.width*9//16,args.ssaa)
    if args.frame is not None:
        i=args.frame
        if not 0<=i<n:
            parser.error(f'Frame must be in 0..{n-1}')
        render(i,i+1)
        with Image.open(frame(i)) as im:
            path=BUILD/f'frame_{i:04d}.png'
            im.save(path)
        print(path)
        return
    jobs=min(n,args.jobs)
    print(f'Rendering {n} frames in {jobs} processes...', flush=True)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        futures=[pool.submit(render,i*n//jobs,(i+1)*n//jobs) for i in range(jobs)]
        for job in futures:
            job.result()
    print('Encoding GIF...',flush=True)
    encode(n,delay)


if __name__=='__main__':
    main()

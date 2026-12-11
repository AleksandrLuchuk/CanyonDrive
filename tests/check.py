"""Проверяет готовый проект. Запуск из корня репозитория, python tests/check.py."""
import csv
import os
import subprocess
import sys
from pathlib import Path
from math import isclose, isfinite
from PIL import Image, ImageChops, ImageStat

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from tools.timeline import COUNT, FPS, HEADER, sample

with (root/'data'/'timeline.csv').open(encoding='ascii') as f:
    rows=csv.reader(f)
    assert next(rows)==HEADER
    data=[[float(s) for s in row] for row in rows]
assert len(data)==COUNT
for i,row in enumerate(data):
    assert len(row)==len(HEADER) and all(map(isfinite,row))
    assert all(isclose(a,b,abs_tol=1e-6) for a,b in zip(row,sample(i)))
for k in range(2,len(HEADER)):
    assert len(set(row[k] for row in data))>1
    delta=sample(COUNT)[k]-sample(0)[k]
    if k in (5,6,7,14,15,16,17):
        delta=(delta+180)%360-180
    assert abs(delta)<1e-6
print('CSV and periodic motion OK',flush=True)
(root/'build').mkdir(exist_ok=True)
exe=root/'build'/('geometry.exe' if os.name=='nt' else 'geometry')
subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O2','tests/geometry.cpp','-o',str(exe)],cwd=root,check=True)
subprocess.run([str(exe)],cwd=root,check=True)

def difference(a,b):
    return sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3

with Image.open(root/'media'/'drive.gif') as gif:
    assert gif.n_frames==COUNT and gif.info['loop']==0
    assert gif.width*9==gif.height*16
    first=gif.convert('RGB')
    prev=first
    diffs=[]
    for i in range(COUNT):
        gif.seek(i)
        assert gif.info['duration']==1000//FPS
        rgb=gif.convert('RGB')
        if i:
            diffs.append(difference(prev,rgb))
        prev=rgb
    seam=difference(prev,first)
    assert min(diffs)>0 and 0<seam<1.3*max(diffs)
    print(f'GIF {gif.size}, frames={COUNT}, duration={COUNT/FPS}s')
    print(f'Mean RGB difference: {min(diffs):.2f}..{max(diffs):.2f}, wrap={seam:.2f}')

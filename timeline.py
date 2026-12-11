"""Кинематика на замкнутой трассе. Длины в метрах, углы в градусах."""
from math import sin, cos, tau, atan2, hypot, degrees, radians
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
FPS, PERIOD = 20, 12
COUNT = FPS * PERIOD
RADIUS = 32.4
HEADER = ('frame,time_s,x,y,z,yaw,pitch,roll,light_x,light_y,light_z,'
          'eye_x,eye_y,eye_z,view_yaw,view_pitch,view_roll,wheel_deg').split(',')


def height(a):
    return .89*sin(3*a)+.55*sin(2*a)


def bank(a):
    return -.053+.035*sin(3*a+.5)


def road(a,offset):
    r=RADIUS+offset
    return (r*cos(a),r*sin(a),height(a)-offset*bank(a))


def sample(i):
    t=i/FPS
    a=tau*t/PERIOD
    c,s=cos(a),sin(a)
    yaw=degrees(a)+90
    pitch=degrees(atan2(2.67*cos(3*a)+1.1*cos(2*a),RADIUS))
    roll=degrees(atan2(bank(a),1))
    # Центр кузова на 0,68 м выше опорной точки дороги вдоль местной нормали.
    p,r=radians(pitch),radians(roll)
    x,y,z=road(a,0)
    x+=.68*(c*sin(r)+s*sin(p)*cos(r))
    y+=.68*(s*sin(r)-c*sin(p)*cos(r))
    z+=.68*cos(p)*cos(r)
    light=(54+24*sin(a),-38+31*cos(a),66+12*cos(2*a))
    # Ракурс меняется от передней четверти через вид сбоку до задней четверти.
    azimuth=radians(89-61*cos(a-.37)+8*sin(2*a))
    distance=5.97+.51*sin(2*a+.5)
    lead=distance*cos(azimuth)
    inward=distance*sin(azimuth)
    ex,ey=x-inward*c-lead*s,y-inward*s+lead*c
    ez=z+1.27+.94*sin(2*a-.4)+.32*sin(3*a)
    dx,dy,dz=x-.27*s-ex,y+.27*c-ey,z-.133-ez
    az=degrees(atan2(dy,dx))
    el=degrees(atan2(dz,hypot(dx,dy)))
    return (i,t,x,y,z,yaw,pitch,roll,*light,ex,ey,ez,az,el,2.5*sin(2*a),i*360*90/COUNT % 360)


def main():
    path = ROOT/'data'/'timeline.csv'
    path.parent.mkdir(exist_ok=True)
    with path.open('w', newline='', encoding='ascii') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(HEADER)
        for i in range(COUNT):
            out.writerow([i] + [f'{v:.8f}' for v in sample(i)[1:]])


if __name__ == '__main__':
    main()

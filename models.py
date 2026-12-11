"""Процедурная геометрия двух OBJ. Код создаёт вершины, материалы и грани."""
import random
from math import cos, sin, tau, pi, sqrt, atan2, hypot
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'assets'
rng = random.Random(45)
materials = {}


def paint(name, rgb, gloss=0, power=28, emission=0):
    materials[name] = (tuple(int(rgb[i:i+2], 16)/255 for i in (0,2,4)),gloss,power,emission)
    return name


def add(p,q): return tuple(x+y for x,y in zip(p,q))
def sub(p,q): return tuple(x-y for x,y in zip(p,q))
def mul(p,f): return tuple(x*f for x in p)
def unit(p): return mul(p, 1/sqrt(sum(x*x for x in p)))
def cross(p,q):
    x,y,z = p
    a,b,c = q
    return (y*c-z*b,z*a-x*c,x*b-y*a)


class Mesh:
    def __init__(self):
        self.v = {}
        self.faces = []
        self.mat = None

    def part(self,name):
        self.faces.append('o '+name)

    def face(self,m,*pts):
        if m != self.mat:
            self.faces.append('usemtl '+m)
            self.mat = m
        ids = []
        for p in pts:
            key = tuple(round(x,5) for x in p)
            ids.append(self.v.setdefault(key,len(self.v)+1))
        for i in range(1,len(ids)-1):
            tri = (ids[0], ids[i], ids[i+1])
            if len(set(tri))==3:
                self.faces.append('f %d %d %d'%tri)

    def save(self,name):
        with (ROOT/(name+'.obj')).open('w',encoding='ascii') as f:
            f.write('mtllib canyon.mtl\n')
            for p in self.v:
                f.write('v %.5f %.5f %.5f\n'%p)
            f.write('\n'.join(self.faces)+'\n')
        print(name, len(self.v), 'vertices,', sum(k.startswith('f ') for k in self.faces),'triangles')


def skin(m, rings, caps=True):
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        for i in range(len(a)):
            mesh.face(m(j,i) if callable(m) else m, a[i-1],a[i],b[i],b[i-1])
    if caps:
        mesh.face(m(0,0) if callable(m) else m,*rings[0][::-1])
        mesh.face(m(len(rings)-2,0) if callable(m) else m,*rings[-1])


def tube(m,p,q,r,r2=None,n=8):
    d = unit(sub(q,p))
    u = unit(cross(d,(0,0,1) if abs(d[2])<.9 else (1,0,0)))
    v = cross(d,u)
    rings = [[add(o,add(mul(u,w*cos(i*tau/n)),mul(v,w*sin(i*tau/n)))) for i in range(n)]
             for o,w in ((p,r),(q,r if r2 is None else r2))]
    skin(m,rings)


def box(m,p,size,a=0):
    x,y,z = p
    w,d,h = mul(size,.5)
    skin(m,[[(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z+b)
             for u,v in ((w,d),(-w,d),(-w,-d),(w,-d))] for b in (-h,h)])


def loft(m,profile,y=0,n=24):
    skin(m,[[(x,y+w*cos(i*tau/n),z+h*sin(i*tau/n)) for i in range(n)] for x,w,h,z in profile])


from timeline import road, RADIUS, height

teal=paint('Lagoon','00c6c9',.68,36)
shade=paint('Petrol','00727f',.52,36)
mint=paint('Aqua','47eddf',.46,28)
white=paint('Pearl','fffae5',.26)
rim=paint('Chrome','c5d9e2',.88,24)
glass=paint('Glass','173652',.28,18)
rubber=paint('Rubber','1d202a',.06)
black=paint('Grille','091425',.13)
metal=paint('Metal','475166',.4)
amber=paint('Amber','ff8818',.27,25,.5)
gold=paint('Gold','ecab44',.5)
red=paint('Vermilion','f52a28',.4,25,.35)
headlight=paint('Headlight','fff4bc',.5,24,.92)


def wheel(x,side):
    mesh.part('Wheel')
    def disc(m,start,end,r,r2=None,n=32):
        tube(m,(x,side*start,.36),(x,side*end,.36),r,r2,n)
    disc(rubber,.711,.748,.315,.36)
    disc(rubber,.748,.943,.36)
    disc(rubber,.943,.983,.36,.314)
    disc(black,.983,.989,.285)
    disc(rim,.989,.998,.262)
    disc(black,.998,1,.237)
    disc(metal,1,1.002,.195)
    disc(black,1.002,1.004,.174)
    for j in range(5):
        a=j*tau/5
        def point(y,r,offset):
            return (x+r*cos(a)-offset*sin(a),y*side,.36+r*sin(a)+offset*cos(a))
        skin(rim,[[point(y,r,v) for r,v in ((.055,-.038),(.24,-.03),(.24,.03),(.055,.038))]
                  for y in (1.005,1.024)])
        tube(black,point(1.024,.067,0),point(1.03,.067,0),.013,n=6)
    disc(rim,1.024,1.036,.057)
    disc(gold,1.036,1.042,.038)


def coupe():
    mesh.part('Body')
    # Точки поперечного сечения в порядке от правого порога до левого.
    sections=[(-2.24,.846,.86),(-2.08,.944,.94),(-1.73,.962,.99),(-1.33,.969,1),
              (-.72,.944,.97),(.52,.935,.941),(1.19,.963,.94),(1.64,.95,.90),
              (2.09,.928,.78),(2.27,.815,.68)]
    def section(x,w,h):
        half=[(.04,h),(.232,h),(.65,h-.024),(w*.91,h-.061),(w,h-.142),
              (w,.71 if h>.88 else h-.185),(w*.981,.334),(w*.89,.207)]
        return [(x,-y,z) for y,z in half[::-1]]+[(x,y,z) for y,z in half]
    def body(j,i):
        if i in (7,9): return white
        if i in (0,1,15): return shade
        if i in (4,12): return mint
        return teal
    skin(body,[section(*s) for s in sections],False)
    for x,w,h in (sections[0],sections[-1]):
        ring=section(x,w,h)
        for i,p in enumerate(ring): mesh.face(teal,(x,0,.46),ring[i-1],p)
    box(black,(0,0,.206),(4.13,1.59,.1))
    # Стёкла, крыша, стойки
    roof=[]
    for z,f,b,w in [(.889,.974,-1.62,.83),(1.38,.137,-.851,.67)]:
        roof.append([(f,-w,z),(f,w,z),(-.53,w,z),(b,w,z),(b,-w,z),(-.53,-w,z)])
    skin(glass,roof,False)
    for i,(p,q) in enumerate(zip(*roof)):
        tube(black if i in (2,5) else teal,p,q,.024 if i in (2,5) else .054)
    for row in roof:
        for i,p in enumerate(row): tube(teal,row[i-1],p,.032)
    for a,b in zip([-.698,-.232,-.04,.04,.232],[-.232,-.04,.04,.232,.698]):
        skin(white if abs(a+b)<.3 and a*b>0 else teal,
             [[(x,y,z) for x,z in [(-.91,1.36),(.18,1.36),(.09,1.422),(-.8,1.422)]]
              for y in (a,b)])
    # Передняя и задняя панели, светотехника и выхлоп
    box(black,(2.273,0,.453),(.052,1.612,.318))
    box(black,(2.198,0,.202),(.295,1.846,.067))
    box(rim,(2.298,0,.274),(.032,1.754,.05))
    for j in range(6):
        box(metal,(2.305,0,.347+j*.044),(.016,.855,.013))
    box(gold,(2.32,0,.468),(.021,.136,.061))
    box(black,(-2.249,0,.608),(.045,1.62,.306))
    box(rim,(-2.26,0,.42),(.107,1.71,.066))
    box(black,(-2.237,0,.244),(.152,1.828,.099))
    box(gold,(-2.29,0,.598),(.02,.416,.175))
    for k in range(6):
        box(black,(-2.303,-.146+.058*k,.598),(.013,.024,.09 if k!=3 else .025))
    for side in [-1,1]:
        for y,r in [(.557,.099),(.76,.091)]:
            tube(rim,(2.208,side*y,.48),(2.323,side*y,.48),r,n=20)
            tube(headlight,(2.323,side*y,.48),(2.334,side*y,.48),r*.79,n=20)
        for y in [.388,.563,.738]:
            tube(red,(-2.277,side*y,.614),(-2.303,side*y,.614),.073,n=16)
        tube(rim,(-2.146,.674*side,.21),(-2.345,.674*side,.21),.071,n=20)
        tube(black,(-2.345,.674*side,.21),(-2.35,.674*side,.21),.052,n=20)
        box(amber,(1.975,side*.93,.519),(.157,.024,.057))
        box(red,(-2.006,side*.941,.586),(.146,.025,.057))
        tube(black,(-2.04,.66*side,.923),(-2.08,.66*side,1.089),.034)
        box(shade,(-2.069,.92*side,1.086),(.26,.052,.131))
        tube(black,(.664,.806*side,.95),(.604,side*1.017,1.03),.026)
        box(teal,(.59,1.039*side,1.076),(.135,.209,.106))
        box(glass,(.517,1.039*side,1.076),(.015,.177,.083))
        box(rim,(-.556,.951*side,.782),(.186,.03,.032))
        box(black,(0,.951*side,.248),(1.886,.105,.084))
        box(white,(0,.95*side,.362),(1.893,.033,.049))
        for j in range(3):
            box(black,(.644+.074*j,.957*side,.656),(.041,.027,.156))
        for x in [-1.365,1.365]:
            # Обводка колёсных арок
            arc=[(x+.406*cos(j*pi/16),side*.969,.36+.406*sin(j*pi/16)) for j in range(17)]
            for p,q in zip(arc,arc[1:]): tube(shade,p,q,.027,n=6)
            tube(black,(x,.94*side,.36),(x,.971*side,.36),.358,n=32)
    box(teal,(-2.075,0,1.094),(.242,1.839,.052))
    for side in (-1,1):
        mesh.part("Body")
        box(white,(-2.075,side*.136,1.122),(.244,.192,.008))
        for k in range(5):
            x=1.28+k*.095
            box(black,(x,.454*side,.922-.09*(x-1.28)),(.042,.253,.012))
        for x in (-1.365,1.365):
            mesh.part('Body')
            wheel(x,side)

roadmat=paint('Asphalt','494859')
edge=paint('Shoulder','75707a')
yellow=paint('Yellow','ffbb2c',0,1,.34)
sand=[paint('Sand'+str(i),v) for i,v in enumerate(('e7a065','eead71','f4b876','df955c'))]
rock=[paint('Stone'+str(i),v) for i,v in enumerate(('a23e30','c15231','df6940','ff9d52','873537','ba4e38'))]
green=[paint('Cactus'+str(i),v) for i,v in enumerate(('1d7663','48904a','658f46'))]
wood=paint('Post','774039')
cloud=paint('Cloud','ffeed3',0,1,.79)


GAS_ANGLE=2.81


def roadway():
    mesh.part('Highway')
    n=480
    for i in range(n):
        a,b=tau*i/n,tau*(i+1)/n
        def band(m,l,r,z=0):
            mesh.face(m,*[add(road(angle,d),(0,0,z)) for angle,d in ((a,l),(a,r),(b,r),(b,l))])
        band(roadmat,-6.36,2.56)
        band(edge,-6.65,-6.36)
        band(edge,2.56,2.85)
        band(white,-6.15,-6.025,.009)
        band(white,2.21,2.335,.009)
        band(yellow,-2.05,-1.93,.01)
        if i%16<9: band(yellow,-1.79,-1.67,.01)
        for l,r in [(-31,-16),(-16,-6.65),(2.85,8),(8,17),(17,36),(36,77)]:
            def ground(t,d):
                p=road(t,d)
                if -7<d<3: return p
                h=height(t)*.62+1.35*sin(6*t+d*.32)+.66*sin(14*t+.7*d)
                return (p[0],p[1],h-1.13 if d>10 or d<-10 else -.55+height(t))
            mesh.face(sand[(i//10+int(l))%3],ground(a,l),ground(a,r),ground(b,r),ground(b,l))
        if abs(a-GAS_ANGLE)<.21: continue
        if i%9==0:
            p=road(a,3.09)
            tube(white,add(p,(0,0,-.33)),add(p,(0,0,.76)),.059,n=5)
            tube(black,add(p,(0,0,.55)),add(p,(0,0,.78)),.063,n=5)
            tube(amber,add(p,(0,0,.71)),add(p,(0,0,.794)),.066,n=5)
        if i%80<37:
            pa,pb=road(a,3.23),road(b,3.23)
            for z in (.454,.666): tube(rim,add(pa,(0,0,z)),add(pb,(0,0,z)),.058,n=5)
            if i%4==0: tube(metal,add(pa,(0,0,-.4)),add(pa,(0,0,.7)),.068,n=5)
    for k in range(24):
        a=k*tau/24
        x,y,z=road(a,4.03)
        s,c=sin(a),cos(a)
        def sign(u,v,w): return x+u*c-v*s,y+u*s+v*c,z+w
        if k%3==0:
            tube(metal,sign(0,0,-.7),sign(0,0,.978),.05)
            for v,m,r in [(0,black,.61),(-.012,yellow,.55),(.012,yellow,.55)]:
                mesh.face(m,*[sign(u,v,1.57+w) for u,w in ((0,r),(r,0),(0,-r),(-r,0))])
            for side in (-1,1):
                for face in (-1,1):
                    mesh.face(black,*[sign(u*face,.022*face,1.57+side*w) for u,w in
                                 [(-.26,0),(-.069,0),(.146,.254),(-.046,.254)]])


def cactus(p,h):
    m=rng.choice(green)
    a=rng.uniform(0,tau)
    def pt(u,z): return add(p,(u*h*cos(a),u*h*sin(a),z*h))
    tube(m,pt(0,-.65),pt(0,.95),h*.075,h*.061,7)
    tube(m,pt(0,.95),pt(0,1.01),h*.061,h*.024,7)
    for k in (-1,1):
        z=rng.uniform(.29,.6)
        tube(m,pt(0,z),pt(k*.207,z),.054*h,n=7)
        tube(m,pt(k*.207,z),pt(k*.245,z+.06),.055*h,n=7)
        tube(m,pt(k*.245,z+.05),pt(k*.245,z+.28),.055*h,h*.039,7)


def mesa(a,r,w,h):
    n=10
    size=[rng.uniform(.76,1.14) for i in range(n)]
    rings=[]
    for z,k in [(-5,1.58),(.24*h,1),(.32*h,.8),(.44*h,.74),(.51*h,.74),
                (.59*h,.68),(.82*h,.64),(.93*h,.6),(.98*h,.63),(h,.56)]:
        rings.append([((r+w*k*size[i]*cos(i*tau/n))*cos(a)-w*k*size[i]*sin(i*tau/n)*sin(a),
                       (r+w*k*size[i]*cos(i*tau/n))*sin(a)+w*k*size[i]*sin(i*tau/n)*cos(a),
                       z+.025*h*sin(i*tau/n*2+a)) for i in range(n)])
    skin(lambda j,i:rock[[2,3,1,0,2,1,2,0,3][j]],rings)


def station(a):
    x,y,z=road(a,10)
    z=height(a)+.09
    def p(u,v,h): return x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z+h
    def cub(m,u,v,h,w,d,b): box(m,p(u,v,h),(w,d,b),a)
    cub(edge,3,0,-.64,15,19,1.26)
    for j in range(-10,10):
        def access(k): return add(road(a+k*.018,2.76),(0,0,.025))
        mesh.face(edge,access(j),access(j+1),p(-4.22,(j+1)*.71,0),p(-4.22,j*.71,0))
    cub(white,4,0,1.42,4.4,12,3)
    for i in range(-2,3): cub(glass,1.76,i*2,.99,.11,1.81,1.77)
    for i in (-1,1):
        cub(red,-2,i*4,1.73,.21,.24,3.59)
        cub(red,-1.9,i*2,.65,.76,.72,1.4)
        cub(white,-1.9,i*2,1.36,.67,.72,.71)
        cub(black,-2.24,i*2,1.39,.03,.56,.35)
    cub(white,.54,0,3.59,8.52,13,.38)
    cub(red,.54,0,3.84,8.55,13.05,.2)
    cub(red,-2.95,0,4.39,.41,3.32,.92)
    for index,letter in enumerate([['111','100','101','101','111'],['010','101','111','101','101'],['111','100','111','001','111']]):
        for i,line in enumerate(letter):
            for j,ch in enumerate(line):
                if ch=='1': cub(headlight,-3.2,.94-index*.94-(j-1)*.20,4.735-i*.17,.11,.205,.174)


def desert():
    roadway()
    mesh.part('Mesas')
    for n,d,w,h in [(45,91,11,19),(33,63,8,11),(19,52,4,7)]:
        for i in range(n):
            a=tau*i/n+rng.uniform(-.062,.062)
            scale=.46 if sin(a)<-.32 else 1
            mesa(a,d+rng.uniform(-3,4),w*rng.uniform(.52,1.27),h*scale*rng.uniform(.35,1.25))
    mesh.part('Roadside')
    station(GAS_ANGLE)
    for i in range(105):
        a=rng.uniform(0,tau)
        if abs(a-GAS_ANGLE)<.28: continue
        d=rng.uniform(5.4,16)
        x,y,z=road(a,d)
        cactus((x,y,height(a)-.53),rng.uniform(1.07,3.36))
    for i in range(310):
        a=rng.random()*tau
        w=rng.uniform(.13,1.08)
        if abs(a-GAS_ANGLE)<.275: continue
        x,y,z=road(a,rng.uniform(4,11))
        tube(rng.choice(rock),(x,y,height(a)-1.55),(x+.18*w,y,height(a)+.84*w-.28),1.35*w,.59*w,6)
    mesh.part('Pylons')
    for i in range(18):
        a=tau*i/18
        if abs(a-GAS_ANGLE)<.33: continue
        p=road(a,6.46)
        tube(wood,add(p,(0,0,-1.3)),add(p,(0,0,6)),.126,.091)
        box(wood,add(p,(0,0,5.54)),(2.35,.14,.16),a)
        for d in (-.88,.88):
            def cable(t):
                b=a+t*tau/18
                x,y,z=road(b,6.46)
                return (x+d*cos(b),y+d*sin(b),z+5.86-3.42*t*(1-t))
            tube(metal,add(cable(0),(0,0,-.34)),cable(0),.073,n=5)
            if abs(a+tau/18-GAS_ANGLE)>.33:
                for j in range(7): tube(black,cable(j/7),cable((j+1)/7),.022,n=4)
    mesh.part('Clouds')
    for i in range(23):
        a=i*tau/23
        z=rng.uniform(12,29)
        for j in range(5):
            b=a+j*.039
            x,y=105*cos(b),105*sin(b)
            w=rng.uniform(2,6)
            loft(cloud,[(x+u*w,w*k,w*.4*k,z+w*.18*k) for u,k in
                        [(-1,.1),(-.6,.88),(0,1.4),(.8,.9),(1,.14)]],y,7)


if __name__=='__main__':
    ROOT.mkdir(exist_ok=True)
    mesh=Mesh()
    coupe()
    mesh.v={(x,y,z-.68):idx for (x,y,z),idx in mesh.v.items()}
    mesh.save('coupe')
    mesh=Mesh()
    desert()
    mesh.save('canyon')
    with (ROOT/'canyon.mtl').open('w',encoding='ascii') as f:
        for name,(rgb,k,p,e) in materials.items():
            f.write(f'newmtl {name}\nKd %.5f %.5f %.5f\n'%rgb)
            f.write(f'Ks {k} {k} {k}\nNs {p}\nKe {e} {e} {e}\n\n')

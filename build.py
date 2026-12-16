import numpy as np,trimesh as t,math,random,sys
from pathlib import Path
from trimesh.transformations import rotation_matrix
from collections import defaultdict
from skimage.measure import marching_cubes
R=random.Random(348); parts=defaultdict(list)
colors={'Siding':'D6C7AC','Stone':'AC9A88','Roof':'766D67','Trim':'EDE0C6','Door':'8C6253','Snow':'F5F3E9','Evergreens':'768672','Metal':'927650','Recesses':'322D2A'}
def put(m,p,color):
 m.apply_translation(p);parts[color].append(m);return m
def box(p,d,c,rad=.035,rot=None):
 d=np.array(d);r=min(rad,min(d)*.34)
 pts=[np.array([a,b,e])*(d/2-r)+np.array(q)*r for a in [-1,1] for b in [-1,1] for e in [-1,1] for q in [(a,b*.55,e*.55),(a*.55,b,e*.55),(a*.55,b*.55,e)]]
 m=t.convex.convex_hull(pts) if r else t.creation.box(d)
 if rot:m.apply_transform(rotation_matrix(rot[0],rot[1]))
 return put(m,p,c)
def ball(p,d,c,sub=1):
 m=t.creation.icosphere(subdivisions=sub);m.apply_scale(d);return put(m,p,c)
def beam(a,b,w,c):
 a=np.array(a);b=np.array(b);v=b-a;m=t.creation.cylinder(radius=w,height=np.linalg.norm(v),sections=10);m.apply_transform(t.geometry.align_vectors([0,0,1],v));put(m,(a+b)/2,c)
def arch(x,y,z,w,h,c):
 pts=[(x-w/2,y,z),(x+w/2,y,z)]+[(x+w/2*math.cos(a),y,z+h-w/2+w/2*math.sin(a)) for a in np.linspace(0,math.pi,19)]
 m=t.convex.convex_hull(pts+[(a,b+.09,e) for a,b,e in pts]);put(m,[0,0,0],c)
def gable(x,y,z,width,depth,rise,axis):
 pts=[(a,b,h) if axis=='y' else (b,a,h) for b in [-depth/2,depth/2] for a,h in [(-width/2,0),(width/2,0),(0,rise)]]
 put(t.convex.convex_hull(pts),(x,y,z),'Siding')

# ---- smooth snow: ellipsoid metaballs -> smooth-union SDF -> marching cubes ----
SNOW=[]
def sblob(c,r,Rm=None):SNOW.append((np.array(c,float),np.array(r,float),np.eye(3) if Rm is None else np.array(Rm,float)))
def frame(x,y,z,half,rise,axis,s):
 slope=rise/half
 def P(u,v,h=.18):return np.array((x+v,y+s*u,z+rise-u*slope+h) if axis=='x' else (x+s*u,y+v,z+rise-u*slope+h))
 n=np.array((0,s*slope,1.) if axis=='x' else (s*slope,0,1.));n/=np.linalg.norm(n)
 al=np.array((1.,0,0)) if axis=='x' else np.array((0,1.,0));tg=np.cross(n,al)
 return P,n,np.column_stack((tg,al,n))
def pad(fr,pts,th=.15,lift=.3,step=.075,edge=.3):
 # pillowy drift: dense small blobs filling the union of disks; thickness rises smoothly from the rim
 P,n,Rm=fr;pts=np.array(pts,float)
 from scipy.ndimage import distance_transform_edt,gaussian_filter as gf
 lo=(pts[:,:2]-pts[:,2:3]).min(0)-step;hi=(pts[:,:2]+pts[:,2:3]).max(0)+step
 us=np.arange(lo[0],hi[0]+1e-6,step);vs=np.arange(lo[1],hi[1]+1e-6,step);U,V=np.meshgrid(us,vs,indexing='ij')
 inside=np.zeros(U.shape,bool)
 for u,v,r in pts:inside|=np.hypot(U-u,V-v)<r
 inside=gf(inside.astype(float),1.2)>.5;dep=distance_transform_edt(inside)*step
 for i,j in zip(*np.nonzero(inside)):
  u,v=us[i],vs[j]
  if u<0:continue
  tk=th*min(1,dep[i,j]/edge)**.5+.015
  sblob(P(u,v)+n*(tk*lift-.03),(step*1.15,step*1.15,tk),Rm)
def chain(a,b,n,r,squash=.75,jitter=.25):
 a=np.array(a,float);b=np.array(b,float)
 for i in range(n):
  f=i/max(1,n-1);rr=r*R.uniform(1-jitter,1+jitter);sblob(a+(b-a)*f,(rr,rr,rr*squash))
def snow_mesh(prims,step=.034,k=.045):
 lo=np.min([c-max(r)-.45 for c,r,_ in prims],0);hi=np.max([c+max(r)+.45 for c,r,_ in prims],0)
 sh=np.ceil((hi-lo)/step).astype(int)+1;S=np.zeros(sh,np.float32)
 axes=[lo[i]+np.arange(sh[i])*step for i in range(3)]
 for c,r,Rm in prims:
  m=max(r)+.4;ix=[slice(max(0,int((c[i]-m-lo[i])/step)),min(sh[i],int((c[i]+m-lo[i])/step)+2)) for i in range(3)]
  X,Y,Z=np.meshgrid(axes[0][ix[0]],axes[1][ix[1]],axes[2][ix[2]],indexing='ij')
  q=(np.stack([X-c[0],Y-c[1],Z-c[2]],-1))@Rm
  k0=np.linalg.norm(q/r,axis=-1);k1=np.linalg.norm(q/r**2,axis=-1)+1e-9
  d=k0*(k0-1)/k1;S[tuple(ix)]+=np.exp(np.clip(-d/k,-60,30))
 F=-k*np.log(S+1e-20);F=np.pad(F,1,constant_values=10)
 v,f,_,_=marching_cubes(F,0.,spacing=(step,)*3)
 m=t.Trimesh(v+lo-step,f,process=True);t.smoothing.filter_taubin(m,iterations=8);m.fix_normals();return m
def roof(x,y,z,half,length,rise,axis,tile=.31):
 slope=rise/half;ang=math.atan(slope);rows=math.ceil(math.hypot(rise,half)/tile);cols=math.ceil(length/tile);cw=length/cols;rw=math.hypot(rise,half)/rows
 for s in [-1,1]:
  def coord(u,v,h):return (x+s*u,y+v,z+rise-u*slope+h) if axis=='y' else (x+v,y+s*u,z+rise-u*slope+h)
  rot=(-s*ang,[0,1,0]) if axis=='x' else (s*ang,[0,1,0])
  if axis=='x':rot=(-s*ang,[1,0,0])
  def dim(a,b,h):return (a,b,h) if axis=='y' else (b,a,h)
  box(coord(half/2,0,0),dim(rows*rw,length,.15),'Roof',.045,rot)
  for j in range(rows):
   for k in range(cols):
    u=(j+.5)*half/rows;v=(k+.5)*cw-length/2;hh=.115+R.uniform(-.012,.012)
    box(coord(u,v,hh),dim(rw*1.03,cw*.985,.138),'Roof',.062,rot)
    for g in [-.21,.05,.25]:
     a,b=coord(u-.30*half/rows,v+g*cw,hh+.104),coord(u+.29*half/rows,v+g*cw+.008,hh+.104);beam(a,b,.007,'Roof')
  for end in [-1,1]:
   beam(coord(0,end*length/2,-.035),coord(half,end*length/2,-.035),.087,'Trim')
def window(x,y,z,w,h,side=False):
 def b(a,d,e,W,D,H,c):
  box((x-d if side else x+a,y+a if side else y+(-d if y>1.5 else d),z+e),(D,W,H) if side else (W,D,H),c)
 b(0,0,0,w,.08,h,'Recesses')
 for sign in [-1,1]:
  b(sign*(w/2-.045),-.094,0,.081,.19,h,'Trim')
  b(0,-.094,sign*(h/2-.037),w,.19,.071,'Trim')
 for s in [-1,1]:b(s*w/2,-.155,0,.095,.15,h+.1,'Trim');b(0,-.155,s*h/2,w+.17,.17,.10,'Trim')
 b(0,-.188,-h/2-.04,w+.23,.23,.10,'Stone')
def rocks_x(x,y,z,w,h,side=False):
 for row in range(math.ceil(h/.32)):
  for col in range(math.ceil(w/.42)):
   a=(col+.5+(.18 if row%2 else 0))*w/math.ceil(w/.42)-w/2
   if side and abs(y+a-.09)<.79 and .82<z+row*.32+.16<1.95:continue
   p=(x,y+a,z+row*.32+.16) if side else (x+a,y,z+row*.32+.16)
   dim=(.13,.21,.15) if side else (.21,.13,.15)
   ball(p,[k*R.uniform(.85,1.1) for k in dim],'Stone')
# smooth snow mound: rounded bulging edge, soft lumps, drifts banked against the walls
m=t.creation.uv_sphere(count=[110,220]);v=m.vertices.copy();zs=v[:,2].copy()
X=np.sign(v[:,0])*np.abs(v[:,0])**.62*2.80;Y=np.sign(v[:,1])*np.abs(v[:,1])**.66*2.38-.06
top=np.clip(zs,0,1)**.55
L=np.zeros(len(v));lr=random.Random(77)
for i in range(40):
 cx,cy=lr.uniform(-2.6,2.6),lr.uniform(-2.3,2.2);sg=lr.uniform(.28,.55)
 L+=lr.uniform(.05,.11)*np.exp(-((X-cx)**2+(Y-cy)**2)/(2*sg*sg))
dx=np.maximum(np.abs(X)-2.06,0);dy=np.maximum(np.maximum(-1.36-Y,Y-1.56),0);dist=np.hypot(dx,dy)
bank=.15*np.exp(-(dist/.42)**2)*(1+.35*np.sin(X*2.3+Y*1.7))
Z=np.where(zs>0,.36+top*(.24+L+bank),.36+zs*.36)
m.vertices=np.column_stack((X,Y,Z));put(m,[0,0,0],'Snow')
box((0,.1,1.48),(4.12,2.85,2.15),'Siding')
for j in range(10):
 for y in [-1.34,1.54]:box((0,y,.62+j*.205),(4.09,.055,.195),'Siding',.022)
gable(0,.1,2.46,3.0,4.12,1.98,'x');roof(0,.1,2.43,1.68,4.46,2.12,'x')
# upper front gable projecting from main roof
gable(-.70,-.74,2.72,2.18,1.65,1.65,'y');roof(-.70,-.74,2.70,1.17,1.93,1.76,'y')
arch(-.70,-1.59,2.76,.77,.93,'Trim');arch(-.70,-1.635,2.80,.53,.68,'Recesses')
box((-.70,-1.68,2.67),(2.20,.48,.18),'Trim')
for x in np.linspace(-1.67,.27,13):beam((x,-1.86,2.71),(x,-1.86,2.98),.034,'Trim')
box((-.70,-1.86,3),(2.13,.10,.09),'Trim')
for i in range(23):
 x=-1.71+i*.091;z=2.98-.14*abs(math.sin(i*math.pi/11));ball((x,-1.935,z),(.082,.058,.078),'Evergreens')
# square dormer upper right, pyramidal shingled cap
box((1.06,-.54,3.39),(1.03,1.24,.91),'Stone');window(1.06,-1.18,3.43,.52,.48)
# Rounded beehive cap clad in rows of tapered shingles (as on the real piece).
cx,cy,z0,RR,H=1.06,-.50,3.80,.70,.80
rows=5
for row in range(rows):
 a0=row/rows*math.pi/2*.92;a1=(row+1)/rows*math.pi/2*.92
 r0,r1=RR*math.cos(a0),RR*math.cos(a1);h0,h1=z0+H*math.sin(a0),z0+H*math.sin(a1)
 n=max(6,round(2*math.pi*r0/.24));off=(row%2)*.5
 for k in range(n):
  th0=(k+off)/n*2*math.pi+.012;th1=(k+1+off)/n*2*math.pi-.012;pts=[]
  for rr,hh in [(r0+.035,h0-.03),(r1,h1)]:
   for th,bulge in [(th0,0),((th0+th1)/2,.018),(th1,0)]:
    pts.append([(rr+bulge)*math.cos(th),(rr+bulge)*math.sin(th),hh])
  pts+=[[x*.86,y*.86,z-.04] for x,y,z in pts]
  put(t.convex.convex_hull(pts),(cx,cy,0),'Roof')
m=t.creation.icosphere(subdivisions=3);m.apply_scale((r1*1.02,r1*1.02,.12));put(m,(cx,cy,h1),'Roof')
def domeblob(a,th,r,thick=.11):
 th=math.radians(th);nrm=np.array((math.cos(a)*math.cos(th)/RR,math.cos(a)*math.sin(th)/RR,math.sin(a)/H));nrm/=np.linalg.norm(nrm)
 q=np.array((cx+RR*math.cos(a)*math.cos(th),cy+RR*math.cos(a)*math.sin(th),z0+H*math.sin(a)))+nrm*.04
 tg=np.cross([0,0,1],nrm);tg=tg/np.linalg.norm(tg) if np.linalg.norm(tg)>1e-6 else np.array((1.,0,0))
 sblob(q,(r,r,thick),np.column_stack((tg,np.cross(nrm,tg),nrm)))
sblob((cx,cy,z0+H+.03),(.2,.2,.1))
for a in np.linspace(.1,.75,5):
 for th in np.linspace(-125,-55,6):domeblob(a,th,.13,.06)
for a in [-.44,.44]:
 for j in range(3):ball((1.06+a,-1.17,3.12+j*.23),(.12,.09,.115),'Stone')
# front projecting entry gable
box((-.30,-1.47,1.16),(1.40,.65,1.48),'Siding');gable(-.30,-1.47,1.82,1.47,.65,.77,'y');roof(-.30,-1.49,1.82,.85,.96,.93,'y',.25)
arch(-.30,-1.825,.54,.84,1.48,'Trim');arch(-.30,-1.87,.56,.66,1.33,'Door')
ball((-.30,-1.893,1.58),(.224,.047,.236),'Recesses',3)
box((-.30,-1.90,.93),(.48,.05,.45),'Door');ball((-.07,-1.954,1.16),(.048,.045,.05),'Metal')
window(2.10,.09,1.38,1.25,.89,True)
rocks_x(2.04,.1,.49,2.64,1.89,True)
for j in range(5):rocks_x(2.055,.10,2.41+j*.31,2.52-j*.45,.25,True)
# gable wreath rings
def wreath(x,y,z,r,side):
 for i in range(22):
  a=i*2*math.pi/22;u=r*math.cos(a);v=r*math.sin(a);ball((x if side else x+u,y+u if side else y,z+v),(.102,.102,.102),'Evergreens')
 for a in [-1,1]:ball((x+.09 if side else x+a*.08,y+a*.08 if side else y+.07,z-r),(.10,.11,.07),'Door')
wreath(2.16,.11,2.77,.31,True)
# tall battered chimney with individual blocks
box((-2.12,.12,2.40),(.49,.69,3.84),'Stone',.10)
cr=random.Random(5)
for j in range(13):
 z=.64+j*.31;sp=.12+(.09 if j%2 else -.09)+cr.uniform(-.05,.05)
 for y0,y1 in [(-.23,sp),(sp,.47)]:
  w=(y1-y0)/2-.012;ball((-2.30,(y0+y1)/2,z+cr.uniform(-.02,.02)),(.13*cr.uniform(.85,1.1),w,.15*cr.uniform(.9,1.08)),'Stone',2)
 xs=-2.12+cr.uniform(-.06,.06)
 for y in [-.22,.46]:
  for a0,a1 in [(-2.37,xs),(xs,-1.87)]:ball(((a0+a1)/2,y,z+cr.uniform(-.02,.02)),((a1-a0)/2-.01,.12,.15*cr.uniform(.9,1.08)),'Stone',2)
box((-2.12,.12,4.53),(.65,.81,.22),'Trim');box((-2.12,.12,4.65),(.41,.56,.045),'Recesses')
# layered evergreen and snow, lantern and mailbox
tx,ty=-1.96,-1.48
for i in range(8):
 radius=.60*(1-i/8.6);z=.48+i*.235
 m=t.creation.cone(radius=radius,height=.40,sections=22);put(m,(tx,ty,z),'Evergreens')
 for a in range(6):
  ang=a*2*math.pi/6+i*.9;sblob((tx+radius*.7*math.cos(ang),ty+radius*.7*math.sin(ang),z+.08),(radius*.22,radius*.22,.05))
sblob((tx,ty,.48+8*.235+.06),(.09,.09,.12))
beam((-1.33,-1.66,.53),(-1.33,-1.66,1.32),.075,'Trim');box((-1.33,-1.69,1.38),(.42,.51,.39),'Metal',.15);box((-1.33,-1.954,1.38),(.25,.02,.064),'Recesses')
for x,y,z in []:
 box((x,y,z),(.165,.15,.23),'Metal');ball((x,y,z+.15),(.13,.11,.06),'Trim')
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes

def wood_rail(x,y,z,w,h,vertical=False):
 box((x,y,z),(w,.12,h),'Trim',.022)
 for i in range(4):
  pts=[]
  for j in range(16):
   l=j/15-.5
   t=(i-1.5)*.19+.065*math.sin(j*.64+i*1.7)+.03*math.sin(j*1.73)
   pts.append((x+w*(t if vertical else l),y-.061,z+h*(l if vertical else t)))
  for a,b in zip(pts,pts[1:]):beam(a,b,.009,'Trim')

def raised_word(word,x,y,z,width,height):
 font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',100)
 bb=font.getbbox(word);im=Image.new('L',(bb[2]-bb[0]+8,bb[3]-bb[1]+8))
 ImageDraw.Draw(im).text((4-bb[0],4-bb[1]),word,font=font,fill=255)
 im.thumbnail((144,50));mask=np.array(im)/255.;vol=np.zeros((7,*mask.shape))
 vol[1:6]=mask
 verts,faces,_,_=marching_cubes(gaussian_filter(vol,.64),.49)
 depth,yy,xx=verts.T
 pts=np.column_stack(((xx/(mask.shape[1]-1)-.5)*width,-depth*.006,(.5-yy/(mask.shape[0]-1))*height))
 m=t.Trimesh(pts,faces,process=True);m.fix_normals();put(m,(x,y,z),'Trim')

# Front plaque and the chamfered bay with a separate side light.
box((1.02,-1.62,1.25),(1.08,.52,1.51),'Stone',.05)
box((1.02,-1.91,1.20),(.96,.07,.71),'Door',.025)
for s in [-1,1]:
 wood_rail(1.02,-1.98,1.20+s*.42,1.14,.13)
 wood_rail(1.02+s*.52,-1.98,1.20,.106,.74,True)
raised_word('Santa',1.02,-1.954,1.36,.79,.225)
raised_word('Claus',1.02,-1.954,1.09,.79,.225)
# Assemble local pieces, then turn the face toward the front-right corner.
before={c:len(ms) for c,ms in parts.items()}
box((0,.14,1.27),(.92,.39,1.63),'Stone',.055)
window(0,-.095,1.36,.64,.74)
for c,ms in parts.items():
 for m in ms[before.get(c,0):]:
  m.apply_transform(rotation_matrix(.92,[0,0,1]));m.apply_translation((1.88,-1.57,0))
box((1.20,-1.48,2.11),(1.88,.88,.19),'Trim',.075)
# Nested arch mouldings and carved panels in the entrance.
def molding(x,y,z,rx,rz):
 pts=[(x+rx*math.cos(a),y,z+rz*math.sin(a)) for a in np.linspace(0,math.pi,25)]
 for a,b in zip(pts,pts[1:]):beam(a,b,.026,'Trim')
 for s in [-1,1]:beam((x+s*rx,y,z-.17),(x+s*rx,y,z),.025,'Trim')
molding(-.30,-1.935,1.56,.25,.29);molding(-.30,-1.937,1.56,.292,.34)
molding(-.70,-1.665,3.13,.32,.39)
for dx in [-.15,0,.15]:wood_rail(-.30+dx,-1.946,.947,.025,.34,True)
for z in [.74,1.15]:wood_rail(-.30,-1.942,z,.54,.065)
# Rear window and door appear on opposite sides when seen from behind.
window(.73,1.68,1.46,1.1,.83)
box((-1.19,1.62,1.28),(.86,.17,1.69),'Trim')
box((-1.19,1.72,1.26),(.65,.10,1.45),'Door')
box((-1.19,1.78,1.51),(.41,.055,.48),'Recesses')
for j in range(4):box((-1.40+j*.138,1.782,.95),(.105,.035,.36),'Door')
ball((-.96,1.81,1.16),(.04,.043,.042),'Metal')
for x,y,z,w,d,h in [(-.57,1.83,.74,.38,.32,.37),(-.95,1.95,.69,.29,.27,.27),(-.31,1.76,.66,.23,.25,.20)]:
 box((x,y,z),(w,d,h),'Door')
 box((x,y,z),(.053,d+.016,h+.016),'Trim');box((x,y,z),(w+.016,.054,h+.02),'Trim')
 for s in [-1,1]:
  a=(x+s*.064,y,z+h/2+.043);ball(a,(.068,.027,.04),'Trim',2)
# Relief on the left elevation: lattice with winding stems and leaf clusters.
for y0 in [-.96,-.69,-.42,.50,.75,1.0]:
 ymax=2.52+1.28*(1-abs(y0-.10)/1.52)
 beam((-2.077,y0,.65),(-2.077,y0+.07,ymax),.026,'Trim')
for j in range(7):
 z=.94+j*.39
 for lo,hi in [(-1.12,-.28),(.42,1.23)]:beam((-2.083,lo,z),(-2.083,hi,z+.026),.022,'Trim')
for s in [-1,1]:
 prev=None
 for j in range(32):
  z=.66+j*.083;y=.12+s*(.47+.25*math.sin(j*.19)+.135*math.sin(j*.47))
  p=(-2.12,y,z)
  if prev:beam(prev,p,.024,'Evergreens')
  if j%2==0:
   for k in [-1,1]:
    m=ball((-2.145,y+k*.063,z+.040),(.032,.092,.04),'Evergreens',2)
  prev=p
# Flared stacked stone supports at the chimney foot and rear foundation.
for j in range(4):
 for k in range(5-j):
  y=.12+(k-(4-j)/2)*.275
  ball((-2.24,y,.63+j*.215),(.225,.175,.16),'Stone',2)
for j in range(2):
 for k in range(12):
  x=-1.96+k*.35
  if abs(x+1.19)<.45:continue
  ball((x,1.54,.65+j*.21),(.195,.112,.135),'Stone',2)
for j in range(4):
 for x in [-1.91,1.91]:ball((x,1.55,1.04+j*.26),(.16,.11,.15),'Stone',2)
# Rear wall lantern with bracket, tapered cap and molded lens.
for x,y,z,direction in [(-1.79,1.74,1.68,1),(-.30,-1.985,2.16,-1)]:
 box((x,y,z),(.125,.15,.22),'Trim',.025)
 for dx in [-.083,.083]:beam((x+dx,y+direction*.086,z-.12),(x+dx*1.15,y+direction*.086,z+.12),.017,'Metal')
 box((x,y,z-.14),(.20,.20,.05),'Metal');m=t.creation.cone(radius=.18,height=.17,sections=4);m.apply_transform(rotation_matrix(math.pi/4,[0,0,1]));put(m,(x,y,z+.12),'Metal')
# Shaped mailbox lid, door rim, handle and post footing.
for a in np.linspace(0,math.pi,16):
 x=-1.33+.19*math.cos(a);z=1.42+.18*math.sin(a)
 beam((x,-1.94,z),(x,-1.44,z),.032,'Metal')
box((-1.33,-1.975,1.42),(.24,.033,.044),'Trim')
# Layered wreath leaves and two pointed ribbon tails.
for x,y,z,r,side in [(2.17,.11,2.77,.31,True),(-.33,1.76,1.66,.21,False)]:
 for i in range(28):
  a=2*math.pi*i/28;u=r*math.cos(a);v=r*math.sin(a)
  m=t.creation.icosphere(subdivisions=2);m.apply_scale((.087,.034,.045));m.apply_transform(rotation_matrix(-a-.75,[0,1,0]))
  if side:m.apply_transform(rotation_matrix(math.pi/2,[0,0,1]))
  put(m,(x+.089 if side else x+u,y+u if side else y+.093,z+v),'Evergreens')
 for s in [-1,1]:
  p=(x+.11,y+s*.061,z-r) if side else (x+s*.061,y+.10,z-r)
  end=(p[0],p[1]+s*.08,p[2]-.15) if side else (p[0]+s*.08,p[1],p[2]-.15)
  beam(p,end,.042,'Door')

# ---- roof snow (matches reference photos) ----
MB=frame(0,.1,2.43,1.68,2.12,'x',1);MF=frame(0,.1,2.43,1.68,2.12,'x',-1)
# back slope: boot-shaped drift at the +x end and a rounded drift at the -x end
pad(MB,[(.12,1.95,.32),(.15,1.45,.34),(.18,.95,.32),(.2,.5,.26),(.5,1.95,.34),(.8,1.85,.36),(1.0,1.55,.34),(1.02,1.12,.3),(.62,1.4,.3)],.13)
pad(MB,[(.12,-.8,.26),(.18,-1.3,.32),(.22,-1.85,.32),(.5,-1.45,.36),(.6,-1.95,.32),(.82,-1.65,.3),(.45,-1.0,.24)],.13)
# soft ridge crest (irregular)
cr2=random.Random(11)
for x in np.linspace(-1.9,2.18,26):sblob((x+cr2.uniform(-.05,.05),.1+cr2.uniform(-.04,.04),4.55+.16),(.13,.14*cr2.uniform(.7,1.25),.1*cr2.uniform(.7,1.2)))
# front slope: valley fill beside the dormer, right-end drift resting on the eave, drift by the chimney
pad(MF,[(.3,.42,.22),(.58,.46,.22)],.14)
pad(MF,[(1.38,1.92,.24),(1.55,1.85,.24),(1.55,2.1,.2)],.15)
pad(MF,[(.95,-1.98,.2),(.65,-2.0,.17)],.12)
# upper front gable: thin lumpy crest on ridge and rakes, drooping lumps at both eaves, soft pads on both slopes
for y in np.linspace(-1.6,.1,12):sblob((-.70+cr2.uniform(-.03,.03),y,4.46+.14),(.1*cr2.uniform(.8,1.25),.12,.07*cr2.uniform(.8,1.3)))
for sgn in [-1,1]:
 P,n,Rm=frame(-.70,-.74,2.70,1.17,1.76,'y',sgn)
 for u in [.1,.25,.4,.85,1.0]:sblob(P(u,-.84+cr2.uniform(-.03,.03))+n*.02,(.11*cr2.uniform(.8,1.2),.12,.07),Rm)
 sblob(P(1.1,-.82,-.02),(.19,.17,.15),Rm)
 pad((P,n,Rm),[(.45,.05,.24),(.65,.25,.26),(.35,.4,.22)] if sgn<0 else [(.4,-.15,.28),(.65,.1,.3),(.35,.35,.26)],.13)
# entry gable: long drift down the right slope onto the bay roof, round lump on the left eave
P,n,Rm=frame(-.30,-1.49,1.82,.85,.93,'y',1)
pad((P,n,Rm),[(.1,-.35,.16),(.35,-.36,.17),(.6,-.37,.17),(.85,-.38,.18)],.17,edge=.12)
P2,n2,Rm2=frame(-.30,-1.49,1.82,.85,.93,'y',-1)
pad((P2,n2,Rm2),[(.78,-.38,.22)],.2,edge=.15);pad((P2,n2,Rm2),[(.15,-.35,.13)],.12,edge=.1)
for x in np.linspace(.55,2.0,12):sblob((x,-1.46+.08*math.sin(x*3),2.22),(.2,.28,.1))
# balcony top rail
for x in np.linspace(-1.68,.28,16):sblob((x,-1.86,3.065),(.09,.075,.05*cr2.uniform(.8,1.3)))
sm=snow_mesh(SNOW);print('snow verts',len(sm.vertices));parts['Snow'].append(sm)
scene=t.Scene()
for c,ms in parts.items():
 mesh=t.util.concatenate(ms);mesh.apply_transform(rotation_matrix(-math.pi/2,[1,0,0]))
 if c=='Snow':mesh.merge_vertices();_=mesh.vertex_normals
 mesh.visual=t.visual.TextureVisuals(material=t.visual.material.PBRMaterial(name=c,baseColorFactor=list(bytes.fromhex(colors[c]))+[255],roughnessFactor=.93,metallicFactor=0));scene.add_geometry(mesh,node_name=c,geom_name=c)
scene.export(str(Path(sys.argv[1])/'Winter Cottage.glb'))

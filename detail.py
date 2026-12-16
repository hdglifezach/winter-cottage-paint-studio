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
ball((1.23,-1.51,2.21),(.92,.44,.115),'Snow',3)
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

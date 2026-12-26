import numpy as np,json,math,random
from shapely.geometry import Polygon,Point,LineString
import mapbox_earcut as me
G=.3026
def P(x,y): return ((x-1040)*G,(y-690)*G)     # 地図の画素 → m
AX=(.7704,.6376)                                # 線路の向き
def US(x,z): return x*AX[0]+z*AX[1],-x*AX[1]+z*AX[0]
def XZ(u,s): return (u*AX[0]-s*AX[1],u*AX[1]+s*AX[0])
def sm(a,b,x): t=min(1,max(0,(x-a)/(b-a)));return t*t*(3-2*t)
def gy(x,z):
    u,s=US(x,z)
    return 0. if s>-12 else -3.*sm(-175,-95,u)
TS=[1.6,1.6,3.4,3,3.6,3.2,4,6,4,2.4,1.6,2,2,3.6,2,3]
SG=json.load(open('src/signs.json'));SW,SH=2048,3072
R=[];Qs=[]     # ライトマップ面 / 四角形
class Rect:
    def __init__(s,o,eu,ev,w,h,d=.42):
        s.o=np.array(o,float);s.eu=np.array(eu,float);s.ev=np.array(ev,float);s.w=max(w,.05);s.h=max(h,.05);s.n=np.cross(s.eu,s.ev);s.d=d;s.i=len(R);R.append(s)
    def at(s,p): q=np.array(p)-s.o;return min(max(q@s.eu,0),s.w),min(max(q@s.ev,0),s.h)
cur=None
def quad(p,layer,col,uv=None,ao=1.,rect=None):
    r=rect or cur
    if uv is None:
        p0=np.array(p[0]);e=np.array(p[1])-p0;L=np.linalg.norm(e) or 1;e/=L;f=np.array(p[3])-p0;f=f-e*(f@e);M=np.linalg.norm(f);f=f/(M or 1);t=TS[layer] if layer<16 else 1;uv=[((np.array(q)-p0)@e/t,(np.array(q)-p0)@f/t) for q in p]
    Qs.append((np.array(p,float),layer,col,np.array(uv,float),ao,r.i,[r.at(q) for q in p]))
def box(c,u,w,d,y0,y1,layer,col,ao=.9,top=True,bot=False,topcol=None,toplayer=None,rect=None):  # c:中心xz u:向き
    ux,uz=u;vx,vz=-uz,ux;K=[(c[0]+ux*a*w/2+vx*b*d/2,c[1]+uz*a*w/2+vz*b*d/2) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
    for i in range(4):
        a,b=K[i],K[(i+1)%4];quad([(b[0],y0,b[1]),(a[0],y0,a[1]),(a[0],y1,a[1]),(b[0],y1,b[1])],layer,col,None,ao*.85,rect)
    if top: quad([(K[0][0],y1,K[0][1]),(K[3][0],y1,K[3][1]),(K[2][0],y1,K[2][1]),(K[1][0],y1,K[1][1])],layer if toplayer is None else toplayer,topcol or col,None,ao,rect)
    if bot: quad([(k[0],y0,k[1]) for k in K],layer,col,None,ao*.4,rect)
def sign(p,k,i,ao=1.,lay=101):
    x,y,w,h=SG[k][i];u0,u1,v0,v1=x/SW,(x+w)/SW,y/SH,(y+h)/SH;quad(p,lay,(255,255,255),[(u0,v1),(u1,v1),(u1,v0),(u0,v0)],ao)
bl=[Polygon(p) for p in json.load(open('src/bld.json'))];bl=[p if p.is_valid else p.buffer(0) for p in bl];rid=json.load(open('src/bld.json'))
from shapely.strtree import STRtree
SKIP={126,145,106,128,83,86,87,137,100}
tree=STRtree(bl)
def clear(a,b,n,me_):  # 前がどれくらい空いているか
    m=((a[0]+b[0])/2,(a[1]+b[1])/2);l=LineString([(m[0]+n[0]*.3,m[1]+n[1]*.3),(m[0]+n[0]*9,m[1]+n[1]*9)]);d=9
    for j in tree.query(l):
        if j!=me_ and j not in SKIP and bl[j].intersects(l): d=min(d,Point(m).distance(bl[j].intersection(l)))
    return d
roadm=np.load('src/roadm.npy')
def onroad(x,z,r=9):
    i=int(x/G+1040-330);j=int(z/G+690-100);k=int(r/G);w=roadm[max(0,j-k):j+k,max(0,i-k):i+k];return w.size and w.any()
def ground_rect(x,z,w=3,h=3): return GR
W0,Z0=P(330,100);W1,Z1=P(1480,1312)
GR=Rect((W0,0,Z1),(1,0,0),(0,0,-1),W1-W0,Z1-Z0,.4)   # 地面（真上から）
def shade(c,k): return tuple(int(min(255,max(0,v*k))) for v in c)
PAL={0:[(214,182,140),(205,170,130),(190,150,112),(222,205,178)],1:[(228,226,220),(214,216,214),(236,230,214),(196,204,208)],2:[(178,108,78),(150,98,74),(122,86,70),(190,140,104),(104,84,76)],3:[(232,224,206),(214,206,190),(236,232,226),(198,186,166),(224,206,170),(182,190,186)],4:[(176,174,168),(160,158,152)],5:[(196,200,202),(120,132,142),(210,204,190),(92,104,112)]}
def glass(p,w,h,rng,kind=0): # 0住宅 1事務所 2吹き抜け
    quad(p,100,(min(255,int(w*25)),min(255,int(h*25)),rng.randrange(256)),[(0,0),(1,0),(1,1),(0,1)],[.35,.6,.85][kind])
def facade(a,b,y0,y1,st,front,rng,lay,col,shop=False,roof=True):
    global cur
    a=np.array(a);b=np.array(b);L=np.linalg.norm(b-a)
    if L<.25: return
    e=(b-a)/L;n=np.array([-e[1],e[0]])  # 外向き
    pt=lambda s,y,d=0:(a[0]+e[0]*s+n[0]*d,y,a[1]+e[1]*s+n[1]*d)
    cur=Rect(pt(0,y0),(e[0],0,e[1]),(0,1,0),L,y1-y0)
    t=TS[lay]
    def w(s0,s1,q0,q1,l=lay,c=col):
        if s1-s0>.01 and q1-q0>.01: T=TS[l];quad([pt(s0,q0),pt(s1,q0),pt(s1,q1),pt(s0,q1)],l,c,[(s0/T,q0/T),(s1/T,q0/T),(s1/T,q1/T),(s0/T,q1/T)])
    def win(s0,s1,q0,q1,d,kind,c=(196,198,198)):
        o=-d;A,B,C,D=pt(s0,q0),pt(s1,q0),pt(s1,q1),pt(s0,q1);a_,b_,c_,d_=pt(s0,q0,o),pt(s1,q0,o),pt(s1,q1,o),pt(s0,q1,o)
        quad([A,B,b_,a_],15,c,None,.9);quad([d_,c_,C,D],15,shade(col,.8),None,.45);quad([A,a_,d_,D],15,shade(col,.85),None,.6);quad([b_,B,C,c_],15,shade(col,.85),None,.6);glass([a_,b_,c_,d_],s1-s0,q1-q0,rng,kind)
    fh=3.15;f1=3.7 if shop else 3.2;ys=[y0,y0+f1]
    while ys[-1]+fh+.5<y1: ys.append(ys[-1]+fh)
    nf=len(ys)-1
    if front<1.0 or L<1.6: w(0,L,y0,y1);return
    # 1階
    if shop and front>2.5:
        k=max(1,round(L/4.6));bw=L/k;w(0,L,y0+3.0,ys[1])
        for i in range(k):
            s0=i*bw;w(s0,s0+.18,y0,y0+3);w(s0+bw-.18,s0+bw,y0,y0+3);q=[pt(s0+.18,y0,-.35),pt(s0+bw-.18,y0,-.35),pt(s0+bw-.18,y0+3,-.35),pt(s0+.18,y0+3,-.35)];j=rng.randrange(16);sign(q,'s',j,1,102)
            quad([pt(s0+.18,y0+3,-.35),pt(s0+bw-.18,y0+3,-.35),pt(s0+bw-.18,y0+3),pt(s0+.18,y0+3)],15,(90,90,90),None,.5)
            for ss,sg in((s0+.18,1),(s0+bw-.18,-1)):
                g=[pt(ss,y0),pt(ss,y0,-.35),pt(ss,y0+3,-.35),pt(ss,y0+3)];quad(g if sg>0 else g[::-1],15,(120,120,118),None,.6)
            if rng.random()<.86:
                h=min(1.05,bw/4.2);j=rng.randrange(35);u0=s0+.12;u1=s0+bw-.12;yb=y0+3.02;d=.22
                sign([pt(u0,yb,d),pt(u1,yb,d),pt(u1,yb+h,d),pt(u0,yb+h,d)],'h',j);quad([pt(u0,yb+h,d),pt(u1,yb+h,d),pt(u1,yb+h),pt(u0,yb+h)],15,(110,110,110),None,.9);quad([pt(u0,yb),pt(u1,yb),pt(u1,yb,d),pt(u0,yb,d)],15,(90,90,90),None,.4)
                for ss,sg in((u0,-1),(u1,1)): g=[pt(ss,yb,0),pt(ss,yb,d),pt(ss,yb+h,d),pt(ss,yb+h,0)];quad(g if sg<0 else g[::-1],15,(120,120,120),None,.8)
            if rng.random()<.42:  # テント
                c=rng.choice([(176,40,34),(30,96,64),(34,62,120),(210,170,60),(120,60,40),(230,226,214)]);d=1.25;yb=y0+3.0
                quad([pt(s0+.15,yb-.55,d),pt(s0+bw-.15,yb-.55,d),pt(s0+bw-.15,yb,.2),pt(s0+.15,yb,.2)],15,c);quad([pt(s0+.15,yb-.82,d),pt(s0+bw-.15,yb-.82,d),pt(s0+bw-.15,yb-.55,d),pt(s0+.15,yb-.55,d)],15,shade(c,.85));quad([pt(s0+.15,yb,.2),pt(s0+bw-.15,yb,.2),pt(s0+bw-.15,yb-.55,d),pt(s0+.15,yb-.55,d)],15,shade(c,.5),None,.4)
            elif rng.random()<.5:
                s=s0+rng.uniform(.6,bw-.6);box((a[0]+e[0]*s+n[0]*.55,a[1]+e[1]*s+n[1]*.55),tuple(e),.55,.5,y0,y0+rng.uniform(.8,1.2),15,rng.choice([(200,60,40),(240,240,235),(60,100,70),(230,190,60)]),.9)
    else:
        if front>2.5 and L>4 and st!='house':
            c=L*rng.uniform(.3,.7);w(0,c-1.3,y0,ys[1]);w(c+1.3,L,y0,ys[1]);w(c-1.3,c+1.3,y0+2.6,ys[1]);win(c-1.3,c+1.3,y0,y0+2.6,.5,2)
        else: w(0,L,y0,ys[1])
    bays=max(1,round(L/(5.6 if st=='mansion' else 3.3 if st!='office' else 2.6)));bw=L/bays
    if st=='mansion' and front>3:
        for f in range(1,nf):
            q0,q1=ys[f],ys[f+1];w(0,L,q0+2.15,q1)
            for i in range(bays):
                s0=i*bw;m=.75;w(s0,s0+m,q0,q0+2.15);w(s0+bw-m,s0+bw,q0,q0+2.15);win(s0+m,s0+bw-m,q0+.05,q0+2.15,.08,0)
                if rng.random()<.7: s=s0+.42;box((a[0]+e[0]*s+n[0]*.4,a[1]+e[1]*s+n[1]*.4),tuple(e),.75,.3,q0+.05,q0+.62,15,(212,212,206),.6)
                if rng.random()<.34:
                    for j in range(rng.randrange(3,7)):
                        s=s0+1+j*.62
                        if s<s0+bw-.6: c=rng.choice([(240,240,240),(90,120,170),(200,80,90),(60,60,70),(230,210,150),(140,180,160)]);h=rng.uniform(.6,1.1);g=[pt(s,q0+2-h,.8),pt(s+.5,q0+2-h,.8),pt(s+.5,q0+2,.8),pt(s,q0+2,.8)];quad(g,15,c);quad(g[::-1],15,c,None,.6)
            d=1.3;pc=shade(col,1.04);yb=q0-.18
            quad([pt(0,q0,d),pt(L,q0,d),pt(L,q0,0),pt(0,q0,0)],8,(168,166,160),None,.7);quad([pt(0,yb),pt(L,yb),pt(L,yb,d),pt(0,yb,d)],15,(206,204,198),None,.42)
            gl=(f%1==0) and (int(col[0])%2==0)
            quad([pt(0,yb,d),pt(L,yb,d),pt(L,q0+1.1,d),pt(0,q0+1.1,d)],lay if not gl else 13,pc if not gl else (186,200,204),[(0,yb/t),(L/t,yb/t),(L/t,(q0+1.1)/t),(0,(q0+1.1)/t)]);quad([pt(L,q0,d-.1),pt(0,q0,d-.1),pt(0,q0+1.1,d-.1),pt(L,q0+1.1,d-.1)],15,shade(col,.95),None,.6);quad([pt(0,q0+1.1,d),pt(L,q0+1.1,d),pt(L,q0+1.1,d-.1),pt(0,q0+1.1,d-.1)],15,(200,200,198))
            for i in range(bays+1):
                s=min(L-.03,max(.03,i*bw));h=q1-.2 if 0<i<bays else q0+1.1;g=[pt(s,yb,0),pt(s,yb,d),pt(s,h,d),pt(s,h,0)];quad(g,15,(222,220,214),None,.7);quad(g[::-1],15,(222,220,214),None,.7)
        w(0,L,ys[-1],y1)
    else:
        for f in range(1 if (st!='house') else 0,nf):
            q0,q1=ys[f],ys[f+1]
            if f==0:continue
            if st=='office' and front>2.5:
                w(0,L,q0,q0+.85);w(0,L,q0+2.45,q1)
                for i in range(bays): s0=i*bw;w(s0,s0+.22,q0+.85,q0+2.45);w(s0+bw-.22,s0+bw,q0+.85,q0+2.45);win(s0+.22,s0+bw-.22,q0+.85,q0+2.45,.14,1)
            elif st=='zakkyo' and front>2.5:
                w(0,L,q0,q0+.75);w(0,L,q0+2.5,q1);
                for i in range(bays):
                    s0=i*bw;w(s0,s0+.45,q0+.75,q0+2.5);w(s0+bw-.45,s0+bw,q0+.75,q0+2.5);win(s0+.45,s0+bw-.45,q0+.75,q0+2.5,.16,1)
                if rng.random()<.34 and L>3.4:
                    j=rng.randrange(35);sw=min(L-.4,rng.uniform(3,5));h=min(.95,sw/4.2);s0=rng.uniform(.2,L-sw-.1);yb=q0+2.42;sign([pt(s0,yb,.12),pt(s0+sw,yb,.12),pt(s0+sw,yb+h,.12),pt(s0,yb+h,.12)],'h',j);quad([pt(s0,yb+h,.12),pt(s0+sw,yb+h,.12),pt(s0+sw,yb+h),pt(s0,yb+h)],15,(120,120,120))
            else:
                w(0,L,q0,q0+1.0);w(0,L,q0+2.1,q1);k=max(1,round(L/3.6));bb=L/k
                for i in range(k):
                    s0=i*bb;ww=min(bb*.62,1.8 if st=='house' else 1.5)*(1 if rng.random()<.75 else .5);o=s0+(bb-ww)/2;w(s0,o,q0+1,q0+2.1);w(o+ww,s0+bb,q0+1,q0+2.1);win(o,o+ww,q0+1,q0+2.1,.1,0)
                    if rng.random()<.22: box((a[0]+e[0]*(o+.4)+n[0]*.22,a[1]+e[1]*(o+.4)+n[1]*.22),tuple(e),.8,.32,q0+.25,q0+.85,15,(208,208,200),.9)
        w(0,L,ys[-1],y1)
    if front>2.5 and L>3:  # 雨どい
        s=L-.15;box((a[0]+e[0]*s+n[0]*.06,a[1]+e[1]*s+n[1]*.06),tuple(e),.09,.09,y0,y1-.4,15,shade(col,.8),.9,False)
    if st=='zakkyo' and front>4.5 and L>4 and nf>=3:  # 袖看板
        k=min(nf-1,rng.randrange(1,4));y=ys[1]+.5;s=rng.choice([.12,L-.12])
        for _ in range(k):
            h=rng.uniform(2.3,3.6);wd=h*.21+.25
            if y+h>y1-.3: break
            j=rng.randrange(21);d0=.25;A,B=pt(s,y,d0),pt(s,y,d0+wd);C,D=pt(s,y+h,d0+wd),pt(s,y+h,d0);th=.11
            ex=np.array([e[0]*th,0,e[1]*th]);f=[tuple(np.array(v)-ex) for v in(A,B,C,D)];g=[tuple(np.array(v)+ex) for v in(B,A,D,C)]
            sign(f if True else f,'v',j);sign(g,'v',j);quad([tuple(np.array(B)-ex),tuple(np.array(B)+ex),tuple(np.array(C)+ex),tuple(np.array(C)-ex)],15,(200,200,200));quad([tuple(np.array(D)-ex),tuple(np.array(C)-ex),tuple(np.array(C)+ex),tuple(np.array(D)+ex)],15,(180,180,180));y+=h+.25
def tri(poly):
    v=np.array(poly.exterior.coords)[:-1];i=me.triangulate_float64(v,np.array([len(v)],np.uint32));return v,i.reshape(-1,3)
def flat(poly,y,lay,col,ao=1,rect=None,flip=False):
    v,I=tri(poly);T=TS[lay]
    for t in I:
        p=v[t];c=(p[1][0]-p[0][0])*(p[2][1]-p[0][1])-(p[1][1]-p[0][1])*(p[2][0]-p[0][0])
        if (c>0)!=flip: p=p[::-1]
        q=[(k[0],y,k[1]) for k in p];q.append(q[2]);quad(q,lay,col,[(k[0]/T,k[2]/T) for k in q],ao,rect)
def roof_rect(poly):
    r=poly.minimum_rotated_rectangle;c=np.array(r.exterior.coords)[:4];e=c[1]-c[0];f=c[3]-c[0]
    return c,e,f
def roof(poly,y,rng,st,big):
    global cur
    c,e,f=roof_rect(poly);L=np.linalg.norm(e);M=np.linalg.norm(f)
    if e[0]*f[1]-e[1]*f[0]>0: c=np.roll(c[::-1],1,0);e=c[1]-c[0];f=c[3]-c[0];L=np.linalg.norm(e);M=np.linalg.norm(f)
    eu=e/L;ev=f/M;cur=Rect((c[0][0],y,c[0][1]),(eu[0],0,eu[1]),(ev[0],0,ev[1]),L,M);rr=cur;rr.n=np.array([0,1.,0])
    lay,col=rng.choice([(7,(150,168,156)),(7,(168,170,168)),(8,(190,186,176)),(7,(140,150,166)),(8,(172,170,164)),(7,(160,140,124))]);flat(poly,y,lay,col)
    inn=poly.buffer(-1.5);ang=tuple(eu)
    if inn.is_empty: return
    def spot(m=1.2):
        i=poly.buffer(-m)
        if i.is_empty: return None
        x0,z0,x1,z1=i.bounds
        for _ in range(30):
            q=(rng.uniform(x0,x1),rng.uniform(z0,z1))
            if i.contains(Point(q)) and all(math.dist(q,o[0])>o[1]+m for o in used): return q
    used=[];A=poly.area
    if A>70 and big:
        q=spot(2.6)
        if q:
            w,d,h=rng.uniform(3,4.4),rng.uniform(2.6,3.6),rng.uniform(2.6,3.4);box(q,ang,w,d,y,y+h,3,(206,202,192),.9,True,False,(160,162,160),7);used.append((q,2.6));ex=(q[0]-ang[1]*d*.505,q[1]+ang[0]*d*.505);box(ex,ang,.85,.05,y,y+2,15,(120,130,136),.9)
            for _ in range(rng.randrange(1,3)): ax=(q[0]+rng.uniform(-1,1),q[1]+rng.uniform(-1,1));box(ax,ang,.06,.06,y+h,y+h+rng.uniform(1.6,3.5),15,(150,150,150),1,False)
    if A>110 and big and rng.random()<.75:
        q=spot(2.4)
        if q:
            r=1.25;used.append((q,2));tc=rng.choice([(226,222,196),(206,216,222),(232,232,226)])
            for k in range(4): box((q[0]+(.8 if k%2 else -.8),q[1]+(.8 if k>1 else -.8)),ang,.12,.12,y,y+1.3,15,(110,112,112),.7,False)
            pr=[(q[0]+r*math.cos(t*math.pi/5),q[1]+r*math.sin(t*math.pi/5)) for t in range(10)]
            for k in range(10): a_,b_=pr[k],pr[(k+1)%10];quad([(b_[0],y+1.3,b_[1]),(a_[0],y+1.3,a_[1]),(a_[0],y+3.2,a_[1]),(b_[0],y+3.2,b_[1])],5,tc,None,.9);quad([(b_[0],y+3.2,b_[1]),(a_[0],y+3.2,a_[1]),(q[0],y+3.65,q[1]),(q[0],y+3.65,q[1])],15,tc)
    k=int(min(9,A/45))
    if k and big:
        q=spot(1.6)
        if q:
            for i in range(k):
                x=(q[0]+eu[0]*i*1.15,q[1]+eu[1]*i*1.15)
                if poly.buffer(-.9).contains(Point(x)): box(x,ang,.9,.38,y+.12,y+1.15,15,(214,214,206),.9);used.append((x,.8))
    for _ in range(int(min(5,A/160))):
        q=spot(1.5)
        if q: w,d=rng.uniform(.8,2.4),rng.uniform(.8,1.6);box(q,ang,w,d,y+.1,y+rng.uniform(.7,1.7),13,(196,198,196),.9);used.append((q,1.6))
    for _ in range(int(min(3,A/140))):
        q=spot(1.2)
        if q and L>8: l=min(L*.4,rng.uniform(4,10));x=(q[0]+eu[0]*l/2,q[1]+eu[1]*l/2);poly.contains(Point((x[0]+eu[0]*l/2,x[1]+eu[1]*l/2))) and box(x,ang,l,.16,y+.15,y+.31,15,(168,150,120),.9)
def building(i,poly,st,h,lay,col,shop,seed,par=.75):
    rng=random.Random(seed);c=list(Polygon(poly).exterior.coords)[:-1]
    if Polygon(c).exterior.is_ccw: c=c[::-1]
    base=min(gy(*p) for p in c);base=min(base,gy(*poly.centroid.coords[0]));top=base+h
    for k in range(len(c)):
        a,b=c[k],c[(k+1)%len(c)];L=math.dist(a,b)
        if L<.05: continue
        e=((b[0]-a[0])/L,(b[1]-a[1])/L);n=(-e[1],e[0]);fr=clear(a,b,n,i);yb=max(base,min(gy(a[0]+n[0],a[1]+n[1]),gy(b[0]+n[0],b[1]+n[1])))
        rd=onroad((a[0]+b[0])/2+n[0]*4,(a[1]+b[1])/2+n[1]*4,5);s=st
        if st=='mansion' and not(fr>4 and (n[1]>.15 or L>14)): s='zakkyo' if False else 'plain'
        facade(a,b,yb,top+par,s,fr,rng,lay,col,shop and fr>3 and rd and L>3)
    global cur
    roof(poly,top,rng,st,st!='house')
    inn=Polygon(c).buffer(-.16,join_style=2);ic=list(inn.exterior.coords)[:-1] if inn.geom_type=='Polygon' and not inn.is_empty else []
    if len(ic)==len(c):
        if inn.exterior.is_ccw: ic=ic[::-1]
        j=min(range(len(ic)),key=lambda q:math.dist(ic[q],c[0]));ic=ic[j:]+ic[:j];cc=shade(col,.92)
        for k in range(len(c)):
            a,b,a2,b2=c[k],c[(k+1)%len(c)],ic[k],ic[(k+1)%len(c)];y=top+par
            quad([(b2[0],top,b2[1]),(a2[0],top,a2[1]),(a2[0],y,a2[1]),(b2[0],y,b2[1])],3,cc,None,.8);quad([(a[0],y,a[1]),(b[0],y,b[1]),(b2[0],y,b2[1]),(a2[0],y,a2[1])],15,(196,194,188))
    return top
def house(i,poly,h,lay,col,seed):
    global cur
    rng=random.Random(seed);r=poly.minimum_rotated_rectangle;c=list(r.exterior.coords)[:-1]
    if Polygon(c).exterior.is_ccw: c=c[::-1]
    if math.dist(c[0],c[1])<math.dist(c[1],c[2]): c=c[1:]+c[:1]
    base=min(gy(*p) for p in c);top=base+h
    for k in range(4):
        a,b=c[k],c[(k+1)%4];L=math.dist(a,b);e=((b[0]-a[0])/L,(b[1]-a[1])/L);facade(a,b,base,top,'house',max(1.2,clear(a,b,(-e[1],e[0]),i)),rng,lay,col)
    C=np.array(c);m=C.mean(0);X=(C[1]-C[0]);L=np.linalg.norm(X);X/=L;Y=(C[2]-C[1]);M=np.linalg.norm(Y);Y/=M;o=.5;hl,hm=L/2+o,M/2+o;rh=hm*.52;rd=max(0,hl-hm) if rng.random()<.5 else hl
    K=[m+X*x*hl+Y*y*hm for x,y in((-1,-1),(1,-1),(1,1),(-1,1))];A=m-X*rd;B=m+X*rd;v=lambda p,y:(p[0],y,p[1]);y0=top-.12;y1=top+rh
    rc=rng.choice([(92,96,104),(70,78,92),(128,72,52),(104,88,76),(60,64,70)]);cur=Rect((K[0][0],y0,K[0][1]),(X[0],0,X[1]),(Y[0],0,Y[1]),2*hl,2*hm);cur.n=np.array([0,1.,0]);cur.lift=lambda a,b,hm=hm,rh=rh:rh*(1-abs(b/hm-1))+.1
    quad([v(K[0],y0),v(K[1],y0),v(B,y1),v(A,y1)],9,rc);quad([v(K[2],y0),v(K[3],y0),v(A,y1),v(B,y1)],9,rc)
    if rd<hl: quad([v(K[1],y0),v(K[2],y0),v(B,y1),v(B,y1)],9,rc);quad([v(K[3],y0),v(K[0],y0),v(A,y1),v(A,y1)],9,rc)
    else:
        for p,q,z in((K[1],K[2],B),(K[3],K[0],A)): d=X*(o if z is B else -o);quad([v(p-d,y0),v(q-d,y0),v(z-d,y1),v(z-d,y1)],lay,col,None,.9)
    quad([v(k,y0) for k in K[::-1]],15,(190,180,165),None,.35)
OV={71:('office',19,1,(222,224,222),1),118:('office',21,1,(216,210,198),1),220:('mansion',33,2,(176,120,92),1),231:('mansion',27,1,(226,222,212),1),243:('mansion',28,0,(208,184,150),0),222:('office',24,1,(206,212,214),1),233:('office',14,6,(150,152,158),0),170:('zakkyo',24,1,(228,224,214),1),152:('mansion',27,2,(150,104,82),1),175:('mansion',27,1,(222,218,208),1),136:('zakkyo',26,1,(232,232,230),1),42:('mansion',18,2,(186,140,110),0),60:('office',15,1,(230,230,226),0),45:('office',12,0,(214,190,154),0),8:('office',13,3,(226,222,212),0),78:('mansion',22,0,(214,196,164),0),89:('zakkyo',18,3,(224,216,200),1),237:('mansion',15,1,(224,222,216),0),225:('mansion',18,2,(170,122,96),0),217:('mansion',30,1,(212,214,212),0),105:('zakkyo',25,13,(44,104,88),1),107:('zakkyo',27,13,(34,96,84),1),265:('zakkyo',18,1,(220,214,200),1),255:('office',21,2,(180,150,130),1),197:('zakkyo',22,2,(196,156,126),1),163:('zakkyo',12,1,(230,226,216),1),184:('zakkyo',18,1,(220,220,216),1),180:('koban',3.4,3,(236,236,232),0),177:('koban',3.2,4,(190,186,178),0)}
R0=random.Random(7)
def main():
    global cur
    for i,p in enumerate(bl):
        if i in SKIP or i in(63,14,149,154): continue
        A=p.area;q=p.simplify(.25);c=p.centroid;d=math.hypot(c.x-(-25),c.y-45)
        if i in OV:
            st,h,lay,col,sh=OV[i]
            if st=='koban': building(i,q,'plain',h,lay,col,False,i,.3);continue
            building(i,q,st,h,lay,col,bool(sh),i);continue
        near=onroad(c.x,c.y,12) and (d<135 or c.y-c.x*.53>60);small=A<105
        kd=abs(c.x*.5358-c.y*.8443+128)<34
        if small and not(near and R0.random()<.8): house(i,p,R0.choice([5.6,5.8,6,8.6]),R0.choice([3,3,5,3]),R0.choice(PAL[3]+PAL[5][2:3]),i);continue
        if A<62: h=R0.choice([6.8,9.6,9.9])
        elif A<140: h=R0.choice([9.6,12.8,13,16,19]) if near else R0.choice([6.6,9.6,9.8])
        elif A<330: h=R0.choice([13,16,19,22,25]) if near else R0.choice([9.6,12.8,16])
        else: h=R0.choice([13,16,19,25])
        if kd and A>120: h+=R0.choice([3,6,9,12])
        lay=R0.choice([0,1,1,2,2,3,3,4]);st=('mansion' if R0.random()<(.42 if A>150 else .1) else R0.choice(['zakkyo','zakkyo','office']))
        building(i,q,st,h,lay,R0.choice(PAL[lay]),near,i)
    # ---- 駅ビル（南口）
    rng=random.Random(5)
    for i,h in((149,9.5),(154,8.2)):
        p=bl[i].simplify(.4);c=list(p.exterior.coords)[:-1]
        if Polygon(c).exterior.is_ccw: c=c[::-1]
        best=max(range(len(c)),key=lambda k:(lambda a,b:math.dist(a,b)*max(0,(b[0]-a[0])/math.dist(a,b)*0+(-(b[0]-a[0]))/math.dist(a,b)*.77-(b[1]-a[1])*0+1e-3))(c[k],c[(k+1)%len(c)]))
        for k in range(len(c)):
            a=np.array(c[k]);b=np.array(c[(k+1)%len(c)]);L=np.linalg.norm(b-a)
            if L<.1: continue
            e=(b-a)/L;n=np.array([-e[1],e[0]]);pt=lambda s,y,d=0:(a[0]+e[0]*s+n[0]*d,y,a[1]+e[1]*s+n[1]*d);cur=Rect(pt(0,0),(e[0],0,e[1]),(0,1,0),L,h+.8)
            def w(q0,q1,l,co,d=0): T=TS[l];quad([pt(0,q0,d),pt(L,q0,d),pt(L,q1,d),pt(0,q1,d)],l,co,[(0,q0/T),(L/T,q0/T),(L/T,q1/T),(0,q1/T)])
            if L>5:
                K=max(1,round(L/4));B=L/K
                for j in range(K):
                    quad([pt(j*B,0),pt(j*B+.35,0),pt(j*B+.35,3.3),pt(j*B,3.3)],6,(62,66,76));sign([pt(j*B+.35,0,-.3),pt(j*B+B,0,-.3),pt(j*B+B,3.3,-.3),pt(j*B+.35,3.3,-.3)],'s',[1,0,5,9][j%4],1,102)
            else: w(0,3.3,6,(62,66,76))
            w(3.3,4.7,10,(134,94,66),.12);w(4.7,h-1,13,(226,228,230));w(h-1,h+.8,13,(196,202,208),.2);quad([pt(0,h-1),pt(L,h-1),pt(L,h-1,.2),pt(0,h-1,.2)],15,(120,120,120),None,.4)
            if i==149 and L>9 and n[1]>-.2 and n[0]<.6:
                x,y,ww,hh=SG['x']['south'];sw=min(L-.6,9.6);s0=(L-sw)/2;u0,u1,v0,v1=x/SW,(x+ww)/SW,y/SH,(y+hh)/SH;quad([pt(s0,3.38,.2),pt(s0+sw,3.38,.2),pt(s0+sw,3.38+sw/8,.2),pt(s0,3.38+sw/8,.2)],101,(255,)*3,[(u0,v1),(u1,v1),(u1,v0),(u0,v0)])
        roof(p,h,rng,'office',True)
    xs=lambda n,p,ao=1:(lambda x,y,w,h:quad(p,101,(255,)*3,[(x/SW,(y+h)/SH),((x+w)/SW,(y+h)/SH),((x+w)/SW,y/SH),(x/SW,y/SH)],ao))(*SG['x'][n])
    # ---- 橋上駅舎・ホーム
    def ub(u0,u1,s0,s1,y0,y1,lay,col,ao=.9,**k): u,s=(u0+u1)/2,(s0+s1)/2;box(XZ(u,s),AX,u1-u0,s1-s0,y0,y1,lay,col,ao,**k)
    def side(u0,s0,u1,s1,y0,y1,fn,out=1):
        global cur
        a=np.array(XZ(u0,s0));b=np.array(XZ(u1,s1));L=np.linalg.norm(b-a);e=(b-a)/L;n=np.array([-e[1],e[0]]);pt=lambda s,y,d=0:(a[0]+e[0]*s+n[0]*d,y,a[1]+e[1]*s+n[1]*d);cur=Rect(pt(0,y0),(e[0],0,e[1]),(0,1,0),L,y1-y0);fn(pt,L)
    u0,u1,s0,s1,cy,ct=-9,19,-13,14.5,4.5,9.2;K=[(u0,s0),(u1,s0),(u1,s1),(u0,s1)]
    for k in range(4):
        a,b=K[(k+1)%4],K[k]
        def fn(pt,L,k=k):
            r=random.Random(k);N=max(2,round(L/3.4));B=L/N;t=3.6;f=lambda x0,x1,q0,q1,l=13,c=(232,232,228):quad([pt(x0,q0),pt(x1,q0),pt(x1,q1),pt(x0,q1)],l,c,[(x0/t,q0/t),(x1/t,q0/t),(x1/t,q1/t),(x0/t,q1/t)])
            f(0,L,cy-.9,cy+1.2);f(0,L,cy+2.6,ct-.7);f(0,L,ct-.7,ct+.5,15,(96,44,40))
            for i in range(N): f(i*B,i*B+.6,cy+1.2,cy+2.6);f(i*B+B-.6,i*B+B,cy+1.2,cy+2.6);glass([pt(i*B+.6,cy+1.2,-.1),pt(i*B+B-.6,cy+1.2,-.1),pt(i*B+B-.6,cy+2.6,-.1),pt(i*B+.6,cy+2.6,-.1)],B-1.2,1.4,r,1)
            if k==0: xs('north',[pt(L/2-6,ct-2.1,.15),pt(L/2+6,ct-2.1,.15),pt(L/2+6,ct-.6,.15),pt(L/2-6,ct-.6,.15)])
        side(*a,*b,cy-.9,ct+.5,fn)
    pc=Polygon([XZ(*k) for k in K]);roof(pc,ct+.3,random.Random(9),'office',True);cur=GR;flat(pc,cy-.9,15,(150,150,146),.35,None,True)
    for u in(-8,5,18):
        for s in(-12.2,0,13.6): cur=GR;ub(u-.4,u+.4,s-.4,s+.4,-3 if s<-12 else 0,cy-.9,4,(170,168,160),.6)
    for sg in(1,-1):
        cur=GR;a,b=sorted((3.5*sg,8.9*sg));ub(-68,98,a,b,0,1.1,4,(176,174,168),.8,topcol=(168,164,158),toplayer=12)
        for (q0,q1) in((-60,-10),(20,90)):
            cx=XZ((q0+q1)/2,(a+b)/2);r=Rect((*(lambda o:(o[0],4.7,o[1]))(XZ(q0,b)),),(AX[0],0,AX[1]),(AX[1],0,-AX[0]),q1-q0,b-a);r.n=np.array([0,1.,0]);cur=r;box(cx,AX,q1-q0,b-a+.6,4.45,4.7,5,(176,182,184),.9,True,True)
            cur=GR
            for u in range(int(q0)+4,int(q1),9): ub(u-.12,u+.12,(a+b)/2-.12,(a+b)/2+.12,1.1,4.45,15,(150,160,158),.55,top=False)
            for u in range(int(q0)+8,int(q1)-6,18): ub(u,u+2.2,(a+b)/2-.25,(a+b)/2+.25,1.1,1.55,15,(60,90,150),.6);ub(u+4,u+5.1,(a+b)/2-.4,(a+b)/2+.4,1.1,2.95,15,rng.choice([(200,40,40),(240,240,240),(40,80,170)]),.6)
            for u in range(int(q0)+12,int(q1),24):
                for f in(1,-1):
                    s=(a+b)/2;w=1.3;p=[(*XZ(u-w*f*0+0,s),)]
    # レール・架線柱・擁壁
    cur=GR
    for s in(-10.6,-1.9,1.9,10.6):
        for g in(-.53,.53): ub(-230,150,s+g-.035,s+g+.035,0,.16,15,(150,120,96),1)
    for u in range(-220,150,36):
        for s in(-12.6,12.6): x=XZ(u,s);box(x,AX,.32,.32,gy(*x)-.2,8.4,4,(150,150,146),.9)
        ub(u-.12,u+.12,-12.6,12.6,7.7,8.1,15,(120,126,126),.9)
    for u in range(-230,150,10):
        a,b=u,u+10
        def fn(pt,L): quad([pt(0,-3.1),pt(L,-3.1),pt(L,.5),pt(0,.5)],4,(168,164,154),[(0,-3.1/3.6),(L/3.6,-3.1/3.6),(L/3.6,.5/3.6),(0,.5/3.6)]);quad([pt(0,.5),pt(L,.5),pt(L,.5,-.3),pt(0,.5,-.3)],4,(180,176,166))
        side(b,-12.35,a,-12.35,-3.1,.6,fn);cur=GR;ub(a,b,-12.2,-12.14,.5,1.7,5,(150,170,176),.9);ub(a,b,12.1,12.16,0,1.5,5,(168,176,176),.9)
    # ---- ペデストリアンデッキ
    D=[P(1040,664),P(1096,708),P(1150,588),P(1104,540)];dy=4.5;poly=Polygon(D);c,e,f=roof_rect(poly);dl=np.linalg.norm(e);dm=np.linalg.norm(f)
    if e[0]*f[1]-e[1]*f[0]>0: c=np.roll(c[::-1],1,0);e=c[1]-c[0];f=c[3]-c[0];dl=np.linalg.norm(e);dm=np.linalg.norm(f)
    e/=dl;f/=dm;cur=Rect((c[0][0],dy,c[0][1]),(e[0],0,e[1]),(f[0],0,f[1]),dl,dm);cur.n=np.array([0,1.,0]);DR=cur;flat(poly,dy,12,(206,176,140));cur=GR;flat(poly,dy-1,4,(170,168,160),.4,None,True)
    def rail(a,b,ya,yb,thick=1.):
        global cur
        a=np.array(a);b=np.array(b);L=math.dist(a,b);e=(b-a)/L;n=np.array([-e[1],e[0]]);pt=lambda s,y,d=0:(a[0]+e[0]*s+n[0]*d,ya+(yb-ya)*s/L+y,a[1]+e[1]*s+n[1]*d);cur=Rect(pt(0,-thick),(e[0],0,e[1]),(0,1,0),L,2.2)
        quad([pt(0,-thick),pt(L,-thick),pt(L,.3),pt(0,.3)],0,(204,174,136));quad([pt(L,0,-.18),pt(0,0,-.18),pt(0,.3,-.18),pt(L,.3,-.18)],0,(204,174,136));quad([pt(0,.3),pt(L,.3),pt(L,.3,-.18),pt(0,.3,-.18)],15,(190,186,176));c=(74,84,96)
        for y in(.62,1.15): 
            for g in([pt(0,y-.04,-.06),pt(L,y-.04,-.06),pt(L,y+.04,-.06),pt(0,y+.04,-.06)],): quad(g,15,c);quad(g[::-1],15,c)
            quad([pt(0,y+.04,-.04),pt(L,y+.04,-.04),pt(L,y+.04,-.12),pt(0,y+.04,-.12)],15,c)
        for s in np.arange(0,L,.42): g=[pt(s,.3,-.08),pt(s+.045,.3,-.08),pt(s+.045,1.12,-.08),pt(s,1.12,-.08)];quad(g,15,c);quad(g[::-1],15,c)
    if Polygon(D).exterior.is_ccw: D=D[::-1]
    for k in range(4):
        a,b=D[k],D[(k+1)%4]
        m=((a[0]+b[0])/2,(a[1]+b[1])/2);u,s=US(*m)
        if s>-15 or m[1]<-37 and False: continue
        if m[0]<14 and s<-20: rail((a[0]+(b[0]-a[0])*.0,a[1]),( a[0]+(b[0]-a[0])*.70,a[1]+(b[1]-a[1])*.70),dy,dy) if math.dist(a,P(1104,540))>math.dist(b,P(1104,540)) else rail((a[0]+(b[0]-a[0])*.30,a[1]+(b[1]-a[1])*.30),b,dy,dy)
        else: rail(a,b,dy,dy)
    cur=GR
    for q in((1062,664),(1096,690),(1088,612),(1118,636),(1112,570),(1136,590)): x=P(*q);box(x,AX,.9,.9,gy(*x),dy-1,0,(196,166,130),.7)
    # デッキから北口広場への階段
    a=np.array(P(1100,552));b=np.array(P(1044,492));L=math.dist(a,b);e=(b-a)/L;n=np.array([-e[1],e[0]]);N=24;wd=3.2;yb=gy(*b);cur=GR
    for k in range(N):
        y1=dy-(dy-yb)*k/N;y2=dy-(dy-yb)*(k+1)/N;p=a+e*L*k/N;q=a+e*L*(k+1)/N;v=lambda o,s,y:(o[0]+n[0]*s,y,o[1]+n[1]*s);quad([v(p,0,y1),v(p,wd,y1),v(q,wd,y1),v(q,0,y1)],12,(196,168,134),None,.9);quad([v(q,wd,y2),v(q,0,y2),v(q,0,y1),v(q,wd,y1)],15,(150,130,104),None,.7)
    rail(tuple(b),tuple(a),yb,dy,1.2);rail(tuple(a+n*wd),tuple(b+n*wd),dy,yb,1.2)
    # ---- ACT
    p=bl[63].simplify(.8);c=list(p.exterior.coords)[:-1]
    if Polygon(c).exterior.is_ccw: c=c[::-1]
    BE=(214,182,142);yb=-3.;top=17.5;r=random.Random(3)
    def act(a,b,y0,y1,strips=True,arch=None,base=True):
        global cur
        a=np.array(a);b=np.array(b);L=math.dist(a,b)
        if L<.3: return
        e=(b-a)/L;n=np.array([-e[1],e[0]]);pt=lambda s,y,d=0:(a[0]+e[0]*s+n[0]*d,y,a[1]+e[1]*s+n[1]*d);cur=Rect(pt(0,y0),(e[0],0,e[1]),(0,1,0),L,(max(arch(s) for s in np.linspace(0,L,9)) if arch else y1)-y0);tp=arch or (lambda s:y1)
        def w(x0,x1,q0,q1,l=0,c=BE,d=0):
            if x1-x0<.01: return
            T=TS[l];qa=q1 if not callable(q1) else q1(x0);qb=q1 if not callable(q1) else q1(x1);quad([pt(x0,q0,d),pt(x1,q0,d),pt(x1,qb,d),pt(x0,qa,d)],l,c,[(x0/T,q0/T),(x1/T,q0/T),(x1/T,qb/T),(x0/T,qa/T)])
        yy=y0+(4.6 if base else 0)
        if base:
            K=max(1,round(L/5));B=L/K
            for i in range(K):
                w(i*B,i*B+.9,y0,yy,6,(116,126,142));w(i*B+.9,i*B+B,y0+3.3,yy,6,(116,126,142))
                if L>6: sign([pt(i*B+.9,y0,-.4),pt(i*B+B,y0,-.4),pt(i*B+B,y0+3.3,-.4),pt(i*B+.9,y0+3.3,-.4)],'s',r.choice([0,4,8,1,5,12]),1,102)
                else: w(i*B+.9,i*B+B,y0,y0+3.3,6,(116,126,142))
        K=max(1,round(L/3.4));B=L/K;ga,gb=yy+3.2,(lambda s:tp(s)-3.2)
        if strips and L>5:
            for i in range(K):
                o=i*B+B/2-.42;w(i*B,o,yy,tp);w(o+.84,i*B+B,yy,tp)
                if i%4==3: w(o,o+.84,yy,tp);continue
                t=gb(o+.4);w(o,o+.84,yy,ga);w(o,o+.84,t,tp)
                for q0 in np.arange(ga,t-.2,3.2): q1=min(t,q0+3.2);glass([pt(o,q0,-.18),pt(o+.84,q0,-.18),pt(o+.84,q1,-.18),pt(o,q1,-.18)],.84,q1-q0,r,2)
                quad([pt(o,ga,0),pt(o,ga,-.18),pt(o,t,-.18),pt(o,t,0)],15,shade(BE,.8),None,.7);quad([pt(o+.84,ga,-.18),pt(o+.84,ga,0),pt(o+.84,t,0),pt(o+.84,t,-.18)],15,shade(BE,.8),None,.7)
        else: w(0,L,yy,tp) if not arch else [w(x,x+L/16,yy,tp) for x in np.linspace(0,L,17)[:-1]]
        if not arch: w(0,L,y1-.5,y1+.02,15,(150,150,152),.12)
        return pt,L
    for k in range(len(c)): act(c[k],c[(k+1)%len(c)],yb,top)
    roof(p,top-.7,random.Random(12),'office',True)
    # ホール（かまぼこ屋根）
    A=np.array(P(1000,372));B=np.array(P(1072,458));L=math.dist(A,B);e=(B-A)/L;nn=np.array([-e[1],e[0]])
    if nn@(np.array(P(900,450))-A)<0: A,B=B,A;e=-e;nn=-nn
    A=A+nn*1.2;B=B+nn*1.2;dep=36;hf=lambda s:top+1.0+8.2*math.sqrt(max(0,1-((s-L/2)/(L/2*1.06))**2))
    r_=act(A,B,yb,0,True,hf,True);pt,_=r_;xs('act',[pt(L/2-6,top+1.7,.15),pt(L/2+6,top+1.7,.15),pt(L/2+6,top+4.7,.15),pt(L/2-6,top+4.7,.15)])
    C,D_=B-nn*dep,A-nn*dep;act(C,D_,top-1,0,False,hf,False);act(B,C,top-1,hf(L),False,None,False);act(D_,A,top-1,hf(0),False,None,False)
    cur=Rect((A[0],top,A[1]),(e[0],0,e[1]),(-nn[0],0,-nn[1]),L,dep);cur.n=np.array([0,1.,0]);cur.lift=lambda a,b:hf(a)-top+.1;N=18
    for k in range(N):
        a0,a1=L*k/N,L*(k+1)/N;v=lambda s,d,y=0:(A[0]+e[0]*s-nn[0]*d,hf(s)+y,A[1]+e[1]*s-nn[1]*d);quad([v(a0,-.5,.05),v(a1,-.5,.05),v(a1,dep,.05),v(a0,dep,.05)],13,(168,176,182));quad([v(a0,-.5,-.9),v(a1,-.5,-.9),v(a1,-.5,.05),v(a0,-.5,.05)],15,(176,182,186))
    def tower(q,w,y0,y1,ang,col,ph,lay=0):
        global cur
        ex=np.array(ang);ey=np.array([-ang[1],ang[0]]);K=[np.array(q)+ex*a*w/2+ey*b*w/2 for a,b in((-1,-1),(1,-1),(1,1),(-1,1))][::-1]
        if Polygon(K).exterior.is_ccw: K=K[::-1]
        for k in range(4):
            a,b=K[k],K[(k+1)%4];facade(a,b,y0,y1,'plain',.5,random.Random(1),lay,col)
        cur=Rect((K[0][0],y1,K[0][1]),(1,0,0),(0,0,1),.5,.5);cur.n=np.array([0,1.,0]);cur.lift=lambda a,b:ph+1;K2=[np.array(q)+(k_-np.array(q))*1.12 for k_ in K]
        for k in range(4): a,b=K2[k],K2[(k+1)%4];quad([(a[0],y1,a[1]),(b[0],y1,b[1]),(q[0],y1+ph,q[1]),(q[0],y1+ph,q[1])],13,(116,100,96))
        return K
    e1=(float(e[0]),float(e[1]));T=tower(P(1128,560),8,top-1,27,AX,BE,3.4)
    for k in range(4):
        a,b=T[k],T[(k+1)%4];ee=(b-a)/np.linalg.norm(b-a);n=np.array([-ee[1],ee[0]]);cur=Rect((a[0],20,a[1]),(ee[0],0,ee[1]),(0,1,0),8,7);pt=lambda s,y,d=.15:(a[0]+ee[0]*s+n[0]*d,y,a[1]+ee[1]*s+n[1]*d);xs('hato',[pt(.6,23.4),pt(7.4,23.4),pt(7.4,25.1),pt(.6,25.1)])
    # 西面の大看板
    ed=[(c[k],c[(k+1)%len(c)]) for k in range(len(c))];g0=P(1085,560);bb=max(ed,key=lambda q:math.dist(*q)*(math.dist(((q[0][0]+q[1][0])/2,(q[0][1]+q[1][1])/2),g0)<24));a,b=map(np.array,bb);L=math.dist(a,b);ee=(b-a)/L;n=np.array([-ee[1],ee[0]]);cur=Rect((a[0],yb,a[1]),(ee[0],0,ee[1]),(0,1,0),L,20);pt=lambda s,y,d=.2:(a[0]+ee[0]*s+n[0]*d,y,a[1]+ee[1]*s+n[1]*d);w=min(L*.6,9);xs('hato',[pt(L/2-w/2,5.4),pt(L/2+w/2,5.4),pt(L/2+w/2,5.4+w/4),pt(L/2-w/2,5.4+w/4)])
    # ---- アリエス
    building(14,bl[14].simplify(.9),'mansion',21,0,(156,122,92),True,14);T=tower(P(842,352),7,-3,29,AX,(140,108,82),3)
    for k in range(4):
        a,b=T[k],T[(k+1)%4];ee=(b-a)/np.linalg.norm(b-a);n=np.array([-ee[1],ee[0]]);cur=Rect((a[0],22,a[1]),(ee[0],0,ee[1]),(0,1,0),7,7);pt=lambda s,y,d=.12:(a[0]+ee[0]*s+n[0]*d,y,a[1]+ee[1]*s+n[1]*d);xs('alies',[pt(1.4,25.6),pt(5.6,25.6),pt(5.6,27.7),pt(1.4,27.7)])
    # ---- 商店街のアーチ
    def arch(q1,q2,name,h=6.2,hh=1.5):
        a=np.array(P(*q1));b=np.array(P(*q2));L=math.dist(a,b);ee=(b-a)/L;n=np.array([-ee[1],ee[0]]);global cur;cur=GR;u=tuple(ee)
        for q in(a,b): box(tuple(q),u,.34,.34,0,h+hh,15,(210,60,72),.9)
        pt=lambda s,y,d:(a[0]+ee[0]*s+n[0]*d,y,a[1]+ee[1]*s+n[1]*d);xs(name,[pt(0,h,.2),pt(L,h,.2),pt(L,h+hh,.2),pt(0,h+hh,.2)]);xs(name,[pt(L,h,-.2),pt(0,h,-.2),pt(0,h+hh,-.2),pt(L,h+hh,-.2)]);quad([pt(0,h+hh,.2),pt(L,h+hh,.2),pt(L,h+hh,-.2),pt(0,h+hh,-.2)],15,(200,60,70));quad([pt(0,h,-.2),pt(L,h,-.2),pt(L,h,.2),pt(0,h,.2)],15,(120,50,56),None,.4)
    arch((768,606),(770,640),'arch');arch((566,609),(568,645),'arch');arch((345,652),(352,690),'arch')
    # ---- バス停の屋根
    props=dict(tree=[],car=[],lamp=[],pole=[],wire=[],sig=[])
    def shelter(x,z,u,L=9):
        global cur
        y=gy(x,z);cur=GR;v=(-u[1],u[0])
        for k in range(int(L//3)+1): s=-L/2+k*3+.0;box((x+u[0]*s,z+u[1]*s),u,.12,.12,y,y+2.5,15,(80,60,54),.8,False)
        N=6;
        for k in range(N):
            f=lambda t:(-1.3+2.6*t,2.5+.55*math.sin(math.pi*t));(d0,h0),(d1,h1)=f(k/N),f((k+1)/N);p=lambda s,d,h:(x+u[0]*s+v[0]*d,y+h,z+u[1]*s+v[1]*d);g=[p(-L/2,d1,h1),p(L/2,d1,h1),p(L/2,d0,h0),p(-L/2,d0,h0)];quad(g,15,(120,58,50));quad(g[::-1],15,(110,70,60),None,.45)
        box((x,z),u,L*.5,.4,y+.4,y+.46,15,(130,96,66),.6)
    for q,u in(((1010,455),(.12,.99)),((1016,500),(.1,.99)),((1040,545),(.6,.8)),((1062,580),(.75,.66)),((905,860),(.0,1.)),((880,935),(.6,.8)),((1003,865),(.35,.94)),((1010,985),(.2,-.98))): x=P(*q);shelter(*x,(u[0]/math.hypot(*u),u[1]/math.hypot(*u)))
    # ---- 時計塔（北口）
    x=P(935,430);cur=GR;y=gy(*x)
    for k in range(4): box(x,AX,1.5-k*.22,1.5-k*.22,y+k*1.6,y+k*1.6+1.6,4,(120,122,122),.9)
    box(x,AX,.9,.9,y+6.4,y+7.3,15,(236,236,230),1);box(x,AX,.3,1.6,y+7.3,y+8.6,15,(70,90,84),1)
    # ---- 自販機
    walk=np.load('src/walk.npy');rp=random.Random(11);H,W=walk.shape;occ=[]
    # ---- 街路樹・街灯・車
    tp=[(905,395),(925,388),(960,395),(1000,440),(1022,470),(1035,520),(1055,560),(875,430),(1010,410),(985,395),(1095,620),(950,910),(962,925),(958,945),(905,905),(888,880),(930,860),(945,975),(980,1010),(870,905),(1030,890),(1015,920)]
    for px,pz in tp:
        x=P(px,pz);props['tree'].append([x[0],gy(*x),x[1],rp.uniform(5.5,8)])
    pk=Polygon([P(*q) for q in((1300,560),(1345,490),(1430,490),(1440,590),(1375,610))])
    for _ in range(80):
        b=pk.bounds;q=(rp.uniform(b[0],b[2]),rp.uniform(b[1],b[3]))
        if pk.contains(Point(q)) and pk.exterior.distance(Point(q))<4 and all(math.dist(q,(t[0],t[2]))>5.5 for t in props['tree']): props['tree'].append([q[0],gy(*q),q[1],rp.uniform(6,9)])
    kd=np.array([.8443,.5358]);kn=np.array([-kd[1],kd[0]]);kc=np.array(P(560,1030))
    for s in np.arange(-60,240,11.5):
        for o in(9.4,-9.4):
            q=kc+kd*s+kn*o
            if W0+2<q[0]<W1-2 and Z0<q[1]<Z1-2:
                i,j=int(q[0]/G+710),int(q[1]/G+590)
                if 0<=j<H and 0<=i<W and not roadm[j,i] and not any(b.contains(Point(q)) for b in bl): props['tree'].append([q[0],0,q[1],rp.uniform(6.5,9.5)])
    for px,pz in((880,445),(930,470),(985,420),(1008,480),(1030,535),(1060,600),(700,370),(920,880),(985,900),(945,1000),(900,850),(760,625),(690,612),(620,612),(500,625),(430,640)): x=P(px,pz);props['lamp'].append([x[0],gy(*x),x[1]])
    # 電柱と電線
    near=np.argwhere(walk>0);rp.shuffle(L_:=near.tolist());import cv2
    dr=cv2.distanceTransform((roadm==0).astype(np.uint8),cv2.DIST_L2,5)*G
    for j,i in L_:
        if not .45<dr[j,i]<.95: continue
        x,z=(i-710)*G,(j-590)*G;u,s=US(x,z)
        if abs(s)<17 or math.hypot(x+35,z-75)<34 or (-55<x<40 and -100<z<-20) or abs((np.array([x,z])-kc)@kn)<13: continue
        if any(math.dist((x,z),(p[0],p[2]))<24 for p in props['pole']) or any(math.dist((x,z),(p[0],p[2]))<4 for p in props['lamp']): continue
        if not(W0+3<x<W1-3 and Z0+3<z<Z1-3): continue
        props['pole'].append([round(x,2),gy(x,z),round(z,2)])
    cur=GR
    for n,(x,y,z) in enumerate(props['pole']):
        K=[(x+.17*math.cos(t*math.pi/3),z+.17*math.sin(t*math.pi/3)) for t in range(6)]
        for k in range(6): a,b=K[k],K[(k+1)%6];quad([(b[0],y,b[1]),(a[0],y,a[1]),(a[0],y+10.5,a[1]),(b[0],y+10.5,b[1])],4,(158,154,146),None,.85)
        nb=sorted(props['pole'],key=lambda p:math.dist((x,z),(p[0],p[2])))[1:5];d=nb[0];l=math.dist((x,z),(d[0],d[2]));u=((d[0]-x)/l,(d[2]-z)/l);w=(-u[1],u[0]);box((x,z),w,1.7,.09,y+9.9,y+10,15,(130,130,128),1);box((x,z),w,1.4,.09,y+8.9,y+9,15,(130,130,128),1)
        if rp.random()<.5: box((x+w[0]*.42,z+w[1]*.42),u,.5,.5,y+7.4,y+8.4,15,(150,154,152),1)
        cnt=0
        for p in nb:
            if p[0]<x or cnt>=2: continue
            l=math.dist((x,z),(p[0],p[2]));ls=LineString([(x,z),(p[0],p[2])])
            if l<42 and not any(bl[q].buffer(-.4).intersects(ls) for q in tree.query(ls)):
                cnt+=1
                for o,h in((-.7,9.95),(0,9.95),(.7,9.95),(.3,8.1),(.25,7.6)): props['wire'].append([round(v,2) for v in(x+w[0]*o,y+h,z+w[1]*o,p[0]+w[0]*o,p[1]+h,p[2]+w[1]*o)])
    # 信号（川越街道の交差点）
    for px,pz,a in((790,1145,0),(850,1185,1),(800,1235,2),(745,1200,3)):
        x=P(px,pz);cur=GR;box(x,tuple(kd),.2,.2,0,6,15,(120,124,122),.9);sg=-1 if a in(0,1) else 1;c_=(x[0]-kn[0]*2.4*sg*-1,x[1]-kn[1]*2.4*sg*-1);box(((x[0]+c_[0])/2,(x[1]+c_[1])/2),tuple(kn),2.6,.1,5.6,5.72,15,(120,124,122),.9);box(c_,tuple(kn),1.25,.3,5.4,5.85,15,(60,64,62),.9,True,True)
        for k,cc in enumerate(((40,220,150),(90,70,20),(90,20,20))):
            for f in(1,-1): q=(c_[0]+kn[0]*(k-1)*.38+kd[0]*.16*f,c_[1]+kn[1]*(k-1)*.38+kd[1]*.16*f);m=.13;g=[(q[0]-kn[0]*m,5.5,q[1]-kn[1]*m),(q[0]+kn[0]*m,5.5,q[1]+kn[1]*m),(q[0]+kn[0]*m,5.76,q[1]+kn[1]*m),(q[0]-kn[0]*m,5.76,q[1]-kn[1]*m)];quad(g,103,cc);quad(g[::-1],103,cc)
    # 駐車車両
    L0=np.load('src/L.npy');lot=(L0==2);dl=cv2.distanceTransform(lot.astype(np.uint8),cv2.DIST_L2,5)*G;ij=np.argwhere((dl>1.9)&(dl<3.6)).tolist();rp.shuffle(ij);pl=[]
    for j,i in ij:
        x,z=(i-710)*G,(j-590)*G
        if len(pl)>=46: break
        if all(math.dist((x,z),q)>5 for q in pl) and not any(b.distance(Point(x,z))<1.6 for b in bl): pl.append((x,z));props['car'].append(['car' if rp.random()<.78 else 'van',round(x,2),gy(x,z),round(z,2),rp.choice([0,math.pi])+math.atan2(-.6376,.7704)*-1,rp.randrange(9)])
    for k,q in enumerate(((922,440),(931,452),(940,464),(949,476),(905,434))): x=P(*q);props['car'].append(['taxi',round(x[0],2),gy(*x),round(x[1],2),math.atan2(-AX[1],-AX[0])*0+2.45,k])
    return props
if __name__=='__main__':
    pr=main();print(len(R),'rects',len(Qs),'quads',{k:len(v) for k,v in pr.items()},sum(r.w*r.h for r in R))
    import pickle;pickle.dump((Qs,[(r.o,r.eu,r.ev,r.w,r.h,r.n,r.d,(None if not hasattr(r,'lift') else [[r.lift(a,b) for a in np.linspace(0,r.w,33)] for b in np.linspace(0,r.h,33)])) for r in R],pr),open('src/city.pkl','wb'))

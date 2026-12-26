# 間接光（空と、日なたの照り返し）を面ごとに焼く
import numpy as np,pickle,json,cv2,time,trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector
import sys;sys.path.insert(0,'src')
from city import US,gy,AX,XZ
Q,RS,pr=pickle.load(open('src/city.pkl','rb'));T0=time.time()
TM=np.array(json.load(open('src/tmean.json'))).mean(1)
P=np.array([q[0] for q in Q]);lay=np.array([q[1] for q in Q]);col=np.array([q[2] for q in Q],float)/255
alb=np.where((lay<16)[:,None],col**2.2*TM[np.minimum(lay,15)][:,None]**1.0,.18);alb[lay==100]=(.10,.12,.14)
def gyv(x,z):
    u=x*AX[0]+z*AX[1];s=-x*AX[1]+z*AX[0];t=np.clip((u+175)/80,0,1);return np.where(s>-12,0,-3*t*t*(3-2*t))
us=np.linspace(-330,330,166);ss=np.r_[np.linspace(-330,-12.05,120),np.linspace(-11.95,330,120)];U,S=np.meshgrid(us,ss);X=U*AX[0]-S*AX[1];Z=U*AX[1]+S*AX[0];Y=np.where(S>-12,0,-3*(lambda t:t*t*(3-2*t))(np.clip((U+175)/80,0,1)))
gv=np.c_[X.ravel(),Y.ravel(),Z.ravel()];n=len(us);I=np.arange(n*(len(ss)-1)).reshape(-1,n)[:,:-1].ravel();gf=np.r_[np.c_[I,I+n,I+1],np.c_[I+1,I+n,I+n+1]]
V=np.r_[P.reshape(-1,3),gv];b=np.arange(len(P))*4;F=np.r_[np.c_[b,b+1,b+2],np.c_[b,b+2,b+3],gf+len(P)*4];nq=len(P)
fa=np.r_[alb,alb,np.tile([.17,.165,.16],(len(gf),1))]
# 木は、すきまの多い板で近似
tv=[];tf=[]
for x,y,z,h in pr['tree']:
    s=trimesh.creation.icosphere(1,h*.27);k=len(tv) and sum(len(a) for a in tv);tv.append(s.vertices*[1,.8,1]+[x,y+h*.72,z]);tf.append(s.faces[::2]+len(V)+(k or 0))
if tv: V=np.r_[V,np.concatenate(tv)];a=np.concatenate(tf);F=np.r_[F,a];fa=np.r_[fa,np.tile([.05,.09,.03],(len(a),1))]
m=trimesh.Trimesh(V,F,process=False);ok=m.area_faces>1e-7;m=trimesh.Trimesh(V,F[ok],process=False);fa=fa[ok];RI=RayMeshIntersector(m,scale_to_box=False);fn=np.cross(V[F[ok][:,1]]-V[F[ok][:,0]],V[F[ok][:,2]]-V[F[ok][:,0]]);fn/=np.linalg.norm(fn,axis=1,keepdims=True);f0=V[F[ok][:,0]]
SUN=np.array([-.62,.56,.55]);SUN/=np.linalg.norm(SUN);SC=np.array([1.,.86,.68])*3.0
def sky(d): 
    y=np.clip(d[:,1],0,1)[:,None];s=np.clip(d@SUN,0,1)[:,None];return (np.array([.80,.88,1.0])*(1-y)**2.2*.95+np.array([.24,.42,.80])*(1-(1-y)**2.2)*.95)+np.array([1.,.8,.5])*s**6*.55
# 高さマップ
W0,Z0,W1,Z1=(330-1040)*.3026,(100-690)*.3026,(1480-1040)*.3026,(1312-690)*.3026;hx=np.arange(W0+.125,W1,.25);hz=np.arange(Z0+.125,Z1,.25);gx,gz=np.meshgrid(hx,hz);o=np.c_[gx.ravel(),np.full(gx.size,60.),gz.ravel()].astype(np.float32);d=np.tile([0,-1,0],(len(o),1)).astype(np.float32)
nt=len(P)*2
m2=trimesh.Trimesh(V[:],np.r_[np.c_[b,b+1,b+2],np.c_[b,b+2,b+3],gf+len(P)*4],process=False);r2=RayMeshIntersector(m2,scale_to_box=False);t=r2.intersects_first(o,d);mm=m2;A=mm.triangles[t];nn=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]);dd=nn[:,1].copy();dd[np.abs(dd)<1e-9]=1e-9;yy=A[:,0,1]-((o[:,0]-A[:,0,0])*nn[:,0]+(o[:,2]-A[:,0,2])*nn[:,2])/dd;yy[t<0]=0;H=np.clip(yy.reshape(gx.shape),-4,59);cv2.imwrite('g/height.png',np.round((H+4)*4).astype(np.uint8));print('height',H.shape,time.time()-T0)
np.save('src/H.npy',H)
# 面の並べ
used=sorted({q[5] for q in Q}|{0});cells=[]
for i in used:
    o_,eu,ev,w,h,n_,dn,lf=RS[i];cells.append((i,max(2,int(np.ceil(w/dn))),max(2,int(np.ceil(h/dn)))))
cells.sort(key=lambda c:-c[2]);AW=2048;x=y=rowh=0;pos={}
for i,w,h in cells:
    if x+w+2>AW: x=0;y+=rowh;rowh=0
    pos[i]=(x+1,y+1,w,h);x+=w+2;rowh=max(rowh,h+2)
AH=y+rowh;AH=int(np.ceil(AH/64)*64);print('atlas',AW,AH,len(used))
pts=[];nrm=[];tx=[]
for i in used:
    x,y,w,h=pos[i];o_,eu,ev,W,Hh,n_,dn,lf=RS[i];a,b_=np.meshgrid((np.arange(w)+.5)/w*W,(np.arange(h)+.5)/h*Hh);a=a.ravel();b_=b_.ravel();p=o_+a[:,None]*eu+b_[:,None]*ev;n_=n_/np.linalg.norm(n_)
    if i==0:
        p[:,1]=gyv(p[:,0],p[:,2])
        ii=np.clip(((p[:,0]-W0)/.25).astype(int),0,H.shape[1]-1);jj=np.clip(((p[:,2]-Z0)/.25).astype(int),0,H.shape[0]-1)
    if lf is not None: L=np.array(lf);p[:,1]=o_[1]+cv2.remap(L.astype(np.float32),(a/W*32).astype(np.float32).reshape(h,w),(b_/Hh*32).astype(np.float32).reshape(h,w),cv2.INTER_LINEAR).ravel()
    pts.append(p+n_*.06);nrm.append(np.tile(n_,(len(p),1)));g=np.mgrid[0:h,0:w];tx.append((y+h-1-g[0].ravel())*AW+x+g[1].ravel())
pts=np.concatenate(pts);nrm=np.concatenate(nrm);tx=np.concatenate(tx);print(len(pts),'texels')
# 建物の中に埋もれた地面の点は、あとで周りからうめる
def tri_nrm(d,t): k=fn[t].copy();k[np.einsum('ij,ij->i',k,d)>0]*=-1;return k
rng=np.random.default_rng(1);E=np.zeros((len(pts),3));E2=np.zeros_like(E);NS=40
t1=np.where(np.abs(nrm[:,1:2])>.9,[[1.,0,0]],[[0,1.,0]]);tu=np.cross(t1,nrm);tu/=np.linalg.norm(tu,axis=1,keepdims=True);tv_=np.cross(nrm,tu)
gold=.6180339887;rot=rng.random(len(pts))
for s in range(NS):
    r=(s+rng.random(len(pts)))/NS;ph=2*np.pi*((s*gold+rot)%1);sr=np.sqrt(r);d=(tu*(sr*np.cos(ph))[:,None]+tv_*(sr*np.sin(ph))[:,None]+nrm*np.sqrt(1-r)[:,None]).astype(np.float32)
    t=RI.intersects_first(pts.astype(np.float32),d);miss=t<0;E[miss]+=sky(d[miss])*np.where(d[miss][:,1:2]<0,.25,1)
    h=~miss;ti=t[h];n0=tri_nrm(d[h],ti);dn_=np.einsum('ij,ij->i',n0,d[h]);tt=np.einsum('ij,ij->i',f0[ti]-pts[h],n0)/np.where(np.abs(dn_)<1e-6,-1e-6,dn_);hp=pts[h]+d[h]*tt[:,None]+n0*.03;c=n0@SUN;lit=c>0;vis=np.zeros(len(c),bool)
    if lit.any(): vis[lit]=~RI.intersects_any(hp[lit].astype(np.float32),np.tile(SUN,(lit.sum(),1)).astype(np.float32))
    amb=np.array([.40,.46,.56])*(.35+.4*(n0[:,1:2]+1)/2)*np.clip(tt/4,.25,1)[:,None]
    E[h]+=fa[ti]*(SC/np.pi*(np.clip(c,0,1)*vis)[:,None]*1.0+amb)
    if s%8==0: print(s,time.time()-T0,flush=True)
E/=NS
A=np.zeros((AH*AW,3),np.float32);M=np.zeros(AH*AW,np.float32);A[tx]=E;M[tx]=1;A=A.reshape(AH,AW,3);M=M.reshape(AH,AW)
# 面ごとに、軽くノイズを消す
for i in used:
    x,y,w,h=pos[i];p=A[y:y+h,x:x+w]
    if min(w,h)>4: p=cv2.bilateralFilter(p.astype(np.float32),5,.16,1.6)
    if i==0:
        a,b_=np.meshgrid((np.arange(w)+.5)/w,(np.arange(h)+.5)/h);hh=cv2.resize(H,(w,h),interpolation=cv2.INTER_LINEAR);gg=gyv(W0+a*(W1-W0),Z0+b_*(Z1-Z0))
        bad=(hh>gg+.35)&(p.sum(2)<.22);k=(~bad).astype(np.float32);q=p*k[...,None]
        for _ in range(3): kb=cv2.blur(k,(3,3));qb=cv2.blur(q,(3,3));f=(k==0)&(kb>0);q[f]=qb[f]/kb[f][:,None];k[f]=1
        p=np.where(k[...,None]>0,q,p)
    A[y:y+h,x:x+w]=p;q=cv2.copyMakeBorder(A[y:y+h,x:x+w],1,1,1,1,cv2.BORDER_REPLICATE);A[y-1:y+h+1,x-1:x+w+1]=q
print('E mean',E.mean(0),np.percentile(E,99))
cv2.imwrite('g/light.webp',(np.sqrt(np.clip(A/1.6,0,1))*255)[...,::-1].astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,88]);cv2.imwrite('/tmp/l.jpg',cv2.resize((np.sqrt(np.clip(A/1.6,0,1))*255)[...,::-1].astype(np.uint8),(1200,int(1200*AH/AW))))
# 書き出し 1面64バイト
N=len(Q);out=np.zeros(N,dtype=[('p','<i2',(4,3)),('u','<i2',(4,2)),('l','<u2',(4,2)),('c','u1',3),('a','u1'),('y','u1'),('z','u1',3)]);out['p']=np.round(P*128).clip(-32767,32767)
big=np.array([q[1]>=100 for q in Q]);uv=np.array([q[3] for q in Q]);
for k in range(N):
    if not big[k]: uv[k]-=np.floor(uv[k].min(0))
out['u']=np.round(uv*np.where(big,32767,512)[:,None,None]).clip(-32767,32767)
lm=np.array([q[6] for q in Q]);px=np.array([pos[q[5]] for q in Q],float);rw=np.array([(RS[q[5]][3],RS[q[5]][4]) for q in Q]);lu=px[:,None,0]+lm[...,0]/rw[:,None,0]*px[:,None,2];lv=px[:,None,1]+px[:,None,3]-lm[...,1]/rw[:,None,1]*px[:,None,3]
out['l'][...,0]=np.round(lu/AW*65535);out['l'][...,1]=np.round(lv/AH*65535);out['c']=[q[2] for q in Q];out['a']=np.round(np.clip([q[4] for q in Q],0,1)*255);out['y']=lay
# 遠い順でなく場所でまとめ、見えないかたまりを描かない
ce=P.mean(1);key=(np.floor((ce[:,2]-Z0)/62).clip(0,5)*6+np.floor((ce[:,0]-W0)/62).clip(0,5)).astype(int);od=np.argsort(key,kind='stable');out=out[od];key=key[od];ch=[[int(np.searchsorted(key,k)),int(np.searchsorted(key,k,'right'))] for k in range(36)]
open('g/city.bin','wb').write(out.tobytes())
x,y,w,h=pos[0];json.dump(dict(n=N,ch=[c for c in ch if c[1]>c[0]],gl=[x/AW,y/AH,w/AW,h/AH],b=[W0,Z0,W1,Z1],**pr),open('g/city.json','w'),separators=(',',':'));print(N,time.time()-T0)

# 地面のテクスチャ（真上から）と、歩ける場所のマスクを、地図から作る
import cv2,numpy as np,json
rng=np.random.default_rng(3)
S=cv2.imread('src/map.png');X0,X1,Y0,Y1=330,1480,100,1312;G=.3026
M=S[Y0:Y1,X0:X1].astype(int);H,W=M.shape[:2]
C={'road':((254,254,254),1),'bg':((233,239,242),2),'lot':((238,238,238),1),'trunk':((156,178,250),9),'green':((204,250,200),6),'green2':((176,235,205),8),'ped':((233,222,222),5),'plat':((187,187,187),3)}
names=list(C);L=np.full((H,W),-1);
for i,k in enumerate(names):
    c,t=C[k];L[np.abs(M-np.array(c)).max(2)<=t]=i
B=np.zeros((H,W),np.uint8);bl=json.load(open('src/bld.json'))
for p in bl: cv2.fillPoly(B,[np.round(np.array(p)/G+[1040-X0,690-Y0]).astype(np.int32)],1)
L[B>0]=1
r=(L==0).astype(np.uint8);n,lab,st,_=cv2.connectedComponentsWithStats(r,connectivity=4)
for i in range(1,n):
    if st[i,4]<900: L[lab==i]=-1
for i in range(len(names)):
    if i in(0,1): continue
    m=(L==i).astype(np.uint8);n,lab,st,_=cv2.connectedComponentsWithStats(m,connectivity=8)
    for j in range(1,n):
        if st[j,4]<60: L[lab==j]=-1
def nearest(L):
    d=[cv2.distanceTransform((L!=i).astype(np.uint8),cv2.DIST_L2,5) for i in range(len(names))];return np.argmin(d,0)
L=nearest(L);
for i in (0,3,4): # 文字で空いた穴をふさぐ
    m=cv2.morphologyEx((L==i).astype(np.uint8),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11)));L[(m>0)&(B==0)]=i
np.save('src/L.npy',L);N=4096;sx=N/W;sy=N/H
hot=[cv2.GaussianBlur(cv2.resize((L==i).astype(np.float32),(N,N),interpolation=cv2.INTER_LINEAR),(0,0),3.2) for i in range(len(names))];C2=np.argmax(hot,0).astype(np.uint8);del hot
px=348/N  # m/px 目安
gx,gz=np.meshgrid((np.arange(N)+.5)/N*W*G+(X0-1040)*G,(np.arange(N)+.5)/N*H*G+(Y0-690)*G)
gx=gx.astype(np.float32);gz=gz.astype(np.float32);U=gx*.7704+gz*.6376;Q=-gx*.6376+gz*.7704
def nz(s,o=1,seed=0):
    a=np.zeros((N,N),np.float32);k=1.;t=0;g=np.random.default_rng(seed)
    for _ in range(o): n=max(2,int(N*px/s));a+=k*cv2.resize(g.random((n,n),np.float32),(N,N),interpolation=cv2.INTER_CUBIC);t+=k;k*=.5;s/=2.2
    return a/t
fine=nz(.17,1,5);mid=nz(2.,3,6);big=nz(18,3,7);A=np.zeros((N,N,3),np.float32)
def put(m,c,v=0): 
    f=(1+(fine-.5)*.30+(mid-.5)*.45+(big-.5)*.35)[...,None];A[m]=(np.array(c,np.float32)*f+v)[m]
def di(m): return cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5)*px
road=(C2==0)|(C2==3);dr=di(road);do=di(~road)
put(C2==1,(.27,.258,.24));put(C2==2,(.21,.21,.212));put((C2==4)|(C2==5),(.13,.17,.055));put(C2==6,(.46,.37,.28));put(C2==7,(.3,.29,.28))
park=C2==4;put(park&(mid>.47),(.36,.30,.21))
# 歩道
side=(~road)&(do<3.2)&((C2==1)|(C2==6)|(C2==7));put(side,(.30,.275,.25))
jt=((np.abs((U%.3)-.15)>.139)|(np.abs((Q%.3)-.15)>.139));A[side&jt]*=.80
chk=((np.floor(U/.3)+np.floor(Q/.3))%5==0)&side;A[chk]*=.86
# スキップ村と南口の石だたみ
def poly(pts):
    m=np.zeros((N,N),np.uint8);q=np.array([[(x-X0)*sx,(y-Y0)*sy] for x,y in pts]);cv2.fillPoly(m,[np.round(q).astype(np.int32)],1);return m>0
skip=poly([(90,672),(560,618),(740,608),(812,600),(850,640),(985,810),(960,835),(790,640),(560,640),(120,700)])&road
put(road,(.155,.155,.158));put(C2==3,(.135,.135,.14));put(skip,(.31,.245,.205))
A[skip&((np.abs((gx%.22)-.11)>.10)|(np.abs((gz%.11)-.055)>.046))]*=.8
band=skip&(np.abs(((gx+gz*.2)%6)-3)<.35);A[band]=A[band]*.4+np.array([.42,.40,.37])*.6
# 補修あと、ひび、マンホール
cr=np.zeros((N,N),np.uint8)
for _ in range(420):
    x,y=rng.integers(0,N,2)
    if not road[y,x] or skip[y,x]: continue
    k=rng.random();a=np.deg2rad(rng.choice([39.6,129.6])+rng.normal(0,3))
    if k<.28:
        w,h=rng.uniform(.8,2)/px,rng.uniform(2,9)/px;m=np.zeros((N,N),np.uint8);cv2.fillPoly(m,[cv2.boxPoints(((float(x),float(y)),(w,h),np.degrees(a))).astype(np.int32)],1);m=(m>0)&road&~skip;A[m]*=rng.choice([.72,.82,1.18])
    elif k<.55: cv2.circle(cr,(int(x),int(y)),int(.31/px),2,-1);cv2.circle(cr,(int(x),int(y)),int(.31/px),3,1)
    else:
        q=np.array([x,y],float);pts=[q.copy()]
        for _ in range(26): a+=rng.normal(0,.42);q=q+np.array([np.cos(a),np.sin(a)])*rng.uniform(4,11);pts.append(q.copy())
        cv2.polylines(cr,[np.array(pts).astype(np.int32)],False,1,1,cv2.LINE_4)
A[(cr==1)&road]*=.62;A[cr==2]=np.array([.20,.19,.18])*(.8+.4*fine[cr==2][:,None]);A[cr==3]*=.5
wear=(nz(.5,2,9)>.34);W_=np.array([.68,.68,.66],np.float32)
def paint(m,c=W_): m=m&wear;A[m]=A[m]*.15+np.array(c,np.float32)*.85
# 縁石と白線
cur=(~road)&(do<.17);A[cur]=np.array([.50,.49,.47])*(1+(fine[cur][:,None]-.5)*.3);A[(~road)&(do>=.17)&(do<.21)]*=.6
wide=cv2.dilate((cv2.resize(dr,(1024,1024))>2.6).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(27,27)));wide=cv2.resize(wide,(N,N),interpolation=cv2.INTER_NEAREST)>0
paint(road&wide&~skip&(np.abs(dr-.55)<.075))
tr=C2==3;tu=gx*.8443+gz*.5358;paint(tr&(np.abs(dr-3.7)<.07)&((tu%8)<5))
# 北口通り（線路沿い）の中央線
nr=(C2==0)&(Q<-14.5)&(Q>-26);paint(nr&(np.abs(Q+20.2)<.07)&((U%9)<5.5)&(U>-175))
def strip(cx,cy,ax,ay,L_,w,st=.9):  # 横断歩道 中心px 向き(進行) 長さ 幅
    x=(cx-1040)*G;z=(cy-690)*G;n=np.hypot(ax,ay);ax/=n;ay/=n;a=(gx-x)*ax+(gz-z)*ay;b=-(gx-x)*ay+(gz-z)*ax;m=(np.abs(a)<L_/2)&(np.abs(b)<w/2);return m,a,b
for cx,cy,ax,ay,l,w in [(820,1190,.55,-.84,30,4),(772,1165,.84,.54,16,4),(868,1225,.84,.54,15,4),(715,355,.8,.6,16,4),(880,425,-.5,.86,11,4),(1105,668,-.64,.77,13,4),(1010,980,.9,.45,12,3.5),(905,833,.8,.6,12,3.5),(965,990,.5,.86,10,3.5),(480,455,.6,-.8,9,3),(735,640,0,1,8,3)]:
    m,a,b=strip(cx,cy,ax,ay,l,w);m&=road;paint(m&((a%.9)<.45))
    for s in (1,-1): pass
# タクシープール（北口）
tx=poly([(872,422),(905,412),(960,412),(992,440),(998,480),(985,500),(948,502),(905,470)])&road;put(tx,(.25,.155,.13));m,a,b=strip(945,455,.77,.64,30,16);paint(tx&((np.abs(a%2.9)<.10)|(np.abs(b)<.06)))
# 駐車場の線
lot=C2==2;dl=di(lot);paint(lot&(dl<4.6)&(dl>.3)&((U%2.5)<.09)&(np.abs(Q%40)<34))
# 線路
rail=(Q>-11.9)&(Q<11.5)&(U>-230)&(U<230)&((np.abs(Q)<6.4)|(U>-68)&(U<98)|(np.abs(Q)<9));rail&=(U>-260)
put(rail,(.285,.255,.225));A[rail]*=(.62+.76*nz(.10,1,12))[rail][:,None]
paint(poly([(700,350),(705,345)]))
# 点字ブロック（駅前）
ty=side&(np.abs(do-1.9)<.15)&(np.hypot(gx,gz-20)<75);A[ty]=np.array([.50,.38,.10])*(.8+.4*fine[ty][:,None])
# ガム・汚れ、建物ぎわの汚れ
B2=cv2.resize(B,(N,N),interpolation=cv2.INTER_LINEAR);db=cv2.distanceTransform((B2==0).astype(np.uint8),cv2.DIST_L2,5)*px;A*=(1-.28*np.exp(-db/.5))[...,None]
g=np.zeros((N,N),np.uint8)
for _ in range(9000):
    x,y=rng.integers(0,N,2)
    if side[y,x] or skip[y,x]: cv2.circle(g,(int(x),int(y)),0,1,-1)
A[g>0]*=.62
out=np.clip(A,0,1)**(1/2.2)*255;cv2.imwrite('g/ground.webp',out[...,::-1].astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,91])
cv2.imwrite('/tmp/gs.jpg',cv2.resize(out[...,::-1].astype(np.uint8),(1400,1400),interpolation=cv2.INTER_AREA))
# 歩けるところ 0.3026m/マス
D=cv2.distanceTransform((B==0).astype(np.uint8),cv2.DIST_L2,5)*G
rr=(L==0)|(L==3);dd=cv2.distanceTransform((~rr).astype(np.uint8),cv2.DIST_L2,5)*G;sk=cv2.resize(skip.astype(np.uint8),(W,H),interpolation=cv2.INTER_NEAREST)>0
xx,yy=np.meshgrid((np.arange(W)+X0-1040)*G,(np.arange(H)+Y0-690)*G);qq=-xx*.6376+yy*.7704
wk=(((~rr)&(dd<4.5)&(L==1))|sk|(L==4)|(L==6)|((~rr)&(L==1)&(np.hypot(xx-0,yy-45)<40)))&(D>.7)&((qq>12.5)|(qq<-14))&(dd>.4*(~sk))
np.save('src/walk.npy',wk.astype(np.uint8));np.save('src/roadm.npy',rr.astype(np.uint8));cv2.imwrite('/tmp/w.png',wk.astype(np.uint8)*255);print(W,H)

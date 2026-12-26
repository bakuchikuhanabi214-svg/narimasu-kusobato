import cv2,numpy as np,json
a=cv2.imread('src/mapN.png');b=cv2.imread('src/mapS.png')
S=np.zeros((532+792,1521,3),np.uint8);S[:792]=a;S[700:1324]=b[168:792]
# N用のヘッダ除去は範囲外
cv2.imwrite('src/map.png',S)
x0,x1,y0,y1=330,1480,100,1312
M=S[y0:y1,x0:x1].astype(int);K=3
def near(c,t):return (np.abs(M-np.array(c)).max(2)<=t).astype(np.uint8)
bl=near((201,208,217),4)|near((171,182,196),5)
bd=near((184,194,205),0)
lab=cv2.connectedComponentsWithStats(bl,connectivity=4)
out=[]
for i in range(1,lab[0]):
    if lab[2][i,4]<110: continue
    m=(lab[1]==i).astype(np.uint8);m=cv2.copyMakeBorder(m,30,30,30,30,cv2.BORDER_CONSTANT)
    k=cv2.getStructuringElement(cv2.MORPH_RECT,(3,3))
    c=cv2.findContours(cv2.dilate(m,k),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0];c=max(c,key=cv2.contourArea)
    f=np.zeros_like(m);cv2.drawContours(f,[c],-1,1,-1)
    kk=min(15,max(3,int(lab[2][i,4]**.5*.35)|1));f=cv2.morphologyEx(f,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_RECT,(kk,kk)));f=cv2.morphologyEx(f,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    cs=cv2.findContours(f,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]
    for c in cs:
        ar=cv2.contourArea(c)
        if ar<140: continue
        p=cv2.approxPolyDP(c,2.6,True)[:,0]-30
        r=cv2.minAreaRect(c)
        if ar>.84*r[1][0]*r[1][1]: p=cv2.boxPoints(r)-30
        if len(p)<3: continue
        out.append([[round((x+x0-1040)*.3026,2),round((y+y0-690)*.3026,2)] for x,y in p.tolist()])
json.dump(out,open('src/bld.json','w'))
V=S[y0:y1,x0:x1].copy();rng=np.random.default_rng(1)
for i,p in enumerate(out):
    q=(np.array(p)/.3026+[1040-x0,690-y0]).astype(np.int32);cv2.polylines(V,[q],True,rng.integers(0,200,3).tolist(),2);cv2.putText(V,str(i),tuple(int(v) for v in q.mean(0)-[8,-4]),0,.45,(0,0,255),1)
print(len(out));cv2.imwrite('src/v.png',cv2.resize(V,None,fx=1.35,fy=1.35))

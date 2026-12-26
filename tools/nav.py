import numpy as np,json,cv2,random,math
from city import P,gy,US
G=.3026;w=np.load('src/walk.npy').astype(np.uint8);H=np.load('src/H.npy');rng=random.Random(2)
h2=cv2.resize(H,(w.shape[1],w.shape[0]),interpolation=cv2.INTER_NEAREST);ys,xs=np.mgrid[0:w.shape[0],0:w.shape[1]];X=(xs-710)*G;Z=(ys-590)*G
U=X*.7704+Z*.6376;S=-X*.6376+Z*.7704;t=np.clip((U+175)/80,0,1);g=np.where(S>-12,0,-3*t*t*(3-2*t));w[h2>g+.4]=0
w=cv2.erode(w,np.ones((2,2),np.uint8));pt=np.argwhere(w>0).tolist();rng.shuffle(pt);N=[];cell={}
for j,i in pt:
    x,z=(i-710)*G,(j-590)*G;k=(int(x//5),int(z//5))
    if any(math.dist((x,z),N[q][:2])<4.2 for a in(-1,0,1) for b in(-1,0,1) for q in cell.get((k[0]+a,k[1]+b),[])): continue
    if math.hypot(x+30,z-40)>190: continue
    cell.setdefault(k,[]).append(len(N));N.append((x,z,gy(x,z)))
E=[[] for _ in N]
for a in range(len(N)):
    for b in range(a+1,len(N)):
        d=math.dist(N[a][:2],N[b][:2])
        if d<8.2:
            k=int(d/.25)+1
            if all(w[int(round((N[a][1]+(N[b][1]-N[a][1])*q/k)/G+590)),int(round((N[a][0]+(N[b][0]-N[a][0])*q/k)/G+710))] for q in range(k+1)): E[a].append(b);E[b].append(a)
# デッキの上
D=[]
for px,py in((1062,664),(1085,682),(1078,640),(1098,655),(1092,612),(1112,625),(1108,585),(1128,598),(1112,560),(1134,575)): x,z=P(px,py);D.append(len(N));N.append((x,z,4.5));E.append([])
for a in D:
    for b in D:
        if a<b and math.dist(N[a][:2],N[b][:2])<13: E[a].append(b);E[b].append(a)
# つながりの小さいかたまりを捨てる
seen={};
for a in range(len(N)):
    if a in seen: continue
    st=[a];c=[a];seen[a]=a
    while st:
        q=st.pop()
        for b in E[q]:
            if b not in seen: seen[b]=a;st.append(b);c.append(b)
    if len(c)<6:
        for q in c: seen[q]=-1
keep=[a for a in range(len(N)) if seen[a]>=0];m={a:i for i,a in enumerate(keep)}
json.dump(dict(n=[[round(v,2) for v in N[a]] for a in keep],e=[[m[b] for b in E[a]] for a in keep]),open('g/nav.json','w'),separators=(',',':'));print(len(keep),sum(len(e) for e in E)/2)

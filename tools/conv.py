import bpy,numpy as np,glob,json,cv2,os
from mathutils import Matrix
KB=['Pelvis','Spine','Spine1','Spine2','Neck','Head']+[s+' '+n for s in 'LR' for n in ('Clavicle','UpperArm','Forearm','Hand','Thigh','Calf','Foot','Toe0')]
PAR={'Pelvis':None,'Spine':'Pelvis','Spine1':'Spine','Spine2':'Spine1','Neck':'Spine2','Head':'Neck'}
for s in 'LR': PAR.update({s+' Clavicle':'Neck',s+' UpperArm':s+' Clavicle',s+' Forearm':s+' UpperArm',s+' Hand':s+' Forearm',s+' Thigh':'Pelvis',s+' Calf':s+' Thigh',s+' Foot':s+' Calf',s+' Toe0':s+' Foot'})
KI={k:i for i,k in enumerate(KB)}
from PIL import Image
def rd(f): a=np.array(Image.open(f));return a[...,[2,1,0,3]] if a.shape[2]==4 else a[...,::-1]
def imp(f): bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=f)
YUP=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
def rot(m): r=np.array(m)[:3,:3];return r/np.linalg.norm(r,axis=0)
def anim(f):
    imp(f+'.fbx');o=[x for x in bpy.data.objects if x.type=='ARMATURE'][0];a,b=map(int,bpy.data.actions[0].frame_range);R=[];P=[]
    for t in range(a,b+1):
        if t>620: break
        bpy.context.scene.frame_set(t);R.append([YUP@rot(o.matrix_world@o.pose.bones['Bip01 '+k].matrix) for k in KB]);P.append(YUP@np.array((o.matrix_world@o.pose.bones['Bip01 Pelvis'].matrix).translation))
    return np.array(R),np.array(P)
def ortho(R): u,_,v=np.linalg.svd(R);return u@v
def loop(R,P,n,st,ln,x):   # stから ln フレームを n コマに、x フレームで重ねてループ
    out=[];op=[]
    for i in range(n):
        t=i/n*ln;w=max(0,1-t/x) if x else 0;f=lambda A,q:A[int(q)]*(1-q%1)+A[min(len(A)-1,int(q)+1)]*(q%1)
        r=f(R,st+t);p=f(P,st+t)
        if w: r=r*(1-w)+f(R,st+t+ln)*w;p=p*(1-w)+f(P,st+t+ln)*w
        out.append(ortho(r));op.append(p)
    return np.array(out),np.array(op)
def inplace(P): P=P.copy();n=len(P)-1;d=(P[-1]-P[0])/n;d[1]=0;P-=np.arange(n+1)[:,None]*d;P[:,[0,2]]-=P[:,[0,2]].mean(0);return P
CL={}
for g in 'mf':
    W,WP=anim(g+'_walk_neutral_01');TX,TP=anim(g+'_cell_phone_textmessage');I,IP=anim(g+'_idle_waiting_01');D,DP=anim(g+'_idle_dust_01');A,AP=anim(g+'_gestic_talk_angry_01');U,UP=anim(g+'_run_neutral_01')
    c={};sp=(np.linalg.norm((WP[-1]-WP[0])[[0,2]])/(len(WP)-1)*30,np.linalg.norm((UP[-1]-UP[0])[[0,2]])/(len(UP)-1)*30)
    c['walk']=loop(W,inplace(WP),24,0,len(W)-1,0);c['run']=loop(U,inplace(UP),16,0,len(U)-1,0)
    s=len(TX)//2;c['phone']=loop(TX,TP,20,s,60,15);c['idle']=loop(I,IP,30,60,120,30);c['dust']=loop(D,DP,44,5,min(150,len(D)-8),0);c['angry']=loop(A,AP,40,90,110,20)
    R=c['walk'][0].copy();q=c['phone'][0][5];up=[KI[k] for k in KB if any(z in k for z in('Clav','Arm','arm','Hand','Neck','Head'))]
    for f in range(24):
        M=R[f,KI['Spine2']]@q[KI['Spine2']].T
        for b in up: R[f,b]=M@q[b]
    c['twalk']=(R,c['walk'][1]);CL[g]=(c,sp,(len(W)-1)/30,(len(U)-1)/30);print(g,sp,len(TX),len(I),len(D),len(A))
ORD=['walk','twalk','idle','phone','dust','angry','run']
CAST=[('Business_Male_01','salary'),('Business_Male_02','biz'),('Business_Male_07','hage'),('Business_Female_03','ol'),('Female_Adult_05','shufu'),('Female_Adult_09','obasan'),('Female_Adult_03','gal'),('Female_Adult_02','joshi'),('Male_Adult_13','ojisan'),('Male_Adult_05','ojii'),('Male_Adult_10','jersey'),('Police_Male_03','police'),('Chef_Female_01','chef'),('Construction_Male_08','genba')]
meta={'clips':[], 'sp':{g:[*CL[g][1],CL[g][2],CL[g][3]] for g in 'mf'},'ch':[],'nb':len(KB)};o0=0
for k in ORD: n=len(CL['m'][0][k][0]);meta['clips'].append([k,o0,n]);o0+=n
blob=bytearray()
def put(a):
    while len(blob)%4: blob.append(0)
    p=len(blob);blob.extend(a.tobytes());return p
for d,name in CAST:
    g='f' if 'Female' in d else 'm';imp(f'{d}/{d}.fbx');arm=[x for x in bpy.data.objects if x.type=='ARMATURE'][0];ms=[x for x in bpy.data.objects if x.type=='MESH'];ob=ms[0];assert len(ms)==1,ms
    for m in ob.modifiers[:]: ob.modifiers.remove(m)
    bpy.context.view_layer.objects.active=ob
    LO={}
    for TG in (800,3000):
        for m in ob.modifiers[:]: ob.modifiers.remove(m)
        nt=sum(len(p.vertices)-2 for p in ob.data.polygons);dm=ob.modifiers.new('d','DECIMATE');dm.ratio=min(1,TG/nt);dm.use_collapse_triangulate=True
        ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
        mw=np.array(ob.matrix_world);V=np.array([v.co for v in me.vertices]);V=(V@mw[:3,:3].T+mw[:3,3])@YUP.T
        gn=[x.name.replace('Bip01 ','') for x in ob.vertex_groups]
        def kb(n):
            if n in KI: return KI[n]
            if 'Finger' in n: return KI[n[0]+' Hand']
            return KI['Head'] if n not in ('Bip01',) else 0
        gm=[kb(n) for n in gn];SI=np.zeros((len(V),4),np.uint8);SW=np.zeros((len(V),4),np.uint8)
        for i,v in enumerate(me.vertices):
            w={}
            for q in v.groups: w[gm[q.group]]=w.get(gm[q.group],0)+q.weight
            t=sorted(w.items(),key=lambda z:-z[1])[:4];s=sum(z[1] for z in t) or 1
            for j,(b,x) in enumerate(t): SI[i,j]=b;SW[i,j]=round(x/s*255)
            SW[i,0]=255-int(SW[i,1:].sum())
        uv=me.uv_layers.active.data;mats=[m.name for m in me.materials];key={};vs=[];idx=[]
        N=np.array([l[:] for l in (x.vector for x in me.corner_normals)])@np.linalg.inv(mw[:3,:3])@YUP.T;N=np.nan_to_num(N);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-6)
        for t in me.loop_triangles:
            mn=mats[t.material_index];qx,qy=(0,0) if 'body' in mn else ((0,1) if 'opacity' in mn else (1,0))
            for l,vi in zip(t.loops,t.vertices):
                u,v=uv[l].uv;u=u%1 if not 0<=u<=1 else u;v=v%1 if not 0<=v<=1 else v;U=((qx+.004+u*.992)/2,(qy+.004+(1-v)*.992)/2);n=N[l];k=(vi,round(U[0]*4096),round(U[1]*4096),round(n[0]*6),round(n[1]*6),round(n[2]*6))
                if k not in key: key[k]=len(vs);vs.append((vi,U,n))
                idx.append(key[k])
        vi=np.array([x[0] for x in vs]);P=np.round(V[vi]/2.2*32767).astype(np.int16);P=np.c_[P,np.zeros(len(P),np.int16)];UVq=np.round(np.clip([x[1] for x in vs],0,1)*65535).astype(np.uint16);Nq=np.round(np.c_[[x[2] for x in vs],np.zeros(len(vs))]*127).astype(np.int8)
        if TG==800: LO=dict(v2=len(vs),i2=len(idx),p2=put(P),nn2=put(Nq),u2=put(UVq),si2=put(SI[vi]),sw2=put(SW[vi]),ix2=put(np.array(idx,np.uint16)))
    # 骨: 休め姿勢
    ab={b.name.replace('Bip01 ',''):arm.matrix_world@b.matrix_local for b in arm.data.bones};RR={k:YUP@rot(ab[k]) for k in KB};RP={k:YUP@np.array(ab[k].translation) for k in KB}
    F=np.zeros((o0,len(KB),3,4));fi=0;c=CL[g][0];hs=RP['Pelvis'][1]/ .895
    for k in ORD:
        R,PP=c[k]
        for f in range(len(R)):
            gp={}
            for b in KB:
                r=R[f,KI[b]];pa=PAR[b]
                gp[b]=PP[f]*np.array([1,1,1])*hs if pa is None else gp[pa]+R[f,KI[pa]]@RR[pa].T@(RP[b]-RP[pa])
                S=r@RR[b].T;F[fi,KI[b],:,:3]=S;F[fi,KI[b],:,3]=gp[b]-S@RP[b]
            # 足の高さを合わせる
            lo=min((F[fi,KI[s+' Toe0']]@np.r_[RP[s+' Toe0'],1])[1]-RP[s+' Toe0'][1] for s in 'LR');lo2=min((F[fi,KI[s+' Foot']]@np.r_[RP[s+' Foot'],1])[1]-RP[s+' Foot'][1] for s in 'LR')
            if k!='run': F[fi,:,1,3]-=min(lo,lo2)
            fi+=1
    im=np.zeros((1024,1024,4),np.uint8);im[...,3]=255
    def tex(p):
        fs=[x for x in glob.glob(f'{d}/*_{p}_color*.tga')]
        return cv2.resize(rd(fs[0]),(512,512),interpolation=cv2.INTER_AREA) if fs else None
    for p,(y,x) in {'body':(0,0),'head':(0,512),'opacity':(512,0)}.items():
        t=tex(p)
        if t is None: continue
        if p=='opacity' and t.shape[2]==4: im[y:y+512,x:x+512]=t
        else: im[y:y+512,x:x+512,:3]=t[...,:3]
    cv2.imwrite(f'../g/p/{name}.webp',im,[cv2.IMWRITE_WEBP_QUALITY,84])
    hd=V[:,1].max();meta['ch'].append(dict(n=name,g=g,v=len(vs),i=len(idx),h=round(float(hd),3),p=put(P),nn=put(Nq),u=put(UVq),si=put(SI[vi]),sw=put(SW[vi]),ix=put(np.array(idx,np.uint16)),a=put(F.astype(np.float16)),fr=o0,**LO));print(name,len(vs),len(idx)//3,hd,mats)
json.dump(meta,open('../g/p/people.json','w'));open('../g/p/people.bin','wb').write(blob);print(len(blob),meta['clips'],meta['sp'])

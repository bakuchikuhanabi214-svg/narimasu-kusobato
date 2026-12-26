import numpy as np,cv2,json
from PIL import Image,ImageDraw,ImageFont
S=512;rng=np.random.default_rng(4)
def nz(n,o=4,seed=0,ax=1,ay=1):
    g=np.random.default_rng(seed);a=np.zeros((S,S),np.float32);k=1;t=0
    for _ in range(o):
        r=g.random((max(1,int(n*ay)),max(1,int(n*ax))),np.float32);r=np.pad(r,3,mode='wrap');h,w=r.shape;b=cv2.resize(r,(int(S*w/(w-6)),int(S*h/(h-6))),interpolation=cv2.INTER_CUBIC);y=int(3*S/(h-6));x=int(3*S/(w-6));a+=k*b[y:y+S,x:x+S];t+=k;k*=.55;n*=2
    return a/t
yy,xx=np.mgrid[0:S,0:S];L=[]
def add(v,tint=(1,1,1)): L.append(np.clip(v if v.ndim==3 else v[...,None]*np.array(tint),0,1))
def tiles(w,h,off,g,var,seed,grout=.62):
    r=yy//h;x=(xx+(r%2)*off)%S;c=x//w;rr=np.random.default_rng(seed).normal(1,var,(S//h+1,S//w+1));v=rr[r,c];ex=np.minimum(x%w,w-1-x%w);ey=np.minimum(yy%h,h-1-yy%h);e=np.minimum(ex,ey);v=v*.86;v[e<g]=grout
    hi=(yy%h==int(g))&(e>=g);v[hi]*=1.07;lo=(h-1-yy%h==int(g))&(e>=g);v[lo]*=.9;return v*(.95+.1*nz(6,4,seed))
add(tiles(16,8,8,1,.045,1,.70),(1,.985,.96))            #0 45二丁 ベージュ
add(tiles(16,16,0,1,.03,2,.72))                          #1 白タイル
add(tiles(32,8,16,1,.10,3,.52),(1,.93,.88))              #2 れんが調
add(.80+.16*(nz(60,2,4)-.5)+.12*(nz(4,4,5)-.5))          #3 吹き付け
v=.78+.22*(nz(3,6,6)-.5);v[(yy%256<2)|(xx%256<2)]*=.72
for cx in(64,192,320,448):
    for cy in(64,192,320,448): v[np.hypot(xx-cx,yy-cy)<4]*=.62
add(v)                                                    #4 打ちっぱなし
add((.80+.13*np.cos(xx/S*2*np.pi*32))*(.94+.1*nz(4,4,7,1,3)))  #5 角波
add(tiles(64,32,32,1,.05,8,.5)*(.85+.3*nz(12,3,9)))     #6 石張り
v=.74+.26*(nz(3,6,10)-.5);v[(xx%256<3)]*=.88;v*=1-.35*np.clip(nz(2,5,11)-.55,0,1)*3;add(v)  #7 防水
v=tiles(128,128,0,2,.05,12,.5)*(.9+.2*nz(30,2,13));add(v) #8 押さえコンクリート
r=(yy%64)/64;v=(.55+.38*np.sin(np.pi*(((xx+(yy//64%2)*32)%64)/64))**.6)*(.72+.4*r);v[(yy%64)<3]*=.4;add(v*(.93+.14*nz(10,3,14)))  #9 かわら
r=(yy%43)/43;v=(.72+.25*np.minimum(r*5,1)*(r<.82))*(.8+.4*nz(3,5,15,1,16));v[r>.82]=.18;add(v,(1,.97,.94))  #10 木のルーバー
r=(yy%32)/32;add((.62+.3*np.sin(r*np.pi)**.5)*(.93+.12*nz(4,4,16)))  #11 シャッター
v=tiles(51,51,0,1,.05,17,.6);add(v*(.94+.12*nz(5,4,18)),(1,.97,.93)) #12 デッキ床
v=.85+.1*(nz(3,4,19,1,4)-.5);v[(xx%256<2)|(yy%128<2)]=.5;add(v)       #13 金属パネル
v=nz(70,2,20);v=.35+.75*v;add(v)                          #14 バラスト
v=.70+.18*(nz(90,2,21)-.5)+.1*(nz(5,3,22)-.5);add(v)      #15 アスファルト・無地
out=(np.concatenate(L,0)*255).astype(np.uint8);cv2.imwrite('g/tiles.webp',out[...,::-1],[cv2.IMWRITE_WEBP_QUALITY,80]);json.dump([L[i].mean((0,1)).tolist() for i in range(16)],open('src/tmean.json','w'))
# ---- 看板
F='/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc';FS='/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
W,H=2048,3072;I=Image.new('RGB',(W,H),(60,60,60));d=ImageDraw.Draw(I);J={'h':[],'v':[],'s':[],'x':{}}
def fnt(z,ser=0): return ImageFont.truetype(FS if ser else F,z,index=0)
def text(box,t,c,ser=0,mx=.8,stroke=None):
    x,y,w,h=box;z=int(h*mx)
    while z>6 and d.textlength(t,font=fnt(z,ser))>w*.92: z-=1
    d.text((x+w/2,y+h/2),t,font=fnt(z,ser),fill=c,anchor='mm',**({'stroke_width':max(2,z//14),'stroke_fill':stroke} if stroke else {}))
HS=[('ハトバーガー','いつでも焼きたて',(196,30,28),(255,255,255)),('牛丼 くるっぽ','並盛 390円',(236,120,20),(255,255,255)),('成増薬局','処方せん受付',(255,255,255),(20,130,70)),('居酒屋 とりあえず','生ビール 299円',(28,24,22),(250,220,150)),('カラオケ ハミング','B1〜5F',(120,30,140),(255,240,80)),('不動産のポッポ','賃貸・売買',(20,110,70),(255,255,255)),('ラーメン 成増軒','味噌・醤油・とんこつ',(200,30,20),(255,225,60)),('歯科クリニック','3F',(245,250,252),(30,110,190)),('100円市場 ひゃくや','',(230,60,110),(255,255,255)),('やきとり ともぐい','全品均一',(250,205,30),(190,20,20)),('珈琲 とまり木','COFFEE & TOAST',(66,40,26),(240,222,190)),('ドラッグ マメ','くすり・化粧品',(255,215,20),(20,60,160)),('学習塾 羽ばたき','合格実績多数',(20,50,130),(255,255,255)),('クリーニング しみぬき堂','鳥のフンもおまかせ',(80,180,225),(255,255,255)),('回転寿司 くちばし','一皿 110円',(170,24,30),(255,255,255)),('パチンコ 大当たり会館','本日開店',(20,20,60),(255,210,40)),('美容室 トサカ','CUT ¥3,300',(240,236,230),(40,40,40)),('ゲームセンター ピコ','2F メダル',(20,150,150),(255,255,120)),('とんかつ 羽衣','ロース定食',(245,238,220),(120,30,20)),('そば処 なります庵','手打ち',(40,60,50),(250,245,225)),('携帯 ピジョン','機種変更',(235,80,30),(255,255,255)),('書店 つばさ','2F・3F',(30,90,60),(255,250,230)),('コンビニ ポッポマート','24時間営業',(250,250,250),(230,90,20)),('整体 首コリ院','60分 2,980円',(255,240,120),(200,40,40)),('ファミレス すずめ亭','ドリンクバー',(180,30,40),(255,240,200)),('中華 成増飯店','餃子',(190,20,20),(255,220,90)),('古着 ムクドリ','買取中',(60,60,70),(230,230,120)),('眼鏡のタカ','検眼無料',(20,60,120),(255,255,255)),('まんが喫茶 巣ごもり','24H',(240,150,20),(40,20,0)),('銀行 ATM','成増支店',(15,80,150),(255,255,255)),('花屋 つぼみ','',(245,245,238),(200,60,120)),('スーパー ハトヤス','24時間営業',(20,80,175),(255,255,255)),('質 買取','ブランド・金',(240,235,40),(200,20,20)),('靴のカルガモ','全品セール',(230,40,50),(255,255,255)),('税理士事務所','4F',(235,235,235),(60,60,70)),('ハト ニ エサヲ ヤラナイデ','板橋区民一同',(255,255,255),(200,20,20))]
for i,(a,b,bg,fg) in enumerate(HS):
    x,y=(i%4)*512,(i//4)*128;d.rectangle((x,y,x+511,y+127),fill=bg);dk=tuple(int(c*.8) for c in bg);d.rectangle((x,y+118,x+511,y+127),fill=dk)
    if b: text((x+10,y+2,492,82),a,fg);text((x+10,y+80,492,40),b,fg,0,.7)
    else: text((x+10,y+6,492,112),a,fg)
    J['h'].append([x+1,y+1,510,126])
VS=[('歯科',(245,250,252),(30,110,190)),('麻雀',(20,90,50),(255,230,80)),('カラオケ',(210,30,110),(255,255,255)),('居酒屋',(190,25,20),(255,255,255)),('整骨院',(255,255,255),(30,150,80)),('まんが',(245,160,20),(30,20,10)),('英会話',(20,70,170),(255,255,255)),('不動産',(20,120,70),(255,255,255)),('やきとり',(25,22,20),(255,120,40)),('質',(245,230,40),(200,20,20)),('ラーメン',(200,30,20),(255,225,60)),('薬',(255,255,255),(210,30,40)),('サウナ',(60,30,110),(255,230,120)),('学習塾',(250,250,250),(20,50,140)),('美容室',(35,35,40),(240,240,240)),('焼肉',(30,20,18),(240,60,30)),('碁会所',(236,228,205),(40,30,20)),('ホテル',(20,40,90),(255,240,190)),('眼科',(240,248,255),(20,90,170)),('占い',(80,20,110),(255,220,255)),('スナック',(150,20,80),(255,230,200))]
for i,(t,bg,fg) in enumerate(VS):
    x,y=i*97,1152;d.rectangle((x,y,x+95,y+511),fill=bg);n=len(t);z=min(84,int(470/n));sp=min(z*1.25,500/n)
    for j,c in enumerate(t): d.text((x+48,y+256+(j-(n-1)/2)*sp),'｜' if c=='ー' else c,font=fnt(z),fill=fg,anchor='mm')
    J['v'].append([x+1,y+1,94,510])
# 店先（奥行きのある絵）
def shop(i,k):
    x,y=(i%4)*512,1664+(i//4)*256;g=np.random.default_rng(100+i);im=Image.new('RGB',(512,256),(30,28,26));q=ImageDraw.Draw(im)
    if k=='shut':
        for r in range(0,256,7): c=int(118+22*np.sin(r));q.rectangle((0,r,511,r+5),fill=(c,c+2,c)); q.line((0,r+6,511,r+6),fill=(70,72,70))
        q.rectangle((0,0,511,14),fill=(90,90,88));q.text((256,120),'テナント募集',font=fnt(44),fill=(180,40,30),anchor='mm') if i%2 else None
    else:
        base={'conv':(236,238,232),'cafe':(120,82,50),'food':(170,120,70),'drug':(225,228,232),'cloth':(205,190,170),'pach':(200,170,220)}[k];cv=np.zeros((256,512,3),np.float32);Y,Xx=np.mgrid[0:256,0:512];cv[:]=np.array(base)*.75;cv*= (1.05-.55*(Y/256))[...,None]
        im=Image.fromarray(np.clip(cv,0,255).astype(np.uint8));q=ImageDraw.Draw(im)
        for lx in range(20,500,80): q.rectangle((lx,14,lx+52,20),fill=(255,252,238))
        if k in('conv','drug'):
            for sy in range(70,230,26):
                q.rectangle((0,sy+21,511,sy+24),fill=(190,190,190))
                for sx in range(0,512,int(g.integers(7,11))): c=g.integers(50,235,3);c=tuple(int(v*.55+c.mean()*.45) for v in c);h=int(g.integers(10,20));q.rectangle((sx,sy+21-h,sx+7,sy+20),fill=c)
        elif k=='cloth':
            for sx in range(20,500,14): c=tuple(int(v) for v in g.integers(50,220,3));h=int(g.integers(60,95));q.rectangle((sx,95,sx+11,95+h),fill=c)
            q.line((10,94,500,94),fill=(60,60,60),width=3)
        elif k=='pach':
            for sx in range(8,500,38):
                c=tuple(int(v) for v in g.integers(90,255,3));q.rectangle((sx,70,sx+32,190),fill=(30,30,40));q.ellipse((sx+4,80,sx+28,106),fill=c);q.rectangle((sx+4,116,sx+28,150),fill=tuple(255-v//2 for v in c))
        else:
            for sx in range(24,480,86): q.rectangle((sx,168,sx+60,174),fill=(70,44,26));q.rectangle((sx+27,174,sx+33,230),fill=(50,32,20));q.ellipse((sx+20,56,sx+40,74),fill=(255,226,160));q.line((sx+30,0,sx+30,56),fill=(20,20,20))
            for _ in range(5): sx=int(g.integers(20,470));c=tuple(int(v) for v in g.integers(30,130,3));q.ellipse((sx+4,112,sx+24,134),fill=(150,110,85));q.rounded_rectangle((sx-3,134,sx+31,190),8,fill=c)
        im=Image.blend(im,Image.new('RGB',im.size,(40,58,72)),.16);q=ImageDraw.Draw(im)
        for s in range(0,513,128): q.rectangle((s-3,0,s+3,255),fill=(70,72,74))
        q.rectangle((0,0,511,8),fill=(60,62,64));q.rectangle((0,228,511,255),fill=(84,84,82))
        for _ in range(5): sx=int(g.integers(8,460));sy=int(g.integers(120,170));q.rectangle((sx,sy,sx+34,sy+46),fill=tuple(int(v) for v in g.integers(150,255,3)));q.rectangle((sx+4,sy+5,sx+30,sy+16),fill=tuple(int(v) for v in g.integers(20,200,3)))
        if k=='food':
            for s in range(130,380,62): q.rectangle((s,10,s+56,66),fill=(150,26,22));q.text((s+28,38),'やきとり麺処'[(s-130)//62],font=fnt(38,1),fill=(245,235,215),anchor='mm')
    I.paste(im,(x,y));J['s'].append([x+1,y+1,510,254])
for i,k in enumerate(['conv','cafe','food','shut','drug','cloth','food','pach','conv','cafe','shut','food','drug','cafe','cloth','food']): shop(i,k)
def sp(n,box,bg,fg,lines,ser=0):
    x,y,w,h=box;d.rectangle((x,y,x+w-1,y+h-1),fill=bg);k=len(lines);yy0=y
    tot=sum(l[1] for l in lines)
    for t,f in lines: hh=h*f/tot;text((x+w*.03,yy0,w*.94,hh),t,fg,ser,.78);yy0+=hh
    J['x'][n]=[x+1,y+1,w-2,h-2]
y=2688
sp('south',(0,y,1024,128),(88,62,44),(250,250,248),[('成 増 駅 南 口',2.2),('NARIMASU STATION SOUTH',1)])
sp('north',(1024,y,1024,128),(24,60,130),(255,255,255),[('成 増 駅  北 口',2.2),('NARIMASU STATION NORTH',1)])
sp('arch',(0,y+128,1024,128),(214,40,60),(255,255,255),[('な り ま す ス キ ッ プ 村',1)])
sp('act',(1024,y+128,512,128),(206,176,136),(70,66,64),[('ACT',2.4),('HALL',1)],1)
sp('hato',(1536,y+128,512,128),(200,24,34),(255,255,255),[('ハトヤス',2.2),('スーパー 24時間営業',1)])
sp('alies',(0,y+256,256,128),(112,92,72),(245,240,230),[('アリエス',1)])
sp('koban',(256,y+256,256,128),(240,240,240),(20,50,120),[('交 番',1)])
sp('taxi',(512,y+256,256,128),(250,205,40),(20,20,20),[('TAXI',1)])
sp('metro',(768,y+256,512,128),(20,90,150),(255,255,255),[('地下鉄成増駅',1)])
sp('fune',(1280,y+256,384,128),(255,255,255),(200,20,20),[('ハトのフン',1),('注意',1.4)])
x0=1664;d.rectangle((x0,y+256,2047,3071),fill=(30,120,60));text((x0,y+256,384,128),'川越街道',(255,255,255));J['x']['kaido']=[x0+1,y+257,382,126]
I.save('g/signs.webp',quality=86);json.dump(J,open('src/signs.json','w'));I.resize((1000,1500)).save('/tmp/si.png')

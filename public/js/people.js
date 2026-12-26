// 成増の人々：骨の動きを焼いた画像から再生し、フンの付き方も1人ずつ変える
import { T, V3, LIGHT, SHADE, SHFS, SQ, clamp, rnd, loadImg, gy } from './world.js';
export const KIND = { salary: { y: 9800 }, biz: { y: 12800 }, hage: { y: 30000, sp: 1 }, ol: { y: 14800 }, shufu: { y: 6800 }, obasan: { y: 7800 }, gal: { y: 5800 }, joshi: { y: 6400 }, ojisan: { y: 5400 }, ojii: { y: 4800 }, jersey: { y: 3800 }, police: { y: 50000, sp: 1 }, chef: { y: 18000, sp: 1 }, genba: { y: 8800 } };
const MIX = ['salary', 'salary', 'salary', 'biz', 'biz', 'hage', 'ol', 'ol', 'shufu', 'shufu', 'obasan', 'gal', 'joshi', 'joshi', 'ojisan', 'ojisan', 'ojii', 'jersey', 'genba'];
const CAP = 56, NEAR = 16, LOD = 24;
export class People {
  constructor(W) { this.W = W; this.L = []; this.t = {}; }
  async load(tick) {
    const M = this.M = await fetch('p/people3.json').then(r => r.json()), B = await fetch('p/people3.bin').then(r => r.arrayBuffer()); tick(); this.clip = Object.fromEntries(M.clips.map(c => [c[0], { o: c[1], n: c[2] }])); this.dur = { twalk: 1.2, walk: 1.2, idle: 4, phone: 2, dust: 2.9, angry: 3.4, run: .74 };
    const I = await Promise.all(M.ch.map(c => loadImg(`p/${c.n}.webp`).then(i => (tick(), i))));
    await this.W.ready; // 光と影の準備が済んでから人を作る（先に作ると描画に失敗して見えなくなる）
    M.ch.forEach((c, k) => {
      const geo = (q, n) => { const g = new T.InstancedBufferGeometry(), at = (n, A, off, s, nz) => g.setAttribute(n, new T.BufferAttribute(new A(B, off, c['v' + q] * s), s, nz)); at('position', Int16Array, c['p' + q], 4, true); at('normal', Int8Array, c['nn' + q], 4, true); at('uv', Uint16Array, c['u' + q], 2, true); at('si', Uint8Array, c['si' + q], 4, false); at('sw', Uint8Array, c['sw' + q], 4, true); g.setIndex(new T.BufferAttribute(new Uint16Array(B, c['ix' + q], c['i' + q]), 1)); g.instanceCount = 0; return g; }, base = [geo(''), geo('2')];
      const mk = (body, cap) => { const g = base[body], g2 = new T.InstancedBufferGeometry(); for (const k in base[1].attributes) if (!k.startsWith('i')) g2.setAttribute(k, base[1].attributes[k]); g2.setIndex(base[1].index); g2.instanceCount = 0; const o = { g, g2, cap, n: 0, s: 0 }; for (const [n, k] of [['iA', 'A'], ['iB', 'F'], ['iC', 'S'], ['iD', 'Q']]) { const b = o[k] = new T.InstancedBufferAttribute(new Float32Array(cap * 4), 4); b.setUsage(T.DynamicDrawUsage); g.setAttribute(n, b); g2.setAttribute(n, b); } return o; }, sets = [mk(0, NEAR), mk(1, CAP)];
      const bt = new T.DataTexture(Float32Array.from(new Uint16Array(B, c.a, c.fr * M.nb * 12), T.DataUtils.fromHalfFloat), M.nb * 3, c.fr, T.RGBAFormat, T.FloatType); bt.needsUpdate = true; const u = { bt: { value: bt }, m: { value: this.W.tex(I[k]) } };
      const sk = `uniform sampler2D bt;attribute vec4 si,sw,iA,iB,iC,iD;mat4 bm(float i,float f){int x=int(i+.5)*3,y=int(f+.5);vec4 a=texelFetch(bt,ivec2(x,y),0),b=texelFetch(bt,ivec2(x+1,y),0),c=texelFetch(bt,ivec2(x+2,y),0);return mat4(a.x,b.x,c.x,0.,a.y,b.y,c.y,0.,a.z,b.z,c.z,0.,a.w,b.w,c.w,1.);}
mat4 sk(float f){return bm(si.x,f)*sw.x+bm(si.y,f)*sw.y+bm(si.z,f)*sw.z+bm(si.w,f)*sw.w;}${SQ}`, body = `vec3 o=position.xyz*2.2;mat4 S=sk(iB.x);if(iB.z>.01)S=S*(1.-iB.z)+sk(iB.y)*iB.z;vec3 p=(S*vec4(o,1.)).xyz;float c=cos(iA.w),s=sin(iA.w);p*=iB.w;p=vec3(p.x*c+p.z*s,p.y,-p.x*s+p.z*c)+iA.xyz;`;
      const mat = this.W.mat(`varying vec3 vP,vN,vO;varying vec2 vU;varying vec4 vQ,vD;${sk}void main(){${body}vec3 n=mat3(S)*normal;n=vec3(n.x*c+n.z*s,n.y,-n.x*s+n.z*c);vP=p;vN=n;vO=o;vU=uv;vQ=iC;vD=iD;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`,
        `uniform sampler2D m;varying vec3 vP,vN,vO;varying vec2 vU;varying vec4 vQ,vD;
float fu(vec3 c,float r,float age){vec3 d=vO-c;float an=atan(d.x,d.z),k=.78+.5*ns(vec2(an*2.2+c.z*9.,c.x*31.));float l=length(d*vec3(1.,d.y<0.?.85:1.,1.));float b=smoothstep(r*k+.006,r*k-.006,l);
float w=an*c.y*1.9,i=floor(w),j=h1(vec2(i,floor(c.z*50.)+3.)),x=abs(fract(w)-.5),len=r*.7+age*.30*j*j,dy=-d.y;float tp=clamp(dy/max(len,.01),0.,1.),hd=step(length(d.xz),r*1.5);float dr=smoothstep(.30,.22,x+.16*tp)*step(0.,dy)*smoothstep(len,len-.02,dy)*hd*step(.35,j);return max(b,dr);}
void main(){vec4 t=texture2D(m,vU);if(t.a<.42)discard;vec3 a=pow(t.rgb,vec3(1.75))*.92,n=normalize(vN);a=mix(a,a*vD.rgb,vD.a);float gl=.0;float f=0.;if(vQ.x>.5)f=fu(vec3(vQ.y,vQ.z,0.),.085+.03*min(vQ.x,4.),vQ.w);if(vQ.x>1.5)f=max(f,fu(vec3(-vQ.y*.8-.05,vQ.z-.16,.05),.10,vQ.w));if(vQ.x>2.5)f=max(f,fu(vec3(.02,vQ.z-.30,.12),.13,vQ.w));
if(f>.02){float k=fbm(vO.xy*17.+vO.z*9.);a=mix(a,mix(vec3(.84,.84,.79),vec3(.17,.19,.10),smoothstep(.60,.72,k)*.85),f);gl=f;n=normalize(n+(vec3(ns(vO.xy*26.),ns(vO.yz*26.),ns(vO.zx*26.))-.5)*.55*f);}
vec3 V=normalize(cameraPosition-vP),R=reflect(-V,n);float s=max(0.,dot(n,SUN)),q=sun(vP,n);vec3 A=max(gli(vP),vec3(.03));float sk=max(0.,dot(n,SUN)*.8+.2);a=a*1.15+.012;vec3 c=a*((A+.10)*(.85+.42*n.y)*1.45+SC*mix(s,sk,.35)*q/3.14159);c+=(A+.12)*pow(1.-max(0.,dot(n,V)),3.)*.6;c+=SC*pow(max(0.,dot(R,SUN)),mix(18.,90.,gl))*(.03+gl*.5)*q;gl_FragColor=vec4(fin(fog(c,vP)),1.);}`, {}, u);
const shm = this.W.mat(`varying vec3 vP;${sk}void main(){${body}p=sq(p,iA.y);vP=p;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`, SHFS, SHADE, u);
      for (const o of sets) { const me = new T.Mesh(o.g, mat), sh = new T.Mesh(o.g2, shm); me.frustumCulled = sh.frustumCulled = false; me.renderOrder = 1; sh.renderOrder = 3; this.W.scene.add(me, sh); } this.t[c.n] = { c, sets, h: c.h, sp: M.sp[c.g] };
    });
    this.umbrella();
  }
  umbrella() {
    const P = [], N = [], K = 8, f = (a, r, y) => [Math.cos(a) * r, y, Math.sin(a) * r]; const tri = (a, b, c) => { const n = new V3(...b).sub(new V3(...a)).cross(new V3(...c).sub(new V3(...a))).normalize(); for (const v of [a, b, c]) { P.push(...v); N.push(n.x, n.y, n.z); } };
    const R = [[0, .30], [.22, .27], [.42, .18], [.56, .02]]; for (let i = 0; i < K; i++) { const a = i / K * 6.283, b = (i + 1) / K * 6.283; for (let j = 0; j < 3; j++) { const [r0, y0] = R[j], [r1, y1] = R[j + 1]; tri(f(b, r0, y0), f(a, r1, y1), f(a, r0, y0)); tri(f(b, r0, y0), f(b, r1, y1), f(a, r1, y1)); } } for (let i = 0; i < 4; i++) { const a = i / 4 * 6.283, b = (i + 1) / 4 * 6.283; tri(f(b, .012, -.8), f(a, .012, -.8), f(a, .012, .3)); tri(f(b, .012, -.8), f(a, .012, .3), f(b, .012, .3)); }
    const g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); const A = new T.InstancedBufferAttribute(new Float32Array(320), 4), B = new T.InstancedBufferAttribute(new Float32Array(320), 4); g.setAttribute('iA', A); g.setAttribute('iB', B); g.instanceCount = 0; const vs = m => `attribute vec4 iA,iB;varying vec3 vP,vN;varying vec4 vC;varying vec3 vO;${SQ}void main(){vec3 p=position;p.xz*=iA.w;vO=p;p+=iA.xyz;${m ? 'p=sq(p,iB.w);' : ''}vP=p;vN=normal;vC=iB;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`;
    const m = new T.Mesh(g, this.W.mat(vs(0), `varying vec3 vP,vN,vO;varying vec4 vC;void main(){vec3 n=normalize(vN);if(!gl_FrontFacing)n=-n;float s=abs(dot(n,SUN))*sun(vP,n*2.);vec3 a=vO.y<-.03?vec3(.1):vC.rgb;float f=vC.a;vec3 c=a*(max(gli(vP),vec3(.05))*1.2+SC*s*.8/3.14);gl_FragColor=vec4(fin(fog(c,vP)),1.);}`, { side: T.DoubleSide })), s = new T.Mesh(g, this.W.mat(vs(1), SHFS, SHADE)); m.frustumCulled = s.frustumCulled = false; s.renderOrder = 3; this.W.scene.add(m, s); this.um = { g, A, B };
  }
  // ---- 歩かせる
  spawn(kind, near, far, at) {
    const N = this.W.nav, c = near || { x: -20, z: 20 }; let i; for (let k = 0; k < 60; k++) { i = Math.random() * N.n.length | 0; const [x, z] = N.n[i], d = Math.hypot(x - c.x, z - c.z); if (N.e[i].length && d < (far || 82) * Math.sqrt(Math.random()) + 6 && (!at || d > at) && (k > 40 || !this.L.some(o => Math.hypot(o.x - x, o.z - z) < 1.1))) break; }
    const [x, z, y] = N.n[i], t = this.t[kind], st = Math.random() < .8 ? (Math.random() < .34 ? 'twalk' : 'walk') : Math.random() < .5 ? 'phone' : 'idle';
    const p = { k: kind, x, y, z, ry: rnd(6.28), n: i, to: -1, pv: -1, st, sc: rnd(1.16, 1.26), v: rnd(.95, 1.45), ph: Math.random(), cl: st, ot: null, tr: 0, spl: 0, sx: 0, sy: 0, age: 0, tm: 0, um: 0, base: st, h: t.h, tint: [rnd(.62, 1.08), rnd(.62, 1.08), rnd(.66, 1.1), kind === 'police' || kind === 'genba' || kind === 'chef' ? 0 : .3], id: Math.random() * 1e6 | 0, ucol: [[.78, .82, .84], [.03, .03, .04], [.05, .09, .25], [.5, .05, .06], [.75, .75, .78]][Math.random() * 5 | 0] }; p.h *= p.sc; this.next(p); this.L.push(p); return p;
  }
  fill(n) { this.L = []; for (let i = 0; i < n; i++) this.spawn(MIX[i % MIX.length]); }
  next(p) { const N = this.W.nav, e = N.e[p.n]; if (!e.length) { p.to = -1; return; } let b = e[0], bs = -9; for (const q of e) { if (q === p.pv && e.length > 1) continue; const [x, z] = N.n[q], s = Math.cos(Math.atan2(x - p.x, z - p.z) - p.ry) + Math.random() * .9; if (s > bs) { bs = s; b = q; } } p.pv = p.n; p.to = b; }
  set(p, st, cl = st) { if (p.cl !== cl) { p.ot = [p.cl, p.ph]; p.tr = 1; p.cl = cl; p.ph = 0; } p.st = st; p.tm = 0; }
  step(dt, bird) {
    const N = this.W.nav, D = this.dur;
    for (const p of this.L) {
      p.tm += dt; p.age += dt; let v = 0;
      if (p.st === 'walk' || p.st === 'twalk') v = p.v; else if (p.st === 'run') v = 3.1;
      if (v) { if (p.to < 0) this.next(p); if (p.to >= 0) { const [tx, tz, ty] = N.n[p.to], o = (p.id % 7 - 3) * .16, dx = tx + o - p.x, dz = tz - o - p.z, d = Math.hypot(dx, dz); if (d < .5) { p.n = p.to; this.next(p); } else { const a = Math.atan2(dx, dz); let q = a - p.ry; q = Math.atan2(Math.sin(q), Math.cos(q)); p.ry += clamp(q, -dt * 4, dt * 4); const m = Math.max(0, Math.cos(q)); p.x += Math.sin(p.ry) * v * m * dt; p.z += Math.cos(p.ry) * v * m * dt; p.y += clamp(ty - p.y, -dt * 2, dt * 2); } } p.vx = Math.sin(p.ry) * v; p.vz = Math.cos(p.ry) * v; } else p.vx = p.vz = 0;
      const sp = this.t[p.k].sp; p.ph += dt / D[p.cl] * (p.cl === 'walk' || p.cl === 'twalk' ? p.v / sp[0] * 1.02 : p.cl === 'run' ? 3.1 / sp[1] : 1); if (p.tr > 0) p.tr = Math.max(0, p.tr - dt * 4);
      if (p.st === 'dust' && p.ph >= .98) { this.set(p, 'angry'); if (bird) p.ry = Math.atan2(bird.x - p.x, bird.z - p.z); } else if (p.st === 'angry' && p.tm > 3.3) this.set(p, 'run'); else if (p.st === 'run' && p.tm > (p.rl || 4)) this.set(p, 'walk'); if (p.um > 0 && p.um < 1) p.um = Math.min(1, p.um + dt * 5);
    }
  }
  splat(p, sx, sy) { p.spl++; p.sx = sx; p.sy = sy; p.age = 0; p.um = 0; this.set(p, 'dust'); p.ph = 0; }
  draw(cam) {
    const C = this.clip, f = cam.getWorldDirection(new V3()), cp = cam.position; for (const k in this.t) for (const o of this.t[k].sets) o.n = o.s = 0; let un = 0;
    // 近い順の3段階：細かい体、軽い体と影、軽い体だけ
    for (const p of this.L) { const dx = p.x - cp.x, dy = p.y + 1 - cp.y, dz = p.z - cp.z, d = Math.hypot(dx, dy, dz); p.band = d > 230 || (d > 6 && (dx * f.x + dy * f.y + dz * f.z) / d < .25) ? 9 : d < LOD ? 0 : d < 58 ? 1 : 2; }
    for (let band = 0; band < 3; band++) {
      if (band === 2) for (const k in this.t) this.t[k].sets[1].s = this.t[k].sets[1].n;
      for (const p of this.L) {
        if (p.band !== band) continue; const t = this.t[p.k]; let o = t.sets[band ? 1 : 0]; if (o.n >= o.cap) o = t.sets[1]; if (o.n >= o.cap) continue; const i = o.n++ * 4, c = C[p.cl], q = (p.ph % 1 + 1) % 1 * c.n, one = p.cl === 'dust', a = q | 0; let fa = c.o + a, fb = c.o + (one ? Math.min(c.n - 1, a + 1) : (a + 1) % c.n), m = q - a; if (p.tr > 0 && p.ot) { const w = C[p.ot[0]]; fb = fa; fa = w.o + Math.min(w.n - 1, (p.ot[1] % 1) * w.n | 0); m = 1 - p.tr; }
        const A = o.A.array, F = o.F.array, S = o.S.array, Q = o.Q.array; A[i] = p.x; A[i + 1] = p.y; A[i + 2] = p.z; A[i + 3] = p.ry; F[i] = fa; F[i + 1] = fb; F[i + 2] = m; F[i + 3] = p.sc; S[i] = p.spl; S[i + 1] = p.sx; S[i + 2] = p.sy; S[i + 3] = Math.min(1.6, p.age * 1.4); Q[i] = p.tint[0]; Q[i + 1] = p.tint[1]; Q[i + 2] = p.tint[2]; Q[i + 3] = p.tint[3];
        if (p.um > 0 && un < 80) { this.um.A.setXYZW(un, p.x + Math.sin(p.ry) * .1, p.y + p.h + .12, p.z + Math.cos(p.ry) * .1, .2 + .8 * p.um); this.um.B.setXYZW(un, ...p.ucol, p.y); un++; }
      }
    }
    for (const k in this.t) this.t[k].sets.forEach((o, j) => { o.g.instanceCount = o.n; o.g2.instanceCount = j ? o.s : o.n; for (const b of [o.A, o.F, o.S, o.Q]) { b.clearUpdateRanges(); b.addUpdateRange(0, o.n * 4); b.needsUpdate = o.n > 0; } }); this.um.g.instanceCount = un; this.um.A.needsUpdate = this.um.B.needsUpdate = true;
  }
}

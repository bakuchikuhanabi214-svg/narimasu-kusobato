// 全国ランキング。サーバーのない所（Claude の中など）では使わない。送るのは端末ごとの乱数・名前・金額だけ
export const has = () => /(^|\.)(emojiclash\.com|workers\.dev)$|^localhost$/.test(location.hostname);
let me = { id: '', n: '' }; try { me = Object.assign(me, JSON.parse(localStorage.getItem('kusobato-rank') || '{}')); } catch {}
if (!/^[a-z0-9]{16,40}$/.test(me.id)) { me.id = [...crypto.getRandomValues(new Uint8Array(12))].map(x => x.toString(16).padStart(2, '0')).join(''); }
const keep = () => { try { localStorage.setItem('kusobato-rank', JSON.stringify(me)); } catch {} };
export const name = () => me.n;
const ask = async (u, o) => { const c = new AbortController(), t = setTimeout(() => c.abort(), 12000); try { const r = await fetch(u, { ...o, signal: c.signal }); return await r.json(); } catch { return { e: 'net' }; } finally { clearTimeout(t); } };
export const top = () => ask(`/api/score?b=all&id=${me.id}`);
export async function send(p, n = me.n) { const r = await ask('/api/score', { method: 'POST', body: JSON.stringify({ b: 'all', id: me.id, n, p }) }); if (!r.e) { me.n = r.me ? r.me.n : n; keep(); } return r; }

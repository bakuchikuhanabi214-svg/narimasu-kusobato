# 成増クソバト

鳩になって夕方の成増駅前を飛び、通行人にフンを落として被害総額を競う100秒の3Dバカゲー。Three.js 製。日本語・英語・クメール語。

- `public/` ゲーム本体（まとめる作業は不要。このまま動く）
- `worker.js` 全国ランキング（Cloudflare Workers + Durable Objects。端末ごとの乱数・名前・被害総額・日時だけを保存）
- `tools/` 街・地面・光・人物のデータを作った Python。素材の置き場所は作った環境のままなので、参考用

`npx wrangler deploy` で公開。

## クレジット
- 地図：© OpenStreetMap contributors（ODbL）
- 人物・動き：Microsoft Rocketbox（MIT、`public/p/ROCKETBOX_LICENSE.txt`）
- Three.js（MIT）

店名・人物は架空です。

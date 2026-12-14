# -*- coding: utf-8 -*-
"""產生 girl.rdc 渲染與效能解析 HTML（圖表為內嵌 SVG，圖片在 ../img/）。
資料：../../data/passes.json、extract.json、api.json、overdraw.json（由 perf_counters.py、extract.py、api_hist.py、prep_img.py 產生）。
"""
import json, html, os
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', '..', 'data')
ld = lambda n: json.load(open(os.path.join(DATA, n), encoding='utf-8'))
passes = ld('passes.json'); ext = ld('extract.json'); api = ld('api.json'); od = ld('overdraw.json')
perf = ld('perf.json'); A = {a['eid']: a for a in perf['actions']}
CSS = open(os.path.join(HERE, 'style.css'), encoding='utf-8').read()
TOTAL = sum(p['ms'] for p in passes)
P = {p['key']: p for p in passes}


def hbar(rows, unit, fmt, highlight=None, width=1000, row_h=26, label_w=260):
    vmax = max(v for _, v, _ in rows) or 1
    plot_w = width - label_w - 90
    h = row_h * len(rows) + 30
    out = [f'<svg class="chart" viewBox="0 0 {width} {h}" role="img" aria-label="長條圖">']
    for i in range(5):
        x = label_w + plot_w * i / 4
        out.append(f'<line x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{h-24}" class="grid"/>')
        out.append(f'<text x="{x:.1f}" y="{h-8}" class="axis" text-anchor="middle">{fmt(vmax*i/4)}</text>')
    for i, (lab, v, tip) in enumerate(rows):
        y = i * row_h + 4
        bw = max(4, plot_w * v / vmax)
        cls = 'bar hl' if highlight and lab in highlight else 'bar'
        out.append(f'<g class="row" data-tip="{html.escape(tip)}">'
                   f'<rect x="0" y="{y-2}" width="{width}" height="{row_h}" class="hit"/>'
                   f'<text x="{label_w-8}" y="{y+row_h/2+2}" class="lab" text-anchor="end">{html.escape(lab)}</text>'
                   f'<path d="M{label_w},{y+3} h{bw-4:.1f} a4,4 0 0 1 4,4 v{row_h-14} a4,4 0 0 1 -4,4 h-{bw-4:.1f} z" class="{cls}"/>'
                   f'<text x="{label_w+bw+6:.1f}" y="{y+row_h/2+2}" class="val">{fmt(v)}{unit}</text></g>')
    out.append('</svg>')
    return '\n'.join(out)


def fig(src, cap, cls=''):
    return f'<figure class="{cls}"><img src="img/{src}.jpg" loading="lazy" alt="{html.escape(cap)}"><figcaption>{cap}</figcaption></figure>'


ms = lambda v: f'{v:.2f}'
pct = lambda v: f'{v/TOTAL*100:.1f}%'

# ---- 圖表資料 ----
order = sorted([p for p in passes if p['ms'] >= 0.03], key=lambda p: -p['ms'])
HL = {P['scene']['name'], P['ss']['name'], P['shadow']['name']}
chart_pass = hbar([(p['name'], p['ms'], f"{p['name']}：{p['ms']:.3f} ms（{pct(p['ms'])}），draw {p['draws']}、dispatch {p['dispatch']}、resolve {p['resolve']}")
                   for p in order], ' ms', ms, highlight=HL)
chart_draws = hbar(sorted([(p['name'], p['draws'], f"{p['name']}：{p['draws']} 個 draw，{p['prims']:,} 個三角形") for p in passes if p['draws'] >= 3],
                          key=lambda r: -r[1]), '', lambda v: f'{v:.0f}', highlight={P['shadow']['name'], P['ashadow']['name']})

API_LABEL = {
    'ID3D11DeviceContext1::VSSetConstantBuffers1': 'VSSetConstantBuffers1（帶 offset）',
    'ID3D11DeviceContext::DrawIndexedInstanced': 'DrawIndexedInstanced',
    'ID3D11DeviceContext::PSSetShaderResources': 'PSSetShaderResources（貼圖）',
    'ID3D11DeviceContext::VSSetConstantBuffers': 'VSSetConstantBuffers',
    'ID3D11DeviceContext::IASetVertexBuffers': 'IASetVertexBuffers',
    'ID3D11DeviceContext::IASetIndexBuffer': 'IASetIndexBuffer',
    'ID3D11DeviceContext1::PSSetConstantBuffers1': 'PSSetConstantBuffers1（帶 offset）',
    'ID3D11DeviceContext::PSSetConstantBuffers': 'PSSetConstantBuffers',
    'ID3D11DeviceContext::Map': 'Map（上傳常數）',
    'ID3D11DeviceContext::IASetInputLayout': 'IASetInputLayout',
    'ID3D11DeviceContext::PSSetSamplers': 'PSSetSamplers',
    'ID3D11DeviceContext::DrawIndexed': 'DrawIndexed',
    'ID3D11DeviceContext::PSSetShader': 'PSSetShader（換 shader）',
}
api_rows = [(API_LABEL.get(k, k.split('::')[-1]), v, f'{k}：{v} 次') for k, v in api['hist'] if k in API_LABEL]
chart_api = hbar(api_rows, '', lambda v: f'{v:.0f}', label_w=300,
                 highlight={'VSSetConstantBuffers1（帶 offset）', 'PSSetConstantBuffers1（帶 offset）'})
api_total = sum(v for _, v in api['hist'])
ndraw = sum(p['draws'] for p in passes)

# 陰影 cascade
import collections
cas = collections.defaultdict(lambda: [0, 0.0, 0])
for eid, x, y, w, h, n in ext['shadow_vp']:
    k = (int(x), int(y), int(w)); a = A[eid]
    cas[k][0] += 1; cas[k][1] += a['gpu_ms']; cas[k][2] += a['prims']
CAS_NAME = {(0, 0, 2048): '第 0 層（最近）', (2048, 0, 2048): '第 1 層', (0, 2048, 2048): '第 2 層', (2048, 2048, 2048): '第 3 層（最遠）', (0, 0, 512): '附加光（聚光燈）512²'}
cas_rows = ''.join(f'<tr><td>{CAS_NAME[k]}</td><td class="num">{v[0]}</td><td class="num">{v[2]/1000:.1f} 千</td><td class="num">{v[1]:.2f} ms</td></tr>'
                   for k, v in sorted(cas.items(), key=lambda kv: list(CAS_NAME).index(kv[0])))
chart_cas = hbar([(CAS_NAME[k], v[1], f'{CAS_NAME[k]}：{v[0]} 個 draw、{v[2]:,} 個三角形、{v[1]:.3f} ms') for k, v in sorted(cas.items(), key=lambda kv: list(CAS_NAME).index(kv[0]))],
                 ' ms', ms, highlight={'第 3 層（最遠）'}, label_w=220)

# 被擋住的 draw
sc = [a for a in perf['actions'] if 2575 <= a['eid'] <= 6082 and a['flags'] & 2]
occ = [a for a in sc if a['samples'] == 0 and a['rast'] > 0]
occ_ms = sum(a['gpu_ms'] for a in occ); occ_tri = sum(a['prims'] for a in occ)
sc_tri = sum(a['prims'] for a in sc)
sh = [a for a in perf['actions'] if 66 <= a['eid'] <= 2571 and a['flags'] & 2]
sh0 = [a for a in sh if a['samples'] == 0]
tr = [a for a in perf['actions'] if 6912 <= a['eid'] <= 7336 and a['flags'] & 2]
tr0 = [a for a in tr if a['samples'] == 0]

g = lambda e: A[e]['gpu_ms']
ao_chain = [
    ('6734', '清深度', g(6734)), ('6753', 'MSAA 深度 → 單取樣深度（PS 寫 oDepth）', g(6753)), ('6757', 'Resolve', g(6757)),
    ('6783', '顏色複製一份（Blit）', g(6783)), ('6797', '<b>GTAO 主計算</b>（半解析度 1344×756，32×32 執行緒群組）', g(6797)),
    ('6809', '水平模糊（2688×756）', g(6809)), ('6821', '垂直模糊（升回 2688×1512）', g(6821)),
    ('6842', 'AO 合成回 MSAA 顏色（全螢幕 2x MSAA）', g(6842)), ('6843', '再 Resolve 一次', g(6843)),
]
ao_rows = ''.join(f'<tr><td class="num">{e}</td><td>{t}</td><td class="num{" hot" if v > 0.5 else ""}">{v:.3f} ms</td></tr>' for e, t, v in ao_chain)
ao_total = sum(v for *_, v in ao_chain)
resolve_ms = sum(a['gpu_ms'] for a in perf['actions'] if 'Resolve' in a['name'])
copy_ms = sum(g(e) for e in (6753, 6783, 6864, 7399))
clear_ms = sum(a['gpu_ms'] for a in perf['actions'] if 'Clear' in a['name'])

T = perf['textures']
rt = [t for t in T if t['flags'] & 6]; asset = [t for t in T if not t['flags'] & 6]
rt_mb = sum(t['bytes'] for t in rt) / 2**20; asset_mb = sum(t['bytes'] for t in asset) / 2**20
big_rt = sorted(rt, key=lambda t: -t['bytes'])[:9]
rt_rows = ''.join(f'<tr><td>{html.escape(t["name"])}</td><td>{t["w"]}×{t["h"]}{" ×"+str(t["ms"])+" MSAA" if t["ms"]>1 else ""}</td><td>{t["fmt"].replace("_TYPELESS","")}</td><td class="num">{t["bytes"]/2**20:.1f} MB</td></tr>' for t in big_rt)

scale = (1920 * 1080) / (2688 * 1512)

page = f'''<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>少女前線2：一幀的渲染技術與效能拆解（RenderDoc）</title>
<style>{CSS}
.pill {{ display:inline-block; font-size:12.5px; padding:1px 8px; border-radius:10px; background:var(--surface-2); color:var(--text-2); margin-left:6px }}
td.good {{ color:#008a17; font-weight:700 }}
</style></head>
<body><main>
<p class="sub">渲染解析 · 2026-12-14 · 資料來源：RenderDoc 1.44 抓幀 <code>girl.rdc</code>（D3D11）＋重播時逐事件 GPU 計時</p>
<h1>少女前線2：一幀畫面是怎麼畫出來的，時間花在哪</h1>
<p class="sub">Unity URP（PC 版、D3D11）、輸出 1920×1080，內部以 2688×1512 渲染。量測機 RTX 3060（驅動 610.88）。貼圖名 <code>c_GrozaSR01_*</code>、<code>s_slg_*</code> 推測為《少女前線2：追放》，未證實。</p>

{fig('final', '這次分析的那一幀（最終輸出）：主角格羅扎蹲在有屋頂的平台上，後面是城市背景')}

<div class="tiles">
<div class="tile"><b>{TOTAL:.1f} ms</b><span>這一幀的 GPU 時間（重播逐事件加總）</span></div>
<div class="tile"><b>2688×1512</b><span>內部解析度：輸出的 1.4 倍，像素量 ×1.96，另加 2x MSAA、TAA</span></div>
<div class="tile"><b>{P['scene']['ms']:.1f} ms</b><span>場景不透明物（{pct(P['scene']['ms'])}），其中 {len(occ)} 個 draw 完全被擋住</span></div>
<div class="tile"><b>{g(6797):.2f} ms</b><span>單一事件最貴：GTAO 環境光遮蔽的 compute</span></div>
<div class="tile"><b>{P['shadow']['ms']+P['ashadow']['ms']:.1f} ms</b><span>陰影（{pct(P['shadow']['ms']+P['ashadow']['ms'])}），{P['shadow']['draws']+P['ashadow']['draws']} 個 draw</span></div>
<div class="tile"><b>{ndraw}</b><span>draw；整幀 API 呼叫 {api_total:,} 次（SRP Batcher 開啟）</span></div>
</div>

<nav class="toc"><b>目錄</b><ol>
<li><a href="#method">資料怎麼來的</a></li><li><a href="#overview">一幀的時間花在哪</a></li>
<li><a href="#res">解析度：1.4 倍＋MSAA＋TAA</a></li><li><a href="#shadow">陰影</a></li>
<li><a href="#scene">主 pass：場景與 overdraw</a></li><li><a href="#char">主 pass：角色與描邊</a></li>
<li><a href="#ao">GTAO 與 MSAA 搬運鏈</a></li><li><a href="#taa">半透明與 TAA</a></li>
<li><a href="#post">Bloom 與合成</a></li><li><a href="#cpu">CPU 端：SRP Batcher</a></li>
<li><a href="#mem">記憶體</a></li><li><a href="#opt">優化建議（依效益排序）</a></li>
<li><a href="#learn">值得借鏡的做法</a></li><li><a href="#super1">對 Super1 的啟示</a></li></ol></nav>

<h2 id="method">1. 資料怎麼來的</h2>
<table>
<tr><th>項目</th><th>做法</th></tr>
<tr><td>抓幀</td><td>RenderDoc 1.44，D3D11，1920×1080，2026-11-30 抓取（771 MB）</td></tr>
<tr><td>GPU 時間</td><td>RenderDoc 內建 Python 的 <code>FetchCounters</code>：<code>EventGPUDuration</code> 量 3 次取中位數，另取 SamplesPassed、PS／VS／CS 呼叫數、光柵化三角形數</td></tr>
<tr><td>pass 分段</td><td>依 RT、viewport、shader 切換分段（Unity 的 D3D11 版沒有留 debug marker）；GTAO 的名字來自 compute shader 資源名 <code>GTAOComputeShader.GTAOMain</code></td></tr>
<tr><td>overdraw</td><td>RenderDoc 的 Quad Overdraw 疊圖，存成浮點 EXR 後上色</td></tr>
<tr><td>腳本</td><td><code>report/tools/</code>：<code>perf_counters.py</code>、<code>extract.py</code>、<code>api_hist.py</code>、<code>passes.py</code>、<code>prep_img.py</code>、<code>gen_html.py</code></td></tr>
</table>
<div class="note warn"><b>使用限制</b>：重播時 GPU 是一個事件一個事件量，事件之間會排空管線，加總會比遊戲實際執行時長；小 draw 特別會被高估。<b>比例</b>比絕對值可靠。另外這是 PC 版，手機版的設定（解析度、陰影、AO）很可能不同。</div>

<h2 id="overview">2. 一幀的時間花在哪</h2>
<p>依 pass 分段（滑鼠移到長條上看細節）。橘色是三大項：場景不透明物、GTAO 那一串、主光陰影，合計 {pct(P['scene']['ms']+P['ss']['ms']+P['shadow']['ms'])}。</p>
{chart_pass}

<table>
<tr><th>順序</th><th>Pass</th><th>事件</th><th>畫到哪裡</th><th class="num">draw</th><th class="num">GPU</th><th class="num">佔比</th></tr>
<tr><td>1</td><td>主光陰影（4 層 cascade）</td><td>66–2191</td><td>4096² 圖集，每層 2048²</td><td class="num">{P['shadow']['draws']}</td><td class="num">{P['shadow']['ms']:.2f} ms</td><td class="num">{pct(P['shadow']['ms'])}</td></tr>
<tr><td>2</td><td>附加光陰影</td><td>2192–2571</td><td>512²（一盞聚光燈）</td><td class="num">{P['ashadow']['draws']}</td><td class="num">{P['ashadow']['ms']:.2f} ms</td><td class="num">{pct(P['ashadow']['ms'])}</td></tr>
<tr><td>3</td><td>調色 LUT 烘焙</td><td>2572</td><td>1024×32</td><td class="num">1</td><td class="num">{P['lut']['ms']:.3f} ms</td><td class="num">{pct(P['lut']['ms'])}</td></tr>
<tr><td>4</td><td>主 pass：場景不透明</td><td>2577–6082</td><td>2688×1512，2x MSAA，RT0 HDR 顏色＋RT1 法線</td><td class="num">{P['scene']['draws']}</td><td class="num hot">{P['scene']['ms']:.2f} ms</td><td class="num">{pct(P['scene']['ms'])}</td></tr>
<tr><td>5</td><td>主 pass：角色本體</td><td>6083–6534</td><td>同上</td><td class="num">{P['char']['draws']}</td><td class="num">{P['char']['ms']:.2f} ms</td><td class="num">{pct(P['char']['ms'])}</td></tr>
<tr><td>6</td><td>主 pass：角色描邊</td><td>6549–6712</td><td>同上</td><td class="num">{P['outline']['draws']}</td><td class="num">{P['outline']['ms']:.2f} ms</td><td class="num">{pct(P['outline']['ms'])}</td></tr>
<tr><td>7</td><td>天空（最後畫）</td><td>6729</td><td>同上</td><td class="num">1</td><td class="num">{P['sky']['ms']:.3f} ms</td><td class="num">{pct(P['sky']['ms'])}</td></tr>
<tr><td>8</td><td>Resolve 顏色、法線</td><td>6730–6731</td><td></td><td class="num">0</td><td class="num">{P['resolve1']['ms']:.2f} ms</td><td class="num">{pct(P['resolve1']['ms'])}</td></tr>
<tr><td>9</td><td>深度複製＋GTAO＋AO 合成</td><td>6734–6864</td><td>半尺寸計算、全尺寸合成</td><td class="num">{P['ss']['draws']}＋3 dispatch</td><td class="num hot">{P['ss']['ms']:.2f} ms</td><td class="num">{pct(P['ss']['ms'])}</td></tr>
<tr><td>10</td><td>半透明</td><td>6912–7336</td><td>2688×1512 MSAA</td><td class="num">{P['trans']['draws']}</td><td class="num">{P['trans']['ms']:.2f} ms</td><td class="num">{pct(P['trans']['ms'])}</td></tr>
<tr><td>11</td><td>Resolve＋TAA</td><td>7337–7399</td><td>HistoryBuffers</td><td class="num">{P['taa']['draws']}</td><td class="num">{P['taa']['ms']:.2f} ms</td><td class="num">{pct(P['taa']['ms'])}</td></tr>
<tr><td>12</td><td>Bloom</td><td>7420–7532</td><td>1344 → 84 → 672</td><td class="num">{P['bloom']['draws']}</td><td class="num">{P['bloom']['ms']:.2f} ms</td><td class="num">{pct(P['bloom']['ms'])}</td></tr>
<tr><td>13</td><td>合成（縮回 1080p＋Bloom＋暗角＋LUT）</td><td>7558</td><td>1920×1080</td><td class="num">1</td><td class="num">{P['comp']['ms']:.2f} ms</td><td class="num">{pct(P['comp']['ms'])}</td></tr>
<tr><td>14</td><td>UI、輸出</td><td>7581–7616</td><td>1920×1080</td><td class="num">3</td><td class="num">{P['ui']['ms']+P['blit']['ms']:.2f} ms</td><td class="num">{pct(P['ui']['ms']+P['blit']['ms'])}</td></tr>
</table>

<h3>draw 數分布</h3>
<p>陰影（主光＋附加光）{P['shadow']['draws']+P['ashadow']['draws']} 個 draw，佔 {(P['shadow']['draws']+P['ashadow']['draws'])/ndraw*100:.0f}%，幾乎和場景本體一樣多。</p>
{chart_draws}

<h2 id="res">3. 解析度：1.4 倍超取樣＋2x MSAA＋TAA</h2>
<div class="grid2">
{fig('with_outline', '主 pass 結束時的 HDR 顏色（2688×1512、2x MSAA）')}
{fig('normal', 'RT1：主 pass 同時寫出的八面體編碼法線，給 GTAO 用')}
</div>
<p>主畫面以 <b>2688×1512</b> 渲染（URP Render Scale 1.4），像素量是 1080p 的 <b>1.96 倍</b>；上面再疊 <b>2x MSAA</b>，後面又有 <b>TAA</b>。等於三種抗鋸齒同時開：</p>
<table>
<tr><th>抗鋸齒</th><th>證據</th><th>成本</th></tr>
<tr><td>超取樣 1.4 倍</td><td>主 RT 2688×1512，最後在合成時縮回 1920×1080</td><td>所有「每像素」成本 ×1.96：場景著色、GTAO、TAA、Resolve、複製</td></tr>
<tr><td>2x MSAA</td><td><code>TempBuffer 37</code>（R16G16B16A16）與深度都是 2 取樣；SamplesPassed ≈ PS 呼叫數 ×2</td><td>顏色＋深度 124 MB；6 次 Resolve 共 {resolve_ms:.2f} ms</td></tr>
<tr><td>TAA</td><td>事件 7361：讀上一幀 <code>HistoryBuffers</code>，5 點鄰域算平均與標準差做 variance clipping，再銳化</td><td>{g(7361)+g(7378)+g(7399):.2f} ms</td></tr>
</table>
<div class="note warn"><b>看法</b>：1.4 倍超取樣是最大的單一旋鈕。粗估「跟解析度成正比」的工作（場景著色、GTAO、TAA、Resolve、複製）約 13～15 ms，降回 1.0 倍會乘上 {scale:.2f}，<b>約可省 5～7 ms</b>（估算，沒有實測）。這看起來是 PC 的高畫質設定，TAA 已經在做時間累積，MSAA 和超取樣可以二選一或都關。</div>
<div class="note">訂正舊文件：<code>docs/girl_rdc_toon_bloom.md</code> 的 Unity 重建用了 4x MSAA，這次從貼圖的 <code>msSamp</code> 讀到遊戲是 <b>2x</b>。</div>

<h2 id="shadow">4. 陰影：{P['shadow']['ms']+P['ashadow']['ms']:.1f} ms、{P['shadow']['draws']+P['ashadow']['draws']} 個 draw</h2>
<div class="grid2">
{fig('shadow_main', '主光陰影圖集 4096²（紅線分隔 4 層 cascade，左上最近、右下最遠）')}
<div>
<table>
<tr><th>層</th><th class="num">draw</th><th class="num">三角形</th><th class="num">GPU</th></tr>
{cas_rows}
</table>
{chart_cas}
</div>
</div>
<p>由近到遠 draw 數是 24 → 32 → 112 → <b>232</b>。越遠的層涵蓋越大的範圍，城市背景的建築、管線、鐵架全部畫進去，第 3 層一層就佔陰影時間的一半。</p>
<table>
<tr><th>觀察</th><th>數據</th><th>意義</th></tr>
<tr><td>場景用了 lightmap＋<b>shadowmask</b></td><td>場景 shader 同時綁 <code>Lightmap-0_comp_shadowmask</code> 和 <code>_MainLightShadowmap</code></td><td>這是 Unity 的 <b>Distance Shadowmask</b>：陰影距離內的靜態物件仍然每幀畫即時陰影。改成 Shadowmask 模式，靜態物件就不用進陰影圖，只剩角色和動態物件</td></tr>
<tr><td>小物件也投影</td><td>{sum(1 for x in ext['shadow_vp'] if x[5]//3 < 300)} / {len(ext['shadow_vp'])} 個陰影 draw 不到 300 個三角形</td><td>小物件的影子在遠層只有幾個 texel，可關投影</td></tr>
<tr><td>畫了但沒寫進任何 texel</td><td>{len(sh0)} 個陰影 draw 的 SamplesPassed = 0，{sum(a['gpu_ms'] for a in sh0):.2f} ms</td><td>完全被別的投影物擋住（或範圍外），白畫</td></tr>
<tr><td>聚光燈陰影 512² 要 {P['ashadow']['ms']:.2f} ms</td><td>{P['ashadow']['draws']} 個 draw、{P['ashadow']['prims']/1000:.0f} 千個三角形</td><td>圖很小但頂點量大，是頂點瓶頸；燈和場景都不動，可以只在角色移動時更新或烘焙</td></tr>
</table>
<p>角色本身的陰影：主角在第 0、1 層各畫一次（見舊文件 2 節「角色陰影 39 個 draw」），佔陰影的比例不高。</p>

<h2 id="scene">5. 主 pass：場景不透明物 {P['scene']['ms']:.2f} ms</h2>
<div class="grid2">
{fig('scene_only', '場景畫完、角色還沒畫（事件 6082）')}
{fig('od_all', f"Quad overdraw（整個主 pass）：平均 {od['od_all']['mean']:.1f}、中位數 {od['od_all']['p50']:.0f}、前 10% 達 {od['od_all']['p90']:.0f} 次以上")}
</div>
<p>場景 {P['scene']['draws']} 個 draw，其中 384 個用同一個 PS（5165），佔 5.8 ms。這個 shader 每個 draw 綁 <b>10 張貼圖</b>：反射探針、lightmap、shadowmask、兩張陰影圖、底色／法線／<code>smoe</code>（smoothness、metallic、AO、emission 打包），加上 <code>rain_normal_02</code>、<code>rain_mask</code>（<b>下雨的地面濕潤與漣漪</b>是寫在通用場景 shader 裡）。</p>

<h3>最大的浪費：{len(occ)} 個 draw 完全被擋住</h3>
<table>
<tr><th>項目</th><th class="num">數值</th></tr>
<tr><td>場景 draw 中 SamplesPassed = 0、但有三角形進光柵化（在視錐內、被前面擋住）</td><td class="num hot">{len(occ)} / {len(sc)}（{len(occ)/len(sc)*100:.0f}%）</td></tr>
<tr><td>這些 draw 的三角形</td><td class="num">{occ_tri/1000:.1f} 千（場景的 {occ_tri/sc_tri*100:.0f}%）</td></tr>
<tr><td>這些 draw 的 GPU 時間</td><td class="num hot">{occ_ms:.2f} ms（場景 pass 的 {occ_ms/P['scene']['ms']*100:.0f}%）</td></tr>
<tr><td>半透明 draw 中完全沒畫出來的</td><td class="num">{len(tr0)} / {len(tr)}</td></tr>
</table>
<p>大多是 <code>s_slg_rooftop03</code>（70 個）、<code>building_g07／g08</code>、<code>StreetBuilding</code> 等背景建築的零件。鏡頭被角色和右邊的牆擋住大半，背後的城市還是整套送出去。Unity 的視錐剔除有做（只有 9 個 draw 完全在畫面外），但<b>沒有遮擋剔除</b>，或是 Occlusion Culling 沒烘、沒涵蓋這些物件。</p>

<h3>Overdraw</h3>
<p>{od['od_all']['ge5']*100:.0f}% 的像素被 shade 5 次以上、{od['od_all']['ge8']*100:.0f}% 在 8 次以上。熱點在兩處：</p>
<ul>
<li><b>遠景建築和植物</b>：細碎的網格疊在一起，quad 效率差（一個 2×2 quad 只覆蓋到 1～2 個像素也要算 4 個）。</li>
<li><b>角色頭髮、外套</b>：頭髮一片一片畫，每片後面再跟一個寫 stencil 的 draw；細三角形的 quad 浪費很明顯。</li>
</ul>
<p>沒有深度預先 pass（depth prepass）。Unity 的不透明物通常由近到遠排序，遠景的像素多半能被 early-Z 擋掉；但被擋住的 draw 仍然付了頂點與光柵化的成本（上一小節）。</p>

<h2 id="char">6. 主 pass：角色與描邊 {P['char']['ms']+P['outline']['ms']:.2f} ms</h2>
<div class="grid2">
{fig('with_char_crop', '角色本體畫完（事件 6534）')}
{fig('with_outline_crop', '描邊畫完（事件 6712）：背面外擴，頭髮是深棕色的框')}
</div>
<p>一個角色 {P['char']['draws']} 個本體 draw＋{P['outline']['draws']} 個描邊 draw、{(P['char']['prims']+P['outline']['prims'])/1000:.0f} 千個三角形，共 {P['char']['ms']+P['outline']['ms']:.2f} ms（{pct(P['char']['ms']+P['outline']['ms'])}）。最貴的是外套（6286，關背面剔除的雙面材質，{g(6286):.2f} ms）和身體（6083，{g(6083):.2f} ms）。</p>
<p>渲染技術（PBR 打底＋Ramp 色帶、臉部 SDF 陰影、頭髮天使環、平滑法線描邊）已在 <code>docs/girl_rdc_toon_bloom.md</code> 詳細拆解並在 Unity 重建驗證，這裡只看成本：</p>
<table>
<tr><th>做法</th><th>成本面的意義</th></tr>
<tr><td>描邊用「同一網格再畫一次、剔除正面」</td><td>{P['outline']['draws']} 個 draw、{P['outline']['prims']/1000:.0f} 千三角形，但只有 {P['outline']['ps']/1000:.0f} 千次 PS（外圈很細），{P['outline']['ms']:.2f} ms。頂點成本為主</td></tr>
<tr><td>描邊也寫法線到 RT1</td><td>GTAO 不會在描邊處算錯，免一個額外 pass</td></tr>
<tr><td>臉用 SDF 貼圖，不吃法線</td><td>省掉臉部的法線貼圖與複雜光照</td></tr>
<tr><td>天空最後畫</td><td>天空 draw 的 PS 呼叫數是 <b>0</b>：整片被擋住，幾乎不花時間</td></tr>
</table>

<h2 id="ao">7. GTAO 與 MSAA 搬運鏈：{P['ss']['ms']:.2f} ms</h2>
<div class="grid2">
{fig('cs_6797_uav0', 'GTAO 原始結果（半解析度，有雜訊）')}
{fig('cs_6821_uav0', '兩次模糊後（全解析度）')}
</div>
<table>
<tr><th class="num">事件</th><th>內容</th><th class="num">GPU</th></tr>
{ao_rows}
<tr><td></td><td><b>合計</b></td><td class="num"><b>{ao_total:.2f} ms</b></td></tr>
</table>
<p>環境光遮蔽用的是 <b>GTAO</b>（Ground Truth AO，compute shader <code>GTAOComputeShader</code>，不是 URP 內建的 SSAO），在半解析度算、兩次可分離模糊、再合成回主畫面。</p>
<div class="note warn"><b>為什麼 GTAO 要 {g(6797):.1f} ms</b>：從反組譯看，(1) 半解析度的執行緒去讀<b>全解析度</b>的深度（<code>TempBuffer 17</code>，2688×1512），每個像素展開 4 個方向、每方向多次 <code>sample_l</code>，貼圖快取命中差；(2) 執行緒群組 32×32＝1024，是 D3D11 的上限，暫存器一多 occupancy 就低。改用半解析度（或 mip 鏈）深度、8×8 群組，是常見的優化。</div>
<div class="note"><b>MSAA 的搬運代價</b>：主畫面是 MSAA，螢幕空間效果卻要單取樣的輸入，所以要 Resolve → 複製 → 算 AO → <b>合成回 MSAA 緩衝</b> → 再 Resolve。整幀 6 次 Resolve＋4 次全螢幕複製＋清除，共 {resolve_ms+copy_ms+clear_ms:.2f} ms（{pct(resolve_ms+copy_ms+clear_ms)}），全是頻寬，沒有畫出新東西。不用 MSAA（只靠 TAA）這整段幾乎都能拿掉。</div>

<h2 id="taa">8. 半透明與 TAA</h2>
<div class="grid2">
{fig('od_trans', f"半透明的 overdraw：只蓋到 {od['od_trans']['cover']*100:.0f}% 的畫面，多在遠景")}
{fig('taa_7361', 'TAA 輸出（事件 7361，寫進 HistoryBuffers0）')}
</div>
<p>半透明 {P['trans']['draws']} 個 draw、{P['trans']['ms']:.2f} ms，不貴；但其中 {len(tr0)} 個完全沒畫出像素。事件 6864 先把顏色縮成半尺寸（1344×756），應該是給半透明讀的 <code>_CameraOpaqueTexture</code>（扭曲、折射用）。</p>
<p>TAA（PS 3772）的做法：</p>
<ul>
<li><b>沒有 motion vector</b>：用深度和上一幀的相機矩陣重投影（只處理相機移動，角色自己的動作不在內）。</li>
<li>5 點十字鄰域，以 <code>1/(1+亮度)</code> 加權，算平均和標準差做 <b>variance clipping</b>（±1.5σ）。</li>
<li>用<b>上一幀深度</b>（事件 7378 把這一幀深度存起來給下一幀用）比對最小／最大深度，偵測被遮住又露出來的區域（disocclusion），這些地方加快換新。</li>
<li>第二個輸出 <code>HistoryBuffers2</code>（R16）存每個像素的「穩定度」，Bloom 的預濾會乘上它（推測用來壓住閃爍的亮點）。</li>
</ul>
<div class="note">舊文件把 7378 的 R16 圖推測成「角色遮罩」；這次對照反組譯，它只是<b>深度的複製</b>（給下一幀的 TAA 用），畫面上看起來像角色剪影是因為角色離鏡頭最近。</div>

<h2 id="post">9. Bloom 與合成：{P['bloom']['ms']+P['comp']['ms']:.2f} ms</h2>
<div class="grid3">
{fig('prefilter', 'Bloom 預濾（1344×756，亮度 ×6 顯示）')}
{fig('bloom_up', 'Bloom 升採樣到 672×376 就停（亮度 ×6）')}
{fig('final', '合成後的最終畫面')}
</div>
<p>這段寫得很省：</p>
<ul>
<li>Bloom 從半尺寸開始，降到 84×47 再升回 <b>672×376 就停</b>，合成時直接加上 1344 的預濾層補細節。8 個 draw 只要 {P['bloom']['ms']:.2f} ms。</li>
<li>調色 LUT（1024×32）每幀只烘一次（{P['lut']['ms']:.3f} ms），合成用<b>一個 uber pass</b> 做完「縮回 1080p＋Bloom＋暗角＋LogC＋內建 LUT＋美術 LUT」，{P['comp']['ms']:.2f} ms。</li>
<li>UI 只有 2 個 draw；其中一個是蓋兩層全螢幕的圖（<code>Img_Squarex4</code>），{g(7581):.2f} ms。</li>
</ul>

<h2 id="cpu">10. CPU 端：SRP Batcher 讓 draw 很便宜</h2>
<p>整幀 {api_total:,} 次 API 呼叫、{ndraw} 個 draw，平均每個 draw <b>{api_total/ndraw:.1f} 次</b>。</p>
{chart_api}
<table>
<tr><th>觀察</th><th>意義</th></tr>
<tr><td><code>VSSetConstantBuffers1</code> 953 次、<code>Map</code> 只有 376 次</td><td>這是 <b>SRP Batcher</b> 的特徵：所有物件常數放在一個大緩衝，draw 之間只換 offset，不用每個 draw 重新上傳</td></tr>
<tr><td>換 shader 只有 86 次</td><td>材質種類收斂得好（場景 384 個 draw 共用一個 PS）</td></tr>
<tr><td><code>PSSetShaderResources</code> 798 次</td><td>換貼圖組是主要的狀態切換；場景沒做貼圖合併</td></tr>
<tr><td>沒有真正的 instancing（DrawIndexedInstanced 的 instance 數都是 1）</td><td>重複的建築零件、管線可以改 GPU Instancing 或 BatchRendererGroup</td></tr>
</table>
<p>和巫師3（DX11 轉 DX12 的轉譯層，每 draw 約 2.7 次 CBV＋1 次 descriptor 複製）相比，這裡的 CPU 送指令成本低很多。這一幀的瓶頸在 <b>GPU</b>（像素量），不在 draw 數。</p>

<h2 id="mem">11. 記憶體</h2>
<div class="tiles">
<div class="tile"><b>{rt_mb:.0f} MB</b><span>{len(rt)} 張 RT（多半是 2688×1512 的 HDR 緩衝）</span></div>
<div class="tile"><b>{asset_mb:.0f} MB</b><span>{len(asset)} 張素材貼圖（BC1／BC3／BC7 壓縮）</span></div>
<div class="tile"><b>{sum(b['bytes'] for b in perf['buffers'])/2**20:.0f} MB</b><span>{len(perf['buffers'])} 個 buffer（網格、常數）</span></div>
</div>
<table><tr><th>最大的 RT</th><th>尺寸</th><th>格式</th><th class="num">大小</th></tr>{rt_rows}</table>
<p>RT 因為 1.4 倍＋MSAA 吃掉 {rt_mb:.0f} MB；降回 1.0 倍、關 MSAA 後約剩 1/4。素材貼圖：2 張 4096² BC7 lightmap 各 21 MB；場景貼圖多為 2048² BC7（每張 5.3 MB），法線用 BC7 而不是 BC5（大小相同，PC 上無差別）。</p>

<h2 id="opt">12. 優化建議（依效益排序）</h2>
<table>
<tr><th>#</th><th>做法</th><th>依據</th><th class="num">估計省下</th></tr>
<tr><td>1</td><td>Render Scale 1.4 → 1.0（或交給升頻）</td><td>每像素工作 ×1.96</td><td class="num hot">5～7 ms</td></tr>
<tr><td>2</td><td>關 MSAA、只留 TAA</td><td>6 次 Resolve＋複製＋AO 合成回 MSAA，共 {resolve_ms+copy_ms+clear_ms:.1f} ms；MSAA 顏色＋深度 124 MB</td><td class="num">0.8～1.5 ms</td></tr>
<tr><td>3</td><td>遮擋剔除（烘 Occlusion Culling，或 GPU 遮擋剔除）</td><td>{len(occ)} 個場景 draw 完全被擋住，{occ_ms:.2f} ms＋同數量的 CPU 提交</td><td class="num">1～1.7 ms</td></tr>
<tr><td>4</td><td>GTAO：讀半解析度深度、8×8 群組、少一個方向</td><td>單一 dispatch {g(6797):.2f} ms</td><td class="num">1 ms 左右</td></tr>
<tr><td>5</td><td>陰影：Distance Shadowmask → Shadowmask；縮短第 3 層距離或改 3 層；小物件不投影</td><td>第 3 層 232 個 draw、1.76 ms；{len(sh0)} 個陰影 draw 白畫</td><td class="num">1～2 ms</td></tr>
<tr><td>6</td><td>聚光燈陰影改成有變動才更新</td><td>512² 卻要 {P['ashadow']['ms']:.2f} ms</td><td class="num">0.3～0.4 ms</td></tr>
<tr><td>7</td><td>重複的背景零件改 instancing、遠景合併網格</td><td>{len([a for a in sc if a['prims']<300])} 個場景 draw 不到 300 三角形；quad overdraw 熱點在遠景</td><td class="num">CPU 為主</td></tr>
</table>
<div class="note take">前 5 項合計估計可從約 {TOTAL:.0f} ms 降到 10 ms 以內（重播計時，實際遊戲時會更低）。其中 1、2 只是改設定，不用動美術資源。</div>

<h2 id="learn">13. 值得借鏡的做法</h2>
<table>
<tr><th>做法</th><th>好在哪</th></tr>
<tr><td>主 pass 用 MRT 同時寫顏色和法線</td><td>不用另跑 DepthNormals prepass，GTAO 直接拿來用</td></tr>
<tr><td>靜態場景用 lightmap＋反射探針，只有角色吃即時光</td><td>場景 shader 一個 PS 打天下（384 個 draw），換 shader 極少</td></tr>
<tr><td>SRP Batcher</td><td>1084 個 draw，CPU 提交仍然便宜</td></tr>
<tr><td>天空最後畫</td><td>被擋住的像素全部跳過</td></tr>
<tr><td>Bloom 半尺寸起跳、只升到 1/4</td><td>8 個 draw、0.2 ms，還保留小光點的銳利度</td></tr>
<tr><td>LUT 先烘、後處理一個 uber pass</td><td>合成只要 0.15 ms</td></tr>
<tr><td>TAA 不用 motion vector，用深度重投影＋上一幀深度判斷遮擋</td><td>省掉 motion vector pass；代價是角色自身動作的鬼影要靠 variance clipping 壓</td></tr>
<tr><td>下雨效果寫在通用場景 shader（<code>rain_normal</code>、<code>rain_mask</code>）</td><td>不另外疊一層貼花或粒子</td></tr>
<tr><td>植被用 Lux URP 的風場（事件 24 畫 128² 的風貼圖）</td><td>現成插件，每幀只花 0.02 ms</td></tr>
<tr><td>卡通角色：PBR＋Ramp、臉 SDF、平滑法線描邊</td><td>見 <code>docs/girl_rdc_toon_bloom.md</code></td></tr>
</table>

<h2 id="super1">14. 對 Super1 的啟示</h2>
<table>
<tr><th>這一幀看到的</th><th>Super1 可以做的</th></tr>
<tr><td>超取樣＋MSAA＋TAA 疊在一起，像素成本 ×2 以上</td><td>抗鋸齒只選一種（TAA 或 MSAA），Render Scale 當畫質選項，預設 1.0 以下</td></tr>
<tr><td>一半的場景 draw 被擋住還是送出去</td><td>有大面積遮擋（牆、屋頂、地形）的關卡要烘 Occlusion Culling，用 RenderDoc 的 SamplesPassed 驗證</td></tr>
<tr><td>Distance Shadowmask 讓靜態物件每幀畫陰影</td><td>靜態場景用 Shadowmask 模式或完全烘焙，即時陰影只留角色</td></tr>
<tr><td>GTAO 單一 dispatch 2 ms</td><td>URP SSAO 也要量；手機版考慮關掉或用烘焙 AO</td></tr>
<tr><td>MSAA 和螢幕空間效果混用，多出 6 次 Resolve</td><td>用了 SSAO／深度貼圖就別開 MSAA</td></tr>
<tr><td>SRP Batcher＋少量 shader</td><td>確認自訂 shader 都相容 SRP Batcher（Frame Debugger 看 "SRP Batch"）</td></tr>
</table>

<h2>附錄：資料來源</h2>
<table>
<tr><td>抓幀</td><td><code>D:\\unity\\3D\\Perf\\RenderDoc\\girl.rdc</code></td></tr>
<tr><td>量測資料</td><td><code>girl\\data\\</code>：perf.json（每事件 GPU 時間與計數器）、passes.json、extract.json（GTAO 綁定、陰影 viewport）、api.json、overdraw.json</td></tr>
<tr><td>Shader 反組譯</td><td><code>renderdoc-mcp-export\\girl\\dump\\shaders\\</code>；GTAO 在 <code>girl\\data\\cs_*.txt</code></td></tr>
<tr><td>卡通渲染細節</td><td><code>docs\\girl_rdc_toon_bloom.md</code></td></tr>
</table>
</main>
<div id="tip"></div>
<script>
const tip=document.getElementById('tip');
document.querySelectorAll('.chart .row').forEach(g=>{{
  g.addEventListener('mousemove',e=>{{const t=g.dataset.tip; if(!t) return; tip.textContent=t; tip.style.opacity=1; tip.style.left=(e.clientX+14)+'px'; tip.style.top=(e.clientY+14)+'px';}});
  g.addEventListener('mouseleave',()=>tip.style.opacity=0);
}});
</script>
</body></html>
'''
open(os.path.join(HERE, '..', 'index.html'), 'w', encoding='utf-8').write(page)
print('ok', len(page))

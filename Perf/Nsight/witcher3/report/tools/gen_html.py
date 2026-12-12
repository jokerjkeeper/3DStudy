# -*- coding: utf-8 -*-
"""產生巫師3 渲染解析 HTML 報告（圖表為內嵌 SVG，圖片在 img/）。"""
import json, html
import gen_aa

cats = json.load(open('cats.json', encoding='utf-8'))
SHADOW = {"CSM 四層", "地形陰影更新", "局部光源陰影", "陰影圖處理", "螢幕空間陰影遮罩(含角色陰影)"}

def hbar(rows, unit, fmt, highlight=None, width=1000, row_h=26, label_w=230, note=None):
    """水平長條圖。rows: [(label, value, tooltip)]；highlight: 屬於強調組的 label 集合。"""
    vmax = max(v for _, v, _ in rows) or 1
    plot_w = width - label_w - 90
    h = row_h * len(rows) + 30
    out = [f'<svg class="chart" viewBox="0 0 {width} {h}" role="img" aria-label="長條圖">']
    # 垂直格線
    for i in range(5):
        x = label_w + plot_w * i / 4
        out.append(f'<line x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{h-24}" class="grid"/>')
        out.append(f'<text x="{x:.1f}" y="{h-8}" class="axis" text-anchor="middle">{fmt(vmax*i/4)}</text>')
    for i, (lab, v, tip) in enumerate(rows):
        y = i * row_h + 4
        bw = max(2, plot_w * v / vmax)
        cls = 'bar hl' if highlight and lab in highlight else 'bar'
        out.append(f'<g class="row" data-tip="{html.escape(tip)}">'
                   f'<rect x="0" y="{y-2}" width="{width}" height="{row_h}" class="hit"/>'
                   f'<text x="{label_w-8}" y="{y+row_h/2+2}" class="lab" text-anchor="end">{html.escape(lab)}</text>'
                   f'<path d="M{label_w},{y+3} h{bw-4:.1f} a4,4 0 0 1 4,4 v{row_h-14} a4,4 0 0 1 -4,4 h-{bw-4:.1f} z" class="{cls}"/>'
                   f'<text x="{label_w+bw+6:.1f}" y="{y+row_h/2+2}" class="val">{fmt(v)}{unit}</text></g>')
    out.append('</svg>')
    return '\n'.join(out)

ms = lambda v: f'{v:.2f}'
pass_rows = [(c['name'], c['ms'], f"{c['name']}：{c['ms']:.3f} ms，draw {c['draws']}、dispatch {c['dispatch']}") for c in cats]
chart_pass = hbar(pass_rows, ' ms', ms, highlight=SHADOW)

draw_rows = sorted([(c['name'], c['draws'], f"{c['name']}：{c['draws']} 個 draw") for c in cats if c['draws'] >= 5], key=lambda r: -r[1])
chart_draws = hbar(draw_rows, '', lambda v: f'{v:.0f}', highlight=SHADOW)

api_rows = [("SetGraphicsRootConstantBufferView", 3723, "每個 draw 平均設 2.7 次常數緩衝"),
            ("IASetVertexBuffers", 2489, "每個 draw 平均 1.8 次"),
            ("SetGraphicsRootDescriptorTable", 1484, "每個 draw 約 1 次"),
            ("CopyDescriptors（CPU 端）", 1466, "每個 draw 約 1 次：把 descriptor 複製到臨時表"),
            ("Draw（Indexed＋非 Indexed）", 1357, "實際的 draw 數"),
            ("IASetIndexBuffer", 1329, ""),
            ("SetPipelineState", 271, "PSO 切換"),
            ("CreateConstantBufferView（CPU 端）", 231, "每幀現場建立 CBV"),
            ("ResourceBarrier", 185, ""),
            ("CopyBufferRegion", 172, "上傳常數／頂點資料")]
chart_api = hbar(api_rows, '', lambda v: f'{v:.0f}', label_w=300)

shadow_ms = sum(c['ms'] for c in cats if c['name'] in SHADOW)
shadow_draws = sum(c['draws'] for c in cats if c['name'] in SHADOW)
total_ms = 12.398

def fig(src, cap, cls=''):
    return f'<figure class="{cls}"><img src="img/{src}.png" loading="lazy" alt="{html.escape(cap)}"><figcaption>{cap}</figcaption></figure>'

page = f'''<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>巫師3 次世代版：一幀的渲染拆解（Nsight Graphics）</title>
<style>
:root {{ color-scheme: light; --surface:#ffffff; --surface-2:#f6f6f4; --text:#191919; --text-2:#666666;
  --line:#e4e4e0; --series-1:#257de0; --series-2:#f47230; --accent:#ec4647;
  --c1:#257de0; --c2:#f47230; --c3:#00b894; --c4:#f2a600; --c5:#ee7fac; --c6:#008a17; --c7:#6a4ce2; }}
@media (prefers-color-scheme: dark) {{ :root {{ color-scheme: dark; --surface:#191919; --surface-2:#232323; --text:#efefef; --text-2:#9c9c9c; --line:#333; --series-1:#338ced; --series-2:#e76624; --c1:#338ced; --c2:#e76624; --c3:#00a888; --c4:#d28e05; --c5:#e24d8b; --c6:#0aac23; --c7:#9887ef; }} }}
* {{ box-sizing:border-box }}
body {{ margin:0; background:var(--surface); color:var(--text); font:16px/1.75 "Microsoft JhengHei","PingFang TC",sans-serif; }}
main {{ max-width:1080px; margin:0 auto; padding:32px 24px 80px }}
h1 {{ font-size:30px; line-height:1.35; margin:8px 0 4px }}
h2 {{ font-size:23px; margin:56px 0 12px; padding-top:16px; border-top:1px solid var(--line) }}
h3 {{ font-size:19px; margin:32px 0 8px }}
.sub {{ color:var(--text-2); margin:0 0 24px }}
table {{ border-collapse:collapse; width:100%; margin:12px 0 20px; font-size:15px }}
th,td {{ border-bottom:1px solid var(--line); padding:7px 10px; text-align:left; vertical-align:top }}
th {{ color:var(--text-2); font-weight:600 }}
td.num {{ text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap }}
.tiles {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; margin:16px 0 }}
.tile {{ background:var(--surface-2); border-radius:10px; padding:14px 16px }}
.tile b {{ display:block; font-size:28px; line-height:1.2 }}
.tile span {{ color:var(--text-2); font-size:14px }}
.grid2 {{ display:grid; grid-template-columns:1fr 1fr; gap:14px }}
.grid4 {{ display:grid; grid-template-columns:repeat(4,1fr); gap:10px }}
.grid3 {{ display:grid; grid-template-columns:repeat(3,1fr); gap:12px }}
@media (max-width:760px) {{ .grid2,.grid3,.grid4 {{ grid-template-columns:1fr 1fr }} }}
figure {{ margin:0 }}
figure img {{ width:100%; display:block; border-radius:6px; background:#000; border:1px solid var(--line) }}
figcaption {{ font-size:13.5px; color:var(--text-2); margin-top:4px; line-height:1.5 }}
figure.wide {{ margin:14px 0 }}
.note {{ background:var(--surface-2); border-left:4px solid var(--series-1); padding:10px 14px; border-radius:4px; margin:14px 0; font-size:15px }}
.warn {{ border-left-color:var(--series-2) }}
.take {{ border-left-color:#008a17 }}
.chart {{ width:100%; height:auto; display:block; margin:8px 0 4px }}
.chart .grid {{ stroke:var(--line); stroke-width:1 }}
.chart .axis {{ fill:var(--text-2); font-size:12px }}
.chart .lab {{ fill:var(--text); font-size:13px }}
.chart .val {{ fill:var(--text-2); font-size:12.5px; font-variant-numeric:tabular-nums }}
.chart .bar {{ fill:var(--series-1) }}
.chart .bar.hl {{ fill:var(--series-2) }}
.chart .hit {{ fill:transparent }}
.chart .row:hover .hit {{ fill:var(--surface-2) }}
.legend {{ display:flex; gap:18px; font-size:14px; color:var(--text-2) }}
.legend i {{ display:inline-block; width:12px; height:12px; border-radius:3px; margin-right:6px; vertical-align:-1px }}
#tip {{ position:fixed; pointer-events:none; background:var(--text); color:var(--surface); font-size:13px; padding:5px 9px; border-radius:6px; opacity:0; transition:opacity .1s; max-width:360px }}
code {{ background:var(--surface-2); padding:1px 5px; border-radius:4px; font-size:.92em }}
nav.toc {{ background:var(--surface-2); border-radius:10px; padding:12px 18px; font-size:15px }}
nav.toc ol {{ margin:4px 0; padding-left:22px }}
details {{ margin:10px 0 }}
summary {{ cursor:pointer; color:var(--text-2) }}
.tabs {{ position:sticky; top:0; z-index:5; background:var(--surface); display:flex; gap:4px; border-bottom:1px solid var(--line); margin:0 -24px 8px; padding:10px 24px 0 }}
.tabs button {{ font:inherit; font-size:15px; border:1px solid var(--line); border-bottom:none; background:var(--surface-2); color:var(--text-2); padding:7px 16px; border-radius:8px 8px 0 0; cursor:pointer }}
.tabs button[aria-selected=true] {{ background:var(--surface); color:var(--text); font-weight:700; border-color:var(--line); margin-bottom:-1px; border-bottom:1px solid var(--surface) }}
.legend.wrap {{ flex-wrap:wrap; gap:8px 18px; margin-top:10px }}
.chart .fb {{ stroke:var(--text-2); stroke-dasharray:3 3; stroke-width:1 }}
.chart .xh {{ stroke:var(--text); stroke-width:1 }}
td.hot {{ color:var(--series-2); font-weight:700 }}
h4 {{ font-size:15px; margin:18px 0 0; color:var(--text-2); font-weight:600 }}
.shots figure img {{ background:#000 }}
</style></head>
<body><main>
<nav class="tabs" role="tablist"><button role="tab" data-tab="capture" aria-selected="true">① 一幀拆解（Capture 重播）</button><button role="tab" data-tab="aa" aria-selected="false">② 五個場景的 GPU Trace（aa 專案）</button></nav>
<section class="tab" id="tab-capture">
<p class="sub">渲染解析 · 2026-12-12 · 資料來源：Nsight Graphics 2026.4.1 Graphics Capture 重播＋GPU Trace</p>
<h1>巫師3 次世代版（DX12）：一幀畫面是怎麼畫出來的</h1>
<p class="sub">RTX 3060、輸出 1280×800、FSR 2.2 品質模式、光追關閉。每個步驟都附上 Nsight 從那一刻擷取出的中間畫面。</p>

{fig('final', '這次分析的那一幀（最終輸出）：室內場景，陽光只從窗戶進來', 'wide')}

<div class="tiles">
<div class="tile"><b>12.4 ms</b><span>這一幀的 GPU 時間（重播、加速時脈）</span></div>
<div class="tile"><b>{shadow_ms:.1f} ms</b><span>陰影相關，佔 {shadow_ms/total_ms*100:.0f}%</span></div>
<div class="tile"><b>1357</b><span>draw，其中陰影 {shadow_draws} 個（{shadow_draws/1357*100:.0f}%）</span></div>
<div class="tile"><b>853×533</b><span>實際渲染解析度，FSR 放大到 1280×800</span></div>
</div>

<nav class="toc"><b>目錄</b><ol>
<li><a href="#method">資料怎麼來的、Nsight 介面導覽</a></li>
<li><a href="#overview">一幀的時間花在哪</a></li>
<li><a href="#shadow">陰影：最大的成本</a></li>
<li><a href="#gbuffer">GBuffer 與 stencil 標記</a></li>
<li><a href="#ao">AO 與螢幕空間陰影遮罩</a></li>
<li><a href="#light">Tiled deferred 光照</a></li>
<li><a href="#forward">前向渲染：透明物與水</a></li>
<li><a href="#ssr">螢幕空間光線追蹤＋REBLUR 降噪</a></li>
<li><a href="#fsr">FSR 2.2 升頻</a></li>
<li><a href="#post">後處理：曝光、Bloom、調色</a></li>
<li><a href="#cpu">CPU 端：轉譯層的代價</a></li>
<li><a href="#trace">GPU Trace：GPU 其實在等 CPU</a></li>
<li><a href="#super1">對 Super1 第一關的啟示</a></li>
</ol></nav>

<h2 id="method">1. 資料怎麼來的</h2>
<p>這次換了做法，不只看 Nsight 的介面。用 Nsight 的 MCP 介面把 Graphics Capture <b>在本機重播</b>，逐一查詢：</p>
<table>
<tr><th>查詢</th><th>得到什麼</th></tr>
<tr><td>每個事件的 GPU 時間</td><td>1620 個 draw／dispatch／copy 各自的耗時，合計 12.4 ms</td></tr>
<tr><td>每個 pass 的輸出目標</td><td>render target 的格式、解析度、viewport；由此判斷 pass 的用途</td></tr>
<tr><td>Shader 綁定的常數緩衝名稱</td><td>名稱還保留著，例如 <code>REBLUR_PrePassConstants</code>、<code>cbFSR22</code>、<code>WaterConstants</code>，可以直接確認技術</td></tr>
<tr><td>中間貼圖</td><td>在指定事件時刻擷取 render target，就是本報告的所有截圖</td></tr>
</table>
<p>在 Nsight 介面裡，對應的位置如下（截圖是你 12-12 抓的另一份 trace，用來說明版面）：</p>
{fig('nsight_ui', '①事件清單：每個 API 呼叫，可依耗時排序　②時間軸：Frames／Queue／Actions，可看出 GPU 哪裡閒著　③吞吐量摘要：選取範圍內各單元的使用率　④Shader 取樣：哪個 shader 最熱、停在哪', 'wide')}
<div class="note warn"><b>使用限制</b>：重播時 GPU 是逐一量測每個事件，和遊戲實際執行時的並行狀況不同，絕對值只能參考，<b>比例</b>比較可靠。這一幀（室內）和 12-09 的 GPU Trace 不是同一個畫面。</div>

<h2 id="overview">2. 一幀的時間花在哪</h2>
<p>依執行順序排列。<b>橘色</b>是陰影相關的 pass，滑鼠移上去可以看 draw 數。</p>
<div class="legend"><span><i style="background:var(--series-2)"></i>陰影相關</span><span><i style="background:var(--series-1)"></i>其他</span></div>
{chart_pass}
<p>三件事一眼就看得出來：</p>
<ol>
<li><b>陰影佔 {shadow_ms:.1f} ms（{shadow_ms/total_ms*100:.0f}%）</b>，比 GBuffer＋光照＋透明物加起來還多，而且這是室內場景。</li>
<li><b>螢幕空間光線追蹤＋降噪</b>（1.5 ms）是次世代版新增的，成本和 GBuffer 差不多。</li>
<li><b>調色 LUT 1.07 ms</b> 是異常值，第 10 節會說明為什麼不採信。</li>
</ol>
<details><summary>表格版（含 draw／dispatch 數）</summary>
<table><tr><th>Pass</th><th class="num">ms</th><th class="num">draw</th><th class="num">dispatch</th></tr>
{''.join(f"<tr><td>{c['name']}</td><td class='num'>{c['ms']:.3f}</td><td class='num'>{c['draws']}</td><td class='num'>{c['dispatch']}</td></tr>" for c in cats)}
</table></details>

<h2 id="shadow">3. 陰影：最大的成本</h2>
<p>巫師3的陰影由五個部分組成：</p>
<table>
<tr><th>部分</th><th>做法</th><th class="num">draw</th><th class="num">ms</th></tr>
<tr><td>CSM（太陽）</td><td>4 層級聯，3072×3072 的 D16 陣列貼圖</td><td class="num">470</td><td class="num">2.90</td></tr>
<tr><td>局部光源陰影</td><td>所有點光源、聚光燈共用一張陰影圖集，依距離給 64／128／256 的格子</td><td class="num">348</td><td class="num">1.39</td></tr>
<tr><td>角色專屬陰影</td><td>另一張 2048×2048 只畫傑洛特（hero shadow）</td><td class="num">32</td><td class="num">≈0.15</td></tr>
<tr><td>地形陰影</td><td>用 compute 更新地形的陰影高度圖，不必每幀畫地形</td><td class="num">0</td><td class="num">0.14</td></tr>
<tr><td>螢幕空間陰影遮罩</td><td>把上面所有陰影投影到螢幕，存成一張遮罩</td><td class="num">31</td><td class="num">0.26</td></tr>
</table>

<h3>CSM 四層：室內也照畫</h3>
<div class="grid4">
{fig('csm0','第 0 層（最近）：只有室內牆面和窗洞')}
{fig('csm1','第 1 層：已經是室外，畫了一整片樹')}
{fig('csm2','第 2 層：更遠的樹和建築')}
{fig('csm3','第 3 層（最遠）：零星物件')}
</div>
<p><b>CSM 的原理</b>：把視錐由近到遠切成幾段，每段各畫一張陰影深度圖。近處的範圍小，同樣解析度下陰影較清楚；遠處的範圍大，比較粗。白色是「沒東西」，越暗代表遮擋物越靠近光源。</p>
<div class="note warn"><b>浪費在哪</b>：玩家在室內，陽光只從窗戶照進來，第 1～3 層卻把室外的森林和建築全畫了，共 376 個 draw、2.3 ms，結果幾乎都被牆擋住。原生寫法會在室內停用遠處的級聯，或改用預先烘焙的陰影。這也是「同一個物件畫 5～9 次深度」的來源。</div>

<h3>局部光源陰影圖集與角色陰影</h3>
<div class="grid2">
{fig('local_shadow_atlas','局部光源陰影圖集（只截有內容的左上角）：每格是一盞燭台或火把的陰影。遠的光源給 64×64，近的給 256×256')}
{fig('shadow_2048','角色專屬陰影：2048×2048 只畫傑洛特，讓主角的陰影永遠清楚，不受 CSM 解析度影響')}
</div>
<p>這兩個是<b>值得學的優化</b>：</p>
<ul>
<li><b>陰影圖集依距離分配解析度</b>：348 個 draw 雖然不少，但每格都很小，填像素的成本低。</li>
<li><b>主角另畫一張高解析度陰影</b>：CSM 解析度可以壓低，玩家最常看的主角陰影仍然清楚。</li>
</ul>

<h3>地形陰影與螢幕空間陰影遮罩</h3>
<div class="grid2">
{fig('terrain_shadow','地形陰影高度圖（已提亮）：compute 增量更新，不必每幀把地形畫進 CSM')}
{fig('shadow_mask','螢幕空間陰影遮罩：各通道分別存不同來源的陰影／AO，光照只要讀這一張')}
</div>

<h2 id="gbuffer">4. GBuffer 與 stencil 標記</h2>
<p>延遲渲染（deferred）先把所有不透明物件的材質資訊寫進 GBuffer，之後再統一計算光照。巫師3用 4 張 render target＋深度，在 853×533 下畫了 265 個 draw，花 1.59 ms。</p>
<div class="grid3">
{fig('gb0','RT0（RGBA8）：底色（albedo）')}
{fig('gb1','RT1（RGBA8）：法線')}
{fig('gb2','RT2（RGBA8）：高光、粗糙度等材質參數')}
{fig('depth','深度（D32＋S8）')}
{fig('stencil','Stencil：角色和部分物件被標記成不同值')}
{fig('ao','AO（R8）：只在接觸處有遮蔽')}
</div>
<p><b>Stencil 標記</b>：畫 GBuffer 時順便在 stencil 寫入材質分類（上圖亮的是角色和特定物件）。之後的光照、皮膚次表面散射等 pass 用 stencil test，只對需要的像素執行，不用讓整個畫面跑最貴的 shader。GBuffer 之後的 11 個 draw 是<b>螢幕空間貼花</b>（<code>SSDecalConstants</code>）：直接修改 GBuffer，地上的污漬、血跡不必另外建模。</p>

<h2 id="ao">5. AO 與螢幕空間陰影遮罩</h2>
<p>AO 用 3 個 compute：先把深度縮成 5 層 mip，再計算遮蔽（0.34 ms），最後模糊並寫進遮罩。用縮小後的深度做取樣，可以用少量取樣涵蓋大範圍。</p>

<h2 id="light">6. Tiled deferred 光照</h2>
<div class="grid2">
{fig('lit_tiled','tiled 光照的結果（已提亮）')}
{fig('lit_all','加上其他光照 pass 後（已提亮）')}
</div>
<p>兩個 compute 完成主要光照：</p>
<ol>
<li><b>光源分塊</b>（0.02 ms）：畫面切成 16×16 像素的格子，每格用 <code>groupshared</code> 和 <code>InterlockedAdd</code> 收集影響它的光源。</li>
<li><b>光照計算</b>（0.38 ms）：每格只算自己清單上的光源。shader 有 2388 行，讀 cube 陣列（點光源陰影）和 2D 陣列（聚光燈陰影）。</li>
</ol>
<p>這是「光源很多」時的標準解法：成本只和「每個像素實際受幾盞燈影響」有關，和場景總燈數無關。URP 的 Forward+ 是同一個想法。</p>

<h2 id="forward">7. 前向渲染：透明物與水</h2>
<p>132 個 draw、0.85 ms。透明物無法寫進 GBuffer，只能逐個用 forward 畫。其中有一個 draw 用了 <b>tessellation</b>（hull／domain shader，常數緩衝叫 <code>WaterConstants</code>），是水面（這裡的澡盆）。</p>
{fig('scene_forward','前向渲染完成後的畫面（已提亮）', 'wide')}

<h2 id="ssr">8. 螢幕空間光線追蹤＋REBLUR 降噪</h2>
<p>這一段共 15 個 compute、1.51 ms，是次世代版新增的。常數緩衝名稱直接寫出 <b>REBLUR</b>：這是 NVIDIA NRD（Real-time Denoisers）的降噪器，通常搭配光線追蹤使用，這裡關了光追仍然在跑。</p>
<div class="grid2">
{fig('ssr_raw','追蹤原始結果（已提亮）：左半是半寬度的追蹤結果，雜訊很重；右側是縮小的 mip')}
{fig('ssr_denoised','REBLUR 降噪後（已提亮）')}
</div>
<table>
<tr><th>步驟</th><th>內容</th><th class="num">ms</th></tr>
<tr><td>準備</td><td>輸出 viewZ、法線、粗糙度給降噪器；建 13 層深度金字塔（Hi-Z）</td><td class="num">0.08</td></tr>
<tr><td>追蹤</td><td><b>半寬度</b>（432×536），每像素只追少量光線，所以雜訊很重</td><td class="num">0.32</td></tr>
<tr><td>REBLUR</td><td>ClassifyTiles → PrePass → TemporalAccumulation → HistoryFix → Blur → PostBlur → TemporalStabilization</td><td class="num">0.99</td></tr>
<tr><td>合成</td><td>寫回場景顏色</td><td class="num">0.10</td></tr>
</table>
<div class="note"><b>學到什麼</b>：「低解析度＋少量取樣＋時間累積降噪」是現代即時渲染的標準套路，成本主要在降噪而不是追蹤。從原始圖看，追的主要是漫反射的間接光（看得到物件的固有色），不只是鏡面反射，所以可能同時包含 SSGI。這點只從截圖判斷，沒有逐行確認 shader。</div>

<h2 id="fsr">9. FSR 2.2 升頻</h2>
<p>常數緩衝 <code>cbFSR22</code> 證實是 <b>FSR 2.2</b>。853×533 → 1280×800，比例 1.5 倍，是品質模式。7 個 dispatch 共 0.51 ms，前面還有一個運動向量轉換（<code>ConvertMotionVectorsData</code>）。</p>
{fig('fsr_compare','同一區域放大比較：左邊是 FSR 前的原始像素，右邊是 FSR 後。燭火和木桶邊緣的細節是用前幾幀的資料重建出來的', 'wide')}
<table>
<tr><th>Dispatch</th><th>FSR 2 的步驟</th><th class="num">ms</th></tr>
<tr><td>1</td><td>計算亮度金字塔（自動曝光用）</td><td class="num">0.02</td></tr>
<tr><td>2</td><td>重建、擴張深度與運動向量</td><td class="num">0.03</td></tr>
<tr><td>3</td><td>Depth clip：判斷歷史資料是否失效（被遮擋、新出現）</td><td class="num">0.10</td></tr>
<tr><td>4、5</td><td>鎖定細小特徵、準備反應遮罩</td><td class="num">0.06</td></tr>
<tr><td>6</td><td><b>累積</b>：在 1280×800 下融合本幀與歷史</td><td class="num">0.24</td></tr>
<tr><td>7</td><td>RCAS 銳化</td><td class="num">0.05</td></tr>
</table>
<p><b>重點</b>：FSR 2 只有累積和銳化是用輸出解析度算的，其他步驟都在低解析度。真正省下來的是前面所有 pass：GBuffer、光照、SSR 的像素數都只有 1280×800 的 44%。</p>

<h2 id="post">10. 後處理：曝光、Bloom、調色</h2>
<div class="grid3">
{fig('bloom640','Bloom 金字塔其中一層（640×400，已提亮）')}
{fig('pre_lut','調色前（已提亮）')}
{fig('post_lut','調色後（已提亮）')}
</div>
<table>
<tr><th>步驟</th><th>做法</th><th class="num">ms</th></tr>
<tr><td>自動曝光</td><td>compute 統計亮度直方圖 → 縮到 1×1 的平均亮度</td><td class="num">0.02</td></tr>
<tr><td>Bloom</td><td>640→320→…→40 往下縮，再一層層往上加回（16 個小 draw）</td><td class="num">0.13</td></tr>
<tr><td>升頻後處理</td><td>在 1280×800 下的 3 個 draw＋3 個 compute</td><td class="num">0.30</td></tr>
<tr><td>調色 LUT</td><td>兩張 64³ LUT（以 8×8 格存在 512×512 貼圖）依權重混合</td><td class="num">1.07？</td></tr>
</table>
<p><b>Bloom 很便宜</b>：多數層的尺寸只有原圖的 1/4 到 1/1024，16 個 draw 合計 0.13 ms。這是用金字塔做大範圍模糊的好處。</p>
<div class="note warn"><b>調色 LUT 的 1.07 ms 不採信</b>：這個 shader 每像素只取 5 次貼圖、做 9 次 <code>pow</code>（線性與 gamma 互轉），在 1280×800 下不應該要 1 ms。12-09 的 GPU Trace 裡，升頻後整段只有約 0.6 ms。比較可能的原因是重播量測的誤差，例如時脈或快取狀態。不過它確實有一個能改的地方：LUT 若直接存成線性或用 sRGB 格式，可以省掉 9 次 <code>pow</code>（那是特殊函數單元 MUFU 的工作，對應 GPU Trace 裡的 Short Scoreboard 停頓）。</div>

<h2 id="cpu">11. CPU 端：轉譯層的代價</h2>
<p>這一幀的 D3D12 API 呼叫次數：</p>
{chart_api}
<p>原生 DX12 的寫法，是在一開始就把資源的 descriptor 放進 heap，畫的時候只切換指標，或用 bindless 直接以索引取用；常數則每幀一次寫進一大塊 buffer，draw 時只給偏移。巫師3看到的卻是：</p>
<ul>
<li><b>每個 draw 都 CopyDescriptors 一次</b>（1466 次，在 CPU 上執行）：DX11「每個 draw 重新綁定資源」的行為被逐一翻成 DX12。</li>
<li><b>每個 draw 平均設 2.7 次 root CBV</b>：DX11 的每個 constant buffer slot 被各自轉成一次 root 設定。</li>
<li><b>每幀現場建立 231 個 CBV</b>：原生寫法會事先建好。</li>
</ul>
<p>再加上開頭就建立 D3D11 device，可以推論 DX12 版是在原本的 DX11 渲染器底下加了一層轉譯。shader 名稱 <code>spirv_cross</code> 只說明經過 SPIR-V 跨平台編譯，不能單獨當作轉譯層的證據。</p>

<h2 id="trace">12. GPU Trace：GPU 其實在等 CPU</h2>
<p>12-09 的 GPU Trace（3 幀、時脈鎖在基礎頻率）：</p>
<div class="tiles">
<div class="tile"><b>49%</b><span>GPU 忙碌比例（gr cycles active）：一半時間在等</span></div>
<div class="tile"><b>9.7 ms</b><span>每幀實際 GPU 工作</span></div>
<div class="tile"><b>~20 ms</b><span>幀與幀的間隔</span></div>
<div class="tile"><b>16.6%</b><span>SM 吞吐量</span></div>
</div>
<p>判讀順序：先看 <b>gr cycles active</b>。接近 100% 是 GPU 瓶頸；明顯低於 100% 代表 GPU 在等 CPU 送工作，這時候優化 shader 對幀率幫助不大。巫師3是後者，和第 11 節的 API 呼叫量吻合。</p>
<table>
<tr><th>最熱的 shader</th><th>取樣佔比</th><th>主要停頓</th><th>意思</th></tr>
<tr><td>一個 pixel shader</td><td class="num">10.6%</td><td>Wait、Short Scoreboard</td><td>等特殊函數單元（pow、exp、rcp）或共享記憶體</td></tr>
<tr><td>5 個 compute shader</td><td class="num">3.5～6.4%</td><td>Long Scoreboard、Texture Throttle</td><td>等貼圖或顯存讀取，是延遲瓶頸</td></tr>
<tr><td>2 個 vertex shader</td><td class="num">各 3.9%</td><td>Immediate Constant Cache Miss</td><td>常數快取未命中，和頻繁切換 CBV 有關</td></tr>
</table>
<div class="note">這是 1280×800 下的結果。分頁②的 5 份 trace 改成 1080p 輸出後，GPU 忙碌比例升到 85～98%，瓶頸換到 GPU。</div>
<div class="note warn">GPU Trace 本身會增加 CPU 負擔，「CPU 瓶頸」的程度可能被放大。要直接證實，可以用 <b>Nsight Systems</b> 看 CPU 各執行緒的時間線，或用不同解析度比較 FPS：FPS 不變就是 CPU 瓶頸。</div>

<h2 id="super1">13. 對 Super1 第一關的啟示</h2>
<p>依「可以直接拿來做」的程度排序：</p>
<table>
<tr><th>巫師3的做法</th><th>Super1 第一關（URP）可以怎麼用</th></tr>
<tr><td>CSM 4 層，室內也畫室外樹木，佔 2.9 ms</td><td>戰棋是固定的俯視鏡頭、可視範圍小：<b>Cascade 1～2 層</b>、縮短 Max Distance；遠景卡片、小草關掉 Cast Shadows</td></tr>
<tr><td>局部光源陰影圖集依距離分配解析度</td><td>URP Additional Lights 的 shadow atlas 與 Shadow Resolution Tiers（Low／Medium／High）是同一套機制，次要光源用 Low</td></tr>
<tr><td>主角另畫一張高解析度陰影</td><td>CSM 可以放心壓低解析度；角色陰影不清楚時，再考慮單位用 blob shadow 或專屬陰影</td></tr>
<tr><td>地形陰影用 compute 增量更新</td><td>第一關地形是靜態的，<b>直接烘焙</b>（Lightmap 或 Shadowmask）就好，不必每幀畫進陰影圖</td></tr>
<tr><td>FSR 2.2：品質模式只算 44% 的像素</td><td>URP 的 Render Scale＋STP／FSR；記得<b>升頻後的後處理</b>不會變便宜</td></tr>
<tr><td>SSR＋REBLUR 1.5 ms</td><td>俯視視角的反射收益低，URP 的 SSAO、螢幕空間效果要個別評估是否值得</td></tr>
<tr><td>Bloom 用金字塔，只要 0.13 ms</td><td>URP Bloom 的 Downscale、Max Iterations 可以調；大範圍模糊一律用金字塔</td></tr>
<tr><td>每個 draw 的綁定成本很高（轉譯層）</td><td>我們是原生 URP，SRP Batcher＋GPU Resident Drawer 已經避開這個問題；<b>先用 GPU Trace 確認第一關是 GPU 還是 CPU 瓶頸</b></td></tr>
</table>
<div class="note take"><b>下一步</b>：用同樣流程抓 Super1 第一關的打包版（Development Build）：先看 gr cycles active，再用這份報告的格式拆每個 pass。</div>

<h2>附錄：資料來源</h2>
<ul>
<li>Graphics Capture：<code>D:\\unity\\3D\\Perf\\Nsight\\witcher3\\witcher3.ngfx-capture</code>，以 Nsight MCP（native profile）重播，擷取每事件 GPU 時間、pipeline 狀態、shader 綁定與中間貼圖。</li>
<li>GPU Trace：<code>witcher3_2026_12_09_18_34_24.ngfx-gputrace</code>，Ampere GA10x、Top-Level Triage、Real-Time Shader Profiler、Lock to Base。</li>
<li>「已提亮」的圖片是 HDR 或很暗的貼圖，為了方便觀看做了亮度拉伸，不代表實際亮度。</li>
<li>Pass 名稱由輸出格式、解析度、常數緩衝名稱推斷；有名稱的（REBLUR、cbFSR22、WaterConstants、SSDecalConstants、CBTerrainShadowsUpdateLevel、CBGlobalShadowsConstants）可信度高，其餘標為推測。</li>
</ul>
</section>
<section class="tab" id="tab-aa" hidden>
{gen_aa.build()}
</section>
</main>
<div id="tip"></div>
<script>
const tip=document.getElementById('tip');
document.querySelectorAll('.chart .row').forEach(g=>{{
  g.addEventListener('mousemove',e=>{{const t=g.dataset.tip; if(!t) return; tip.textContent=t; tip.style.opacity=1; tip.style.left=(e.clientX+14)+'px'; tip.style.top=(e.clientY+14)+'px';}});
  g.addEventListener('mouseleave',()=>tip.style.opacity=0);
}});
function showTab(t){{document.querySelectorAll('.tab').forEach(x=>x.hidden=(x.id!=='tab-'+t));document.querySelectorAll('.tabs button').forEach(b=>b.setAttribute('aria-selected',b.dataset.tab===t));}}
document.querySelectorAll('.tabs button').forEach(b=>b.addEventListener('click',()=>{{showTab(b.dataset.tab);history.replaceState(null,'','#'+b.dataset.tab);window.scrollTo(0,0);}}));
if(location.hash==='#aa') showTab('aa');
document.querySelectorAll('svg.area').forEach(sv=>{{
  const ys=sv.dataset.ys.split(',').map(Number),L=+sv.dataset.l,pw=+sv.dataset.pw,n=+sv.dataset.n,xh=sv.querySelector('.xh');
  sv.addEventListener('mousemove',e=>{{const r=sv.getBoundingClientRect(),vx=(e.clientX-r.left)/r.width*sv.viewBox.baseVal.width;
    const i=Math.round((vx-L)/pw*(n-1)); if(i<0||i>=n){{tip.style.opacity=0;xh.style.opacity=0;return;}}
    const x=L+pw*i/(n-1); xh.setAttribute('x1',x);xh.setAttribute('x2',x);xh.style.opacity=.6;
    tip.textContent=(i/10).toFixed(1)+' ms：GPU 忙碌 '+ys[i]+'%';tip.style.opacity=1;tip.style.left=(e.clientX+14)+'px';tip.style.top=(e.clientY+14)+'px';}});
  sv.addEventListener('mouseleave',()=>{{tip.style.opacity=0;xh.style.opacity=0;}});
}});
</script>
</body></html>
'''
open('D:/unity/3D/Perf/Nsight/witcher3/report/index.html', 'w', encoding='utf-8').write(page)
print('ok', len(page))

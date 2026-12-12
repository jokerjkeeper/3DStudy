# -*- coding: utf-8 -*-
"""產生分頁②：aa 專案 5 份 GPU Trace 的比較（回傳 HTML 片段）。"""
import json, html

SC = [("DEC09", "12-09 室內（1280×800）", "12-09 18:34"),
      ("15_04_19", "浴室（室內）", "12-12 15:04"),
      ("15_08_22", "對話特寫", "12-12 15:08"),
      ("15_16_51", "白果園・夕陽騎馬", "12-12 15:16"),
      ("15_24_28", "白果園・村莊騎馬", "12-12 15:24")]
GROUPS = [("陰影（CSM、地形、遮罩）", [0, 1, 4]),
          ("GBuffer＋局部光源陰影", [2]),
          ("AO＋光照", [3, 5, 6]),
          ("前向／透明／水", [7]),
          ("SSR＋REBLUR 降噪", [8]),
          ("FSR＋曝光＋運動向量", [9, 10]),
          ("升頻後處理＋Bloom＋調色＋UI", [11, 12, 13])]
COL = ["var(--c1)", "var(--c2)", "var(--c3)", "var(--c4)", "var(--c5)", "var(--c6)", "var(--c7)"]

segs = json.load(open('aa/segs.json', encoding='utf-8'))
fs = json.load(open('aa/frames_summary.json', encoding='utf-8'))
fs['DEC09'] = None


def load(n):
    return json.load(open(f'aa/{n}.json'))


def stacked():
    """每個場景一條水平堆疊長條，7 組依固定順序上色。"""
    W, LW, RH = 1000, 190, 44
    vals = {n: [sum(segs['data'][n]['segs'][i]['ms'] for i in idx) for _, idx in GROUPS] for n, _, _ in SC}
    vmax = 20.0
    pw = W - LW - 70
    H = RH * len(SC) + 34
    o = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="各場景每幀 GPU 時間組成">']
    for t in range(0, 21, 5):
        x = LW + pw * t / vmax
        o.append(f'<line x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{H-26}" class="grid"/><text x="{x:.1f}" y="{H-8}" class="axis" text-anchor="middle">{t} ms</text>')
    for r, (n, lab, _) in enumerate(SC):
        y = r * RH + 6
        o.append(f'<text x="{LW-10}" y="{y+RH/2-2}" class="lab" text-anchor="end">{html.escape(lab)}</text>')
        x = LW
        for g, v in enumerate(vals[n]):
            w = pw * v / vmax
            tip = f"{lab}｜{GROUPS[g][0]}：{v:.2f} ms"
            o.append(f'<g class="row" data-tip="{html.escape(tip)}"><rect x="{x:.1f}" y="{y}" width="{max(w-2,0.5):.1f}" height="{RH-16}" rx="3" style="fill:{COL[g]}"/></g>')
            x += w
        tot = sum(vals[n])
        o.append(f'<text x="{x+6:.1f}" y="{y+RH/2-2}" class="val">{tot:.1f} ms</text>')
    o.append('</svg>')
    leg = ''.join(f'<span><i style="background:{COL[g]}"></i>{html.escape(name)}</span>' for g, (name, _) in enumerate(GROUPS))
    tbl = '<table><tr><th>場景</th>' + ''.join(f'<th class="num">{html.escape(name)}</th>' for name, _ in GROUPS) + '<th class="num">合計</th></tr>'
    for n, lab, _ in SC:
        tbl += f'<tr><td>{html.escape(lab)}</td>' + ''.join(f'<td class="num">{v:.2f}</td>' for v in vals[n]) + f'<td class="num"><b>{sum(vals[n]):.2f}</b></td></tr>'
    tbl += '</table>'
    return f'<div class="legend wrap">{leg}</div>' + '\n'.join(o) + f'<details><summary>表格版（ms／幀，3 幀平均）</summary>{tbl}</details>', vals


def area(n, title, color='var(--c1)'):
    """GR Engine Active 的時間序列（0.1 ms 平均），標出幀邊界。"""
    if n in ('DEC09', '15_03_38'):
        pts = json.load(open(f'aa/gr_{n}.json'))
    else:
        pts = json.load(open(f'aa/sh_{n}.json'))['series']['0']
    R = load(n)
    end = R['info']['trace_time_range']['end_ns']
    B = 100_000
    nb = end // B + 1
    acc = [0.0] * nb
    wt = [0] * nb
    for p in pts:
        b = p['time_range']['start_ns'] // B
        acc[b] += p['value'] * p['time_range']['duration_ns']
        wt[b] += p['time_range']['duration_ns']
    ys = [acc[i] / wt[i] if wt[i] else 0 for i in range(nb)]
    W, H, L, T, Bm = 1000, 150, 40, 10, 24
    pw, ph = W - L - 10, H - T - Bm
    X = lambda i: L + pw * i / (nb - 1)
    Y = lambda v: T + ph * (1 - v / 100)
    d = f'M{X(0):.1f},{Y(0):.1f} ' + ' '.join(f'L{X(i):.1f},{Y(v):.1f}' for i, v in enumerate(ys)) + f' L{X(nb-1):.1f},{Y(0):.1f} Z'
    o = [f'<svg class="chart area" viewBox="0 0 {W} {H}" data-n="{nb}" data-l="{L}" data-pw="{pw}" data-ys="{",".join(f"{v:.0f}" for v in ys)}">']
    for v in (0, 50, 100):
        o.append(f'<line x1="{L}" y1="{Y(v):.1f}" x2="{W-10}" y2="{Y(v):.1f}" class="grid"/><text x="{L-6}" y="{Y(v)+4:.1f}" class="axis" text-anchor="end">{v}%</text>')
    for f in R['frames'][1:]:
        x = X(f['start_ns'] / B)
        o.append(f'<line x1="{x:.1f}" y1="{T}" x2="{x:.1f}" y2="{H-Bm}" class="fb"/>')
    o.append(f'<path d="{d}" style="fill:{color};fill-opacity:.25;stroke:{color};stroke-width:1.2"/>')
    for t in range(0, int(end / 1e6) + 1, 10):
        o.append(f'<text x="{X(t*1e6/B):.1f}" y="{H-6}" class="axis" text-anchor="middle">{t} ms</text>')
    o.append(f'<line class="xh" x1="0" y1="{T}" x2="0" y2="{H-Bm}" style="opacity:0"/></svg>')
    return f'<h4>{html.escape(title)}</h4>' + ''.join(o)


def metrics_table():
    rows = []
    for n, lab, t in SC:
        R = load(n)
        m = R['metrics'][-1]
        fr = [f['duration_ns'] / 1e6 for f in R['frames']]
        gpu = sum(s['ms'] for s in segs['data'][n]['segs'])
        draws = sum((a['b'] or 1) for a in R['actions']['Default'] if a['t'] == 'draw') / len(R['frames'])
        rows.append((lab, t, sum(fr) / len(fr), gpu, m['gr'], m['sm'], m['l2'], m['vram'], m['l2hit'], draws, segs['data'][n]['async_ms']))
    h = '<table><tr><th>場景</th><th>時間</th><th class="num">幀間隔</th><th class="num">GPU 工作</th><th class="num">GR 忙碌</th><th class="num">SM</th><th class="num">L2</th><th class="num">VRAM</th><th class="num">L2 命中</th><th class="num">draw／幀</th><th class="num">非同步 compute</th></tr>'
    for r in rows:
        gr_cls = ' class="num hot"' if r[4] > 80 else ' class="num"'
        h += (f'<tr><td>{html.escape(r[0])}</td><td>{r[1]}</td><td class="num">{r[2]:.1f} ms</td><td class="num">{r[3]:.1f} ms</td>'
              f'<td{gr_cls}>{r[4]:.0f}%</td><td class="num">{r[5]:.0f}%</td><td class="num">{r[6]:.0f}%</td><td class="num">{r[7]:.0f}%</td><td class="num">{r[8]:.0f}%</td><td class="num">{r[9]:.0f}</td><td class="num">{r[10]:.2f} ms</td></tr>')
    return h + '</table>'


STALL = {"Long Scoreboard": "等貼圖或顯存讀取", "Wait": "等固定延遲的指令相依", "Short Scoreboard": "等特殊函數（pow、exp）或共享記憶體",
         "Not Selected": "warp 已就緒，但排程器選了別人（代表很忙，不是壞事）", "Selected": "正在發指令（真的在工作）",
         "Math Pipe Throttle": "運算單元滿載", "MIO Throttle": "共享記憶體／特殊指令佇列滿", "Barrier": "等同一群組的其他執行緒（groupshared 同步）",
         "Texture Throttle": "貼圖單元佇列滿", "Immediate Constant Cache Miss": "常數快取未命中"}


def shader_table():
    d = json.load(open('aa/shmap.json', encoding='utf-8'))
    h = '<table><tr><th>Shader</th><th>類型</th><th class="num">取樣佔比</th><th>所在 pass</th><th>前兩大停頓原因</th></tr>'
    TY = {"fragment": "Pixel", "compute": "Compute", "vertex": "Vertex"}
    for p in d['top']:
        m = d['map'].get(p['hash'], {})
        where = max(m.items(), key=lambda x: x[1])[0] if m else '—'
        st = '<br>'.join(f'{html.escape(s)} {v:.0f}%：{STALL.get(s, "")}' for s, v in p['stalls'][:2])
        h += f'<tr><td><code>…{p["hash"][-6:]}</code></td><td>{TY.get(p["type"], p["type"])}</td><td class="num">{p["pct"]:.1f}%</td><td>{html.escape(where)}</td><td>{st}</td></tr>'
    return h + '</table>'


def build():
    chart, vals = stacked()
    shots = ''.join(
        f'<figure><img src="img/aa_{n}.jpg" loading="lazy" alt=""><figcaption>{html.escape(lab)}・{t}</figcaption></figure>'
        for n, lab, t in [("15_03_38", "過場動畫（略過畫面）", "15:03"), ("15_04_19", "浴室（室內）", "15:04"), ("15_08_22", "對話特寫", "15:08"),
                          ("15_16_51", "白果園・夕陽騎馬", "15:16"), ("15_24_28", "白果園・村莊騎馬", "15:24")])
    v = {n: vals[n] for n, _, _ in SC}
    return f'''
<p class="sub">資料來源：<code>D:\\unity\\3D\\Perf\\Nsight\\witcher3\\aa\\aa.ngfx-proj</code> 登記的 5 份 GPU Trace（2026-12-12 15:03～15:24），另加 12-09 那份對照。設定都相同：Top-Level Triage、Real-Time Shader Profiler、3 幀、<b>鎖在基礎時脈</b>（1320 MHz）、V-Sync 關。</p>
<h1>巫師3：五個場景的 GPU Trace 比較</h1>

<div class="grid3 shots">{shots}</div>

<div class="tiles">
<div class="tile"><b>1920×1080</b><span>這批的輸出解析度（12-09 是 1280×800）</span></div>
<div class="tile"><b>85～98%</b><span>GPU 忙碌比例：這批是 <strong>GPU 瓶頸</strong></span></div>
<div class="tile"><b>3.1～3.4 ms</b><span>SSR＋REBLUR：每個場景都是最大的單一區塊</span></div>
<div class="tile"><b>1700+</b><span>野外 GBuffer 階段的 draw 數（室內約 640）</span></div>
</div>

<h2 id="aa-1">1. 結論先講：解析度一提高，瓶頸就換到 GPU</h2>
{metrics_table()}
<p>12-09 那份（1280×800）GPU 只忙 49%，所以判斷是 CPU 瓶頸。今天這批改成 1080p 輸出後，GPU 忙碌比例上升到 85～98%，幀間隔和 GPU 的工作時間很接近：<b>同一個遊戲、同一台機器，瓶頸會隨解析度和場景換邊</b>。文章裡「巫師3是 CPU 瓶頸」的結論，要加上「在 1280×800」這個前提。</p>
<div class="note warn">這批都鎖在基礎時脈（1320 MHz），GPU 比平常慢，容易偏向 GPU 瓶頸。實際遊玩會加速到更高時脈，GPU 時間大約會少 25～30%，但 1080p 下仍然很接近 16.7 ms 的 60 FPS 預算。</div>
<p>內部渲染解析度沒有變：和 12-09 比，AO、光照、SSR 這類「隨像素數成長」的 pass 大約慢了 2～2.7 倍，接近 1920×1080 和 1280×800 的像素比，所以仍是 FSR 品質模式，內部約 1280×720。</p>

<h3>GPU 忙碌的時間線</h3>
<p>這是 Nsight 時間軸上「GR Engine Active」那一列的數據（每 0.1 ms 取平均，虛線是幀邊界）。滑鼠移上去可以看數值。</p>
{area('DEC09', '12-09 室內 1280×800：GPU 忙一陣、停一陣，在等 CPU')}
{area('15_16_51', '12-12 白果園 1080p：幾乎整段都是 100%，GPU 是瓶頸')}
{area('15_03_38', '12-12 過場動畫略過畫面：GPU 幾乎全閒（7%）')}
<p><b>過場動畫那份</b>每幀只有 6 個 draw、14 次 copy，GPU 只工作約 1.3 ms，幀間隔卻是 15～19 ms。這是預錄的影片：由 CPU 解碼，每幀把畫面 copy 上 GPU 就結束，幀率由影片決定。這份不納入下面的比較。</p>

<h2 id="aa-2">2. 每幀的 GPU 時間組成</h2>
<p>trace 本身沒有 pass 名稱。方法：每幀的 dispatch 順序和第①頁 capture 完全一致（37 個；有幾幀在最前面多 1 個），用 dispatch 當錨點切段，再對回 capture 已確認的 pass。GBuffer 和局部光源陰影之間沒有 dispatch 可以分隔，所以合成一段。</p>
{chart}
<ol>
<li><b>SSR＋REBLUR 在 1080p 下每個場景都要 3.1～3.4 ms</b>，佔 18～23%，是最大的固定成本。它和場景內容無關，只和像素數有關。</li>
<li><b>野外的 GBuffer 階段暴增</b>：浴室 1.8 ms（641 draw）→ 白果園 3.0～3.8 ms（1700+ draw）。草、樹、灌木大量增加 draw 數，vertex shader 的取樣佔比也從室內的 7～10% 升到 15～17%。</li>
<li><b>陰影在每個場景都要 2.9～4.2 ms</b>。對話特寫畫面裡只有兩個人，CSM 仍畫了 525 個 draw、3.25 ms。陰影的成本由場景決定，不是由鏡頭看到什麼決定。</li>
<li><b>對話特寫的升頻後處理明顯較重</b>（1.07 ms、7 個 draw；其他場景 0.5～0.8 ms、3 個 draw），很可能是過場鏡頭才開的景深。</li>
<li><b>畫面尾段（Bloom、調色、UI）在 1080p 遊玩畫面要 1.2～2.2 ms</b>，佔 8～12%，大部分是 UI：HUD、小地圖、字幕的每個元素都是「copy＋draw」一組。</li>
<li>FSR 約 1.2 ms、AO 約 1 ms、tiled 光照約 1 ms，各場景都差不多。</li>
</ol>

<h2 id="aa-3">3. 最熱的 shader 在哪個 pass（白果園・夕陽）</h2>
<p>Real-Time Shader Profiler 的取樣，按每個 pass 的時間範圍再查一次，就知道 shader 屬於哪一段（shader 沒有除錯資訊，只能用雜湊值識別）：</p>
{shader_table()}
<p>整體來看，compute 佔取樣的 43～59%，pixel 佔 28～38%，vertex 在野外升到 15～17%。各場景最熱的 shader 幾乎是同一批（AO、FSR、REBLUR、tiled 光照、尾段的全螢幕 pass），也就是<b>畫面後段的螢幕空間效果是固定支出</b>，場景越簡單，它們的佔比越高。</p>
<div class="note">尾段最熱的 pixel shader（…7cbac2，6～11%）停頓型態是 Wait＋Short Scoreboard，和第①頁調色 LUT 大量 <code>pow</code> 的特徵一致。不過 trace 裡尾段沒有任何單一 draw 超過 0.14 ms，所以第①頁 capture 重播量到的 1.07 ms 仍視為重播誤差。</div>

<h2 id="aa-4">4. 對 Super1 的補充啟示</h2>
<table>
<tr><th>這批 trace 看到的</th><th>對 Super1 的意義</th></tr>
<tr><td>瓶頸隨解析度換邊（1280×800 CPU → 1080p GPU）</td><td>量測要固定解析度和場景；第一關要在<b>目標解析度</b>（2560×1440 固定比例）下測</td></tr>
<tr><td>螢幕空間效果（SSR、AO、FSR）是固定支出，加起來約 5～6 ms</td><td>URP 的 SSAO、螢幕空間效果、升頻都是「每像素」成本，Render Scale 是最直接的旋鈕</td></tr>
<tr><td>植被讓 draw 數翻倍、vertex 成本上升</td><td>第一關的森林要靠 GPU Resident Drawer／instancing 合批，遠處用卡片</td></tr>
<tr><td>對話特寫照樣畫完整的陰影</td><td>演出或 UI 全螢幕時，可以暫停或降低戰場陰影的更新</td></tr>
<tr><td>UI 1～2 ms</td><td>UI 元素多、材質多時也要量；能合批就合批</td></tr>
<tr><td>預錄影片時 GPU 幾乎全閒</td><td>播影片時的效能問題在 CPU 解碼，不在 GPU</td></tr>
</table>
'''

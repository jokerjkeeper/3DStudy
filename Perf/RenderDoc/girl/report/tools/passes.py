# -*- coding: utf-8 -*-
"""把 perf.json 依事件範圍分 pass，輸出 passes.json 與各類統計。"""
import json, sys, os
D = os.path.join(os.path.dirname(__file__), '..', '..', 'data')
d = json.load(open(os.path.join(D, 'perf.json'), encoding='utf-8'))
A = d['actions']
PASSES = [  # (key, 名稱, 起, 迄)
 ('misc',   '前置（探針／小 RT）',        0, 65),
 ('shadow', '主光陰影（2048×4 cascade）',  66, 2191),
 ('ashadow','附加光陰影（512²）',           2192, 2571),
 ('lut',    '內建 LUT 烘焙',              2572, 2574),
 ('scene',  '主 pass：場景不透明',          2575, 6082),
 ('char',   '主 pass：角色本體',            6083, 6548),
 ('outline','主 pass：角色描邊',            6549, 6728),
 ('sky',    '主 pass：天空',               6729, 6729),
 ('resolve1','MSAA Resolve（顏色＋法線）',  6730, 6733),
 ('ss',     '深度複製＋螢幕空間（SSAO）',    6734, 6911),
 ('trans',  '半透明',                       6912, 7336),
 ('taa',    'Resolve＋歷史／遮罩',          7337, 7419),
 ('bloom',  'Bloom',                       7420, 7534),
 ('comp',   '合成（Bloom＋暗角＋LUT＋縮放）', 7535, 7560),
 ('ui',     'UI',                          7561, 7600),
 ('blit',   '輸出到 BackBuffer',            7601, 99999),
]
out = []
for k, n, a, b in PASSES:
    xs = [x for x in A if a <= x['eid'] <= b]
    draws = [x for x in xs if x['flags'] & 2]
    out.append({'key': k, 'name': n, 'eid': [a, min(b, A[-1]['eid'])],
                'ms': sum(x.get('gpu_ms', 0) for x in xs),
                'draws': len(draws), 'dispatch': sum(1 for x in xs if x['flags'] & 4),
                'resolve': sum(1 for x in xs if 'Resolve' in x['name']),
                'clears': sum(1 for x in xs if 'Clear' in x['name']),
                'prims': sum(x.get('prims', 0) for x in xs),
                'ps': sum(x.get('ps', 0) for x in xs),
                'samples': sum(x.get('samples', 0) for x in xs),
                'vs': sum(x.get('vs', 0) for x in xs),
                'cs': sum(x.get('cs', 0) for x in xs)})
json.dump(out, open(os.path.join(D, 'passes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
tot = sum(p['ms'] for p in out)
for p in out:
    print(f"{p['name']:<28}{p['ms']:7.3f} {p['ms']/tot*100:5.1f}%  dc{p['draws']:4d} disp{p['dispatch']} res{p['resolve']} prims{p['prims']:>8} ps{p['ps']:>10} samp{p['samples']:>10}")
print('total', tot)

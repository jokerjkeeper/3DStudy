# -*- coding: utf-8 -*-
"""把 data/img 的匯出圖整理成報告用的 jpg（Unity 中間 RT 上下翻正、深度／AO／遮罩拉對比、overdraw 上色）。"""
import os, sys
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import cv2, numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', '..', 'data', 'img')
DST = os.path.join(HERE, '..', 'img')
os.makedirs(DST, exist_ok=True)
W = 1280

def out(im, name, w=W):
    im = im.convert('RGB')
    if im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    im.save(os.path.join(DST, name + '.jpg'), quality=86)

def load(name, flip=True):
    im = Image.open(os.path.join(SRC, name + '.png'))
    return ImageOps.flip(im) if flip else im

def norm(a, lo=None, hi=None, gamma=1.0):
    a = a.astype(np.float32)
    lo = np.percentile(a, 1) if lo is None else lo
    hi = np.percentile(a, 99.5) if hi is None else hi
    a = np.clip((a - lo) / max(hi - lo, 1e-6), 0, 1) ** gamma
    return Image.fromarray((a * 255).astype(np.uint8))

# 一般畫面
out(load('final', False), 'final')
for n in ['scene_only', 'with_char', 'with_outline', 'after_ss', 'after_trans', 'taa_7361', 'normal', 'half_6864']:
    out(load(n), n)
# 光照前後放大比對：角色區域
# 深度：反向 Z，取非 0 拉對比
for n in ['depth_main', 'shadow_main']:
    a = np.array(Image.open(os.path.join(SRC, n + '.png')).convert('I;16') if False else Image.open(os.path.join(SRC, n + '.png')))
    if a.ndim == 3: a = a[..., 0]
    nz = a[a > 0]
    im = norm(a, np.percentile(nz, 1) if nz.size else 0, np.percentile(nz, 99.5) if nz.size else 1, 0.6)
    im = ImageOps.flip(im)
    if n == 'shadow_main':
        d = ImageDraw.Draw(im); s = im.width // 2
        d.line([(s, 0), (s, im.height)], fill=255, width=6); d.line([(0, s), (im.width, s)], fill=255, width=6)
        out(im, n, 900)
    else:
        out(im, n)
# AO（R 通道）
for n in ['cs_6797_uav0', 'cs_6821_uav0']:
    a = np.array(Image.open(os.path.join(SRC, n + '.png')).convert('RGB'))[..., 0]
    out(ImageOps.flip(norm(a, 0, 255)), n)
# 遮罩
a = np.array(Image.open(os.path.join(SRC, 'mask_7378.png')).convert('RGB'))[..., 0]
out(ImageOps.flip(norm(a)), 'mask_7378')
# Bloom：亮度拉高
for n in ['prefilter', 'bloom_up']:
    a = np.array(Image.open(os.path.join(SRC, n + '.png')).convert('RGB')).astype(np.float32)
    a = np.clip(a * 6, 0, 255).astype(np.uint8)
    out(ImageOps.flip(Image.fromarray(a)), n)
# overdraw 熱度圖
def heat(name, vmax):
    a = cv2.imread(os.path.join(SRC, name + '.exr'), cv2.IMREAD_UNCHANGED)[..., 0]
    a = np.flipud(a)
    t = np.clip(a / vmax, 0, 1)
    rgb = cv2.applyColorMap((t * 255).astype(np.uint8), cv2.COLORMAP_TURBO)[..., ::-1]
    rgb[a == 0] = 0
    im = Image.fromarray(rgb)
    # 色條
    bar = Image.new('RGB', (im.width, 70), (25, 25, 25)); d = ImageDraw.Draw(bar)
    try: f = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 34)
    except Exception: f = None
    for x in range(40, im.width - 40):
        v = (x - 40) / (im.width - 80)
        c = cv2.applyColorMap(np.array([[int(v * 255)]], np.uint8), cv2.COLORMAP_TURBO)[0, 0][::-1]
        d.line([(x, 8), (x, 30)], fill=tuple(int(k) for k in c))
    for i in range(0, vmax + 1, max(1, vmax // 8)):
        x = 40 + (im.width - 80) * i / vmax
        d.text((x - 8, 32), str(i), fill=(230, 230, 230), font=f)
    full = Image.new('RGB', (im.width, im.height + 70)); full.paste(im, (0, 0)); full.paste(bar, (0, im.height))
    out(full, name)
    return a
a = heat('od_all', 12)
b = heat('od_trans', 6)
import json
st = {'od_all': {'mean': float(a.mean()), 'p50': float(np.percentile(a, 50)), 'p90': float(np.percentile(a, 90)),
                 'p99': float(np.percentile(a, 99)), 'ge5': float((a >= 5).mean()), 'ge8': float((a >= 8).mean())},
      'od_trans': {'mean': float(b.mean()), 'cover': float((b > 0).mean()), 'p99': float(np.percentile(b, 99))}}
json.dump(st, open(os.path.join(HERE, '..', '..', 'data', 'overdraw.json'), 'w'), indent=1)
print(st)

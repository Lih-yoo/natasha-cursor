# -*- coding: utf-8 -*-
"""从 Q 版形象图抠出透明背景,生成指针用的多尺寸 PNG。"""
from PIL import Image, ImageFilter
import numpy as np
from collections import deque
import os

SRC = r"C:\Users\Administrator\Desktop\Chibi_mascot_based_on_the_refe_2026-12-04T12-19-48.png"
OUT = r"C:\Users\Administrator\WorkBuddy\2026-12-06-16-40-48\natasha_cursor\assets"
os.makedirs(OUT, exist_ok=True)

im = Image.open(SRC).convert("RGB")
a = np.array(im)
h, w = a.shape[:2]
print("source:", im.size)

# 背景判定:亮度高且接近中性色(白/浅灰)
mx = a.max(axis=2); mn = a.min(axis=2)
bg_candidate = (mn > 232) & ((mx - mn) < 18)

# 从四边 flood-fill,只去掉与边缘连通的背景 —— 玩偶内部高光得以保留
visited = np.zeros((h, w), dtype=bool)
dq = deque()
for x in range(w):
    for y in (0, h-1):
        if bg_candidate[y, x] and not visited[y, x]:
            visited[y, x] = True; dq.append((y, x))
for y in range(h):
    for x in (0, w-1):
        if bg_candidate[y, x] and not visited[y, x]:
            visited[y, x] = True; dq.append((y, x))

print("seed pixels:", len(dq))
while dq:
    y, x = dq.popleft()
    for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
        ny, nx = y+dy, x+dx
        if 0 <= ny < h and 0 <= nx < w and not visited[ny,nx] and bg_candidate[ny,nx]:
            visited[ny,nx] = True
            dq.append((ny,nx))

removed = int(visited.sum())
print("removed bg pixels:", removed, f"({removed/(h*w)*100:.1f}%)")

alpha = np.where(visited, 0, 255).astype(np.uint8)
alpha_img = Image.fromarray(alpha, "L")
# 只羽化边缘,避免整体变糊:轻微高斯
alpha_img = alpha_img.filter(ImageFilter.GaussianBlur(0.8))

rgba = im.convert("RGBA")
rgba.putalpha(alpha_img)
bbox = alpha_img.getbbox()
rgba = rgba.crop(bbox)
print("tight bbox:", bbox, "->", rgba.size)

# 存一份高清透明图
rgba.save(os.path.join(OUT, "chibi_base.png"))

# 生成指针用的几个尺寸(指针主体 ≈ 72px,预览放大)
for size in (72, 96, 160, 256):
    r = rgba.resize((size, size), Image.LANCZOS)
    r.save(os.path.join(OUT, f"chibi_{size}.png"))
    print(f"chibi_{size}.png saved")

# 预览
prev = Image.new("RGB", (600, 320), (235, 235, 235))
big = rgba.resize((300, 300), Image.LANCZOS)
prev.paste(big, (10, 10), big)
small = rgba.resize((140, 140), Image.LANCZOS)
prev.paste(small, (340, 20), small)
prev.save(os.path.join(OUT, "_chibi_preview.png"))
print("preview saved")

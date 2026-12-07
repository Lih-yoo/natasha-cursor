# -*- coding: utf-8 -*-
"""批量抠掉四张姿势图的背景,裁紧并统一高度,供指针程序使用。"""
from PIL import Image, ImageFilter
import numpy as np
from collections import deque
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PDIR = os.path.join(HERE, "assets", "poses")
OUT = os.path.join(HERE, "assets")

# 按生成时间排序:point, sit, eat, back(撅屁股)
FILES = {
    "pose_point.png": "Keep_the_EXACT_same_character__2026-12-06T09-48-45.png",
    "pose_sit.png":   "Keep_the_EXACT_same_character__2026-12-06T09-50-28.png",
    "pose_eat.png":   "Keep_the_EXACT_same_character__2026-12-06T09-50-49.png",
    "pose_butt.png":  "Keep_the_EXACT_same_cute_chibi_2026-12-06T09-51-32.png",
}


def remove_bg(im):
    a = np.array(im.convert("RGB"))
    h, w = a.shape[:2]
    mx, mn = a.max(axis=2), a.min(axis=2)
    # 背景:亮且接近中性色
    bg = (mn > 218) & ((mx - mn) < 24)
    visited = np.zeros((h, w), dtype=bool)
    dq = deque()
    for x in range(w):
        for y in (0, h - 1):
            if bg[y, x] and not visited[y, x]:
                visited[y, x] = True; dq.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if bg[y, x] and not visited[y, x]:
                visited[y, x] = True; dq.append((y, x))
    while dq:
        y, x = dq.popleft()
        for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and bg[ny, nx]:
                visited[ny, nx] = True; dq.append((ny, nx))
    alpha = np.where(visited, 0, 255).astype(np.uint8)
    al = Image.fromarray(alpha, "L").filter(ImageFilter.GaussianBlur(0.7))
    rgba = im.convert("RGBA"); rgba.putalpha(al)
    bbox = al.getbbox()
    if bbox:
        rgba = rgba.crop(bbox)
    return rgba


for outname, srcname in FILES.items():
    src = os.path.join(PDIR, srcname)
    im = Image.open(src).convert("RGB")
    rgba = remove_bg(im)
    rgba.save(os.path.join(OUT, outname))
    print(f"{outname}: {rgba.size}")

# 拼预览
prev = Image.new("RGB", (4 * 260, 300), (248, 244, 240))
for i, outname in enumerate(FILES):
    im = Image.open(os.path.join(OUT, outname)).convert("RGBA")
    im.thumbnail((240, 260))
    prev.paste(im, (i * 260 + (260-im.width)//2, 10), im)
prev.save(os.path.join(PDIR, "_poses_clean.png"))
print("preview saved")

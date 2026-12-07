# -*- coding: utf-8 -*-
"""批量抠掉 poses2 五张姿势图的背景,存到 assets。"""
from PIL import Image, ImageFilter
import numpy as np
from collections import deque
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PDIR = os.path.join(HERE, "assets", "poses2")
OUT = os.path.join(HERE, "assets")

FILES = {
    "pose_ball.png":  "Keep_the_EXACT_same_cute_chibi_2026-12-06T10-07-15.png",
    "pose_snack.png": "Keep_the_EXACT_same_cute_chibi_2026-12-06T10-07-33.png",
    "pose_punch.png": "Keep_the_EXACT_same_cute_chibi_2026-12-06T10-07-49.png",
    "pose_cheer.png": "Keep_the_EXACT_same_cute_chibi_2026-12-06T10-08-05.png",
    "pose_watch.png": "Keep_the_EXACT_same_cute_chibi_2026-12-06T10-08-21.png",
}

def remove_bg(im):
    a = np.array(im.convert("RGB"))
    h, w = a.shape[:2]
    mx, mn = a.max(axis=2), a.min(axis=2)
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
    al = Image.fromarray(np.where(visited, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.7))
    rgba = im.convert("RGBA"); rgba.putalpha(al)
    bbox = al.getbbox()
    return rgba.crop(bbox) if bbox else rgba

for outname, srcname in FILES.items():
    im = Image.open(os.path.join(PDIR, srcname)).convert("RGB")
    rgba = remove_bg(im)
    rgba.save(os.path.join(OUT, outname))
    print(f"{outname}: {rgba.size}")

prev = Image.new("RGB", (5 * 240, 280), (248, 244, 240))
for i, outname in enumerate(FILES):
    im = Image.open(os.path.join(OUT, outname)).convert("RGBA")
    im.thumbnail((220, 250))
    prev.paste(im, (i * 240 + (240-im.width)//2, 10), im)
prev.save(os.path.join(PDIR, "_poses2_clean.png"))
print("preview saved")

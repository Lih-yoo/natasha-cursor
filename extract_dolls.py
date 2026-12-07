# -*- coding: utf-8 -*-
"""从截图中抠出四个娜塔莎玩偶的头部,生成透明 PNG。"""
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
import os

SRC = r"C:\Users\Administrator\Desktop\微信图片_20261204182303_45_15.jpg"
OUT = r"C:\Users\Administrator\WorkBuddy\2026-12-06-16-40-48\natasha_cursor\assets"
os.makedirs(OUT, exist_ok=True)

# 预览图 (760x1021) 来自原图 crop((0,350,1280,2070)) 后 thumbnail(760,1100)
# 缩放系数
PREVIEW_W = 760
SCALE = 1280 / PREVIEW_W          # 1.6842
Y_OFFSET = 350

def to_orig(pt):
    x, y = pt
    return (int(round(x * SCALE)), int(round(Y_OFFSET + y * SCALE)))

def to_orig_poly(poly):
    return [to_orig(p) for p in poly]

# 四个玩偶头部的多边形轮廓(预览坐标),描点来自坐标网格图
DOLLS = {
    "blue": {
        "poly": [(310,145),(360,155),(400,190),(425,240),(425,300),
                 (405,340),(370,360),(310,365),(255,355),(215,325),
                 (195,280),(195,225),(215,180),(255,155)],
        "cut":   (180, 130, 445, 385),   # 裁剪框(预览坐标)
        "label": "左键 · 嘟嘴亲亲",
    },
    "purple": {
        # 收紧轮廓,左下避开红玩偶面部
        "poly": [(550,205),(610,220),(648,260),(662,305),(650,365),
                 (615,405),(575,420),(525,405),(495,375),(478,335),
                 (472,285),(492,240),(525,213)],
        "cut":   (460, 195, 675, 435),
        # 仅排除左下角被红玩偶遮住的极小区域
        "exclude": [(460,380),(500,380),(500,435),(460,435)],
        "label": "侧键 · 撇嘴生气",
    },
    "red": {
        "poly": [(425,315),(460,325),(485,355),(495,395),(485,435),
                 (455,460),(415,468),(380,455),(360,425),(352,385),
                 (365,350),(395,325)],
        "cut":   (335, 300, 510, 480),
        "label": "右键 · 吐舌头",
    },
    "green": {
        "poly": [(150,625),(210,635),(260,675),(285,730),(285,790),
                 (260,840),(210,870),(150,878),(90,865),(45,830),
                 (20,780),(20,720),(45,675),(90,640)],
        "cut":   (5, 610, 300, 895),
        "label": "默认 · 吐舌卖萌",
    },
}

im = Image.open(SRC).convert("RGB")
arr = np.array(im)

for name, cfg in DOLLS.items():
    x0,y0,x1,y1 = cfg["cut"]
    ox0,oy0 = to_orig((x0,y0)); ox1,oy1 = to_orig((x1,y1))
    crop = im.crop((ox0,oy0,ox1,oy1))
    ca = np.array(crop).astype(np.int16)

    # 多边形 mask(在原图坐标,再平移到裁剪框坐标)
    mask = Image.new("L", crop.size, 0)
    d = ImageDraw.Draw(mask)
    poly = [(x-ox0, y-oy0) for x,y in to_orig_poly(cfg["poly"])]
    d.polygon(poly, fill=255)
    if "exclude" in cfg:
        ex = [(x-ox0, y-oy0) for x,y in to_orig_poly(cfg["exclude"])]
        d.polygon(ex, fill=0)

    # 亮度阈值:玩偶暗,背景亮
    lum = 0.299*ca[:,:,0] + 0.587*ca[:,:,1] + 0.114*ca[:,:,2]
    alpha = np.where(lum < 185, 255, 0).astype(np.uint8)
    alpha = Image.fromarray(alpha)
    # 用多边形 mask 求交
    alpha = Image.composite(alpha, Image.new("L", crop.size, 0), mask)
    # 轻微羽化 + 中值去噪
    alpha = alpha.filter(ImageFilter.MedianFilter(3))
    alpha = alpha.filter(ImageFilter.GaussianBlur(0.8))

    rgba = crop.convert("RGBA")
    rgba.putalpha(alpha)
    # 裁掉全透明边缘
    bbox = alpha.getbbox()
    if bbox:
        rgba = rgba.crop(bbox)
    # 缩放到合适尺寸(高度约 220px,保留清晰度)
    maxh = 240
    if rgba.height > maxh:
        w = int(rgba.width * maxh / rgba.height)
        rgba = rgba.resize((w, maxh), Image.LANCZOS)
    rgba.save(os.path.join(OUT, f"doll_{name}.png"))
    print(f"{name:7s} -> {rgba.size}, {cfg['label']}")

# 生成预览拼图
prevs = []
for name in ["green","blue","purple","red"]:
    p = Image.open(os.path.join(OUT, f"doll_{name}.png")).convert("RGBA")
    prevs.append((name,p))
canvas = Image.new("RGBA", (4*260, 300), (245,245,245,255))
from PIL import ImageFont
d = ImageDraw.Draw(canvas)
for i,(name,p) in enumerate(prevs):
    px = i*260 + (260-p.width)//2
    py = 10
    canvas.alpha_composite(p, (px,py))
    d.text((i*260+10, 265), f"{name}: {DOLLS[name]['label']}", fill=(20,20,20,255))
canvas.convert("RGB").save(os.path.join(OUT,"_dolls_preview.png"))
print("preview saved")

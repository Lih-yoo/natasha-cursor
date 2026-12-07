# -*- coding: utf-8 -*-
"""设计一个粉色可爱风格的鼠标指针 .cur 文件。"""
from PIL import Image, ImageDraw
import struct, os

OUT = r"C:\Users\Administrator\WorkBuddy\2026-12-06-16-40-48\natasha_cursor\assets"
os.makedirs(OUT, exist_ok=True)

S = 6          # 超采样倍数
N = 32         # 最终尺寸
size = N * S

def build_arrow():
    """粉色爱心箭头指针"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # 经典箭头轮廓(放大坐标)
    pts = [(2,2), (2,25), (8,19), (12,28), (17,25), (13,17), (23,17)]
    pts = [(x*S, y*S) for x, y in pts]
    # 深色描边(画粗一点)
    d.line(pts + [pts[0]], fill=(150, 45, 95, 255), width=3*S, joint="curve")
    # 粉色填充
    d.polygon(pts, fill=(255, 138, 186, 255))
    # 白色高光
    d.line([(4*S, 5*S), (4*S, 20*S)], fill=(255, 255, 255, 210), width=2*S)
    # 箭头上的小爱心(参数方程)
    import math
    hx, hy, r = 18*S, 8*S, 4*S
    hp = []
    for i in range(30):
        t = 2*math.pi*i/30
        x = 16*math.sin(t)**3
        y = 13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t)
        hp.append((hx + x*r/17.0, hy - y*r/17.0))
    d.polygon(hp, fill=(255, 255, 255, 230))
    return img.resize((N, N), Image.LANCZOS)

def build_gem():
    """钻石/宝石风格指针(备选)"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(3,2), (3,24), (9,18), (14,28), (19,25), (14,17), (24,17)]
    pts = [(x*S, y*S) for x, y in pts]
    d.line(pts + [pts[0]], fill=(120, 80, 40, 255), width=3*S, joint="curve")
    d.polygon(pts, fill=(255, 214, 92, 255))
    d.line([(5*S, 6*S), (5*S, 19*S)], fill=(255, 255, 255, 220), width=2*S)
    return img.resize((N, N), Image.LANCZOS)

def save_cur(img, path, hotspot=(2, 2)):
    """把 RGBA 图存成 .cur(Windows 光标格式),带 hotspot。"""
    tmp = path + ".tmp.ico"
    img.save(tmp, format="ICO", sizes=[(N, N)])
    data = bytearray(open(tmp, "rb").read())
    # ICONDIR: [0:2]保留 [2:4]类型(1=ico,2=cur) [4:6]数量
    data[2:4] = struct.pack("<H", 2)
    # ICONDIRENTRY 起始于 6: [6]宽 [7]高 [8]色数 [9]保留
    # [10:12]planes -> CUR 里是 hotspot X ; [12:14]bitCount -> hotspot Y
    data[10:12] = struct.pack("<H", hotspot[0])
    data[12:14] = struct.pack("<H", hotspot[1])
    open(path, "wb").write(data)
    os.remove(tmp)
    print("saved:", path, os.path.getsize(path), "bytes")

arrow = build_arrow()
arrow.save(os.path.join(OUT, "cursor_preview.png"))
save_cur(arrow, os.path.join(OUT, "natasha.cur"), hotspot=(2, 2))

gem = build_gem()
save_cur(gem, os.path.join(OUT, "natasha_gem.cur"), hotspot=(2, 2))
print("done")

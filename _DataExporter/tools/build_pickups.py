# -*- coding: utf-8 -*-
# 주인공 발밑 링과 아이템 테두리 빛. 떨어지는 아이템 그림은 build_dot_ui.py 가 ComfyUI 원화로 만든다
#
# 사용: python build_pickups.py    hero_ring.png 를 쓴다

from PIL import Image, ImageFilter
import os, sys
from pixkit import W, H, big
sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DST = os.path.join(ROOT, r"Assets\_Art\Sprites")
UP = 4


def glow_of(img, grow, strength=1.0):
    # 도트 링: 64 격자로 내려 1도트씩 키운 링을 알파 단계로 쌓고 최근접으로 다시 키운다 (가우시안 번짐 안 씀)
    a0 = img.split()[3].resize((W, H), Image.NEAREST).point(lambda v: 255 if v > 40 else 0)
    steps = [0.7, 0.4, 0.2]
    masks = [a0]
    for i in range(grow):
        masks.append(masks[-1].filter(ImageFilter.MaxFilter(3)))
    out = Image.new("L", (W, H), 0)
    for i in range(grow, 0, -1):
        out.paste(int(255 * steps[min(i - 1, 2)] * strength), (0, 0, W, H), masks[i])
    g = Image.new("RGBA", img.size, (255, 255, 255, 0))
    g.putalpha(out.resize(img.size, Image.NEAREST))
    return g


def hero_ring():
    """주인공 발밑 링 — 흰 도트 타원 고리(바깥 진하게 · 안쪽 옅게). 바닥에 눕혀 쓰고 색은 런타임 틴트 (Art2DBuilder FootRing)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = im.load()
    cx, cy, r = 31.5, 31.5, 20.0
    for y in range(H):
        for x in range(W):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if r - 1.5 <= d < r + 1.5:
                px[x, y] = (255, 255, 255, 255)
            elif r - 3.5 <= d < r - 1.5:
                px[x, y] = (255, 255, 255, 90)
    return big(im, UP)


if __name__ == "__main__":
    hero_ring().save(os.path.join(DST, "hero_ring.png"))
    print("발밑 링")

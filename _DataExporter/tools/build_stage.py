# -*- coding: utf-8 -*-
# 맵 바닥 · 소품 생성기 v2 - SlayerDog 도트 (볼트 SlayerDog/SlayerDog 기획서.md 맵 10)
#
# 규칙
# - 바닥 타일 한 장 = 셀 하나 = 2 유닛. 64 도트를 ×4 확대 256px, PPU 128 (build_meta 배율 표 4)
# - 바닥은 이어 붙는다: 무늬는 64 주기로 맞추고 점 장식은 가장자리를 넘으면 반대편으로 감는다
# - 바닥 대비는 낮게, 외곽선 없음. 캐릭터 · 적이 외곽선으로 서고 바닥은 뒤로 물러난다
# - 위험 색(레드오렌지)은 바닥에 넓게 쓰지 않는다. 바닥 색은 아래 THEMES, 결만 원화에서 가져온다
# - 소품은 빌보드로 선다(TilemapStreamer). 원화는 comfy_dot_ui.py 의 prop_* · ground_*
# - 맵마다 Assets/_Art/Stage/<key>/ 에 tile_stage_1~4 · deco_* 를 쓴다. Art2DBuilder 가 폴더마다 바닥 프리팹
#   obj_ground_<key> 를 굽고, Tables/map 의 groundKey 가 그 주소를 가리킨다 (key 는 gen_slayer.js MAPS 와 같다)
# - 하위 폴더도 ×4 배율이라 build_meta 배율 표(_art_scale.json)에 폴더마다 적는다
#
# 사용: python build_stage.py [--preview]

from PIL import Image, ImageDraw
import os, sys, json, random, math
from pixkit import *
import numpy as np
from build_dot_ui import raw, lifted, PICK

# 채택한 원화 (seed, 번호) — comfy_dot_ui.py gen
for _k, _v in dict(sakura=2, stone_lantern=(200, 2), snow_rock=2, target=2, palace_wall=2, pine=1, red_lantern=(200, 1),
                   blue_lantern=2, chimney=1, bamboo=(200, 1), temple_bell=1, stupa=1, talisman_post=(200, 1), peach_tree=1,
                   float_rock=2, banner=(200, 2), fountain=2, barrel=2, bookshelf=1, crystal=(200, 2), candelabra=1,
                   runestone=1, ice_spike=(200, 2), snow_pine=2, mushroom=1, stump=2, vine_bush=(200, 2), cannon=2,
                   crate=2).items():
    PICK["prop_" + _k] = _v if isinstance(_v, tuple) else (100, _v)
CROP = {"stone_lantern": (0.45, 0.0, 0.9, 1.0)}     # 한 장에 여럿 그려진 원화에서 쓸 칸 (가로 · 세로 비율)
sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DST = os.path.join(ROOT, r"Assets\_Art\Stage")
PREVIEW_DIR = os.path.join(ROOT, "_DataExporter", "preview", "maps")
UP = 4


# ---------------------------------------------------------------- 바닥

def wrap_px(d, x, y, c):
    d.point((x % W, y % H), fill=c)


def wrap_blob(d, x, y, pts, c):
    for dx, dy in pts:
        wrap_px(d, x + dx, y + dy, c)


def speckle(d, rnd, n, cols):
    for _ in range(n):
        x, y = rnd.randrange(W), rnd.randrange(H)
        c = cols[rnd.randrange(len(cols))]
        wrap_px(d, x, y, c)
        if rnd.random() < 0.5:
            wrap_px(d, x + 1, y, c)


PETAL = [(0, 0), (1, 0), (0, 1)]
PEBBLE = [(0, 0), (1, 0), (0, 1), (1, 1)]
TUFT = [(0, 0), (1, -1), (2, 0), (1, 0)]
LEAF = [(0, 0), (1, 0), (1, 1), (2, 1)]


def floor_pattern(d, t, variant, rnd):
    k = t["pattern"]
    a, b = t["floor"], t["alt"]
    det = t["detail"]
    if k == "roof":
        # 기와 줄: 16 도트마다 한 줄, 반 칸씩 엇갈린 둥근 끝
        for row in range(0, 64, 8):
            d.line([(0, row + 7), (63, row + 7)], fill=b)
            off = 0 if (row // 8) % 2 == 0 else 8
            for x in range(off, 64 + 16, 16):
                d.line([((x - 1) % 64, row), ((x - 1) % 64, row + 6)], fill=b)
    elif k == "cobble":
        for row in range(0, 64, 16):
            off = 0 if (row // 16) % 2 == 0 else 8
            d.line([(0, row), (63, row)], fill=b)
            for x in range(off, 64 + 16, 16):
                d.line([(x % 64, row), (x % 64, row + 15)], fill=b)
    elif k == "planks":
        for x in range(0, 64, 16):
            d.line([(x, 0), (x, 63)], fill=b)
            seam = (x * 7 + variant * 13) % 64
            d.line([(x, seam), (x + 15, seam)], fill=b)
            wrap_px(d, x + 3, seam + 4, det)
            wrap_px(d, x + 12, seam - 5, det)
    elif k == "carpet":
        for x in range(0, 64, 32):
            d.line([(x + 1, 0), (x + 1, 63)], fill=b)
            d.line([(0, x + 1), (63, x + 1)], fill=b)
        if variant in (2, 4):
            for i in range(-4, 5):
                wrap_px(d, 16 + i, 16 + abs(i) - 4, det)
                wrap_px(d, 16 + i, 16 - abs(i) + 4, det)
                wrap_px(d, 48 + i, 48 + abs(i) - 4, det)
                wrap_px(d, 48 + i, 48 - abs(i) + 4, det)
    elif k == "ice":
        if variant in (2, 3):
            x, y = rnd.randrange(64), rnd.randrange(64)
            for _ in range(22):
                wrap_px(d, x, y, b)
                x += rnd.choice((1, 1, 0))
                y += rnd.choice((1, 0, -1))
    elif k == "cloud":
        if variant in (2, 4):
            cx, cy = 20 + variant * 6, 30
            for i in range(14):
                ang = i * 0.45
                wrap_px(d, int(cx + math.cos(ang) * (3 + i * 0.5)), int(cy + math.sin(ang) * (3 + i * 0.5)), det)

    # 점 장식 — 변형마다 양이 다르다 (1 = 거의 없음)
    shape = {"petals": PETAL, "pebbles": PEBBLE, "tufts": TUFT, "leaves": LEAF}.get(t.get("dots"))
    if shape:
        n = {1: 1, 2: 4, 3: 7, 4: 2, 5: 3, 6: 0, 7: 5, 8: 2}[variant]
        for _ in range(n):
            wrap_blob(d, rnd.randrange(64), rnd.randrange(64), shape, det)


# 바닥 타일 변형 수 (Art2DBuilder.GrassTileNames 와 같게)
TILE_VARIANTS = 8


def ground_tex(key, n):
    """ComfyUI 바닥 원화의 n 번째 조각 → 64×64 명암. 마주 보는 가장자리가 이어지게 디더로 겹친다."""
    PICK["ground_" + key] = (200, 1)
    g = np.asarray(raw("ground_" + key).convert("L"), np.float32)
    if key == "skull_deck":
        g = g.T                                    # 널빤지는 세로결
    x, y = ((0, 0), (512, 0), (0, 512), (512, 512), (256, 256), (256, 0), (0, 256), (256, 512))[n]
    t = np.asarray(Image.fromarray(g[y:y + 512, x:x + 512].astype(np.uint8)).resize((64, 64), Image.BOX), np.float32)
    yy, xx = np.mgrid[0:64, 0:64]
    edge = np.minimum.reduce([xx, yy, 63 - xx, 63 - yy]) / 14.0        # 0 = 가장자리
    bayer = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
    return np.where(edge > np.tile(bayer, (16, 16)), t, np.roll(t, (32, 32), (0, 1)))


def tile(t, variant):
    rnd = random.Random(variant * 31 + sum(map(ord, t["key"])))
    base = ground_tex(t["key"], 0)
    other = ground_tex(t["key"], variant - 1)
    yy, xx = np.mgrid[0:64, 0:64]
    # 가장자리 10 도트는 모든 변형이 같다 — 8장이 어떻게 섞여도 이음매가 없다
    inner = np.minimum.reduce([xx, yy, 63 - xx, 63 - yy]) > 10 + (xx * 7 + yy * 13) % 5
    lum = np.where(inner, other, base)
    lo, hi = np.percentile(base, (22, 80))
    rgb = np.empty((64, 64, 3), np.uint8)
    rgb[:] = t["floor"]
    # 대비는 낮게 — 바닥은 뒤로 물러난다
    rgb[lum < lo] = [(a + b) // 2 for a, b in zip(t["floor"], t["alt"])]
    rgb[lum > hi] = [(a + b) // 2 for a, b in zip(t["floor"], t["patch"])]
    im = Image.fromarray(rgb)
    floor_pattern(ImageDraw.Draw(im), t, variant, rnd)
    return im.convert("RGBA")


# ---------------------------------------------------------------- 소품


THEMES = [
    dict(key="snow_sakura", name="벚꽃 설산", floor=(112, 118, 150), alt=(102, 108, 142), patch=(128, 136, 168), speck=(140, 148, 180),
         pattern="none", dots="petals", detail=(226, 150, 184),
         props=("sakura", "stone_lantern", "snow_rock")),
    dict(key="palace_range", name="궁궐 활터", floor=(150, 122, 86), alt=(138, 112, 80), patch=(162, 134, 96), speck=(170, 142, 102),
         pattern="none", dots="pebbles", detail=(140, 114, 82),
         props=("target", "palace_wall", "pine")),
    dict(key="moon_roof", name="달밤 기와지붕", floor=(56, 62, 98), alt=(46, 52, 84), patch=(64, 70, 108), speck=(70, 80, 118),
         pattern="roof", dots=None, detail=(80, 90, 130),
         props=("red_lantern", "chimney", "blue_lantern")),
    dict(key="bamboo_temple", name="대나무 산사", floor=(74, 100, 66), alt=(66, 90, 60), patch=(84, 112, 72), speck=(92, 120, 78),
         pattern="none", dots="leaves", detail=(130, 156, 90),
         props=("bamboo", "temple_bell", "stupa")),
    dict(key="mist_realm", name="안개 선계", floor=(96, 140, 132), alt=(88, 130, 124), patch=(110, 154, 146), speck=(124, 168, 158),
         pattern="cloud", dots=None, detail=(170, 210, 200),
         props=("talisman_post", "peach_tree", "float_rock")),
    dict(key="castle_square", name="성채 광장", floor=(108, 106, 116), alt=(94, 92, 102), patch=(118, 116, 126), speck=(124, 122, 132),
         pattern="none", dots=None, detail=(150, 148, 156),
         props=("banner", "fountain", "barrel")),
    dict(key="mage_library", name="마탑 서고", floor=(80, 58, 110), alt=(70, 50, 98), patch=(88, 66, 120), speck=(92, 70, 124),
         pattern="carpet", dots=None, detail=(160, 128, 66),
         props=("bookshelf", "crystal", "candelabra")),
    dict(key="glacier_fjord", name="빙하 피오르", floor=(96, 140, 170), alt=(88, 130, 160), patch=(112, 156, 186), speck=(124, 168, 196),
         pattern="ice", dots=None, detail=(170, 210, 230),
         props=("runestone", "ice_spike", "snow_pine")),
    dict(key="giant_forest", name="거목 숲", floor=(52, 86, 48), alt=(46, 78, 44), patch=(60, 96, 54), speck=(66, 104, 58),
         pattern="none", dots="tufts", detail=(90, 136, 70),
         props=("mushroom", "stump", "vine_bush")),
    dict(key="skull_deck", name="해골섬 갑판", floor=(112, 78, 52), alt=(96, 66, 44), patch=(122, 86, 58), speck=(126, 90, 60),
         pattern="none", dots=None, detail=(80, 60, 44),
         props=("cannon", "barrel", "crate")),
]


# 소품 배율 — 나무는 캐릭터 1.7 배(두 배는 수관이 몹을 가렸다), 벽 · 책장 · 분수는 1.6 배, 나머지 1.25 배. 같은 도트 밀도로 크게 그린다
BIG = {"sakura": 1.7, "pine": 1.7, "snow_pine": 1.7, "peach_tree": 1.7, "bamboo": 1.7, "mushroom": 1.6,
       "palace_wall": 1.6, "bookshelf": 1.6, "fountain": 1.6, "temple_bell": 1.6, "stupa": 1.6, "chimney": 1.6,
       "banner": 1.6, "runestone": 1.6, "talisman_post": 1.6, "vine_bush": 1.4, "float_rock": 1.4, "cannon": 1.4}


# 소품은 배경이다 — 채도 35% · 명도 10% 낮춰 적 · 주인공 · 아이템보다 덜 튀게 (위험 > 주인공 > 아이템 > 소품)
DECO_SAT = 0.65
DECO_VAL = 0.9


def mute(im):
    import numpy as np
    a = np.array(im).astype(np.float32)
    rgb = a[..., :3]
    gray = rgb.mean(axis=2, keepdims=True)
    rgb = (gray + (rgb - gray) * DECO_SAT) * DECO_VAL
    a[..., :3] = np.clip(rgb, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def prop_img(name, k, old):
    """ComfyUI 소품 원화 → 도트. 크기는 지금 게임에 있는 그림의 상자(old)를 따른다."""
    rgb, fg = lifted("prop_" + name)
    if name in CROP:
        x0, y0, x1, y1 = CROP[name]
        h, w = fg.shape
        keep = np.zeros_like(fg)
        keep[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = True
        fg = fg & keep
    if name == "temple_bell":                      # 틀 안에 갇힌 흰 바탕
        fg = fg & ~(rgb.astype(int).min(-1) > 235)
    # 원화가 그린 회색 바닥 그림자: 바탕에 닿은 무채색만 뺀다 (물체는 짙은 외곽선이 막는다)
    c = rgb.astype(int)
    gray = (c.max(-1) - c.min(-1) < 22) & (c.min(-1) > 90)
    gray[:int(np.nonzero(fg)[0].mean())] = False
    if name == "runestone":                        # 돌 자체가 회색이다
        gray[:] = False
    flood = Image.new("L", (fg.shape[1] + 2, fg.shape[0] + 2), 255)
    flood.paste(Image.fromarray((~fg | gray).astype(np.uint8) * 255), (1, 1))
    ImageDraw.floodfill(flood, (0, 0), 128)
    fg = fg & (np.array(flood)[1:-1, 1:-1] != 128)
    ys, xs = np.nonzero(fg)
    src = Image.fromarray(np.dstack([rgb, fg.astype(np.uint8) * 255]), "RGBA").crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    side = int(round(W * k))
    x0, y0, x1, y1 = (v // UP for v in old.getbbox())
    bw, bh = min(side - 2, int((x1 - x0) * 1.25)), y1 - y0
    r = min(bw / src.width, bh / src.height)
    small = src.convert("RGBa").resize((max(1, round(src.width * r)) , max(1, round(src.height * r))), Image.BOX).convert("RGBA")
    a = np.array(small)
    solid = a[..., 3] > 110
    col = np.array(small.convert("RGB").quantize(14, dither=Image.NONE).convert("RGB"))
    body = np.dstack([col, solid.astype(np.uint8) * 255])
    pad = np.pad(body, ((1, 1), (1, 1), (0, 0)))
    m = pad[..., 3] > 0
    ring = dilate(m) & ~m
    pad[ring] = (*BLACK, 255)
    art = mute(Image.fromarray(pad.astype(np.uint8), "RGBA"))
    im = Image.new("RGBA", (side, side))
    foot = y1                                      # 바닥선도 그대로
    sw = int(art.width * 0.32)
    ImageDraw.Draw(im).ellipse([side // 2 - sw, foot - 3, side // 2 + sw, foot], fill=(20, 16, 26, 90))
    im.alpha_composite(art, (max(0, (side - art.width) // 2), max(0, foot - art.height)))
    return im


def lineup(t, tiles, props, hero):
    T = W * UP
    prev = Image.new("RGBA", (T * 4, T * 3))
    rnd = random.Random(3)
    for y in range(3):
        for x in range(4):
            prev.alpha_composite(big(tiles[rnd.randrange(len(tiles))], UP), (x * T, y * T))
    for i, p in enumerate(props.values()):
        pb = big(p, UP)
        prev.alpha_composite(pb, (int(T * (0.3 + i * 1.25)) - (pb.width - T) // 2, int(T * 1.0) - pb.height))
    if hero is not None:
        prev.alpha_composite(hero, (int(T * 1.5), int(T * 1.6)))
    return prev


def write_scale(keys):
    path = os.path.join(ROOT, "_DataExporter", "_art_scale.json")
    table = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fp:
            table = json.load(fp)
    for k in keys:
        table["Assets/_Art/Stage/" + k] = UP
    with open(path, "w", encoding="utf-8") as fp:
        json.dump(table, fp, ensure_ascii=False, indent=1, sort_keys=True)


def main():
    preview_only = "--preview" in sys.argv
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    heroes = ["shiba", "jindo", "akita", "chow", "pug", "shepherd", "poodle", "husky", "beagle", "dachshund"]
    thumbs = []
    for n, t in enumerate(THEMES, start=1):
        tiles = [tile(t, v) for v in range(1, TILE_VARIANTS + 1)]
        props = {}
        for k in t["props"]:
            old = Image.open(os.path.join(DST, t["key"], "deco_%s.png" % k)).convert("RGBA")
            props[k] = prop_img(k, BIG.get(k, 1.25), old)
        hp = os.path.join(ROOT, r"Assets\_Art\Sprites", "dog_%s_idle.png" % heroes[n - 1])
        hero = Image.open(hp).convert("RGBA") if os.path.exists(hp) else None
        prev = lineup(t, tiles, props, hero)
        prev.save(os.path.join(PREVIEW_DIR, "map%02d_%s.png" % (n, t["key"])))
        thumbs.append(prev.resize((prev.width // 4, prev.height // 4), Image.NEAREST))

        if not preview_only:
            out = os.path.join(DST, t["key"])
            os.makedirs(out, exist_ok=True)
            for i, im in enumerate(tiles, start=1):
                big(im, UP).save(os.path.join(out, "tile_stage_%d.png" % i))
            for k, im in props.items():
                big(im, UP).save(os.path.join(out, "deco_%s.png" % k))

    sheet = Image.new("RGBA", (thumbs[0].width * 5, thumbs[0].height * 2))
    for i, th in enumerate(thumbs):
        sheet.alpha_composite(th, ((i % 5) * th.width, (i // 5) * th.height))
    sheet.save(os.path.join(PREVIEW_DIR, "maps_all.png"))
    if not preview_only:
        write_scale([t["key"] for t in THEMES])
    print("맵 %d종 · 미리보기 %s%s" % (len(THEMES), PREVIEW_DIR, "" if preview_only else " · Assets 반영 %s/<key>" % DST))


main()

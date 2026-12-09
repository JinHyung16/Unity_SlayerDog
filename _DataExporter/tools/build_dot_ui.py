# -*- coding: utf-8 -*-
# ComfyUI 원화(comfy_dot_ui.py) → UI 그림
#   python build_dot_ui.py            _DataExporter/preview/dot_ui/ 에만 쓰고 lineup.png 를 낸다
#   python build_dot_ui.py --apply    Assets 에 덮어쓴다 (같은 이름은 .meta 유지, 새 이름은 .meta 를 만든다)
# 만드는 것
#   스킬 · 능력치 아이콘   색 칸을 채운 48 도트 ×2      Resources/UI/Icons/<스킬 id> · stat_*
#   스킬 트리 노드 아이콘  바탕 없는 48 도트 ×2         Resources/UI/Icons/trait_* · node_core · node_gate
#   노드 테두리 · 바탕     흰 계조 64 도트 ×2 (색은 런타임) Resources/UI/ui_node_{round,square,keystone}[_bg]
#   스킬 트리 배경 · 가장자리 어둡게                    Resources/UI/ui_tree_backdrop · ui_tree_vignette
#   떨어지는 아이템        64 도트 ×4 + 테두리 빛        _Art/Sprites/pickup_*
# 발밑 링은 build_pickups.py, 보스 스킬 아이콘은 build_skillicons.py, 사각 틀은 build_uiskin.py 가 만든다

import hashlib, os, re, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import pixkit
from build_dot_heroes import ROOT, cutout, dots, despeckle
from comfy_dot_ui import RAW

PREVIEW = os.path.join(ROOT, "_DataExporter", "preview", "dot_ui")
UI_DIR = os.path.join(ROOT, "Assets", "Resources", "UI")
ICON_DIR = os.path.join(UI_DIR, "Icons")
SPRITES = os.path.join(ROOT, "Assets", "_Art", "Sprites")
INK = (30, 18, 40)
SEED = 700
# 원화 키: 장 번호 | (시드, 장). 없으면 (SEED, 1)
PICK = {
    "chest": 2, "magnet": 2, "meat": (710, 2), "bone": (200, 1),
    "2001": 2, "2002": 2, "2003": 2, "2004": 2, "2005": 2, "2006": 2, "2007": 3, "2008": 2, "2011": 2, "2013": 2,
    "2014": (710, 2), "2015": 2, "2016": 2, "2018": 2, "2019": 2, "2022": 2, "2023": (200, 1), "2024": (710, 2),
    "2025": 2, "2026": 3, "2101": (710, 1), "2102": 2, "2201": (710, 2), "2203": 2, "2204": 2, "2205": (710, 2),
    "2206": 3, "2207": 2, "2210": 2, "stat_damage": 2, "stat_maxhp": 2, "stat_movespeed": 2, "stat_healonkill": 2,
    "node_keystone": 2, "trait_cooldown": 2, "trait_critchance": 2, "trait_count": 2, "trait_duration": 2,
    "core": 2, "gate": 2, "trait_area": 2,
}
# 흰 · 은색 그림: 그림자 지우기가 몸까지 먹는다
PALE = {"bone", "stat_movespeed", "2201", "2208", "2022", "2102", "gate", "node_round", "node_square", "node_keystone"}
# 세로로 선 그림은 돌려서 대각선으로 칸을 채운다 (반시계 각도)
ROTATE = {"2009": -45, "2024": -45, "2102": 135, "2202": -45, "2206": -45, "2208": -45, "stat_damage": -45, "meat": -45}
HOLE = 0.70     # 테두리 안 구멍 지름 (ConstellationPalette.IconInsetRatio = (1 - HOLE) / 2)

# 아이콘 칸 바탕색
RED, ORANGE, GOLD, GREEN, TEAL, BLUE, PURPLE, STEEL = (
    (190, 48, 62), (214, 108, 40), (200, 156, 40), (60, 148, 72), (36, 150, 170), (52, 96, 190), (128, 66, 180), (92, 108, 140))
TILES = {
    "2001": RED, "2002": TEAL, "2003": ORANGE, "2004": PURPLE, "2005": ORANGE, "2006": STEEL, "2007": GREEN, "2008": RED,
    "2009": STEEL, "2010": GOLD, "2011": ORANGE, "2012": STEEL, "2013": GOLD, "2014": PURPLE, "2015": BLUE, "2016": BLUE,
    "2017": BLUE, "2018": RED, "2019": BLUE, "2020": GREEN, "2021": ORANGE, "2022": TEAL, "2023": GREEN, "2024": PURPLE,
    "2025": ORANGE, "2026": GOLD, "2101": STEEL, "2102": RED, "2103": TEAL, "2201": RED, "2202": GREEN, "2203": PURPLE,
    "2204": GOLD, "2205": RED, "2206": GOLD, "2207": RED, "2208": STEEL, "2209": BLUE, "2210": ORANGE,
    "stat_damage": RED, "stat_maxhp": PURPLE, "stat_movespeed": TEAL, "stat_healonkill": GREEN,
}
ICONS = TILES     # build_skillicons.py 가 건너뛰는 목록
# 스킬 트리 노드 안 그림: 파일 이름 → 원화 키
NODE_ICONS = {
    "trait_damage": "stat_damage", "trait_maxhp": "stat_maxhp", "trait_movespeed": "stat_movespeed",
    "trait_lifesteal": "stat_healonkill", "trait_cooldown": "trait_cooldown", "trait_critchance": "trait_critchance",
    "trait_critdamage": "trait_critdamage", "trait_area": "trait_area", "trait_count": "trait_count",
    "trait_duration": "trait_duration", "trait_unique": "trait_unique", "node_core": "core", "node_gate": "gate",
}
FRAMES = ("node_round", "node_square", "node_keystone")
# 아이템: (원화 키, 들어갈 (너비, 높이) 도트, 빛 두께, 빛 세기)
PICKUPS = {
    "pickup_kibble": ("bone", (20, 16), 1, 0.55),   # 수십 개 깔려도 적보다 눈에 덜 띄게 작게
    "pickup_box":    ("chest", (34, 34), 3, 1.0),
    "pickup_meat":   ("meat", (28, 28), 2, 0.8),
    "pickup_magnet": ("magnet", (30, 30), 2, 0.9),
}


def raw(key):
    pick = PICK.get(key, 1)
    seed, n = pick if isinstance(pick, tuple) else (SEED, pick)
    return Image.open(r"%s\%s_s%d_%05d_.png" % (RAW, key, seed, n)).convert("RGB")


def raws():
    """쓰는 원화 파일 이름 (나머지는 지워도 된다)."""
    keys = set(TILES) - {"2020"} | set(NODE_ICONS.values()) | set(FRAMES) | {p[0] for p in PICKUPS.values()} | {"backdrop"}
    picks = {k: PICK.get(k, 1) for k in keys}
    return {"%s_s%d_%05d_.png" % ((k,) + (p if isinstance(p, tuple) else (SEED, p))) for k, p in picks.items()}


def lifted(key):
    """바탕과, 바탕에 닿은 옅은 회색 그림자를 뺀다."""
    rgb, fg = cutout(raw(key))
    a = rgb.astype(int)
    soft = ~fg if key in PALE else ~fg | ((a.max(-1) - a.min(-1) < 16) & (a.min(-1) > 130))
    flood = Image.new("L", (rgb.shape[1] + 2, rgb.shape[0] + 2), 255)
    flood.paste(Image.fromarray(soft.astype(np.uint8) * 255), (1, 1))
    ImageDraw.floodfill(flood, (0, 0), 128)
    fg = fg & (np.array(flood)[1:-1, 1:-1] != 128)
    if key in ROTATE:
        turn = lambda x: x.rotate(ROTATE[key], Image.NEAREST, expand=True)
        fg = np.array(turn(Image.fromarray(fg.astype(np.uint8) * 255))) > 127
        rgb = np.array(turn(Image.fromarray(rgb)))
    return rgb, fg


def volley():
    """화살비: 화살 한 발(2202 원화)을 아래로 향하게 세 발."""
    rgb, fg = cutout(raw("2202"))
    ys, xs = np.nonzero(fg)
    one = np.dstack([rgb, fg.astype(np.uint8) * 255])[ys.min():ys.max() + 1, xs.min():xs.max() + 1][::-1, ::-1]
    h, w = one.shape[:2]
    canvas = Image.new("RGBA", (int(w * 4.2), int(h * 1.35)), (255, 255, 255, 0))
    for i, drop in enumerate((0.35, 0.0, 0.2)):
        canvas.alpha_composite(Image.fromarray(one, "RGBA"), (int(w * 1.6 * i), int(h * drop)))
    out = np.array(canvas)
    return out[..., :3], out[..., 3] > 127


def subject(key, w, h):
    """원화에서 바탕을 빼고 w×h 도트 안에 들어가게 줄인다."""
    rgb, fg = volley() if key == "2020" else lifted(key)
    assert 0.008 < fg.mean() < 0.9, "%s: 바탕이 안 빠졌다 (%.2f)" % (key, fg.mean())
    return despeckle(dots(rgb, fg, h, w, colors=24))


def centered(g, n, cy=None):
    h, w = g.shape[:2]
    left, top = n // 2 - w // 2, (n // 2 if cy is None else cy) - h // 2
    out = np.zeros((n, n, 4), np.uint8)
    out[top:top + h, left:left + w] = g
    return Image.fromarray(out, "RGBA")


def tile(key, color, n=48):
    """색 칸: 가운데가 밝은 4 단 바탕 + 그림 뒤 빛 + 반짝임 + 입체 테두리."""
    yy, xx = np.mgrid[0:n, 0:n]
    d = np.hypot(xx - (n - 1) / 2, yy - (n - 1) / 2) / (n * 0.62)
    steps = np.array([0.62, 0.46, 0.32, 0.20])[np.clip((d * 4).astype(int), 0, 3)]
    bg = (np.array(color)[None, None, :] * steps[..., None]).astype(np.uint8)
    out = Image.fromarray(np.dstack([bg, np.full((n, n), 255, np.uint8)]), "RGBA")

    art = pixkit.rim(centered(subject(key, n - 8, n - 8), n), INK + (255,))
    light = tuple(min(255, int(c * 0.6 + 120)) for c in color)
    halo = art.getchannel("A").filter(ImageFilter.MaxFilter(5)).point(lambda a: 150 if a else 0)
    glow = Image.new("RGBA", (n, n), light + (0,))
    glow.putalpha(halo)
    out.alpha_composite(glow)
    out.alpha_composite(art)

    pen = ImageDraw.Draw(out)
    rnd = np.random.RandomState(int(hashlib.md5(key.encode()).hexdigest()[:8], 16))
    free = [(x, y) for x in range(4, n - 4) for y in range(4, n - 4) if not halo.getpixel((x, y))]
    for i in rnd.choice(len(free), min(3, len(free)), replace=False) if free else []:     # 그림이 없는 자리에 반짝임 3 개
        x, y = free[i]
        pen.point([(x, y), (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], fill=light + (255,))
    hi, lo = tuple(min(255, int(c * 1.15 + 30)) for c in color), tuple(int(c * 0.45) for c in color)
    pen.rectangle([0, 0, n - 1, n - 1], outline=INK + (255,))
    pen.line([(1, n - 2), (1, 1), (n - 2, 1)], fill=hi + (255,))
    pen.line([(2, n - 2), (n - 2, n - 2), (n - 2, 2)], fill=lo + (255,))
    return pixkit.big(out, 2)


def node_icon(key):
    return pixkit.big(pixkit.rim(centered(subject(key, 44, 44), 48), INK + (255,)), 2)


def frame(key, n=64):
    """빈 테두리 원화 → (테두리, 안쪽 바탕). 둘 다 흰 계조라 런타임이 색을 곱한다."""
    rgb, fg = cutout(raw(key))
    ys, xs = np.nonzero(fg)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    im = Image.fromarray(np.dstack([rgb, (fg * 255).astype(np.uint8)]), "RGBA").crop(box).resize((n, n), Image.BOX)
    a = np.array(im).astype(float)
    solid = a[..., 3] > 127
    lum = a[..., :3].mean(-1)
    # 원화마다 가운데 생김새가 달라서, 바깥 실루엣을 HOLE 배로 줄인 모양을 구멍으로 뚫는다
    outside = Image.new("L", (n + 2, n + 2), 0)
    outside.paste(Image.fromarray(solid.astype(np.uint8) * 255), (1, 1))
    ImageDraw.floodfill(outside, (0, 0), 128)
    solid = np.array(outside)[1:-1, 1:-1] != 128
    k = int(round(n * HOLE))
    small = Image.new("L", (n, n), 0)
    small.paste(Image.fromarray(solid.astype(np.uint8) * 255).resize((k, k), Image.NEAREST), ((n - k) // 2, (n - k) // 2))
    hole = np.array(small) > 127
    assert 0.2 < hole.mean() < 0.6, "%s: 구멍 크기가 이상하다 (%.2f)" % (key, hole.mean())

    ring = solid & ~hole
    lo, up = np.percentile(lum[ring], (3, 97))
    v = np.clip((lum - lo) / max(1, up - lo) * 205 + 50, 0, 255)
    v = (np.round(v / 41) * 41).clip(0, 255).astype(np.uint8)
    front = np.dstack([v, v, v, (ring * 255).astype(np.uint8)])
    front = pixkit.rim(Image.fromarray(front, "RGBA"), INK + (255,))

    grown = np.array(Image.fromarray((hole * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
    yy, xx = np.mgrid[0:n, 0:n]
    d = np.hypot(xx - n * 0.42, yy - n * 0.38) / (n * 0.5)
    shade = np.array([255, 225, 195, 170], np.uint8)[np.clip((d * 3).astype(int), 0, 3)]
    back = np.dstack([shade, shade, shade, (grown * 255).astype(np.uint8)])
    return pixkit.big(front, 2), pixkit.big(Image.fromarray(back, "RGBA"), 2)


def backdrop():
    im = raw("backdrop").resize((320, 320), Image.BOX)
    im = Image.fromarray((np.array(im) * 0.62).astype(np.uint8)).quantize(32).convert("RGBA")
    return pixkit.big(im, 2)


def vignette(w=256, h=160):
    """스킬 트리 화면 가장자리를 어둡게 흐리는 한 장 (가운데는 투명)."""
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]) / (0.24 * h)
    t = np.clip((edge - 0.12) / 0.88, 0, 1)          # 맨 가장자리 12% 는 완전히 가린다
    alpha = ((1 - t) ** 1.6 * 255).astype(np.uint8)
    out = np.dstack([np.full((h, w), 8, np.uint8), np.full((h, w), 6, np.uint8), np.full((h, w), 16, np.uint8), alpha])
    return Image.fromarray(out, "RGBA")


def ensure_meta(folder, name):
    """새 파일은 같은 폴더의 기존 스프라이트 meta 를 본떠 경계 0 · 경로 md5 GUID 로 한 번만 쓴다."""
    path = os.path.join(folder, name + ".png.meta")
    if os.path.exists(path):
        return
    template = "2001" if folder == ICON_DIR else "ui_bar_fill"
    src = open(os.path.join(folder, template + ".png.meta"), encoding="utf-8").read()
    rel = os.path.relpath(os.path.join(folder, name + ".png"), ROOT).replace("\\", "/")
    src = re.sub(r"guid: [0-9a-f]{32}", "guid: " + hashlib.md5(rel.encode()).hexdigest(), src, count=1)
    src = src.replace(template + "_", name + "_")
    open(path, "w", encoding="utf-8", newline="\n").write(src)


def save(im, folder, name, apply):
    im.save(os.path.join(PREVIEW, name + ".png"))
    if not apply:
        return
    for left in range(9, -1, -1):       # 유니티가 읽고 있으면 쓰기가 잠깐 실패한다
        try:
            im.save(os.path.join(folder, name + ".png"))
            break
        except OSError:
            if left == 0:
                raise
            time.sleep(2)
    if folder != SPRITES:
        ensure_meta(folder, name)


def main():
    from build_pickups import glow_of
    apply = "--apply" in sys.argv
    os.makedirs(PREVIEW, exist_ok=True)
    cells = []
    for name, color in sorted(TILES.items()):
        cells.append(tile(name, color))
        save(cells[-1], ICON_DIR, name, apply)
    for name, key in NODE_ICONS.items():
        cells.append(node_icon(key))
        save(cells[-1], ICON_DIR, name, apply)
    for key in FRAMES:
        front, back = frame(key)
        save(front, UI_DIR, "ui_" + key, apply)
        save(back, UI_DIR, "ui_" + key + "_bg", apply)
        both = back.copy()
        both.alpha_composite(front)
        cells.append(both.resize((96, 96), Image.NEAREST))
    save(backdrop(), UI_DIR, "ui_tree_backdrop", apply)
    save(vignette(), UI_DIR, "ui_tree_vignette", apply)
    items = []
    for name, (key, (w, h), grow, strength) in PICKUPS.items():
        img = pixkit.big(pixkit.rim(centered(subject(key, w, h), 64, cy=34), INK + (255,)), 4)
        save(img, SPRITES, name, apply)
        save(glow_of(img, grow, strength), SPRITES, name + "_glow", apply)
        items.append(img)
    sheet = Image.new("RGBA", (104 * 10, 104 * ((len(cells) + 9) // 10) + 256), (26, 24, 44, 255))
    for i, c in enumerate(cells):
        sheet.alpha_composite(c, (i % 10 * 104 + 4, i // 10 * 104 + 4))
    for i, img in enumerate(items):
        sheet.alpha_composite(img, (i * 256, sheet.height - 256))
    sheet.save(os.path.join(PREVIEW, "lineup.png"))
    print("아이콘 %d · 테두리 %d · 아이템 %d%s" % (len(cells) - len(FRAMES), len(FRAMES), len(items), " 적용" if apply else " (미리보기)"))


if __name__ == "__main__":
    main()

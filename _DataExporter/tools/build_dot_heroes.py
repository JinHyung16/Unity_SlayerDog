# -*- coding: utf-8 -*-
# ComfyUI 원화(comfy_dot_heroes.py) → 게임 주인공 스프라이트 (64 도트 ×4) + 로비 초상화
#   python build_dot_heroes.py            _DataExporter/preview/dot_heroes/ 에만 쓰고 lineup.png 를 낸다
#   python build_dot_heroes.py --apply    Assets 에 덮어쓴다 (이름이 같아 .meta 유지)
# 고른 원화는 아래 PICKS. 걷기 2프레임은 idle 의 발을 한쪽씩 들어 만든다.

import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import pixkit

RAW = r"D:\ComfyUI\output\SlayerDog_dot"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SPRITES = os.path.join(ROOT, "Assets", "_Art", "Sprites")
LOBBY = os.path.join(ROOT, "Assets", "Resources", "Lobby")
PREVIEW = os.path.join(ROOT, "_DataExporter", "preview", "dot_heroes")
SUFFIX = {"down": "", "up": "up", "side": "side"}
BODY = 44               # 정수리(모자 · 귀 제외) ~ 발끝 도트. 모든 캐릭터 · 방향이 같은 키
MAX_H, MAX_W = 60, 62   # 바닥선 61 위로 들어가는 한계
LEG = 6                 # 걷기에서 들어 올리는 발 높이 (도트)
LIFT = 2

# 앞 · 뒤 · 옆을 한 장에 같이 뽑은 시트(comfy_dot_heroes.py gen turn)에서 고른다 — 옷 · 무기가 방향끼리 맞는다
# 키: (시드, {방향: (장, figures() 번호, 좌우반전, 시트의 정수리 y [, 버릴 상자])})  — 옆면은 게임이 오른쪽 보기를 기준으로 뒤집어 쓴다
PICKS = {
    "shiba":     (2300, {"down": (4, 5, False, 673), "up": (4, 7, False, 675), "side": (4, 3, True, 225)}),
    "jindo":     (1100, {"down": (4, 9, False, 726), "up": (4, 4, False, 130), "side": (4, 10, True, 722)}),
    "akita":     (1100, {"down": (4, 6, False, 398), "up": (4, 10, False, 722), "side": (4, 9, True, 720)}),
    "chow":      (1100, {"down": (3, 4, False, 640), "up": (3, 7, False, 725), "side": (3, 6, True, 600)}),
    "pug":       (2100, {"down": (2, 1, False, 150), "up": (2, 4, False, 150), "side": (2, 3, False, 150)}),
    "shepherd":  (1100, {"down": (3, 5, False, 640), "up": (3, 8, False, 650), "side": (3, 6, True, 645)}),
    "poodle":    (1100, {"down": (4, 4, False, 92), "up": (4, 1, False, 100), "side": (4, 3, True, 92)}),
    "husky":     (1000, {"down": (4, 4, False, 335), "up": (4, 9, False, 750), "side": (4, 6, False, 345)}),
    "beagle":    (1100, {"down": (2, 9, False, 715), "up": (2, 7, False, 568), "side": (2, 1, False, 100)}),
    "dachshund": (1000, {"down": (3, 5, False, 700), "up": (3, 7, False, 805), "side": (3, 2, True, 200)}),
}


# 줄이면서 탁해진 포인트 색 되살리기: (키, 방향): (탁해진 색, 원래 색)
TINT = {("akita", "down"): ((213, 122, 99), (244, 138, 44))}


# 줄이면서 뭉개진 얼굴은 64 격자에 직접 찍는다 (원화를 바꾸면 좌표도 다시 잡는다): (키, 방향): [(x0, x1, y0, y1, 색)] 양 끝 포함, 순서대로
SKIN, LASH, IRIS, GLOW, WHITE = (252, 226, 214), (58, 24, 20), (150, 66, 20), (242, 152, 44), (255, 255, 255)
PAINT = {
    ("shiba", "down"): [(25, 39, 26, 32, SKIN), (25, 26, 26, 27, (194, 82, 66)), (38, 39, 26, 27, (194, 82, 66)), (31, 32, 26, 26, (232, 118, 74)),
                        (27, 29, 28, 28, LASH), (35, 37, 28, 28, LASH), (27, 29, 29, 29, IRIS), (35, 37, 29, 29, IRIS),
                        (27, 29, 30, 31, GLOW), (35, 37, 30, 31, GLOW), (27, 27, 29, 29, WHITE), (35, 35, 29, 29, WHITE),
                        (25, 26, 31, 31, (246, 176, 158)), (38, 39, 31, 31, (246, 176, 158)), (31, 33, 32, 32, (196, 102, 96))],
    ("pug", "down"):   [(29, 29, 25, 30, (186, 118, 40)), (34, 34, 25, 30, (186, 118, 40)), (31, 32, 27, 29, (206, 62, 40)),
                        (24, 24, 31, 31, SKIN), (29, 29, 31, 31, SKIN), (34, 34, 31, 31, SKIN), (39, 39, 31, 31, SKIN),
                        (26, 28, 32, 32, (96, 48, 36)), (35, 37, 32, 32, (96, 48, 36)), (26, 28, 33, 33, (176, 104, 62)), (35, 37, 33, 33, (176, 104, 62)),
                        (26, 26, 32, 32, WHITE), (35, 35, 32, 32, WHITE)],
    ("pug", "side"):   [(34, 39, 29, 29, SKIN), (36, 37, 29, 29, (96, 48, 36)), (36, 37, 30, 30, (176, 104, 62)),
                        (39, 39, 23, 27, (255, 208, 76)), (40, 40, 23, 27, (186, 118, 40))],
    ("shiba", "portrait"): [(21, 40, 30, 39, SKIN), (21, 22, 30, 33, (194, 82, 66)), (30, 32, 30, 30, (232, 118, 74)),
                            (23, 27, 31, 31, LASH), (36, 40, 31, 31, LASH), (24, 27, 32, 33, IRIS), (36, 39, 32, 33, IRIS),
                            (24, 27, 34, 36, GLOW), (36, 39, 34, 36, GLOW), (24, 25, 32, 33, WHITE), (36, 37, 32, 33, WHITE),
                            (22, 23, 37, 37, (246, 176, 158)), (40, 41, 37, 37, (246, 176, 158)), (30, 33, 38, 38, (196, 102, 96))],
}


# 삿갓에 가린 귀 · 몸에 가린 꼬리를 찍는다 (옆모습 원화처럼 귀가 삿갓을 뚫고 나온다)
INK = {"K": (60, 26, 20), "O": (244, 150, 82), "W": (255, 234, 212)}
EAR = (".K....", "KOK...", "KOWK..", "KOWOK.", "KOWWOK", "KOOOOK")
TAIL = (".....KK..", "....KWWK.", "...KWWWWK", "..KOWWWWK", ".KOOOWWOK", "KOOOOOOOK", "KOOOOOOOK", "KOOOOOOK.", ".KOOOOK..", "..KKKK...")
EARS = [(EAR, 24, 7, False), (tuple(r[::-1] for r in EAR), 36, 7, False)]
BIG_EAR = tuple("".join(c * 2 for c in r) for r in EAR for _ in range(2))
STAMP = {("shiba", "down"): EARS + [(TAIL, 42, 41, True)],                                # (그림, x, y, 몸 뒤에)
         ("shiba", "up"): EARS + [(TAIL, 28, 43, False)],
         ("shiba", "portrait"): [(BIG_EAR, 18, 2, False), (tuple(r[::-1] for r in BIG_EAR), 34, 2, False)]}


def stamp(body, art, x, y, behind):
    for dy, row in enumerate(art):
        for dx, c in enumerate(row):
            if c != "." and not (behind and body[y + dy, x + dx, 3]):
                body[y + dy, x + dx] = (*INK[c], 255)


def touch(grid, at):
    """손으로 찍는 도트(PAINT · STAMP)를 64 격자에 얹는다."""
    for x0, x1, y0, y1, color in PAINT.get(at, ()):
        grid[y0:y1 + 1, x0:x1 + 1] = (*color, 255)
    for art in STAMP.get(at, ()):
        stamp(grid, *art)


def tint(g, old, new):
    hit = (g[..., 3] > 0) & (np.abs(g[..., :3].astype(int) - old).sum(-1) < 45)
    assert hit.any(), "TINT 가 맞는 도트가 없다 %s" % (old,)
    g[hit, :3] = new
    return g


def figures(im, min_h=45, min_w=20):
    """한 장에 여러 방향이 그려진 시트에서 인물마다의 상자를 (윗줄부터, 왼쪽부터) 돌려준다."""
    a = np.array(im.convert("RGB")).astype(int)
    solid = np.abs(a - np.median(a[:8, :8].reshape(-1, 3), 0)).max(-1) >= 20
    m = Image.fromarray((solid * 255).astype(np.uint8)).resize((im.width // 4, im.height // 4), Image.BOX)
    m = m.point(lambda v: 255 if v > 40 else 0)
    boxes, n = [], 0
    for y in range(m.height):
        for x in range(m.width):
            if m.getpixel((x, y)) != 255:
                continue
            n = n % 250 + 1
            ImageDraw.floodfill(m, (x, y), n)
            ys, xs = np.nonzero(np.array(m) == n)
            if ys.max() - ys.min() >= min_h and xs.max() - xs.min() >= min_w:     # 4배 한 px 아래는 장식 · 얼굴
                boxes.append((max(xs.min() * 4 - 12, 0), max(ys.min() * 4 - 12, 0),
                              min(xs.max() * 4 + 16, im.width), min(ys.max() * 4 + 16, im.height)))
            m = m.point(lambda v: 254 if v == n else v)
    return sorted([tuple(int(v) for v in box) for box in boxes], key=lambda b: (b[3] // 300, b[0]))


def cutout(im):
    """가장자리에서 이어진 흰 바탕을 지우고, 떨어진 잔 조각을 버린다."""
    im = im.convert("RGB")
    a = np.array(im).astype(int)
    # 바탕은 모서리 색과 거의 같은 곳만 — 흰 피부 · 흰 머리는 바탕보다 조금 어둡거나 따뜻하다
    # 잘라 낸 상자 모서리에는 옆 인물이 걸치므로 네 변 전체의 중앙값을 쓴다
    corner = np.median(np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]), 0)
    white = np.abs(a - corner).max(-1) < 7
    # 원화가 그린 바닥 그림자(맨 아래 옅은 회색 띠)도 바탕으로 본다 — 외곽선에 갇힌 흰 신발은 남는다
    low = np.nonzero((~white).sum(1) > 3)[0].max()
    band = np.arange(a.shape[0])[:, None] > low - 40
    white |= band & (a.min(-1) > 140) & (a.max(-1) - a.min(-1) < 70)
    white |= band & (a.min(-1) > 130) & (a[..., 2] - a[..., 0] > 30)
    m = Image.fromarray(np.where(white, 255, 0).astype(np.uint8)).convert("L")
    # 둘레 8px 여백 — 옆 인물 조각이 모서리에 걸쳐도 채우기는 여백에서 시작한다 (깎는 5px 보다 넓게)
    pad = Image.new("L", (im.width + 16, im.height + 16), 255)
    pad.paste(m, (8, 8))
    # 외곽선의 좁은 틈으로 새지 않게, 바탕을 5px 깎아서 채운 뒤 다시 5px 불린다
    pad = pad.filter(ImageFilter.MinFilter(11))
    ImageDraw.floodfill(pad, (0, 0), 128)
    flood = Image.fromarray((np.array(pad) == 128).astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(11))
    fg = ~((np.array(flood)[8:-8, 8:-8] > 0) & white)

    # 큰 덩어리만 남긴다 (1/4 크기에서 표시 → 원본에 적용)
    small = Image.fromarray((fg * 255).astype(np.uint8)).resize((256, 256), Image.NEAREST)
    comps = []
    px = small.load()
    for y in range(256):
        for x in range(256):
            if px[x, y] == 255:
                n = len(comps) + 1
                ImageDraw.floodfill(small, (x, y), n)
                comps.append(int((np.array(small) == n).sum()))
                px = small.load()
    lab = np.array(small)
    # 가장자리에 걸친 작은 덩어리는 옆 인물의 조각이다
    edge = set(np.concatenate([lab[:2].ravel(), lab[-2:].ravel(), lab[:, :2].ravel(), lab[:, -2:].ravel()]).tolist())
    keep = [i + 1 for i, c in enumerate(comps) if c == max(comps) or (c >= max(comps) * 0.06 and i + 1 not in edge)]
    k = Image.fromarray((np.isin(lab, keep) * 255).astype(np.uint8)).resize(im.size, Image.NEAREST)
    # 발 사이에 갇힌 하늘색 그림자는 바깥에서 채워지지 않으니 따로 지운다
    shade = band & (a.min(-1) > 130) & (a[..., 2] - a[..., 0] > 40)
    return np.array(im), fg & (np.array(k) > 0) & ~shade


def dots(rgb, fg, max_h, max_w, colors=64):
    """원화 → 도트 격자. 칸마다 최빈색, 어두운 선이 1/3 넘게 지나가면 선을 살린다."""
    ys, xs = np.nonzero(fg)
    rgb = rgb[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    fg = fg[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = fg.shape
    s = min(max_h / h, max_w / w)
    gh, gw = max(1, round(h * s)), max(1, round(w * s))

    q = Image.fromarray(rgb[fg].reshape(1, -1, 3)).quantize(colors, Image.MEDIANCUT)
    pal = np.array(q.getpalette()[:colors * 3]).reshape(-1, 3)
    idx = np.full((h, w), -1)
    idx[fg] = np.array(q).ravel()
    dark = np.nonzero(pal @ (0.3, 0.6, 0.1) < 60)[0]

    out = np.zeros((gh, gw, 4), np.uint8)
    for y in range(gh):
        for x in range(gw):
            blk = idx[y * h // gh:(y + 1) * h // gh, x * w // gw:(x + 1) * w // gw].ravel()
            op = blk[blk >= 0]
            if len(op) * 2 < len(blk):
                continue
            d = op[np.isin(op, dark)]
            out[y, x, :3] = pal[np.bincount(d if len(d) * 3 >= len(op) else op).argmax()]
            out[y, x, 3] = 255
    return out


def despeckle(g):
    """둘레 8칸에 비슷한 색이 하나도 없는 외톨이 도트는 둘레의 최빈색으로. 흰 반짝임(눈)은 남긴다."""
    src = g.copy()
    for y, x in zip(*np.nonzero(src[..., 3])):
        c = src[y, x, :3].astype(int)
        if c.min() > 225:
            continue
        nb = src[max(y - 1, 0):y + 2, max(x - 1, 0):x + 2].reshape(-1, 4)
        nb = nb[nb[:, 3] > 0][:, :3].astype(int)
        if len(nb) > 4 and (np.abs(nb - c).sum(-1) < 90).sum() <= 1:   # 1 = 자기 자신
            cols, cnt = np.unique(nb, axis=0, return_counts=True)
            g[y, x, :3] = cols[cnt.argmax()]
    return g


def outline(g):
    """실루엣 바깥 도트를 동색의 진한 선으로."""
    body = g[..., 3] > 0
    inner = body.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        inner &= pixkit.nb(body, dy, dx)
    for y, x in zip(*np.nonzero(body & ~inner)):
        c = g[y, x, :3]
        if c @ (0.3, 0.6, 0.1) > 60:
            g[y, x, :3] = pixkit.ink(tuple(int(v) for v in c))
    return g


def center_x(g):
    """발 · 몸통 기준 가운데 — 아래 40% 의 중앙값."""
    xs = np.nonzero(g[int(g.shape[0] * 0.6):, :, 3])[1]
    return int(np.median(xs))


def place(g):
    gh, gw = g.shape[:2]
    left = min(max(32 - center_x(g), 1), 63 - gw)
    top = pixkit.FOOT - gh
    out = np.zeros((64, 64, 4), np.uint8)
    out[top:top + gh, left:left + gw] = g
    return out


def lift(body, x0, x1):
    """x0~x1 의 발(아래 LEG 도트)을 LIFT 도트 들어 올린다."""
    out = body.copy()
    y1 = pixkit.FOOT
    y0 = y1 - LEG
    out[y0:y1, x0:x1] = body[y0 + LIFT:y1 + LIFT, x0:x1]
    # 들어 올리며 빈 자리는 비우고, 옷자락은 발이 비운 칸을 덮지 않는다
    out[y1 - LIFT:y1, x0:x1] = 0
    return out


def finish(body):
    img = pixkit.rim(Image.fromarray(body, "RGBA"), pixkit.HERO_RIM)
    a = np.array(img)
    sm = Image.new("L", (64, 64), 0)
    ImageDraw.Draw(sm).ellipse([32 - 11, pixkit.FOOT - 2, 32 + 11, pixkit.FOOT + 2], fill=255)
    a[(np.array(sm) > 127) & (a[..., 3] == 0)] = (30, 18, 40, 110)
    return pixkit.big(Image.fromarray(a, "RGBA"), 4)


def sway(body, dx, dy):
    """발 위쪽 몸을 한 도트 옮긴다. 비는 줄은 원래 도트로 메운다."""
    cut = pixkit.FOOT - LEG
    out = body.copy()
    if dy < 0:      # 위로 뜰 때 이음 줄은 원래 도트를 남긴다 (roll 은 빈 줄이 생긴다)
        out[:cut + dy] = body[-dy:cut]
    else:
        out[:cut] = np.roll(body[:cut], dx, 1)
    return out


def frames(body, side):
    # 정면 · 뒷면은 든 발 반대로 뒤뚱, 옆면은 한 장에서 몸이 한 도트 뜬다
    a, b = lift(body, 18, 32), lift(body, 32, 46)
    a, b = (a, sway(b, 0, -1)) if side else (sway(a, 1, 0), sway(b, -1, 0))
    return [finish(body), finish(a), finish(b)]


def sized(rgb, fg, crown, body, colors=64):
    """정수리 ~ 발끝이 body 도트가 되게 줄인다. 모자 · 귀는 그 위로 더 나온다."""
    ys, xs = np.nonzero(fg)
    h = ys.max() - ys.min() + 1
    k = body / (ys.max() - crown)
    if body == BODY:    # 큰 모자 · 무기는 캔버스에 맞춰 몸을 조금 줄인다
        k = min(k, MAX_H / h, MAX_W / (xs.max() - xs.min() + 1))
    return outline(despeckle(dots(rgb, fg, round(h * k), 999, colors)))


def portrait(rgb, fg, crown, body=70, recolor=None, at=None):
    """머리 ~ 가슴 64×64 도트 ×12 = 768px. 정수리를 같은 줄에 놓아 머리 크기를 맞춘다."""
    g = sized(rgb, fg, crown, body)
    if recolor:
        g = tint(g, *recolor)
    ys = np.nonzero(fg)[0]
    top = 18 - round((crown - ys.min()) * body / (ys.max() - crown))
    gh, gw = g.shape[:2]
    full = np.zeros((64, 64, 4), np.uint8)
    y0, x0 = max(top, 1), 32 - gw // 2
    part = g[:64 - y0, max(-x0, 0):max(-x0, 0) + min(gw, 64)]
    full[y0:y0 + part.shape[0], max(x0, 0):max(x0, 0) + part.shape[1]] = part
    touch(full, at)
    return pixkit.big(pixkit.rim(Image.fromarray(full, "RGBA"), pixkit.HERO_RIM), 12)


def main():
    apply = "--apply" in sys.argv
    os.makedirs(PREVIEW, exist_ok=True)
    sheet = Image.new("RGBA", (256 * 9, 256 * len(PICKS)), (250, 236, 200, 255))
    for r, (key, (seed, views)) in enumerate(PICKS.items()):
        for c, view in enumerate(("down", "up", "side")):
            n, fig, flip, crown, *junk = views[view]
            im = Image.open(os.path.join(RAW, "%s_turn_s%d_%05d_.png" % (key, seed, n)))
            box = figures(im)[fig]
            rgb, fg = cutout(im.crop(box))
            for x0, y0, x1, y1 in junk:     # 위 인물의 발처럼 붙어 버린 조각 (시트 좌표)
                fg[max(y0 - box[1], 0):y1 - box[1], max(x0 - box[0], 0):x1 - box[0]] = False
            crown -= box[1]
            if flip:
                rgb, fg = rgb[:, ::-1].copy(), fg[:, ::-1].copy()
            g = sized(rgb, fg, crown, BODY)
            if (key, view) in TINT:
                g = tint(g, *TINT[key, view])
            assert g.shape[0] <= MAX_H and g.shape[1] <= MAX_W + 1, "%s %s %s 가 캔버스를 넘는다" % (key, view, g.shape[:2])
            body = place(g)
            touch(body, (key, view))
            idle, w0, w1 = frames(body, view == "side")
            assert idle.size == (256, 256) and w0.tobytes() != w1.tobytes(), key + view
            suf = SUFFIX[view]
            for name, im in (("idle%s" % suf, idle), ("walk%s0" % suf, w0), ("walk%s1" % suf, w1)):
                fn = "dog_%s_%s.png" % (key, name)
                im.save(os.path.join(PREVIEW, fn))
                if apply:
                    im.save(os.path.join(SPRITES, fn))
            for i, im in enumerate((idle, w0, w1)):
                sheet.alpha_composite(im, ((c * 3 + i) * 256, r * 256))
            if view == "down":
                p = portrait(rgb, fg, crown, 58 if key == "shiba" else 70, TINT.get((key, view)), (key, "portrait"))   # 시바는 삿갓이 커서 작게
                p.save(os.path.join(PREVIEW, "portrait_%s.png" % key))
                if apply:
                    p.save(os.path.join(LOBBY, "portrait_%s.png" % key))
                    # 시작 탭의 전신 — 대기 그림을 그대로 ×3 (자른 상자는 열 영웅 공통이라 키 비례가 유지된다)
                    idle.crop((4, 8, 252, 256)).resize((744, 744), Image.NEAREST).save(os.path.join(LOBBY, "full_%s.png" % key))
        print(key, flush=True)
    sheet.save(os.path.join(PREVIEW, "lineup.png"))


if __name__ == "__main__":
    main()

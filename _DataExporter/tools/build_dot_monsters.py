# -*- coding: utf-8 -*-
# ComfyUI 원화(comfy_dot_monsters.py) → 게임 몬스터 · 보스 스프라이트 (도트 ×4, 걷기 2프레임 + 죽음 2프레임)
# 몬스터마다 애니 시트(sheets/<맵>_<역할>.png: 줄 = 앞 걷기 · 뒤 걷기 · 옆 걷기 · 죽음, 칸 2개)도 같이 낸다
#   python build_dot_monsters.py            _DataExporter/preview/dot_monsters/ 에만 쓰고 lineup.png 를 낸다
#   python build_dot_monsters.py --sheets   원화마다 인물 번호를 찍은 고르기용 그림 (preview/dot_monsters/pick_<맵>.png)
#   python build_dot_monsters.py --apply    Assets 에 덮어쓰고 옛 3 · 4번째 프레임을 지운다
# 고른 원화는 아래 PICKS

import glob, os, re, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import pixkit
from build_meta import guid_for
from build_dot_heroes import ROOT, SPRITES, figures, cutout, dots, despeckle, outline
from comfy_dot_monsters import MOBS, RAW

PREVIEW = os.path.join(ROOT, "_DataExporter", "preview", "dot_monsters")
SEED = 200
SUFFIX = {"down": "", "up": "up", "side": "side"}
# 캔버스 배율은 Tables/enemy scale (build_mobs.py ROLE_K · build_bosses.py K) 과 같아야 화면 도트 크기가 맞는다
ROLE_K = {"grunt": 1.0, "runner": 0.95, "brute": 1.35, "spitter": 1.05, "swarm": 0.75, "boss": 1.5 * 1.7}
HEIGHT = {"grunt": 44, "runner": 36, "brute": 66, "spitter": 50, "swarm": 24, "boss": 140}   # 몸 높이(도트) — 역할끼리 같은 키

# 번호 대신 (x0, y0, x1, y1) 을 쓰면 그 상자를 자른다 (인물이 붙어 번호가 합쳐진 원화)
# "맵-역할": (장, 앞 번호, 뒤 번호, 옆 번호, 옆을 좌우반전 [, 시드])  — 옆면은 오른쪽을 보게 한다
PICKS = {
    "snow_sakura-grunt": (1, 14, 13, 11, False),
    "snow_sakura-runner": (2, 4, 5, 2, False),
    "snow_sakura-brute": (2, 4, 6, 3, False),
    "snow_sakura-spitter": (2, 5, 4, 6, True),
    "snow_sakura-swarm": (2, 3, 7, 6, False),
    "snow_sakura-boss": (1, 7, 13, 12, False, 400),
    "palace_range-grunt": (1, 21, 13, 22, True),
    "palace_range-runner": (1, 7, 2, 0, False),
    "palace_range-brute": (3, 8, 11, 9, False, 300),
    "palace_range-spitter": (2, 4, 7, 5, False, 300),
    "palace_range-swarm": (2, 7, 3, 5, False),
    "palace_range-boss": (1, 1, 9, 5, True, 300),
    "moon_roof-grunt": (1, 23, 24, 21, False),
    "moon_roof-runner": (1, 17, 10, 23, True),
    "moon_roof-brute": (1, 1, 11, 12, True),
    "moon_roof-spitter": (1, 18, 20, 21, True),
    "moon_roof-swarm": (1, 20, 22, 18, True),
    "moon_roof-boss": (2, 8, 6, 9, False),
    "bamboo_temple-grunt": (5, 2, 6, 3, False, 400),
    "bamboo_temple-runner": (2, 9, 1, 0, False),
    "bamboo_temple-brute": (1, 0, 2, 1, True, 300),
    "bamboo_temple-spitter": (2, 11, 10, 9, True, 300),
    "bamboo_temple-swarm": (1, 5, 4, 0, True),
    "bamboo_temple-boss": (4, 8, 10, 9, False, 300),
    "mist_realm-grunt": (2, 2, 1, 5, False),
    "mist_realm-runner": (2, 5, 4, 6, True),
    "mist_realm-brute": (2, 3, 7, 1, False),
    "mist_realm-spitter": (1, 24, 2, 20, False),
    "mist_realm-swarm": (1, 10, 5, 0, False),
    "mist_realm-boss": (1, 3, 4, 2, True),
    "castle_square-grunt": (2, 6, 2, 9, False),
    "castle_square-runner": (1, 22, 16, 24, True),
    "castle_square-brute": (4, 6, 7, 8, False, 300),
    "castle_square-spitter": (1, 20, 22, 25, False),
    "castle_square-swarm": (1, 10, 9, 8, True),
    "castle_square-boss": (2, 3, 4, 1, True),
    "mage_library-grunt": (7, 2, 6, 3, False, 400),
    "mage_library-runner": (1, 5, 3, 11, False),
    "mage_library-brute": (1, 16, 19, 17, True),
    "mage_library-spitter": (1, 9, 5, 12, False),
    "mage_library-swarm": (1, 11, 3, 8, False),
    "mage_library-boss": (1, 5, 4, 2, False, 300),
    "glacier_fjord-grunt": (2, 1, 7, 4, True),
    "glacier_fjord-runner": (2, 6, 7, 8, True),
    "glacier_fjord-brute": (1, 4, 5, 3, True, 300),
    "glacier_fjord-spitter": (2, 4, 5, 8, True),
    "glacier_fjord-swarm": (1, 10, 11, 12, False),
    "glacier_fjord-boss": (2, 3, 6, 5, True),
    "giant_forest-grunt": (1, 13, 13, 16, False),
    "giant_forest-runner": (2, 8, 4, 5, False),
    "giant_forest-brute": (1, 11, 15, 10, False),
    "giant_forest-spitter": (1, 17, 14, 21, True),
    "giant_forest-swarm": (1, 13, 22, 7, False),
    "giant_forest-boss": (4, (664, 292, 920, 640), 2, 3, False, 300),
    "skull_deck-grunt": (1, 5, 3, 7, True, 300),
    "skull_deck-runner": (1, 5, 4, 10, True),
    "skull_deck-brute": (2, 4, 6, 5, True),
    "skull_deck-spitter": (2, 4, 8, 10, False),
    "skull_deck-swarm": (2, 7, 6, 3, False),
    "skull_deck-boss": (2, 7, 6, 5, False),
}


# 뒷모습 원화가 없으면 앞 · 반전 그림의 얼굴을 지워 쓴다: "맵-역할": 지울 구역 (좌, 우, 위, 아래 — 몸 크기 비율)
FACELESS_BACK = {"giant_forest-grunt": (0.2, 0.8, 0.45, 0.8), "skull_deck-brute": (0.05, 0.5, 0.2, 0.8)}


# 원화에 깔린 바닥 그림자 · 선: "맵-역할": 발 근처에서 이보다 납작한 조각(키 비율)을 지운다
GROUND = {"palace_range-brute": 0.1, "palace_range-boss": 0.045, "skull_deck-grunt": 0.095, "moon_roof-boss": 0.045}
# 팔 · 다리 · 뿔 사이에 갇힌 흰 바탕까지 지울 몬스터: 키 또는 (키, 방향): 위에서 이 비율 아래만 (그 위는 흰 눈 · 광택)
HOLES = {"palace_range-brute": 0.45, "bamboo_temple-boss": 0.45, "snow_sakura-boss": 0.45,
         ("snow_sakura-boss", "up"): 0.0, ("snow_sakura-boss", "side"): 0.0}


def raw(key, n, seed):
    return Image.open(r"%s\%s_s%d_%05d_.png" % (RAW, key, seed, n)).convert("RGB")


# 뒤에 겹친 큰 나무 줄기가 머리 위로 잘려 들어온 상자: (맵-역할, 방향): 위쪽 이 높이(px)까지에서 초록이 아닌 것을 지운다
TRIM = {("giant_forest-boss", "down"): 48}


def boxes(im):
    return figures(im, min_h=18, min_w=14)


def pick_sheets():
    os.makedirs(PREVIEW, exist_ok=True)
    font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 18)
    for m, roles in MOBS.items():
        s = Image.new("RGB", (1536, 320 * len(roles)), "white")
        for r, role in enumerate(roles):
            for n in (1, 2):
                try:  # 안 고른 원화는 지우므로 한 장만 남아 있을 수 있다
                    im = raw("%s-%s" % (m, role), n, SEED)
                except OSError:
                    continue
                t = im.resize((768, 320))
                d = ImageDraw.Draw(t)
                for i, (x0, y0, x1, y1) in enumerate(boxes(im)):
                    d.text((x0 // 2 + 2, y0 // 2), str(i), fill="red", font=font)
                d.text((4, 298), "%s n%d" % (role, n), fill="blue", font=font)
                d.rectangle([0, 0, 767, 319], outline="blue", width=2)
                s.paste(t, ((n - 1) * 768, r * 320))
        s.save(os.path.join(PREVIEW, "pick_%s.png" % m))
        print(m, flush=True)


def largest(fg):
    """가장 큰 덩어리만 — 옆 인물이 같이 잘린 것 · 떨어진 장식을 버린다."""
    m = Image.fromarray((fg * 255).astype(np.uint8)).copy()     # 복사 안 하면 floodfill 이 안 써진다
    best, area, n = 0, 0, 0
    for y, x in zip(*np.nonzero(fg)):
        if m.getpixel((int(x), int(y))) != 255:
            continue
        n += 1
        ImageDraw.floodfill(m, (int(x), int(y)), n)
        size = m.histogram()[n]
        if size > area:
            best, area = n, size
        if n == 254:
            break
    keep = np.array(m) == best
    assert best and not (keep & ~fg).any(), "largest 가 바탕을 골랐다"
    return keep


def clean(im, ground=0, holes=None):
    """바탕 지우기 + 발밑 정리."""
    rgb, fg = cutout(im)
    a = rgb.astype(int)
    bg = np.median(np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]), 0)
    ys = np.nonzero(fg)[0]
    low = np.arange(a.shape[0])[:, None] > ys.max() - (ys.max() - ys.min()) * 0.18
    fg &= ~(low & (np.abs(a - bg).max(-1) < 7))             # 다리 사이에 갇힌 바탕
    dark = (a @ (0.3, 0.6, 0.1) < 70) & fg
    for y in range(ys.max(), ys.min(), -1):                 # 외곽선 아래로 깔린 그림자 띠
        if dark[y].any():
            break
        fg[y] = False
    if holes is not None:
        fg &= ~((np.abs(a - bg).max(-1) < 14) & (np.arange(a.shape[0])[:, None] >= a.shape[0] * holes))
    if ground:
        ys = np.nonzero(fg)[0]
        thin = max(2, int((ys.max() - ys.min()) * ground))
        top = ys.max() - (ys.max() - ys.min()) * 0.16
        for x in range(fg.shape[1]):
            edge = np.flatnonzero(np.diff(np.concatenate(([0], fg[:, x].astype(np.int8), [0]))))
            for y0, y1 in zip(edge[::2], edge[1::2]):
                if y0 >= top and y1 - y0 <= thin:
                    fg[y0:y1, x] = False
    return rgb, largest(fg)


def faceless(g, box):
    """구역 안의 눈 · 입을 둘레에서 가장 많은 색으로 덮는다."""
    ys, xs = np.nonzero(g[..., 3])
    h, w = ys.max() - ys.min(), xs.max() - xs.min()
    y0, y1 = ys.min() + int(h * box[2]), ys.min() + int(h * box[3])
    x0, x1 = xs.min() + int(w * box[0]), xs.min() + int(w * box[1])
    part = g[y0:y1, x0:x1]
    solid = part[..., 3] > 0
    cols, cnt = np.unique(part[solid][:, :3], axis=0, return_counts=True)
    base = cols[cnt.argmax()]
    if base @ (0.3, 0.6, 0.1) < 60:     # 얼굴이 어두운 구멍(나무)이면 바로 아래 결을 이어 붙인다
        below = g[y1:y1 + max(1, int(h * 0.12)), x0:x1]
        tiled = np.tile(below, (part.shape[0] // below.shape[0] + 1, 1, 1))[:part.shape[0]]
        swap = solid & (tiled[..., 3] > 0)
        part[swap] = tiled[swap]
    else:
        part[solid & (np.abs(part[..., :3].astype(int) - base).sum(-1) > 60), :3] = base
    return g


def sprite(im, box, flip, role, key, view):
    rgb, fg = clean(im.crop(box), GROUND.get(key, 0), HOLES.get((key, view), HOLES.get(key)))
    if flip:
        rgb, fg = rgb[:, ::-1].copy(), fg[:, ::-1].copy()
    n = int(round(64 * ROLE_K[role]))
    g = outline(despeckle(dots(rgb, fg, min(HEIGHT[role], n - 5), n - 4)))
    h, w = g.shape[:2]
    out = np.zeros((n, n, 4), np.uint8)
    left = (n - w) // 2
    out[n - 3 - h:n - 3, left:left + w] = g
    return out


def step(body, x0, x1):
    """x0~x1 쪽 발을 들어 올린다."""
    n = body.shape[0]
    h = n - 3 - np.nonzero(body[..., 3])[0].min()
    leg, up, foot = max(3, h // 7), max(1, h // 22), n - 3
    out = body.copy()
    out[foot - leg:foot - up, x0:x1] = body[foot - leg + up:foot, x0:x1]
    out[foot - up:foot, x0:x1] = 0
    return out


def hop(body):
    """몸 전체가 살짝 뜬다 (옆면)."""
    up = max(1, body.shape[0] // 60)
    out = np.zeros_like(body)
    out[:-up] = body[up:]
    return out


def finish(body):
    n = body.shape[0]
    img = pixkit.rim(Image.fromarray(body, "RGBA"))
    a = np.array(img)
    xs = np.nonzero(body[n * 3 // 4:, :, 3])[1]
    half = max(6, (xs.max() - xs.min()) * 2 // 5) if len(xs) else n // 6
    sm = Image.new("L", (n, n), 0)
    ImageDraw.Draw(sm).ellipse([n // 2 - half, n - 5, n // 2 + half, n - 1], fill=255)
    a[(np.array(sm) > 127) & (a[..., 3] == 0)] = (30, 18, 40, 110)
    return pixkit.big(Image.fromarray(a, "RGBA"), 4)


def frames(body, side):
    n = body.shape[0]
    a, b = step(body, 0, n // 2), hop(body) if side else step(body, n // 2, n)
    return [finish(a), finish(b)]


def death(body):
    """죽음 2장 — 맞고 납작해졌다가 옆으로 쓰러져 어둡게 식는다 (앞모습으로 만든다)."""
    n = body.shape[0]
    ys, xs = np.nonzero(body[..., 3])
    g = body[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = g.shape[:2]

    def put(part, lift=0):
        part = part[:n - 4, :n - 4]
        out = np.zeros_like(body)
        ph, pw = part.shape[:2]
        left = (n - pw) // 2
        out[n - 3 - lift - ph:n - 3 - lift, left:left + pw] = part
        return out

    squash = np.array(Image.fromarray(g, "RGBA").resize((min(round(w * 1.2), n - 4), max(4, round(h * 0.76))), Image.NEAREST))
    solid = squash[..., 3] > 0
    squash[solid, :3] = (squash[solid, :3] * 0.55 + np.array((255, 236, 228)) * 0.45).astype(np.uint8)
    down = np.rot90(g).copy()
    solid = down[..., 3] > 0
    down[solid, :3] = (down[solid, :3] * 0.6 + np.array((70, 56, 96)) * 0.4).astype(np.uint8)
    return [finish(put(squash)), finish(put(down))]


def anim_sheet(rows):
    n = rows[0][0].width
    out = Image.new("RGBA", (n * 2, n * len(rows)), (0, 0, 0, 0))
    for r, row in enumerate(rows):
        for c, im in enumerate(row):
            out.paste(im, (c * n, r * n))
    return out


def save(im, name, apply):
    im.save(os.path.join(PREVIEW, name))
    if not apply:
        return
    path = os.path.join(SPRITES, name)
    new = open(os.path.join(PREVIEW, name), "rb").read()
    # 같으면 안 쓴다 — 유니티가 읽고 있는 파일은 쓰기가 Errno 22 로 실패할 수 있다
    for left in range(9, -1, -1):
        if os.path.exists(path) and open(path, "rb").read() == new:
            break
        try:
            open(path, "wb").write(new)
        except OSError:
            if left == 0:
                raise
            time.sleep(2)
    if os.path.exists(path + ".meta"):
        return
    # 새 파일(죽음 프레임)은 같은 몬스터의 걷기 meta(발밑 피벗 · PPU)를 GUID 만 바꿔 쓴다
    like = os.path.join(SPRITES, name.rsplit("_", 1)[0] + "_walk0.png.meta")
    meta = open(like, encoding="utf-8").read()
    meta = re.sub(r"guid: \w+", "guid: " + guid_for("Assets\\_Art\\Sprites\\" + name), meta, count=1)
    open(path + ".meta", "w", encoding="utf-8", newline="\n").write(meta)


def main():
    if "--sheets" in sys.argv:
        return pick_sheets()
    apply = "--apply" in sys.argv
    missing = ["%s-%s" % (m, r) for m, roles in MOBS.items() for r in roles if "%s-%s" % (m, r) not in PICKS]
    assert not apply or not missing, "PICKS 가 빠진 몬스터가 있다: %s" % missing
    os.makedirs(os.path.join(PREVIEW, "sheets"), exist_ok=True)
    rows = []
    for m, roles in MOBS.items():
        row = []
        for role in roles:
            key = "%s-%s" % (m, role)
            if key not in PICKS:
                continue
            n, front, back, side, flip, *seed = PICKS[key]
            im = raw(key, n, seed[0] if seed else SEED)
            bx = boxes(im)
            anim = []
            for view, idx in (("down", front), ("up", back), ("side", side)):
                src, box = im, bx[idx] if isinstance(idx, int) else idx
                if (key, view) in TRIM:
                    top = np.array(src.crop(box))
                    part = top[:TRIM[key, view]]
                    part[part[..., 1] <= part[..., 0].astype(int) + 4] = 255
                    src, box = Image.fromarray(top), (0, 0, top.shape[1], top.shape[0])
                body = sprite(src, box, flip and view == "side", role, key, view)
                if view == "up" and key in FACELESS_BACK:
                    body = faceless(body[:, ::-1].copy(), FACELESS_BACK[key])
                f = frames(body, view == "side")
                assert f[0].tobytes() != f[1].tobytes(), key + view
                for i, fr in enumerate(f):
                    save(fr, "mob_%s_%s_walk%s%d.png" % (m, role, SUFFIX[view], i), apply)
                anim.append(f)
                if view == "down":
                    dead = death(body)
                row.append(f[0])
            for i, fr in enumerate(dead):
                save(fr, "mob_%s_%s_death%d.png" % (m, role, i), apply)
            anim_sheet(anim + [dead]).save(os.path.join(PREVIEW, "sheets", "%s_%s.png" % (m, role)))
            if apply:
                for old in glob.glob(os.path.join(SPRITES, "mob_%s_%s_walk*[23].png*" % (m, role))):
                    os.remove(old)
        if row:
            rows.append(row)
        print(m, flush=True)
    # 보스는 따로 — 칸 크기가 다르다
    for name, keep in (("lineup", lambda im: im.width < 600), ("lineup_boss", lambda im: im.width >= 600)):
        cell = 344 if name == "lineup" else 652
        picked = [[im for im in row if keep(im)] for row in rows]
        sheet = Image.new("RGBA", (cell * max(1, max(map(len, picked), default=1)), cell * max(1, len(picked))), (110, 116, 140, 255))
        for r, row in enumerate(picked):
            for c, im in enumerate(row):
                sheet.alpha_composite(im, (c * cell + (cell - im.width) // 2, r * cell + cell - im.height))
        sheet.save(os.path.join(PREVIEW, name + ".png"))


if __name__ == "__main__":
    main()

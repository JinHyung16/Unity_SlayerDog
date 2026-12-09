# -*- coding: utf-8 -*-
# 시바 무사 새 도안 (시험) — pixelfx 방식: 코드로 그리고, 렌더해서 보고, 고친다
#   python draw_shiba.py            _DataExporter/preview/shiba_v2/ 에 15장 + compare.png
#   python draw_shiba.py --apply    위 15장과 로비 초상화를 Assets 에 덮어쓴다 (이름이 같아 .meta 유지)
# build_heroes.py 는 시바를 쓰지 않는다 (HAND_DRAWN)
import os, sys, shutil
from PIL import Image
from pixkit import Fig, render, rim, big, HERO_RIM

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SPRITES = os.path.join(ROOT, "Assets", "_Art", "Sprites")
LOBBY = os.path.join(ROOT, "Assets", "Resources", "Lobby")
PORTRAIT = "portrait_shiba.png"
OUT = os.path.join(ROOT, "_DataExporter", "preview", "shiba_v2")

FUR = (230, 128, 52)
FUR_FAR = (178, 90, 40)
CREAM = (253, 238, 212)
EAR_IN = (240, 164, 142)
EYE = (40, 24, 30)
WHITE = (255, 255, 255)
BLUSH = (246, 146, 140)
STRAW = (222, 178, 92)
STRAW_DK = (172, 124, 60)
GI = (62, 66, 102)
HAKAMA = (46, 46, 76)
RED = (204, 54, 56)
SCARF = (82, 164, 62)
SCARF_FAR = (58, 124, 52)
SHEATH = (84, 36, 48)
GRIP = (52, 42, 54)
GOLD = (238, 194, 74)
SANDAL = (150, 102, 56)

# 걷기 4박자: (몸 높이, 앞뒤 보폭, 목도리 · 꼬리 흔들림)
IDLE = (0, 0, 0)
WALK = [(0, 1, 0), (-2, 0, 1), (0, -1, 2), (-2, 0, 3)]
WAVE = [0, -1, -2, -1]


def hat(f, cx, y, side=False):
    """삿갓 — 낮고 넓은 원뿔. y = 챙 아래 선."""
    tip = cx - (2 if side else 0)
    f.p(STRAW).g((tip - 1, y - 15), (tip + 1, y - 15), (cx + 22, y - 3), (cx + 20, y), (cx - 20, y), (cx - 22, y - 3))
    p = f.flat(STRAW_DK)
    for dx in (-13, -6, 1, 8, 15):
        p.l((tip + dx * 0.1, y - 12), (cx + dx, y - 3))
    f.p(STRAW_DK, shade=False).r(cx - 20, y - 2, cx + 20, y - 1)
    f.flat((252, 222, 146)).l((tip - 2, y - 13), (cx - 17, y - 4))


def ears(f, cx, y, flick=0):
    """삿갓 비탈을 뚫고 나온 귀 — 견종 실루엣의 열쇠."""
    for s in (-1, 1):
        t = flick if s > 0 else 0
        f.p(FUR).g((cx + s * 8, y - 8), (cx + s * 16, y - 17 + t), (cx + s * 17, y - 5))
        f.flat(EAR_IN).g((cx + s * 11, y - 9), (cx + s * 15, y - 14 + t), (cx + s * 15, y - 8))


def legs_front(f, b, step):
    for s in (-1, 1):
        lift = 4 if step == s else 0
        x = 32 + s * 5
        f.p(FUR).r(x - 2, 52 + b, x + 2, 58 - lift)
        f.p(CREAM).e(x - 4, 55 - lift, x + 4, 60 - lift)
        f.flat(SANDAL).r(x - 3, 60 - lift, x + 3, 60 - lift)


def scarf_tail(f, x, y, w, color, wave):
    """바람에 날리는 목도리 끝. 왼쪽 아래로 처지고 걷는 동안 물결친다."""
    f.p(color).g((x, y), (x - 5, y + 2 + wave), (x - 10, y + 2 - wave), (x - 13, y + 6 + wave),
                 (x - 9, y + 5 - wave), (x - 8, y + 9 + wave), (x - 4, y + w + 3), (x, y + w))


def front(b, step, sway, k=1.0):
    f = Fig(k)
    wave = WAVE[sway]
    hb = b
    # 뒤: 칼집 · 꼬리 · 목도리 끝
    f.p(SHEATH).g((20, 44 + b), (23, 42 + b), (12, 55 + b), (9, 56 + b), (9, 53 + b))
    f.flat(GOLD).r(10, 53 + b, 11, 54 + b)
    f.p(FUR).e(42 + (sway % 2), 40 + b, 53 + (sway % 2), 51 + b)
    f.p(CREAM).e(45 + (sway % 2), 42 + b, 50 + (sway % 2), 47 + b)
    scarf_tail(f, 22, 38 + b, 4, SCARF_FAR, wave)
    legs_front(f, b, step)
    # 몸: 도복 + 하카마
    f.p(GI).g((23, 37 + b), (41, 37 + b), (43, 48 + b), (21, 48 + b))
    f.p(HAKAMA).g((22, 48 + b), (42, 48 + b), (44 + max(step, 0), 53 + b), (34, 53 + b), (32, 51 + b), (30, 53 + b), (20 + min(step, 0), 53 + b))
    f.flat(CREAM).g((28, 40 + b), (36, 40 + b), (32, 45 + b))
    f.flat((34, 34, 58)).l((28, 40 + b), (34, 46 + b))
    f.p(RED).r(22, 47 + b, 42, 49 + b)
    f.p(RED).g((25, 49 + b), (28, 49 + b), (27 + wave * 0.4, 54 + b), (24 + wave * 0.4, 53 + b))
    # 팔 — 걸을 때 반대 다리와 엇갈려 흔든다
    for s in (-1, 1):
        swing = -3 if step == -s else (1 if step == s else 0)
        x = 32 + s * 12
        f.p(GI).g((32 + s * 8, 38 + b), (x + s * 2, 40 + b), (x + s * 3, 46 + b + swing), (x - s * 3, 47 + b + swing))
        f.p(CREAM).e(x - 3, 44 + b + swing, x + 3, 49 + b + swing)
    # 칼 손잡이 — 왼손 앞, 가슴을 가리지 않게 허리 옆
    f.p(GRIP).g((43, 43 + b), (52, 34 + b), (54, 36 + b), (45, 45 + b))
    f.p(GOLD).g((41, 42 + b), (43, 41 + b), (47, 45 + b), (45, 46 + b))
    f.flat(CREAM).d1((47, 41 + b), (49, 39 + b), (51, 37 + b))
    # 머리
    f.p(FUR).e(17, 15 + hb, 47, 39 + hb)
    f.p(CREAM, line=False, light=False).e(17, 28 + hb, 31, 39 + hb)
    f.p(CREAM, line=False, light=False).e(33, 28 + hb, 47, 39 + hb)
    f.p(CREAM, line=False, light=False).e(24, 29 + hb, 40, 39 + hb)
    f.flat(CREAM).r(23, 23 + hb, 26, 24 + hb)
    f.flat(CREAM).r(38, 23 + hb, 41, 24 + hb)
    for x in (23, 38):
        f.flat(EYE).r(x, 26 + hb, x + 2, 30 + hb)
        f.flat(WHITE).r(x, 26 + hb, x + 1, 27 + hb)
    f.flat(BLUSH).r(19, 32 + hb, 22, 33 + hb)
    f.flat(BLUSH).r(42, 32 + hb, 45, 33 + hb)
    f.flat(EYE).g((30, 30 + hb), (34, 30 + hb), (32, 33 + hb))
    f.flat(EYE).d1((32, 34 + hb), (31, 35 + hb), (30, 35 + hb), (33, 35 + hb), (34, 35 + hb))
    # 목도리 감은 부분
    f.p(SCARF).g((20, 37 + b), (26, 36 + b), (32, 39 + b), (38, 36 + b), (44, 37 + b), (40, 41 + b), (32, 42 + b), (24, 41 + b))
    hat(f, 32, 23 + (b if step else b // 2))
    ears(f, 32, 23 + (b if step else b // 2), 1 if sway == 2 else 0)
    return f


def back(b, step, sway):
    f = Fig()
    wave = WAVE[sway]
    legs_front(f, b, step)
    f.p(HAKAMA).g((22, 48 + b), (42, 48 + b), (44 + max(step, 0), 53 + b), (34, 53 + b), (32, 51 + b), (30, 53 + b), (20 + min(step, 0), 53 + b))
    f.p(GI).g((23, 37 + b), (41, 37 + b), (43, 49 + b), (21, 49 + b))
    f.p(RED).r(22, 47 + b, 42, 49 + b)
    for s in (-1, 1):
        swing = -3 if step == -s else (1 if step == s else 0)
        x = 32 + s * 12
        f.p(GI).g((32 + s * 8, 38 + b), (x + s * 2, 40 + b), (x + s * 3, 46 + b + swing), (x - s * 3, 47 + b + swing))
        f.p(CREAM).e(x - 3, 44 + b + swing, x + 3, 49 + b + swing)
    # 머리 뒤통수
    f.p(FUR).e(17, 15 + b, 47, 39 + b)
    f.p(CREAM, line=False, light=False).e(17, 31 + b, 23, 37 + b)
    f.p(CREAM, line=False, light=False).e(41, 31 + b, 47, 37 + b)
    # 목도리 — 목에 감고 두 갈래가 왼쪽 등으로 날린다 (꼬리와 겹치지 않게)
    f.p(SCARF_FAR).g((24, 39 + b), (28, 39 + b), (19 + wave, 52 + b), (17 + wave, 49 + b), (13 + wave, 51 + b))
    f.p(SCARF).g((21, 38 + b), (26, 39 + b), (14 - wave, 47 + b), (13 - wave, 43 + b), (8 - wave, 44 + b))
    f.p(SCARF).g((20, 36 + b), (44, 36 + b), (41, 41 + b), (32, 42 + b), (23, 41 + b))
    # 칼: 왼쪽 아래 칼집 끝에서 오른쪽 위 손잡이까지
    f.p(SHEATH).g((12, 54 + b), (15, 56 + b), (44, 44 + b), (43, 41 + b))
    f.flat(GOLD).r(13, 54 + b, 15, 55 + b)
    f.p(GOLD).g((43, 40 + b), (46, 39 + b), (48, 45 + b), (45, 46 + b))
    f.p(GRIP).g((46, 40 + b), (54, 36 + b), (56, 39 + b), (47, 43 + b))
    # 말린 꼬리 — 위로 솟아 오른쪽으로 말린다
    t = (sway % 2) - (1 if sway == 3 else 0)
    f.p(FUR).g((28, 51 + b), (25 + t, 46 + b), (27 + t, 41 + b), (33 + t, 39 + b), (39 + t, 42 + b), (39 + t, 47 + b), (35 + t, 48 + b), (35 + t, 45 + b), (32 + t, 44 + b), (31 + t, 47 + b), (34, 52 + b))
    f.flat(CREAM).g((28 + t, 45 + b), (29 + t, 42 + b), (33 + t, 41 + b), (36 + t, 43 + b), (32 + t, 43 + b), (30 + t, 46 + b))
    hat(f, 32, 23 + (b if step else b // 2))
    ears(f, 32, 23 + (b if step else b // 2), 1 if sway == 2 else 0)
    return f


def side(b, step, sway):
    """오른쪽을 본다."""
    f = Fig()
    wave = WAVE[sway]
    f.p(SCARF_FAR).g((25, 36 + b), (17, 35 + b - wave), (9, 32 + b + wave), (12, 35 + b), (10, 37 + b - wave), (17, 38 + b + wave), (25, 39 + b))
    # 꼬리
    t = sway % 2
    f.p(FUR).e(13 + t, 40 + b, 27 + t, 53 + b)
    f.p(CREAM).e(16 + t, 43 + b, 23 + t, 50 + b)
    f.flat(FUR).e(19 + t, 45 + b, 22 + t, 49 + b)

    def leg(hipx, dx, lift, col):
        fx = hipx + dx
        f.p(col).g((hipx - 2, 51 + b), (hipx + 3, 51 + b), (fx + 2, 58 - lift), (fx - 2, 58 - lift))
        f.p(CREAM if col == FUR else (214, 190, 164)).e(fx - 3, 55 - lift, fx + 5, 60 - lift)
        f.flat(SANDAL).r(fx - 2, 60 - lift, fx + 4, 60 - lift)

    if step == 0:
        up = 3 if sway else 0                       # 지나가는 박자: 먼 발(1) · 가까운 발(3) 번갈아 든다
        leg(35, 0, up if sway == 1 else 0, FUR_FAR)
        leg(29, 0, up if sway == 3 else 0, FUR)
    else:
        leg(32, -8 * step, 2 if step > 0 else 0, FUR_FAR)
        leg(31, 8 * step, 2 if step < 0 else 0, FUR)
    # 칼집 — 몸 뒤로 빠진다
    f.p(SHEATH).g((26, 47 + b), (28, 50 + b), (10, 56 + b), (9, 54 + b))
    f.flat(GOLD).r(10, 54 + b, 11, 55 + b)
    # 먼 팔
    f.p((44, 46, 74)).g((34, 40 + b), (38, 40 + b), (39 + step * 4, 47 + b), (35 + step * 4, 48 + b))
    # 몸
    f.p(GI).g((25, 37 + b), (39, 37 + b), (41, 48 + b), (23, 48 + b))
    f.p(HAKAMA).g((23, 48 + b), (41, 48 + b), (42 + abs(step), 53 + b), (22 - abs(step), 53 + b))
    f.flat(CREAM).g((36, 40 + b), (39, 40 + b), (39, 44 + b))
    f.p(RED).r(23, 47 + b, 41, 49 + b)
    # 칼 손잡이
    f.p(GRIP).g((40, 45 + b), (51, 40 + b), (52, 42 + b), (41, 47 + b))
    f.p(GOLD).g((39, 43 + b), (40, 43 + b), (43, 48 + b), (41, 49 + b))
    f.flat(CREAM).d1((44, 44 + b), (47, 43 + b), (50, 42 + b))
    # 가까운 팔
    ax = 30 - step * 4
    f.p(GI).g((28, 39 + b), (34, 39 + b), (ax + 4, 46 + b), (ax - 2, 47 + b))
    f.p(CREAM).e(ax - 2, 44 + b, ax + 4, 49 + b)
    # 머리: 뒤통수 + 튀어나온 주둥이
    f.p(FUR).e(19, 15 + b, 45, 39 + b)
    f.p(CREAM, line=False, light=False).e(27, 29 + b, 44, 39 + b)
    f.p(CREAM).g((39, 28 + b), (48, 29 + b), (51, 31 + b), (50, 35 + b), (44, 37 + b), (38, 36 + b))
    f.flat(CREAM).r(38, 31 + b, 42, 35 + b)
    f.flat(EYE).r(48, 29 + b, 51, 31 + b)
    f.flat(WHITE).d1((49, 29 + b))
    f.flat(EYE).l((44, 35 + b), (48, 34 + b))
    f.flat(CREAM).r(35, 23 + b, 38, 24 + b)
    f.flat(EYE).r(36, 26 + b, 38, 30 + b)
    f.flat(WHITE).r(36, 26 + b, 37, 27 + b)
    f.flat(BLUSH).r(34, 32 + b, 37, 33 + b)
    f.p(SCARF).g((24, 37 + b), (16, 36 + b + wave), (7, 37 + b - wave), (11, 38 + b), (9, 40 + b + wave), (17, 39 + b - wave), (24, 40 + b))
    f.p(SCARF).g((22, 36 + b), (32, 37 + b), (42, 37 + b), (39, 41 + b), (30, 42 + b), (23, 40 + b))
    hy = 23 + (b if step else b // 2)
    hat(f, 32, hy, side=True)
    f.p(FUR_FAR).g((34, hy - 9), (40, hy - 16), (41, hy - 6))
    f.p(FUR).g((16, hy - 5), (18, hy - 18 + (1 if sway == 2 else 0)), (27, hy - 9))
    f.flat(EAR_IN).g((19, hy - 8), (19, hy - 14), (24, hy - 10))
    return f


VIEWS = (("", front), ("up", back), ("side", side))


def frame(draw, pose):
    return big(rim(render(draw(*pose)), HERO_RIM), 4)


def portrait():
    """로비 초상화 768px — build_heroes.portrait 와 같은 틀: 2배 촘촘히 다시 그려 상반신(8~56 × 0~48)을 자른다."""
    img = rim(render(front(*IDLE, k=2.0)), HERO_RIM)
    return big(img.crop((16, 0, 112, 96)), 8)


def main():
    os.makedirs(OUT, exist_ok=True)
    names, rows = [], []
    for suffix, draw in VIEWS:
        frames = [("idle" + suffix, IDLE)] + [("walk%s%d" % (suffix, i), (b, s, i)) for i, (b, s, _) in enumerate(WALK)]
        row = []
        for part, pose in frames:
            fn = "dog_shiba_%s.png" % part
            im = frame(draw, pose)
            assert im.size == (256, 256)
            im.save(os.path.join(OUT, fn))
            names.append(fn)
            row.append((fn, im))
        rows.append(row)
    # 비교 시트: 방향마다 위 = 지금 게임, 아래 = 새 도안
    sheet = Image.new("RGBA", (256 * 5, 256 * 6 + 24), (96, 104, 128, 255))
    for r, row in enumerate(rows):
        for c, (fn, im) in enumerate(row):
            old = Image.open(os.path.join(SPRITES, fn)).convert("RGBA")
            sheet.alpha_composite(old, (c * 256, r * 520))
            sheet.alpha_composite(im, (c * 256, r * 520 + 256))
    sheet.convert("RGB").save(os.path.join(OUT, "compare.png"))
    for part in ("walk", "walkup", "walkside"):
        fr = [Image.new("RGBA", (256, 256), (96, 104, 128, 255)) for _ in range(4)]
        for i in range(4):
            fr[i].alpha_composite(Image.open(os.path.join(OUT, "dog_shiba_%s%d.png" % (part, i))))
        fr[0].save(os.path.join(OUT, part + ".gif"), save_all=True, append_images=fr[1:], duration=100, loop=0)
    portrait().save(os.path.join(OUT, PORTRAIT))
    if "--apply" in sys.argv:
        for n in names:
            shutil.copyfile(os.path.join(OUT, n), os.path.join(SPRITES, n))
        shutil.copyfile(os.path.join(OUT, PORTRAIT), os.path.join(LOBBY, PORTRAIT))
    print("%d장 → %s%s" % (len(names), OUT, " · Sprites 반영" if "--apply" in sys.argv else ""))


if __name__ == "__main__":
    main()

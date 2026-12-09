# -*- coding: utf-8 -*-
# GPT 이미지 시트 → 유니티 스프라이트 반입기
#
# 쓰는 곳: 볼트 `GPT 이미지 프롬프트.md` 로 GPT 에서 받은 시트를 게임 규격으로 맞춘다.
#   python import_gpt_sheet.py anchors                          GPT 에 붙일 톤앤매너 레퍼런스 시트를 만든다
#   python import_gpt_sheet.py idle <키> <시트.png> [--apply]    정면 · 뒷면 · 옆면 시트 (1×3) → dog_<키>_idle · idleup · idleside
#   python import_gpt_sheet.py walk <키> <시트.png> [--apply]    걷기 시트 (3행 × 4열) → dog_<키>_walk · walkup · walkside 0~3
#   python import_gpt_sheet.py walk <키> <줄.png> --dir side     방향 하나만 받은 줄 (1행 × 4열)
#   python import_gpt_sheet.py selftest                         합성 시트로 왕복 검사
#
# 규격 (스펙 노트 도트 규격): 256×256 = 64 도트 × 4 최근접. 바닥선 · 가로 중심은 기존 idle 그림에 맞춘다.
# 기본은 _DataExporter/preview/gpt_import/<키>/ 에만 쓰고 report.png 를 같이 낸다. 눈으로 본 뒤 --apply 로 Sprites 에 덮어쓴다.
# 같은 이름을 덮어쓰므로 .meta(GUID · 피벗 · PPU)가 그대로 남아 프리팹 참조가 끊기지 않는다 — build_meta 는 새 파일 이름이 생겼을 때만.
# 한계: GPT 의 도트가 64 격자와 안 맞으면 4×4 다수결로 줄이는 과정에서 1도트 선이 일부 끊긴다. report.png 의 diff 수치로 걸러 낸다.

import os, sys, shutil, random
import numpy as np
from PIL import Image
import pixkit

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SPRITES = os.path.join(ROOT, "Assets", "_Art", "Sprites")
PREVIEW = os.path.join(ROOT, "_DataExporter", "preview")
KEYS = ["shiba", "jindo", "akita", "chow", "pug", "shepherd", "poodle", "husky", "beagle", "dachshund"]

CELL = 256          # 게임 스프라이트 한 장
GRID = 64           # 논리 도트 (CELL / 4)
K = CELL // GRID
DIRS = ("down", "up", "side")                      # 시트 행 순서 = 정면 · 뒷면 · 옆면
SUFFIX = {"down": "", "up": "up", "side": "side"}
BG_TOL = 80         # 배경색과 이 이상 멀어야 그림으로 본다
SNAP_TOL = 90       # 팔레트와 이 이상 먼 색은 번진 배경색으로 보고 지운다
MIN_BLOB = 4        # 이보다 작은 조각(도트)은 잡티로 지운다
DRIFT_WARN = 0.35   # 기준 idle 과 이만큼 다르면 캐릭터가 달라진 것
STILL_WARN = 0.01   # 앞 프레임과 이보다 덜 다르면 움직임이 없는 것


def name_idle(key, d):
    return "dog_%s_idle%s.png" % (key, SUFFIX[d])


def name_walk(key, d, i):
    return "dog_%s_walk%s%d.png" % (key, SUFFIX[d], i)


# ---------------------------------------------------------------- 읽기 · 배경 지우기

def load(path):
    return Image.open(path).convert("RGBA")


def detect_bg(im):
    a = np.array(im)
    if (a[..., 3] < 250).mean() > 0.2:
        return None                                  # 진짜 투명 배경 (그림자 몇 도트는 해당 없음)
    n = max(4, min(a.shape[0], a.shape[1]) // 64)
    patches = [a[:n, :n], a[:n, -n:], a[-n:, :n], a[-n:, -n:]]
    return tuple(int(np.median(np.concatenate([p.reshape(-1, 4)[:, c] for p in patches]))) for c in range(3))


def fg_mask(a, bg):
    if bg is None:
        return a[..., 3] > 127
    d = np.sqrt(((a[..., :3].astype(int) - np.array(bg)) ** 2).sum(-1))
    return (d > BG_TOL) & (a[..., 3] > 127)


def ref_palette(ref):
    a = np.array(ref).reshape(-1, 4)
    a = a[a[:, 3] > 0]
    return np.unique(a, axis=0)


def check_bg(bg, pal):
    if bg is None:
        return
    d = np.sqrt(((pal[:, :3].astype(int) - np.array(bg)) ** 2).sum(-1))
    if d.min() < BG_TOL:
        raise SystemExit("배경색 %s 이 캐릭터 색과 비슷해 배경만 지울 수 없다 — GPT 에 마젠타(#FF00FF) 배경으로 다시 받는다" % (bg,))


# ---------------------------------------------------------------- 시트 자르기 · 맞추기

def slice_sheet(im, rows, cols):
    w, h = im.size
    cw, ch = w // cols, h // rows
    cells = []
    for r in range(rows):
        row = []
        for c in range(cols):
            cell = im.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch))
            row.append(cell if (cw, ch) == (CELL, CELL) else cell.resize((CELL, CELL), Image.BOX if cw > CELL else Image.NEAREST))
        cells.append(row)
    return cells


def body_bbox(mask):
    ys, xs = np.nonzero(mask)
    if len(ys) == 0:
        return None
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def ref_geometry(ref):
    a = np.array(ref)
    m = a[..., 3] >= 200                             # 그림자(반투명)는 뺀 몸통
    x0, y0, x1, y1 = body_bbox(m)
    ys, xs = np.nonzero(m)
    return dict(h=y1 - y0, bottom=y1, cx=xs.mean())


def grid_phase(frames):
    """GPT 가 그린 도트 격자가 이미지 원점에서 몇 px 어긋났는지 (0~K-1). 4×4 블록 안 색이 가장 덜 섞이는 위상."""
    best, bp = None, (0, 0)
    for py in range(K):
        for px in range(K):
            tot = 0.0
            for f in frames:
                a = np.array(f).astype(np.float32)[py:, px:]
                gh, gw = a.shape[0] // K, a.shape[1] // K
                a = a[:gh * K, :gw * K]
                a[..., 3] = (a[..., 3] > 127) * 255.0
                blk = a.reshape(gh, K, gw, K, 4).transpose(0, 2, 1, 3, 4).reshape(gh, gw, K * K, 4)
                tot += float(blk.var(axis=2).sum(-1).mean())
            if best is None or tot < best:
                best, bp = tot, (px, py)
    return bp


def place(frames_rgba, masks, ref_g):
    """한 방향 프레임들을 같은 배율 · 같은 이동으로 기준 idle 위치에 맞춘다 (프레임끼리의 상대 움직임은 보존)."""
    hs = [body_bbox(m)[3] - body_bbox(m)[1] for m in masks]
    s = float(np.clip(ref_g["h"] / float(np.median(hs)), 0.6, 1.6))
    if abs(s - 1.0) < 0.04:
        s = 1.0                                      # 걷기는 한 도트 위아래로 뛰어 높이가 들쭉날쭉 — 이 정도 차이로 다시 그리면 도트가 번진다
    scaled, smasks = [], []
    for f, m in zip(frames_rgba, masks):
        sz = max(1, int(round(CELL * s)))
        # 최근접 — 보간하면 도트 색이 섞인다. 팔레트 맞추기 · 다수결이 들쭉날쭉한 도트 폭을 정리한다
        fs = f.resize((sz, sz), Image.NEAREST)
        scaled.append(fs)
        smasks.append(np.array(Image.fromarray((m * 255).astype(np.uint8)).resize((sz, sz), Image.NEAREST)) > 127)
    bottoms = [body_bbox(m)[3] for m in smasks]
    cxs = [np.nonzero(m)[1].mean() for m in smasks]
    px, py = grid_phase(scaled)
    dy = int(round(ref_g["bottom"] - max(bottoms)))
    dx = int(round(ref_g["cx"] - float(np.mean(cxs))))
    # 이동량을 (격자 위상 + 4 의 배수)로 — 도트 경계가 우리 4×4 블록 경계와 정확히 겹친다
    dy = -py + K * int(round((dy + py) / float(K)))
    dx = -px + K * int(round((dx + px) / float(K)))
    out = []
    for fs in scaled:
        canvas = Image.new("RGBA", (CELL * 3, CELL * 3), (0, 0, 0, 0))
        canvas.paste(fs, (CELL + dx, CELL + dy), fs)
        out.append(canvas.crop((CELL, CELL, CELL * 2, CELL * 2)))
    return out, s, dx, dy


# ---------------------------------------------------------------- 64 도트로 줄이기 · 색 맞추기

def to_grid(img, bg_mask_img=None):
    """CELL → GRID. 4×4 블록마다 불투명이 절반 이상이면 도트, 색은 그 블록의 최빈색."""
    a = np.array(img)
    out = np.zeros((GRID, GRID, 4), dtype=np.uint8)
    for gy in range(GRID):
        for gx in range(GRID):
            blk = a[gy * K:(gy + 1) * K, gx * K:(gx + 1) * K].reshape(-1, 4)
            op = blk[blk[:, 3] > 127]
            if len(op) * 2 < len(blk):
                continue
            cols, cnt = np.unique(op[:, :3], axis=0, return_counts=True)
            out[gy, gx, :3] = cols[cnt.argmax()]
            out[gy, gx, 3] = 255
    return out


def snap(grid, pal):
    """팔레트의 가장 가까운 색으로. 너무 먼 색(번진 배경)은 지운다. 그림자 색은 팔레트의 알파를 따른다."""
    out = grid.copy()
    ys, xs = np.nonzero(grid[..., 3] > 0)
    P = pal[:, :3].astype(int)
    for y, x in zip(ys, xs):
        d = np.sqrt(((P - grid[y, x, :3].astype(int)) ** 2).sum(-1))
        i = int(d.argmin())
        if d[i] > SNAP_TOL:
            out[y, x] = (0, 0, 0, 0)
        else:
            out[y, x] = pal[i]
    return out


def ref_shadow(grid, refgrid):
    """기준 idle 의 바닥 그림자(반투명 도트)를 빈 자리에 그대로 붙인다 — GPT 에는 그림자를 그리지 말라고 했다."""
    sh = (refgrid[..., 3] > 0) & (refgrid[..., 3] < 200) & (grid[..., 3] == 0)
    grid[sh] = refgrid[sh]
    return grid


def drop_specks(grid):
    a = grid[..., 3] > 0
    seen = np.zeros_like(a)
    for sy in range(GRID):
        for sx in range(GRID):
            if not a[sy, sx] or seen[sy, sx]:
                continue
            comp, stack = [], [(sy, sx)]
            seen[sy, sx] = True
            while stack:
                y, x = stack.pop()
                comp.append((y, x))
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < GRID and 0 <= nx < GRID and a[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
            if len(comp) < MIN_BLOB:
                for y, x in comp:
                    grid[y, x] = (0, 0, 0, 0)
    return grid


def upscale(grid):
    return Image.fromarray(grid, "RGBA").resize((CELL, CELL), Image.NEAREST)


def diff_ratio(a, b):
    """두 64 도트 그림이 다른 도트의 비율 (둘 중 하나라도 그려진 도트 기준)."""
    ma, mb = a[..., 3] > 0, b[..., 3] > 0
    u = ma | mb
    if u.sum() == 0:
        return 0.0
    same = ma & mb & (np.abs(a[..., :3].astype(int) - b[..., :3].astype(int)).sum(-1) < 24)
    return 1.0 - same.sum() / float(u.sum())


# ---------------------------------------------------------------- 명령

def process_dir(cells, ref, pal):
    """한 방향(셀 목록) → 64 도트 그리드 목록과 배율 · 이동."""
    bg = None
    masks, rgba = [], []
    for c in cells:
        b = detect_bg(c)
        check_bg(b, pal)
        a = np.array(c)
        m = fg_mask(a, b)
        if m.sum() < 50:
            raise SystemExit("빈 칸이 있다 — 시트의 칸 수(행 × 열)가 맞는지 확인")
        a[~m] = (0, 0, 0, 0)
        a[m, 3] = 255
        rgba.append(Image.fromarray(a, "RGBA"))
        masks.append(m)
    placed, s, dx, dy = place(rgba, masks, ref_geometry(ref))
    refg = to_grid_keep_alpha(ref)
    grids = [ref_shadow(drop_specks(snap(to_grid(p), pal)), np.array(refg)) for p in placed]
    return grids, s, dx, dy


def report_sheet(rows, path):
    """위 = 기준 idle, 아래 = 새 프레임. 한 방향이 한 줄."""
    n = max(len(r) for r in rows)
    sheet = Image.new("RGBA", (CELL * n, CELL * len(rows)), (58, 58, 68, 255))
    for r, row in enumerate(rows):
        for c, im in enumerate(row):
            sheet.paste(im, (c * CELL, r * CELL), im)
    sheet.convert("RGB").save(path)


def cmd_walk(key, sheet, layout, only, ref_dir, out_dir):
    rows, cols = layout
    cells = slice_sheet(load(sheet), rows, cols)
    dirs = [only] if only else list(DIRS)
    if len(dirs) != rows:
        raise SystemExit("행 수(%d)와 방향 수(%d)가 다르다 — 줄 하나면 --dir, 3행이면 --layout 3x4" % (rows, len(dirs)))
    if cols != 4:
        raise SystemExit("걷기는 4열이어야 한다 (열 %d)" % cols)
    os.makedirs(out_dir, exist_ok=True)
    rep_rows, notes, written = [], [], []
    for r, d in enumerate(dirs):
        ref = load(os.path.join(ref_dir, name_idle(key, d)))
        pal = ref_palette(ref)
        grids, s, dx, dy = process_dir(cells[r], ref, pal)
        refg = to_grid(ref)
        prev = refg
        row = [ref]
        for i, g in enumerate(grids):
            drift = diff_ratio(refg, g)
            still = diff_ratio(prev, g)
            tag = []
            if drift > DRIFT_WARN:
                tag.append("캐릭터가 달라짐")
            if i > 0 and still < STILL_WARN:
                tag.append("앞 프레임과 같음")
            notes.append("%-5s %d  기준과 %4.0f%% 다름  앞 프레임과 %4.0f%% 다름  %s" % (d, i, drift * 100, still * 100, " · ".join(tag)))
            prev = g
            im = upscale(g)
            fn = name_walk(key, d, i)
            im.save(os.path.join(out_dir, fn))
            written.append(fn)
            row.append(im)
        notes.append("%-5s 배율 ×%.2f  이동 (%+d, %+d)px" % (d, s, dx, dy))
        rep_rows.append(row)
    report_sheet(rep_rows, os.path.join(out_dir, "report.png"))
    print("\n".join(notes))
    return written


def cluster_palette(grid, tol=40, cap=48):
    px = grid[grid[..., 3] > 0][:, :3].astype(int)
    cols, cnt = np.unique(px, axis=0, return_counts=True)
    kept = []
    for i in np.argsort(-cnt):
        c = cols[i]
        if all(np.sqrt(((c - k) ** 2).sum()) > tol for k in kept):
            kept.append(c)
        if len(kept) >= cap:
            break
    return np.array([[c[0], c[1], c[2], 255] for c in kept], dtype=np.uint8)


def add_shadow(grid, ref):
    """기준 idle 의 바닥 그림자를 새 그림 발 가운데로 옮겨 붙인다."""
    ra = np.array(to_grid_keep_alpha(ref))
    sh = (ra[..., 3] > 0) & (ra[..., 3] < 200)
    if sh.sum() == 0:
        return grid
    ys, xs = np.nonzero(sh)
    body = grid[..., 3] == 255
    by = np.nonzero(body.any(1))[0].max()
    fx = np.nonzero(body[max(0, by - 2):by + 1].any(0))[0]
    cx = (fx.min() + fx.max()) / 2.0
    ox = int(round(cx - xs.mean()))
    oy = int(by - 2 - ys.min())
    colr = ra[ys[0], xs[0]]
    for y, x in zip(ys, xs):
        ny, nx = y + oy, x + ox
        if 0 <= ny < GRID and 0 <= nx < GRID and grid[ny, nx, 3] == 0:
            grid[ny, nx] = colr
    return grid


def to_grid_keep_alpha(img):
    a = np.array(img)
    out = np.zeros((GRID, GRID, 4), dtype=np.uint8)
    for gy in range(GRID):
        for gx in range(GRID):
            out[gy, gx] = a[gy * K + K // 2, gx * K + K // 2]
    return Image.fromarray(out, "RGBA")


def cmd_idle(key, sheet, layout, ref_dir, out_dir):
    rows, cols = layout
    if rows * cols != 3:
        raise SystemExit("idle 시트는 정면 · 뒷면 · 옆면 3칸 (1x3)")
    cells = [c for row in slice_sheet(load(sheet), rows, cols) for c in row]
    os.makedirs(out_dir, exist_ok=True)
    rep, notes, written = [], [], []
    for d, cell in zip(DIRS, cells):
        ref = load(os.path.join(ref_dir, name_idle(key, d)))
        b = detect_bg(cell)
        a = np.array(cell)
        m = fg_mask(a, b)
        if m.sum() < 50:
            raise SystemExit("빈 칸이 있다 (%s)" % d)
        a[~m] = (0, 0, 0, 0)
        a[m, 3] = 255
        im = Image.fromarray(a, "RGBA")
        placed, s, dx, dy = place([im], [m], ref_geometry(ref))
        g = to_grid(placed[0])
        g = snap(g, cluster_palette(g))                # 새 그림 자체의 색만 쓴다 (기준 팔레트는 안 쓴다)
        g = drop_specks(g)
        rimmed = np.array(pixkit.rim(Image.fromarray(g, "RGBA"), pixkit.HERO_RIM))
        rimmed = add_shadow(rimmed, ref)
        out = upscale(rimmed)
        fn = name_idle(key, d)
        out.save(os.path.join(out_dir, fn))
        written.append(fn)
        rep.append([ref, out])
        notes.append("%-5s 배율 ×%.2f  이동 (%+d, %+d)px  색 %d개" % (d, s, dx, dy, len(np.unique(rimmed.reshape(-1, 4), axis=0))))
    report_sheet([[r[0] for r in rep], [r[1] for r in rep]], os.path.join(out_dir, "report.png"))
    print("\n".join(notes))
    return written


def cmd_anchors(out_dir):
    """GPT 에 톤앤매너만 알려 줄 레퍼런스. 만들 캐릭터 자신은 뺀다 — 넣으면 그 그림을 그대로 베낀다."""
    os.makedirs(out_dir, exist_ok=True)
    idles = {k: load(os.path.join(SPRITES, name_idle(k, "down"))) for k in KEYS}
    mag = (255, 0, 255, 255)

    def sheet(keys, cols):
        rows = (len(keys) + cols - 1) // cols
        im = Image.new("RGBA", (CELL * cols, CELL * rows), mag)
        for i, k in enumerate(keys):
            im.alpha_composite(idles[k], (i % cols * CELL, i // cols * CELL))
        return im

    written = []
    for k in KEYS:
        fn = "anchor_%s.png" % k
        sheet([o for o in KEYS if o != k], 3).convert("RGB").save(os.path.join(out_dir, fn))
        written.append(fn)
    sheet(KEYS, 5).convert("RGB").save(os.path.join(out_dir, "anchor_all.png"))
    written.append("anchor_all.png")
    return written


def apply_files(names, src, dst=SPRITES):
    for n in names:
        shutil.copyfile(os.path.join(src, n), os.path.join(dst, n))
    print("Sprites 에 덮어씀 %d장 (.meta 유지)" % len(names))


# ---------------------------------------------------------------- 검사

def _synth_sheet(key, out, cell=256, bg=(255, 0, 255), alpha=False, seed=7, scale=1.0):
    """기존 걷기 프레임을 12칸 시트로 만든다. 방향마다 엉뚱한 위치로 어긋나게 하고(4 의 배수 아님), 배경 노이즈를 섞는다.
    scale != 1 이면 LANCZOS 로 다시 그려 도트가 번진다 — GPT 도트가 격자에 안 맞을 때의 최악 가정."""
    rnd = random.Random(seed)
    sheet = Image.new("RGBA", (cell * 4, cell * 3), (0, 0, 0, 0) if alpha else bg + (255,))
    k = cell // CELL
    for r, d in enumerate(DIRS):
        sx, sy = rnd.randint(-10, 10), rnd.randint(-8, 8)
        for i in range(4):
            fr = load(os.path.join(SPRITES, name_walk(key, d, i)))
            if scale != 1.0:
                n = int(round(CELL * scale))
                fr = fr.resize((n, n), Image.LANCZOS)
            if k > 1:
                fr = fr.resize((fr.width * k, fr.height * k), Image.NEAREST)
            n = fr.width
            tile = Image.new("RGBA", (cell, cell), (0, 0, 0, 0) if alpha else bg + (255,))
            tile.paste(fr, ((cell - n) // 2 + sx * k, (cell - n) + sy * k), fr)
            if not alpha:
                a = np.array(tile.convert("RGB")).astype(int)
                a = np.clip(a + np.random.RandomState(seed + r * 4 + i).randint(-5, 6, a.shape), 0, 255).astype(np.uint8)
                tile = Image.fromarray(a, "RGB").convert("RGBA")
            sheet.paste(tile, (i * cell, r * cell))
    sheet.save(out)


def _score(key, out_dir):
    worst_iou, worst_same = 1.0, 1.0
    for d in DIRS:
        for i in range(4):
            got = np.array(to_grid_keep_alpha(load(os.path.join(out_dir, name_walk(key, d, i)))))
            want = np.array(to_grid_keep_alpha(load(os.path.join(SPRITES, name_walk(key, d, i)))))
            ma, mb = got[..., 3] > 0, want[..., 3] > 0
            iou = (ma & mb).sum() / float((ma | mb).sum())
            worst_iou = min(worst_iou, iou)
            worst_same = min(worst_same, 1.0 - diff_ratio(got, want))
    return worst_iou, worst_same


def cmd_selftest():
    tmp = os.path.join(PREVIEW, "gpt_selftest")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    ok = True

    def run(label, need_iou, need_same, **kw):
        nonlocal ok
        sheet = os.path.join(tmp, label + ".png")
        _synth_sheet("shiba", sheet, **kw)
        out = os.path.join(tmp, label)
        cmd_walk("shiba", sheet, (3, 4), None, SPRITES, out)
        iou, same = _score("shiba", out)
        good = iou >= need_iou and same >= need_same
        print("[%s] %s  최저 실루엣 일치 %.2f (기준 %.2f)  최저 색 일치 %.2f (기준 %.2f)" % ("통과" if good else "실패", label, iou, need_iou, same, need_same))
        ok = ok and good
        return out

    # 어긋남만 있는 경우 (도트는 살아 있다) — 거의 그대로 돌아와야 한다
    run("shift_256", 0.97, 0.90)
    run("shift_512", 0.97, 0.90, cell=512)
    run("shift_transparent", 0.97, 0.90, alpha=True)
    # 도트가 번진 경우 (최악 가정) — 실루엣은 남아야 한다
    run("blurred_094", 0.85, 0.40, scale=0.94)

    # 한 줄(방향 하나) 시트
    one = os.path.join(tmp, "side_row.png")
    full = load(os.path.join(tmp, "shift_256.png"))
    full.crop((0, 512, 1024, 768)).save(one)
    cmd_walk("shiba", one, (1, 4), "side", SPRITES, os.path.join(tmp, "side_row"))

    # 배경이 흰색이면 외곽선(밝은 1도트)과 구분이 안 되니 멈춰야 한다
    _synth_sheet("shiba", os.path.join(tmp, "white.png"), bg=(255, 255, 255))
    try:
        cmd_walk("shiba", os.path.join(tmp, "white.png"), (3, 4), None, SPRITES, os.path.join(tmp, "white"))
        print("[실패] 흰 배경을 거르지 못했다")
        ok = False
    except SystemExit as e:
        print("[통과] 흰 배경 거부 — %s" % e)

    # idle 반입: 새 디자인(테두리 · 그림자 없음, 색이 다름)을 받아 게임 규격으로 — 색을 바꾼 시바로 흉내 낸다
    rim_c = np.array(pixkit.HERO_RIM)
    cells = []
    for d in DIRS:
        a = np.array(load(os.path.join(SPRITES, name_idle("shiba", d))))
        a[(a[..., :3] == rim_c[:3]).all(-1)] = 0          # 밝은 테두리 제거
        a[a[..., 3] < 200] = 0                              # 그림자 제거
        a[..., :3] = a[..., :3][..., ::-1]                  # 색을 통째로 바꾼다 (RGB → BGR)
        cells.append(Image.fromarray(a, "RGBA"))
    isheet = Image.new("RGB", (CELL * 3, CELL), (255, 0, 255))
    for i, c in enumerate(cells):
        isheet.paste(c.convert("RGB"), (i * CELL + 6, 5), c)   # 4 의 배수가 아닌 어긋남
    ipath = os.path.join(tmp, "idle_sheet.png")
    isheet.save(ipath)
    iout = os.path.join(tmp, "idle_out")
    inames = cmd_idle("shiba", ipath, (1, 3), SPRITES, iout)
    good = True
    for d, fn in zip(DIRS, inames):
        got = np.array(load(os.path.join(iout, fn)))
        want = np.array(load(os.path.join(SPRITES, fn)))
        gm, wm = got[..., 3] >= 200, want[..., 3] >= 200
        iou = (gm & wm).sum() / float((gm | wm).sum())
        rim_n = int((got[..., :3] == rim_c[:3]).all(-1).sum())
        shadow_n = int(((got[..., 3] > 0) & (got[..., 3] < 200)).sum())
        step = (got.shape == (CELL, CELL, 4)) and (got[::K, ::K].repeat(K, 0).repeat(K, 1) == got).all()
        ok_d = iou >= 0.90 and rim_n > 100 and shadow_n > 0 and step
        good = good and ok_d
        print("  idle %-5s 실루엣 일치 %.2f  테두리 %d칸  그림자 %d칸  ×4 격자 %s" % (d, iou, rim_n, shadow_n, step))
    print("[%s] idle 반입" % ("통과" if good else "실패"))
    ok = ok and good

    # --apply: 같은 이름으로 덮어쓰고 .meta 는 건드리지 않는다
    fake = os.path.join(tmp, "fake_sprites")
    os.makedirs(fake)
    shutil.copyfile(os.path.join(SPRITES, inames[0] + ".meta"), os.path.join(fake, inames[0] + ".meta"))
    meta_before = open(os.path.join(fake, inames[0] + ".meta"), "rb").read()
    apply_files(inames, iout, fake)
    good = (open(os.path.join(fake, inames[0] + ".meta"), "rb").read() == meta_before
            and all(open(os.path.join(fake, n), "rb").read() == open(os.path.join(iout, n), "rb").read() for n in inames))
    print("[%s] apply — 파일 복사 · .meta 유지" % ("통과" if good else "실패"))
    ok = ok and good

    # 앵커: 10장 + 전체, 자기 자신이 빠졌는지
    names = cmd_anchors(os.path.join(tmp, "anchors"))
    good = len(names) == 11 and Image.open(os.path.join(tmp, "anchors", "anchor_shiba.png")).size == (768, 768)
    print("[%s] 앵커 %d장" % ("통과" if good else "실패", len(names)))
    ok = ok and good
    print("전체 결과:", "통과" if ok else "실패")
    return ok


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    cmd = argv[1]
    opt = lambda f, d=None: argv[argv.index(f) + 1] if f in argv else d
    layout = tuple(int(x) for x in opt("--layout", "").split("x")) if opt("--layout") else None
    if cmd == "selftest":
        return 0 if cmd_selftest() else 1
    if cmd == "anchors":
        out = opt("--out", os.path.join(PREVIEW, "gpt_refs"))
        print("\n".join(os.path.join(out, n) for n in cmd_anchors(out)))
        return 0
    if cmd in ("walk", "idle"):
        key, sheet = argv[2], argv[3]
        if key not in KEYS:
            raise SystemExit("키는 %s 중 하나" % ", ".join(KEYS))
        only = opt("--dir")
        out = opt("--out", os.path.join(PREVIEW, "gpt_import", key))
        ref_dir = opt("--ref", SPRITES)
        if cmd == "walk":
            names = cmd_walk(key, sheet, layout or ((1, 4) if only else (3, 4)), only, ref_dir, out)
        else:
            names = cmd_idle(key, sheet, layout or (1, 3), ref_dir, out)
        print("미리보기:", os.path.join(out, "report.png"))
        if "--apply" in argv:
            apply_files(names, out)
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

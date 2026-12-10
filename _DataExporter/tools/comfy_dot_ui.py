# -*- coding: utf-8 -*-
# ComfyUI 로 도트 UI 원화를 뽑는다 — 워크플로우 세 개
#   2d_Dot_UI_Item_Icon     아이템 · 아이콘 한 개 (픽업 · 스킬 · 능력치 · 하트 · 재화)
#   2d_Dot_UI_Panel_Frame   빈 테두리 (스킬 트리 노드 · HUD 칸)
#   2d_Dot_UI_SkillTree_Backdrop   스킬 트리 배경
#   python comfy_dot_ui.py workflow                            ComfyUI 화면용 워크플로우 JSON 저장
#   python comfy_dot_ui.py gen [키 ...] [--seed N] [--batch N]   이미 있으면 건너뜀
import glob, sys, time
from comfy_dot_heroes import graph, post, wait, save_workflow

RAW = r"D:\ComfyUI\output\SlayerDog_dot_ui"
# 아이콘은 SDXL base + 도트 LoRA(pixel-art-xl). 물건만 흰 바탕에 뽑고, 색 칸 바탕은 build_dot_ui.py 가 입힌다
CKPT, LORA, LORA_STRENGTH = "sd_xl_base_1.0.safetensors", "pixel-art-xl.safetensors", 0.9
KINDS = {
    "icon": ("2d_Dot_UI_Item_Icon",
             "pixel art, ",
             ", video game item icon, centered, large, filling the image, thick dark outline, vivid colors, "
             "plain white background",
             "photo, 3d render, text, letters, watermark, multiple icons, icon set, sprite sheet, grid, collection, "
             "ui frame, border, blurry, person, hands, scenery, ground, shadow, small object, colored background"),
    "frame": ("2d_Dot_UI_Panel_Frame",
              "pixel art, game ui, ",
              ", empty plain black center, flat front view, perfectly symmetrical, centered, filling the image, plain white background",
              "photo, 3d render, text, letters, multiple frames, sprite sheet, grid, item inside, gem, character, blurry"),
    "backdrop": ("2d_Dot_UI_SkillTree_Backdrop",
                 "pixel art, ", ", seen straight on, dark and calm, low contrast, background for a game menu",
                 "text, letters, watermark, character, person, ui, frame, border, bright, planet, horizon, ground"),
    # 맵 소품 · 바닥 결 — build_stage.py 가 읽는다
    "prop": ("2d_Dot_Stage_Prop",
             "pixel art, ",
             ", 2d top-down rpg map prop, single object, front view, whole object visible, centered, thick dark outline, "
             "plain white background",
             "photo, 3d render, isometric room, text, letters, watermark, multiple objects, sprite sheet, grid, collection, "
             "ui, border, frame, person, character, animal, scenery, landscape, colored background, cropped"),
    "ground": ("2d_Dot_Stage_Ground",
               "top down close up texture of ",
               ", seen from directly above, flat, evenly lit, uniform, fills the whole image",
               "perspective, horizon, sky, object, character, person, building, text, watermark, border, frame, vignette"),
}
ITEMS = {
    "prop_sakura": ("prop", "a cherry blossom tree in full pink bloom with a dark trunk"),
    "prop_stone_lantern": ("prop", "a tall slim japanese toro stone lantern with a pagoda roof cap on a pillar"),
    "prop_snow_rock": ("prop", "a grey boulder capped with white snow"),
    "prop_target": ("prop", "an archery target board with red rings on a wooden stand"),
    "prop_palace_wall": ("prop", "a short section of korean palace wall, red plaster with dark tiled roof"),
    "prop_pine": ("prop", "a dark green pine tree"),
    "prop_red_lantern": ("prop", "one red paper lantern hanging on a short wooden post, nothing else"),
    "prop_blue_lantern": ("prop", "a blue paper lantern on a wooden post"),
    "prop_chimney": ("prop", "a red brick chimney with a small puff of smoke"),
    "prop_bamboo": ("prop", "three thick bamboo stalks with leaves growing from the ground, no pot"),
    "prop_temple_bell": ("prop", "a bronze temple bell hanging in a wooden frame"),
    "prop_stupa": ("prop", "a stone buddhist pagoda with five tiers"),
    "prop_talisman_post": ("prop", "one single thick wooden stake wrapped with a yellow paper seal"),
    "prop_peach_tree": ("prop", "a round peach tree with pink peaches"),
    "prop_float_rock": ("prop", "a floating rock island with green moss and white mist under it"),
    "prop_banner": ("prop", "a tall blue flag on a thin wooden pole, flag only"),
    "prop_fountain": ("prop", "a round stone water fountain"),
    "prop_barrel": ("prop", "a wooden barrel with iron hoops"),
    "prop_bookshelf": ("prop", "a tall wooden bookshelf full of colorful books"),
    "prop_crystal": ("prop", "three tall pointed purple crystal shards standing upright"),
    "prop_candelabra": ("prop", "a golden standing candelabra with three lit candles"),
    "prop_runestone": ("prop", "a tall grey viking runestone with glowing blue runes"),
    "prop_ice_spike": ("prop", "three tall sharp icicle shards sticking up from the ground, pale blue"),
    "prop_snow_pine": ("prop", "a pine tree covered in snow"),
    "prop_mushroom": ("prop", "a giant red mushroom with white spots"),
    "prop_stump": ("prop", "a mossy tree stump"),
    "prop_vine_bush": ("prop", "a low round shrub bush, no trunk"),
    "prop_cannon": ("prop", "an old iron pirate ship cannon on a wooden carriage, side view"),
    "prop_crate": ("prop", "a wooden cargo crate"),
    "ground_snow_sakura": ("ground", "fresh white snow surface, soft bumps"),
    "ground_palace_range": ("ground", "bare dry sandy dirt soil"),
    "ground_moon_roof": ("ground", "dark blue slate surface, rough stone grain"),
    "ground_bamboo_temple": ("ground", "short green grass lawn"),
    "ground_mist_realm": ("ground", "soft white mist and clouds over teal water"),
    "ground_castle_square": ("ground", "large irregular cobblestones"),
    "ground_mage_library": ("ground", "purple velvet fabric"),
    "ground_glacier_fjord": ("ground", "smooth glacier ice with a few thin cracks"),
    "ground_giant_forest": ("ground", "forest soil covered in moss and small leaves"),
    "ground_skull_deck": ("ground", "old wood plank grain, vertical boards"),
    "bone": ("icon", "a single white skeleton leg bone with two round knobs at each end, diagonal, object only"),
    "meat": ("icon", "a fried chicken drumstick with a white bone sticking out, golden brown meat"),
    "magnet": ("icon", "a red horseshoe magnet with silver tips"),
    "chest": ("icon", "a closed wooden treasure chest with gold trim"),
    "2001": ("icon", "open wolf jaws with sharp white fangs biting, red"),
    "2002": ("icon", "a burst of sharp blue ice crystals"),
    "2003": ("icon", "a roaring golden lion head"),
    "2004": ("icon", "a purple crescent moon with floating sleep bubbles"),
    "2005": ("icon", "a steel drill breaking through brown rocks"),
    "2006": ("icon", "three curved daggers fanned out"),
    "2007": ("icon", "a green tornado whirlwind"),
    "2008": ("icon", "a round black spiked landmine with a red light"),
    "2009": ("icon", "a long spear with a steel tip and red tassel, diagonal"),
    "2010": ("icon", "a ball of yellow crackling lightning"),
    "2011": ("icon", "a coiled leather whip"),
    "2012": ("icon", "a spinning four blade steel fan blade weapon"),
    "2013": ("icon", "a glowing golden eye of horus"),
    "2014": ("icon", "a purple magic missile comet with a long swirling tail, flying diagonally"),
    "2015": ("icon", "a glowing blue magic rune circle"),
    "2016": ("icon", "a mystic eye shooting a blue lightning bolt"),
    "2017": ("icon", "a howling grey wolf head with a lightning bolt"),
    "2018": ("icon", "a red clawed fist wrapped in flames"),
    "2019": ("icon", "a glowing blue energy shield"),
    "2020": ("icon", "three large arrows side by side pointing down, red feathers"),
    "2021": ("icon", "a round clay pot bomb with a burning fuse and fire"),
    "2022": ("icon", "a steel chakram ring blade"),
    "2023": ("icon", "one v shaped wooden boomerang, two flat arms"),
    "2024": ("icon", "a kunai throwing knife, black diamond shaped blade, cloth wrapped handle with round ring at the end, weapon only"),
    "2025": ("icon", "a flaming meteor rock falling diagonally"),
    "2026": ("icon", "a golden metronome"),
    "2101": ("icon", "a heavy iron kite shield with a gold cross, front view"),
    "2102": ("icon", "a huge broad greatsword, diagonal"),
    "2103": ("icon", "a blue ghostly running dog with speed trails"),
    "2201": ("icon", "a big white and blue crescent sword slash energy wave"),
    "2202": ("icon", "one wooden arrow with steel head and red feathers, diagonal"),
    "2203": ("icon", "a steel four pointed ninja shuriken with a center hole"),
    "2204": ("icon", "a glowing golden open palm"),
    "2205": ("icon", "a tall rectangular yellow paper strip charm with red ink brush strokes"),
    "2206": ("icon", "a golden war hammer with holy light"),
    "2207": ("icon", "an orange fireball with a flame tail"),
    "2208": ("icon", "a double bladed battle axe"),
    "2209": ("icon", "a long glowing blue energy arrow, diagonal"),
    "2210": ("icon", "a wooden blunderbuss gun firing with muzzle flash"),
    "stat_damage": ("icon", "a steel sword pointing up with red power aura"),
    "stat_maxhp": ("icon", "a big glossy red heart"),
    "stat_movespeed": ("icon", "a leather boot with white wings"),
    "stat_healonkill": ("icon", "a green potion bottle with a healing cross"),
    "trait_cooldown": ("icon", "a wooden hourglass with glowing blue sand"),
    "trait_critchance": ("icon", "a red sniper crosshair target"),
    "trait_critdamage": ("icon", "a yellow and red impact explosion starburst"),
    "trait_area": ("icon", "a round shockwave blast expanding, cyan"),
    "trait_count": ("icon", "three glowing energy orbs in a triangle"),
    "trait_duration": ("icon", "a golden pocket watch"),
    "trait_unique": ("icon", "a golden royal crown with red gem"),
    "core": ("icon", "a golden dog paw print emblem"),
    "gate": ("icon", "a heavy iron padlock"),
    "node_round": ("frame", "one round silver steel medallion ring frame, beveled metal rim"),
    "node_square": ("frame", "one square silver steel item slot frame, beveled metal rim, corner rivets"),
    "node_keystone": ("frame", "one octagon ornate silver steel emblem frame, thick beveled rim, four pointed ornaments"),
    "backdrop": ("backdrop", "deep navy night sky with faint purple nebula and tiny stars"),
}


def ui_graph(key, seed, batch):
    kind, subject = ITEMS[key]
    _, before, after, neg = KINDS[kind]
    g = graph(before + subject + after, neg, seed, batch, "SlayerDog_dot_ui/%s_s%d" % (key, seed))
    g["1"]["inputs"]["ckpt_name"] = CKPT
    g["12"] = {"class_type": "LoraLoader", "inputs": {"model": ["1", 0], "clip": ["1", 1], "lora_name": LORA,
               "strength_model": LORA_STRENGTH, "strength_clip": LORA_STRENGTH}}
    g["2"]["inputs"]["clip"] = g["3"]["inputs"]["clip"] = ["12", 1]
    g["5"]["inputs"]["model"] = ["12", 0]
    if ITEMS[key][0] == "ground":     # 바닥은 LoRA 를 끈다 — 켜면 무엇을 시켜도 벽돌 줄이 나온다
        g["12"]["inputs"].update(strength_model=0.0, strength_clip=0.0)
    return g


def main():
    a = sys.argv[1:]
    if a[0] == "workflow":
        for kind, (name, *_) in KINDS.items():
            save_workflow(ui_graph(next(k for k, v in ITEMS.items() if v[0] == kind), 100, 4), name)
        return
    opt = {"--seed": 100, "--batch": 4}
    for k in opt:
        if k in a:
            i = a.index(k)
            opt[k] = int(a[i + 1])
            del a[i:i + 2]
    for key in a[1:] or [k for k, v in ITEMS.items() if v[0] == "icon"]:
        if glob.glob(r"%s\%s_s%d_*.png" % (RAW, key, opt["--seed"])):
            continue
        t = time.time()
        wait(post(ui_graph(key, opt["--seed"], opt["--batch"])))
        print(key, "%.0fs" % (time.time() - t), flush=True)


if __name__ == "__main__":
    main()

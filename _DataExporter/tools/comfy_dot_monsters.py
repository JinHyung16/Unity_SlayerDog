# -*- coding: utf-8 -*-
# ComfyUI(2d_Dot_SD_Monster_3View 워크플로우)로 맵 몬스터 · 보스 원화를 뽑는다. 게임 규격 변환은 build_dot_monsters.py
#   python comfy_dot_monsters.py workflow                                  ComfyUI 화면용 워크플로우 JSON 저장
#   python comfy_dot_monsters.py gen [맵:역할 | 맵 ...] [--seed N] [--batch N]   3방향 시트 (이미 있으면 건너뜀)
import glob, sys, time
from comfy_dot_heroes import graph, post, wait, save_workflow

NAME = "2d_Dot_SD_Monster_3View"
RAW = r"D:\ComfyUI\output\SlayerDog_dot_mob"
STYLE = ("masterpiece, high score, great score, absurdres, pixel art, (chibi:1.4), (super deformed:1.3), cute monster mascot, big head, tiny body, stubby legs, "
         "full body, standing, thick black outline, cel shading, white background, simple background, "
         "(three views:1.4), turnaround, exactly three figures in one row, (front view, side view, back view:1.2), same design, same size, wide spacing, ")
NEG = ("lowres, worst quality, low quality, low score, bad score, bad anatomy, jpeg artifacts, signature, watermark, text, logo, "
       "blurry, 3d, realistic, photo, 1girl, sexy, nsfw, (muscular:1.4), abs, pectorals, tall, long legs, (many creatures:1.3), sprite sheet, mini figures, "
       "items on ground, background objects, scenery, colorful background, gradient background, "
       "drop shadow, frame, border, cropped, out of frame, overlapping, close-up, portrait, inset, color swatch")

# 맵 키 · 역할은 build_mobs.py MOBS / build_bosses.py BOSSES 와 같다
MOBS = {
    "snow_sakura": {
        "grunt": "no humans, red oni imp, one horn, fangs, yellow loincloth, wooden club",
        "runner": "no humans, small blue fire fox spirit, flame tail, glowing white eyes",
        "brute": "no humans, big fat round blue oni, two horns, fangs, yellow loincloth, black iron kanabo",
        "spitter": "no humans, tengu yokai, red face, long nose, straw hat, dark robe, feather fan",
        "swarm": "no humans, tiny round snow spirit, white snowball body, little tuft",
        "boss": "no humans, huge red oni ogre boss, big angry face, yellow eyes, two big black horns, (dark navy armor covering shoulders and back:1.3), gold belt, giant kanabo",
    },
    "palace_range": {
        "grunt": "no humans, green korean dokkaebi goblin, one horn, messy hair, fur clothes, wooden club",
        "runner": "no humans, small orange fire fox, four legs, flaming tail",
        "brute": "no humans, walking wooden totem golem, carved wooden mask face, log body, stubby wooden arms and legs, straw rope belt",
        "spitter": "1other, korean ghost girl, (very long black hair:1.4), pale face, red glowing eyes, white hanbok dress, floating",
        "swarm": "no humans, tiny cyan will-o-the-wisp, flame creature, glowing eyes",
        "boss": "no humans, huge white nine-tailed fox, gumiho, four legs, many fluffy tails with red tips, fox face, red eyes, red forehead mark",
    },
    "moon_roof": {
        "grunt": "1other, small ninja minion, dark purple hood, face mask, red belt, kunai",
        "runner": "no humans, black shadow cat, four legs, glowing yellow eyes",
        "brute": "no humans, haunted red samurai armor, empty helmet, glowing orange eyes, katana",
        "spitter": "no humans, tanuki sorcerer, leaf on head, brown robe, glowing green orb",
        "swarm": "no humans, tiny purple bat, round body, red eyes, small wings",
        "boss": "no humans, huge shadow shogun, dark purple samurai armor, tall kabuto crest, glowing eyes, long sword",
    },
    "bamboo_temple": {
        "grunt": "no humans, (monkey:1.4), brown fur, monkey face, round ears, short tail, orange monk robe",
        "runner": "no humans, small green bamboo forest spirit, leaf on head",
        "brute": "no humans, bronze temple golem, (metal body:1.3), bell shaped body, angry glowing yellow eyes, huge bronze fists, green patina",
        "spitter": "no humans, (toad monk yokai:1.3), gray green frog face, dark gray monk robe, straw hat, golden orb",
        "swarm": "no humans, tiny green grasshopper bug, antennae, translucent wings",
        "boss": "no humans, huge bronze guardian golem, (big head with angry face:1.3), glowing eyes, large prayer bead necklace, heavy bronze armor, big fists",
    },
    "mist_realm": {
        "grunt": "1other, jiangshi, pale green skin, qing dynasty hat, yellow paper talisman on forehead, navy robe, arms forward",
        "runner": "no humans, small white cloud spirit, fluffy cloud body",
        "brute": "no humans, jade green stone guardian lion, curly mane, fangs",
        "spitter": "no humans, old fox taoist, white beard, teal robe, staff with green orb",
        "swarm": "no humans, tiny pink peach fairy, peach shaped body, leaf",
        "boss": "1other, huge jiangshi emperor, pale green skin, ornate qing emperor hat, talisman, purple and gold imperial robe, long claws",
    },
    "castle_square": {
        "grunt": "no humans, skeleton soldier, iron helmet, short sword, glowing red eyes",
        "runner": "no humans, small gray wolf, four legs, yellow eyes",
        "brute": "no humans, big fat green ogre, (big angry face:1.2), yellow eyes, lower tusks, pointy ears, brown leather vest, wooden club",
        "spitter": "no humans, necromancer, purple hooded robe, glowing green eyes, staff with green orb",
        "swarm": "no humans, tiny brown sewer rat, pink ears, long tail",
        "boss": "no humans, huge fallen knight commander, black plate armor, red cape, horned helmet, greatsword",
    },
    "mage_library": {
        "grunt": "no humans, living book monster, (closed bright red hardcover book body:1.3), big fanged mouth on front cover, plain back cover, gold corners, little red legs",
        "runner": "no humans, living candle creature, flame on head, wax body",
        "brute": "no humans, purple amethyst crystal golem, big fists, glowing eyes",
        "spitter": "no humans, red imp, two horns, dark robe, orange fireball",
        "swarm": "no humans, tiny dark blue ink blob slime, glowing eyes",
        "boss": "no humans, huge (upright standing book monster:1.3), tall closed purple grimoire body, big mouth with sharp teeth and one big eye on front cover, gold corners, stubby arms and legs",
    },
    "glacier_fjord": {
        "grunt": "no humans, ice blue goblin, horned viking helmet, small axe",
        "runner": "no humans, small white frost wolf, four legs, blue eyes, ice crystals",
        "brute": "no humans, big pale blue yeti troll, (angry face:1.2), white shaggy fur, tusks, ice horns, big fists",
        "spitter": "1other, ice witch, blue witch hat, blue robe, pale skin, ice staff",
        "swarm": "no humans, tiny living snowflake crystal creature, cute eyes",
        "boss": "no humans, huge frost giant, ice blue skin, white beard, horned helmet, fur, giant ice axe",
    },
    "giant_forest": {
        "grunt": "no humans, mushroom soldier, red spotted mushroom cap, small spear",
        "runner": "no humans, giant bee, yellow and black stripes, translucent wings, stinger",
        "brute": "no humans, rotten tree stump monster, wooden body, moss, leaves, glowing green eyes",
        "spitter": "no humans, poisonous flower monster, pink petals, green stem body, angry face",
        "swarm": "no humans, tiny spore creature, purple mushroom cap, light green body",
        "boss": "no humans, huge treant tree monster, brown bark body, (angry wooden face:1.2), glowing green eyes, wooden arms, root feet, green leaf crown",
    },
    "skull_deck": {
        "grunt": "no humans, skeleton pirate, (red bandana covering whole head:1.3), cutlass, blue vest",
        "runner": "no humans, small red octopus, tentacle legs",
        "brute": "no humans, teal fish man, fins, scales, golden trident",
        "spitter": "no humans, ghost sailor, translucent cyan ghost, bandana, holding lantern",
        "swarm": "no humans, tiny cyan sea slime, water droplet shape",
        "boss": "no humans, huge ghost pirate captain, skull face, tricorne hat, long teal coat, ghostly tail, cutlass",
    },
}


def sheet_graph(map_key, role, seed, batch):
    g = graph(STYLE + MOBS[map_key][role], NEG, seed, batch, "SlayerDog_dot_mob/%s-%s_s%d" % (map_key, role, seed))
    g["4"]["inputs"].update(width=1536, height=640)
    return g


def main():
    a = sys.argv[1:]
    if a[0] == "workflow":
        save_workflow(sheet_graph("snow_sakura", "grunt", 100, 2), NAME)
        return
    opt = {"--seed": 100, "--batch": 2}
    for k in opt:
        if k in a:
            i = a.index(k)
            opt[k] = int(a[i + 1])
            del a[i:i + 2]
    jobs = []
    for want in a[1:] or list(MOBS):
        m, _, role = want.partition(":")
        jobs += [(m, r) for r in ([role] if role else MOBS[m])]
    for m, r in jobs:
        if glob.glob(r"%s\%s-%s_s%d_*.png" % (RAW, m, r, opt["--seed"])):
            continue
        t = time.time()
        wait(post(sheet_graph(m, r, opt["--seed"], opt["--batch"])))
        print(m, r, "%.0fs" % (time.time() - t), flush=True)


if __name__ == "__main__":
    main()

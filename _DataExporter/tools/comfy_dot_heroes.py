# -*- coding: utf-8 -*-
# ComfyUI(2d_Dot_SD_DogHero_3View 워크플로우)로 주인공 원화를 뽑는다. 게임 규격 변환은 build_dot_heroes.py
#   python comfy_dot_heroes.py workflow                        ComfyUI 화면용 워크플로우 JSON 저장
#   python comfy_dot_heroes.py gen [키 ...] [--seed N] [--batch N]   3방향 시트
# ComfyUI 가 127.0.0.1:8188 에 떠 있어야 한다 (D:\ComfyUI\ComfyUI_Open.bat)

import json, sys, time, urllib.request

URL = "http://127.0.0.1:8188"
# 워크플로우 이름 = 2d_<그림체>_<비율>_<대상>_<구도> — 이름만 보고 무엇을 뽑는지 알 수 있게
WORKFLOWS = r"D:\ComfyUI\ComfyUI_windows_portable\ComfyUI\user\default\workflows"
NAME = "2d_Dot_SD_DogHero_3View"
CKPT = "animagine-xl-4.0.safetensors"

STYLE = ("masterpiece, high score, great score, absurdres, pixel art, (chibi:1.3), (super deformed:1.3), 2 heads tall, (oversized head:1.2), small body, "
         "stubby short legs, solo, dog ears, dog tail, full body, standing, arms at sides, thick black outline, "
         "cel shading, white background, simple background, ")
NEG = ("lowres, worst quality, low quality, low score, bad score, bad anatomy, jpeg artifacts, signature, watermark, "
       "text, logo, blurry, 3d, realistic, photo, multiple views, character sheet, multiple girls, 2girls, 2boys, "
       "background objects, scenery, particles, colorful background, abstract background, drop shadow, frame, border, cropped, out of frame, animal, furry, animal face, snout, long legs, tall, slender, high heels, nsfw")
HEROES = {
    "shiba": "1girl, (conical straw hat:1.2), shiba inu ears, curled shiba tail, orange hair, short hair, big amber eyes, short dark indigo kimono, red sash, green capelet, katana",
    "jindo": "1girl, white dog ears, curled white tail, white hair, long hair, dark eyes, black korean gat hat, wide brim, royal blue hanbok robe, red belt, wooden bow",
    "akita": "1boy, rust orange tail, black hood with dog ears, black mouth mask, red scarf, dark ninja outfit, orange eyes, glaring, shadowed face, holding kunai",
    "chow": "1girl, round fluffy orange dog ears, fluffy orange tail, dark orange brown hair, fluffy mane-like hair, closed eyes, smile, saffron monk robe, red sash, prayer beads, wooden staff",
    "pug": "1girl, (brown floppy dog ears:1.3), curly fawn tail, light brown hair, short bob cut, big brown eyes, jitome, (small black taoist hat:1.2), (dark navy blue taoist robe:1.3), wide sleeves, red trim, (yellow ofuda on hat:1.4), (holding yellow paper talisman:1.3)",
    "shepherd": "1girl, tall german shepherd ears, brown and black tail, brown hair, ponytail, determined, silver plate armor, blue tabard, gold circlet, shield, war hammer",
    "poodle": "1girl, curly poodle ears, pom pom tail, white lavender curly hair, long hair, purple eyes, smug, purple witch hat, purple wizard robe with stars, staff with cyan orb",
    "husky": "1girl, grey husky ears, fluffy grey tail, silver grey hair, wild hair, blue eyes, grin, fang, horned viking helmet, brown fur cloak, leather tunic, battle axe",
    "beagle": "1girl, long floppy brown dog ears, white tipped tail, brown hair, bob cut, brown eyes, happy, green feathered ranger hat, green tunic, brown cloak, longbow",
    "dachshund": "1girl, long floppy reddish brown dog ears, thin tail, reddish brown long hair, smirk, eyepatch, black pirate tricorne hat, red captain coat, gold trim, hand cannon",
}


# 시트: 앞 · 옆 · 뒤를 한 장에 — 방향마다 따로 뽑으면 옷 · 무기가 달라진다
SHEET = ("(character turnaround:1.4), (multiple views:1.3), reference sheet, same character three times in a row, "
         "front view, side view profile, back view, wide spacing, (chibi only:1.3), (same outfit and same headwear in every view:1.3), ")


def sheet_graph(key, seed, batch):
    style = STYLE.replace("solo, ", "").replace("arms at sides, ", "")
    neg = NEG.replace("multiple views, character sheet, ", "") + ", overlapping, close-up, portrait, inset, color swatch"
    g = graph(style + SHEET + HEROES[key], neg, seed, batch, "SlayerDog_dot/%s_turn_s%d" % (key, seed))
    g["4"]["inputs"].update(width=1536, height=1024)
    return g


def graph(positive, negative, seed, batch, prefix):
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": CKPT}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": positive}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": negative}},
        "4": {"class_type": "EmptyLatentImage", "inputs": {"width": 1024, "height": 1024, "batch_size": batch}},
        "5": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["2", 0], "negative": ["3", 0],
              "latent_image": ["4", 0], "seed": seed, "steps": 26, "cfg": 5.5,
              "sampler_name": "euler_ancestral", "scheduler": "normal", "denoise": 1.0}},
        "6": {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["5", 0], "vae": ["1", 2],
              "tile_size": 768, "overlap": 64, "temporal_size": 64, "temporal_overlap": 8}},
        "7": {"class_type": "SaveImage", "inputs": {"images": ["6", 0], "filename_prefix": prefix}},
    }


def ui_workflow(g, name):
    """화면에서 열어 바로 돌릴 수 있는 형식. 뒤에 붙은 3 노드는 도트 미리보기(원화의 1/8 도트 · 32색)다."""
    g["7"]["inputs"]["filename_prefix"] = name + "/raw"
    w, h = g["4"]["inputs"]["width"] // 8, g["4"]["inputs"]["height"] // 8
    g["8"] = {"class_type": "ImageScale", "inputs": {"image": ["6", 0], "upscale_method": "area", "width": w, "height": h, "crop": "disabled"}}
    g["9"] = {"class_type": "ImageQuantize", "inputs": {"image": ["8", 0], "colors": 32, "dither": "none"}}
    g["10"] = {"class_type": "ImageScale", "inputs": {"image": ["9", 0], "upscale_method": "nearest-exact", "width": w * 8, "height": h * 8, "crop": "disabled"}}
    g["11"] = {"class_type": "SaveImage", "inputs": {"images": ["10", 0], "filename_prefix": name + "/dot"}}
    info = json.load(urllib.request.urlopen(URL + "/object_info"))
    pos = {"1": (0, 0), "2": (420, 0), "3": (420, 260), "4": (420, 520), "5": (880, 0), "6": (1240, 0),
           "7": (1600, 0), "8": (1240, 560), "9": (1600, 560), "10": (1960, 560), "11": (2320, 560), "12": (0, 260)}
    nodes, links = [], []
    for nid, n in g.items():
        spec = info[n["class_type"]]
        ins, widgets = [], []
        order = list(spec["input"].get("required", {}).items()) + list(spec["input"].get("optional", {}).items())
        for name, decl in order:
            v = n["inputs"].get(name)
            if isinstance(v, list):
                src, slot = v
                typ = info[g[src]["class_type"]]["output"][slot]
                links.append([len(links) + 1, int(src), slot, int(nid), len(ins), typ])
                ins.append({"name": name, "type": typ, "link": len(links)})
            elif v is not None:
                widgets.append(v)
                if name == "seed":
                    widgets.append("fixed")
        outs = [{"name": o, "type": t, "links": []} for o, t in zip(spec["output_name"], spec["output"])]
        nodes.append({"id": int(nid), "type": n["class_type"], "pos": list(pos[nid]),
                      "size": [380, 220 if n["class_type"] in ("CLIPTextEncode", "KSampler") else 120],
                      "flags": {}, "order": int(nid), "mode": 0, "inputs": ins, "outputs": outs,
                      "properties": {}, "widgets_values": widgets})
    by_id = {n["id"]: n for n in nodes}
    for lid, src, slot, _, _, _ in links:
        by_id[src]["outputs"][slot]["links"].append(lid)
    return {"last_node_id": max(n["id"] for n in nodes), "last_link_id": len(links), "nodes": nodes, "links": links,
            "groups": [], "config": {}, "extra": {}, "version": 0.4}


def save_workflow(g, name):
    path = "%s\\%s.json" % (WORKFLOWS, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(ui_workflow(g, name), f, ensure_ascii=False, indent=1)
    print(path)


def post(g):
    req = urllib.request.Request(URL + "/prompt", json.dumps({"prompt": g}).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))["prompt_id"]


def wait(pid):
    while True:
        h = json.load(urllib.request.urlopen(URL + "/history/" + pid))
        if pid in h:
            st = h[pid]["status"]
            if st["status_str"] != "success":
                raise SystemExit("ComfyUI 실패: %s" % st)
            return
        time.sleep(3)


def main():
    a = sys.argv[1:]
    if a[0] == "workflow":
        save_workflow(sheet_graph("shiba", 1000, 4), NAME)
        return
    opt = {"--seed": 1100, "--batch": 4}
    for k in opt:
        if k in a:
            i = a.index(k)
            opt[k] = int(a[i + 1])
            del a[i:i + 2]
    keys = a[1:] or list(HEROES)
    for k in keys:
        t = time.time()
        wait(post(sheet_graph(k, opt["--seed"], opt["--batch"])))
        print(k, "%.0fs" % (time.time() - t), flush=True)


if __name__ == "__main__":
    main()

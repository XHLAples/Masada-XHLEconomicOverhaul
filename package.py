import hashlib
import json
import os
import shutil
import subprocess
import zipfile

PROJECT = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(PROJECT, "_tools", "MasadaTools")
REPAK = os.path.join(TOOLS, "repak", "repak.exe")
BUILD = os.path.join(PROJECT, "build")
DIST = os.path.join(PROJECT, "dist")

MOD = {
    "id": "XHLEconomicOverhaul",
    "src_stem": "Masada-Windows_XHLEconomicOverhaul_1_P",
    "manifest": "Masada Playtest 27496805 / XHL Economic Overhaul (XHL经济大修) (single merged mod: ores, modules, turrets, fuel compression, deployables, blueprints, ships, bounty rewards) / requires matching .utoc and .ucas\n",
    "meta": {
        "id": "XHLEconomicOverhaul",
        "title": "XHL经济大修",
        "version": "1.2.1",
        "type": "pak",
        "description": "XHL Economic Overhaul（XHL经济大修）：单容器合并版，重制矿石、模块、炮塔、燃料、可部署物、蓝图与舰船价格；燃料堆叠采用20/20/20（Large由原版10提高到20），压缩率按单件单格燃料密度重校；按方案A分段上调赏金信用点（14张表120行）。基于当前中文本地化数据表，需排在中文资源包之上。适配 Build 27496805。",
        "authors": ["XHLAples"],
        "builds": ["27496805"],
        "priority": 99,
        "dependencies": [],
        "clientSideOnly": False,
        "serverSideOnly": False,
        "saveGameAltering": False,
    },
}


def main():
    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST, exist_ok=True)
    mid = MOD["id"]
    stem = MOD["src_stem"]
    version = MOD["meta"]["version"]
    build = MOD["meta"]["builds"][0]
    stage = os.path.join(DIST, "stage_" + mid)
    marker_root = os.path.join(stage, "marker_src")
    rel_manifest = os.path.join("Masada", "Content", "Mods", mid, "manifest.txt")
    marker_file = os.path.join(marker_root, rel_manifest)
    os.makedirs(os.path.dirname(marker_file), exist_ok=True)
    with open(marker_file, "w", encoding="utf-8", newline="\n") as f:
        f.write(MOD["manifest"])
    marker_pak = os.path.join(stage, stem + ".pak")
    res = subprocess.run([REPAK, "pack", marker_root, marker_pak, "--mount-point", "../../../", "--version", "V11"], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"repak failed: {res.stdout}\n{res.stderr}")

    # 1) local Mod Manager import zip (pak/utoc/ucas + modinfo.json)
    local_stage = os.path.join(stage, "local")
    os.makedirs(local_stage, exist_ok=True)
    for ext in (".pak", ".utoc", ".ucas"):
        src = marker_pak if ext == ".pak" else os.path.join(BUILD, stem + ext)
        shutil.copyfile(src, os.path.join(local_stage, mid + ext))
    meta_path = os.path.join(local_stage, "modinfo.json")
    with open(meta_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(MOD["meta"], f, ensure_ascii=False, indent=2)
    local_zip = os.path.join(DIST, mid + ".zip")
    with zipfile.ZipFile(local_zip, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name in (mid + ".pak", mid + ".utoc", mid + ".ucas", "modinfo.json"):
            z.write(os.path.join(local_stage, name), arcname=name)
    print("wrote local", local_zip, os.path.getsize(local_zip))

    # 2) Masada-Mods submission zip: exactly the three root files, no modinfo.json
    sub_dir = os.path.join(stage, "submission")
    os.makedirs(sub_dir, exist_ok=True)
    for ext in (".pak", ".utoc", ".ucas"):
        src = marker_pak if ext == ".pak" else os.path.join(BUILD, stem + ext)
        shutil.copyfile(src, os.path.join(sub_dir, stem + ext))
    sub_zip = os.path.join(DIST, f"{mid}-{version}-b{build}.zip")
    with zipfile.ZipFile(sub_zip, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for ext in (".pak", ".utoc", ".ucas"):
            name = stem + ext
            z.write(os.path.join(sub_dir, name), arcname=name)
    sha = hashlib.sha256(open(sub_zip, "rb").read()).hexdigest()
    with open(os.path.join(DIST, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{sha}  {os.path.basename(sub_zip)}\n")
    print("wrote submission", sub_zip, os.path.getsize(sub_zip), "sha256", sha)
    with zipfile.ZipFile(sub_zip) as z:
        for i in z.infolist():
            print("  ", i.filename, i.file_size, i.compress_size)
    shutil.rmtree(stage)


if __name__ == "__main__":
    main()

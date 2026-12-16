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
    "src_stem": "Masada-Windows_XHLEconomicOverhaul_99_P",
    "manifest": "Masada Playtest 27304004 / XHL Economic Overhaul (XHL经济大修) (single merged mod: ores, modules, turrets, fuel compression, deployables, blueprints, ships, bounty rewards) / requires matching .utoc and .ucas\n",
    "meta": {
        "id": "XHLEconomicOverhaul",
        "title": "XHL经济大修",
        "version": "1.1.0",
        "type": "pak",
        "description": "XHL Economic Overhaul（XHL经济大修）：单容器合并版，重制矿石、模块、炮塔、燃料、可部署物、蓝图与舰船价格；燃料堆叠统一为10并加入压缩修正；按方案A分段上调赏金信用点。基于当前中文本地化数据表，需排在中文资源包之上。适配 Build 27304004。",
        "authors": ["XHLAples"],
        "builds": ["27304004"],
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
    stage = os.path.join(DIST, "stage_" + mid)
    marker_root = os.path.join(stage, "marker_src")
    rel_manifest = os.path.join("Masada", "Content", "Mods", mid, "manifest.txt")
    marker_file = os.path.join(marker_root, rel_manifest)
    os.makedirs(os.path.dirname(marker_file), exist_ok=True)
    with open(marker_file, "w", encoding="utf-8", newline="\n") as f:
        f.write(MOD["manifest"])
    pak_path = os.path.join(stage, mid + ".pak")
    res = subprocess.run([REPAK, "pack", marker_root, pak_path, "--mount-point", "../../../", "--version", "V11"], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"repak failed: {res.stdout}\n{res.stderr}")
    for ext in (".utoc", ".ucas"):
        shutil.copyfile(os.path.join(BUILD, MOD["src_stem"] + ext), os.path.join(stage, mid + ext))
    meta_path = os.path.join(stage, "modinfo.json")
    with open(meta_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(MOD["meta"], f, ensure_ascii=False, indent=2)
    zip_path = os.path.join(DIST, mid + ".zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name in (mid + ".pak", mid + ".utoc", mid + ".ucas", "modinfo.json"):
            z.write(os.path.join(stage, name), arcname=name)
    print("wrote", zip_path, os.path.getsize(zip_path))
    with zipfile.ZipFile(zip_path) as z:
        for i in z.infolist():
            print("  ", i.filename, i.file_size, i.compress_size)
    shutil.rmtree(stage)


if __name__ == "__main__":
    main()

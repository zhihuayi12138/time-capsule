# -*- coding: utf-8 -*-
"""Assemble the submission package from the working tree.

The project copy must not carry build output, caches or the agent's scratch
files: the reviewer has to be able to rebuild it from source alone.
"""
import os
import shutil
import zipfile

ROOT = r"D:\time-capsule"
PKG_ROOT = r"D:\time-capsule\deliver_pkg"
PKG = os.path.join(PKG_ROOT, "课程设计提交包")

PROJ_EXCLUDE_DIRS = {
    "build", ".hvigor", ".idea", ".appanalyzer", "oh_modules", "node_modules",
    "__pycache__", ".preview", ".test", "build_tmp", "deliver", "deliver_pkg",
    "shots_raw", ".git", "_incoming",
}
PROJ_EXCLUDE_FILES = {".DS_Store", "Thumbs.db", "desktop.ini"}
PROJ_EXCLUDE_SUFFIX = (".hap", ".hsp", ".har", ".pyc", ".log", ".tmp")
PROJ_EXCLUDE_PREFIX = ("emu_", "l_", "lg_")


def _skip_file(name):
    if name in PROJ_EXCLUDE_FILES:
        return True
    if name.endswith(PROJ_EXCLUDE_SUFFIX):
        return True
    if name.startswith(PROJ_EXCLUDE_PREFIX):
        return True
    # tools/_*.py are one-off patch scripts, not part of the deliverable
    if name.startswith("_") and name.endswith(".py"):
        return True
    # l1.json / l12.json style layout dumps
    if name.startswith("l") and name[1:].split(".")[0].isdigit() and name.endswith(".json"):
        return True
    return False


def copy_project(src, dst):
    """Copy the project tree, skipping build output and scratch artifacts."""
    copied = 0
    for base, dirs, files in os.walk(src):
        rel = os.path.relpath(base, src)
        if rel == ".":
            rel = ""
        dirs[:] = [d for d in dirs if d not in PROJ_EXCLUDE_DIRS]
        target_dir = os.path.join(dst, rel) if rel else dst
        os.makedirs(target_dir, exist_ok=True)
        for name in files:
            if _skip_file(name):
                continue
            s = os.path.join(base, name)
            shutil.copy2(s, os.path.join(target_dir, name))
            copied += 1
    return copied


def main():
    # 只清自己的 staging 与自己的 zip：deliver_pkg 下还可能放着同学的包
    if os.path.isdir(PKG):
        shutil.rmtree(PKG)
    os.makedirs(PKG)
    own_zip = os.path.join(PKG_ROOT, "张恒毅-250410079.zip")
    if os.path.isfile(own_zip):
        os.remove(own_zip)

    # 01 项目工程 -------------------------------------------------------
    proj = os.path.join(PKG, "01_项目工程")
    n = copy_project(ROOT, proj)
    print("project files:", n)
    assert os.path.isfile(os.path.join(proj, "prompt.md")), "prompt.md missing at project root"
    assert os.path.isfile(os.path.join(proj, "build-profile.json5"))
    assert not os.path.isdir(os.path.join(proj, "entry", "build")), "build output leaked"

    # 02 课程设计报告 ---------------------------------------------------
    rep_dst = os.path.join(PKG, "02_课程设计报告")
    os.makedirs(rep_dst)
    rep_src = os.path.join(ROOT, "deliver", "02_课程设计报告")
    for name in os.listdir(rep_src):
        shutil.copy2(os.path.join(rep_src, name), os.path.join(rep_dst, name))

    # 04 验证与过程材料 -------------------------------------------------
    ev_dst = os.path.join(PKG, "04_验证与过程材料")
    os.makedirs(ev_dst)
    ev_src = os.path.join(ROOT, "deliver", "04_验证与过程材料")
    for name in os.listdir(ev_src):
        s = os.path.join(ev_src, name)
        if os.path.isfile(s):
            shutil.copy2(s, os.path.join(ev_dst, name))
    shots_dst = os.path.join(ev_dst, "运行截图")
    shutil.copytree(os.path.join(ROOT, "deliver", "shots"), shots_dst)
    fig_dst = os.path.join(ev_dst, "报告插图")
    shutil.copytree(os.path.join(ROOT, "deliver", "figures"), fig_dst)

    # 顶层 README
    shutil.copy2(os.path.join(ROOT, "README.md"), os.path.join(PKG, "README.md"))

    # 03 答辩 PPT（PPTX + PDF 各一份）------------------------------------
    ppt_dst = os.path.join(PKG, "03_答辩PPT")
    os.makedirs(ppt_dst)
    ppt_src = os.path.join(ROOT, "deliver", "03_答辩PPT")
    for name in os.listdir(ppt_src):
        if name.lower().endswith((".pptx", ".pdf")):
            shutil.copy2(os.path.join(ppt_src, name), os.path.join(ppt_dst, name))
    assert os.path.isfile(os.path.join(ppt_dst, "时间胶囊答辩PPT.pptx")), "pptx missing"

    # 打包：压缩包根目录直接是 01_项目工程 等五项，不再多套一层文件夹
    zip_path = os.path.join(PKG_ROOT, "张恒毅-250410079.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for base, dirs, files in os.walk(PKG):
            for name in files:
                full = os.path.join(base, name)
                rel = os.path.relpath(full, PKG)
                z.write(full, rel)
    size = os.path.getsize(zip_path)
    print("zip:", zip_path, "%.2f MB" % (size / 1024 / 1024))

    total = 0
    for base, dirs, files in os.walk(PKG):
        total += len(files)
    print("package files:", total)


if __name__ == "__main__":
    main()

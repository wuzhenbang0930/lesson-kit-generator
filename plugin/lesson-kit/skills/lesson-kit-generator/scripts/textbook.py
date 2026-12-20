#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""教材资源定位 / 下载 / 页面渲染工具 —— lesson-kit-generator 专用。

数据源：TapXWorld/ChinaTextbook（GitHub，86k★，国家中小学智慧教育平台电子课本 PDF）
备用源：GalliumNitride-DL/HighSchoolTextbooks（人教版新高中单文件 PDF）

用法：
  python3 textbook.py subjects
  python3 textbook.py library [关键词]        # 先看本地教材库有什么
  python3 textbook.py versions 高中 英语
  python3 textbook.py books 高中 英语 人教版
  python3 textbook.py download 高中 英语 人教版 "必修 第一册"   # 本地有则直接复用，否则下载进本地教材库
  python3 textbook.py download 高中 英语 人教版 "必修 第一册" --out ./textbook   # 强制指定目录
  python3 textbook.py render ./textbook/xxx.pdf 1-12 --out ./pages --dpi 150
  python3 textbook.py outline ./textbook/xxx.pdf
  python3 textbook.py md ./textbook/xxx.pdf            # 有文本层才转 md（带页码标记），存 PDF 同目录；扫描版自动跳过

环境变量 GITHUB_TOKEN 可选：未登录时 GitHub API 限 60 次/小时，带上 token 更稳。
依赖：requests（标准库 urllib 亦可，已改为 urllib 无第三方依赖）；render 需要 PyMuPDF。
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request

REPO = "TapXWorld/ChinaTextbook"
BRANCH = "master"
ALT_REPO = "GalliumNitride-DL/HighSchoolTextbooks"
ALT_BRANCH = "main"
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".cache")
# 本地教材库：下载的 PDF 统一落这里，下次同版本同册直接复用，不再联网
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compat import library_root  # noqa: E402

LIB_DIR = os.path.join(library_root(), "textbooks")
API = "https://api.github.com/repos/{repo}/contents/{path}?ref={branch}"
RAW = "https://raw.githubusercontent.com/{repo}/{branch}/{path}"


def _token():
    tk = os.environ.get("GITHUB_TOKEN")
    if tk:
        return tk
    try:
        import subprocess
        tk = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=10).stdout.strip()
        return tk or None
    except Exception:  # noqa
        return None


def _headers():
    h = {"User-Agent": "lesson-kit-generator/1.0", "Accept": "application/vnd.github+json"}
    tk = _token()
    if tk:
        h["Authorization"] = "Bearer " + tk
    return h


def api_list(repo, branch, path):
    key = os.path.join(CACHE, (repo + "_" + branch + "_" + path).replace("/", "__") + ".json")
    if os.path.exists(key) and os.path.getsize(key) > 10:
        with open(key, "r", encoding="utf-8") as f:
            return json.load(f)
    url = API.format(repo=repo, branch=branch, path=urllib.parse.quote(path))
    req = urllib.request.Request(url, headers=_headers())
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa
        sys.stderr.write("GitHub API 请求失败：%s\n可稍后重试，或设置 GITHUB_TOKEN 环境变量。\n" % e)
        sys.exit(2)
    if isinstance(data, dict):
        sys.stderr.write("路径不存在或不可列出：%s\n" % path)
        sys.exit(2)
    os.makedirs(CACHE, exist_ok=True)
    with open(key, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    return data


def _dirs(items):
    return [i["name"] for i in items if i.get("type") == "dir"]


def _files(items):
    return [i for i in items if i.get("type") == "file"]


def _norm(s):
    return s.replace(" ", "").replace("\u3000", "").replace("　", "")


def _pick(names, kw):
    """按关键词模糊匹配目录/文件名（忽略空格）。规则：完全相等 > 前缀 > 包含，同级取最短名。"""
    kw = _norm(kw)
    scored = []
    for n in names:
        n_norm = _norm(n)
        tails = {n_norm, n_norm.split("·")[-1]}
        best = None
        for t in tails:
            stem = t[:-4] if t.lower().endswith(".pdf") else t
            if stem == kw:
                rank = 0
            elif stem.startswith(kw):
                rank = 1
            elif kw in stem:
                rank = 2
            else:
                continue
            best = rank if best is None else min(best, rank)
        if best is not None:
            scored.append((best, len(n_norm), n))
    if not scored:
        return None
    scored.sort()
    return scored[0][2]


def cmd_subjects(_):
    items = api_list(REPO, BRANCH, "")
    print("\n".join(_dirs(items)))


def cmd_versions(a):
    items = api_list(REPO, BRANCH, a.stage)
    subs = _dirs(items)
    sub = _pick(subs, a.subject) or a.subject
    ver = _dirs(api_list(REPO, BRANCH, "%s/%s" % (a.stage, sub)))
    print("学段：%s\n学科：%s\n可选版本：" % (a.stage, sub))
    for v in ver:
        print("  - " + v)


def _group_books(files):
    """把 xxx.pdf / xxx.pdf.1 / xxx.pdf.2 归并成一本。"""
    books = {}
    for f in files:
        m = re.match(r"^(.*?\.pdf)(?:\.(\d+))?$", f["name"])
        if not m:
            continue
        books.setdefault(m.group(1), []).append(f)
    out = []
    for name, parts in sorted(books.items()):
        parts.sort(key=lambda x: int(re.match(r"^.*?\.pdf(?:\.(\d+))?$", x["name"]).group(1) or 0))
        raw_size = sum(p["size"] for p in parts)
        broken = all(p["size"] < 2000 for p in parts)
        out.append({"name": name, "parts": [p["name"] for p in parts], "size": raw_size, "broken": broken})
    return out


def _list_books(stage, sub, ver):
    items = api_list(REPO, BRANCH, "%s/%s/%s" % (stage, sub, ver))
    return _group_books(_files(items))


def cmd_books(a):
    items = api_list(REPO, BRANCH, a.stage)
    sub = _pick(_dirs(items), a.subject) or a.subject
    vers = _dirs(api_list(REPO, BRANCH, "%s/%s" % (a.stage, sub)))
    ver = _pick(vers, a.version)
    if not ver:
        sys.stderr.write("未找到版本 %s。可选：%s\n" % (a.version, "、".join(vers)))
        sys.exit(2)
    books = _list_books(a.stage, sub, ver)
    print("学科：%s | 版本：%s\n" % (sub, ver))
    for b in books:
        flag = "  [空文件/损坏]" if b["broken"] else ""
        split = "  (%d 个分片，需合并)" % len(b["parts"]) if len(b["parts"]) > 1 else ""
        print("  - %s  %.1fMB%s%s" % (b["name"], b["size"] / 1048576.0, split, flag))


def _safe(name):
    return re.sub(r'[\\/:*?"<>|\r\n\t]', "_", name)


def _lib_path(stage, sub, ver, book):
    """本地教材库路径：<LIB_DIR>/<学段>/<学科>/<版本>/<书名>"""
    return os.path.join(LIB_DIR, _safe(stage), _safe(sub), _safe(ver), _safe(book))


def cmd_library(a):
    """列出本地教材库已有 PDF，可按关键词过滤。"""
    if not os.path.isdir(LIB_DIR):
        print("本地教材库为空：" + LIB_DIR)
        print("下载教材时加 --download 会把 PDF 存进这里，下次直接复用。")
        return
    kw = _norm(a.keyword or "")
    hits = []
    for root, _, files in os.walk(LIB_DIR):
        for f in sorted(files):
            if not f.lower().endswith(".pdf"):
                continue
            full = os.path.join(root, f)
            rel = os.path.relpath(full, LIB_DIR)
            if kw and kw not in _norm(rel):
                continue
            hits.append((rel, os.path.getsize(full) / 1048576.0))
    if not hits:
        print("本地教材库无匹配（%s）：%s" % (a.keyword or "全部", LIB_DIR))
        return
    print("本地教材库：%s\n共 %d 本：" % (LIB_DIR, len(hits)))
    for rel, mb in hits:
        print("  - %s  %.1fMB" % (rel, mb))


def _find_local(stage, sub, ver, book):
    """在本地教材库中按关键词找已下载的 PDF（纯本地，不联网）。"""
    kws = [_norm(k) for k in (stage, sub, ver, book) if k]
    if not kws or not os.path.isdir(LIB_DIR):
        return []
    hits = []
    for root, _, files in os.walk(LIB_DIR):
        for f in files:
            if not f.lower().endswith(".pdf"):
                continue
            full = os.path.join(root, f)
            rel = _norm(os.path.relpath(full, LIB_DIR))
            if all(k in rel for k in kws):
                hits.append((len(rel), full))
    hits.sort()
    return [h[1] for h in hits]


def cmd_download(a):
    # ① 先查本地，命中就直接用，不再联网
    if not a.out:
        local = _find_local(a.stage, a.subject, a.version, a.book)
        if local:
            print("本地教材库已命中，跳过联网：" + local[0])
            if len(local) > 1:
                print("（另有 %d 本同名匹配：%s）" % (len(local) - 1, "、".join(os.path.basename(x) for x in local[1:])))
            return
    items = api_list(REPO, BRANCH, a.stage)
    sub = _pick(_dirs(items), a.subject) or a.subject
    vers = _dirs(api_list(REPO, BRANCH, "%s/%s" % (a.stage, sub)))
    ver = _pick(vers, a.version)
    if not ver:
        sys.stderr.write("未找到版本 %s。可选：%s\n" % (a.version, "、".join(vers)))
        sys.exit(2)
    books = _list_books(a.stage, sub, ver)
    names = [b["name"] for b in books if not b["broken"]]
    book = _pick(names, a.book) if a.book else None
    if not book:
        sys.stderr.write("未匹配到册次「%s」。%s 下可选：\n  %s\n" % (a.book, ver, "\n  ".join(names)))
        sys.exit(2)
    b = [x for x in books if x["name"] == book][0]
    out_dir = a.out or LIB_DIR
    if a.out:
        dest = os.path.join(out_dir, _safe(book))
    else:
        dest = _lib_path(a.stage, sub, ver, book)
    # 本地已有 → 直接复用，不联网
    if os.path.exists(dest) and os.path.getsize(dest) > 100000:
        print("本地已存在，跳过下载：" + dest)
        return
    os.makedirs(os.path.dirname(dest) or out_dir, exist_ok=True)
    tmp_parts = []
    for p in b["parts"]:
        rel = "%s/%s/%s/%s" % (a.stage, sub, ver, p)
        url = RAW.format(repo=REPO, branch=BRANCH, path=urllib.parse.quote(rel))
        part_path = dest + ".part_" + os.path.basename(p)
        if not (os.path.exists(part_path) and os.path.getsize(part_path) > 0):
            sys.stderr.write("下载 %s ...\n" % p)
            req = urllib.request.Request(url, headers={"User-Agent": "lesson-kit-generator/1.0"})
            with urllib.request.urlopen(req, timeout=120) as r, open(part_path, "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
        tmp_parts.append(part_path)
    with open(dest, "wb") as out:
        for pp in tmp_parts:
            with open(pp, "rb") as f:
                out.write(f.read())
    for pp in tmp_parts:
        try:
            os.remove(pp)
        except OSError:
            pass
    print("已保存：" + dest)
    print("大小：%.1fMB" % (os.path.getsize(dest) / 1048576.0))


def cmd_render(a):
    try:
        import fitz  # PyMuPDF
    except ImportError:
        sys.stderr.write("需要 PyMuPDF：python3 -m pip install pymupdf -i https://mirrors.aliyun.com/pypi/simple/\n")
        sys.exit(2)
    m = re.match(r"^(\d+)(?:-(\d+))?$", a.pages)
    if not m:
        sys.stderr.write("页码格式：12 或 12-18\n")
        sys.exit(2)
    s = int(m.group(1))
    e = int(m.group(2) or m.group(1))
    doc = fitz.open(a.pdf)
    os.makedirs(a.out, exist_ok=True)
    base = os.path.splitext(os.path.basename(a.pdf))[0]
    for i in range(s - 1, min(e, len(doc))):
        page = doc[i]
        pix = page.get_pixmap(dpi=a.dpi)
        path = os.path.join(a.out, "%s_p%03d.png" % (base, i + 1))
        pix.save(path)
        print(path)
    print("总页数：%d" % len(doc))


def cmd_outline(a):
    """打印 PDF 大纲 + 每页前 80 字文本（扫描件通常无文本层，会提示走人工翻目录页）。"""
    try:
        import fitz
    except ImportError:
        sys.stderr.write("需要 PyMuPDF：python3 -m pip install pymupdf\n")
        sys.exit(2)
    doc = fitz.open(a.pdf)
    toc = doc.get_toc()
    if toc:
        for lvl, title, pg in toc:
            print("%s%s .... p% s" % ("  " * (lvl - 1), title, pg))
    else:
        print("[无 PDF 大纲]")
    print("总页数：%d" % len(doc))
    hit = 0
    for i, page in enumerate(doc):
        t = (page.get_text() or "").strip().replace("\n", " ")
        if t:
            hit += 1
            if a.grep and not re.search(a.grep, t):
                continue
            print("p%03d | %s" % (i + 1, t[:80]))
    if hit == 0:
        print("[无文本层：扫描型 PDF。改用 render 渲染前 3-8 页目录页，人工定位章节页码]")


def cmd_md(a):
    """把有文本层的 PDF 转成带页码标记的 md + 每页首行的 index.md，供后续 grep 定位章节、抽图题/原文。
    扫描版（无文本层）直接跳过：OCR 只会引入错误且丢图，原图仍必须 render。"""
    try:
        import fitz
    except ImportError:
        sys.stderr.write("需要 PyMuPDF：python3 -m pip install pymupdf -i https://mirrors.cloud.tencent.com/pypi/simple/\n")
        sys.exit(2)
    rng = None
    if a.pages:
        m = re.match(r"^(\d+)(?:-(\d+))?$", a.pages)
        if not m:
            sys.stderr.write("页码格式：12 或 12-18\n")
            sys.exit(2)
        rng = (int(m.group(1)), int(m.group(2) or m.group(1)))
    doc = fitz.open(a.pdf)
    total = len(doc)
    texts = [(p.get_text("text") or "").strip() for p in doc]
    hit = sum(1 for t in texts if len(t) > 20)
    if hit < max(1, int(total * 0.3)):
        print("[扫描版] 仅 %d/%d 页有文本层，跳过转 md（转出来是空的）。章节定位改用 render 渲染目录页，原图必须 render 裁切。" % (hit, total))
        return
    out_dir = a.out or os.path.dirname(os.path.abspath(a.pdf))
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(a.pdf))[0]
    md_path = os.path.join(out_dir, stem + ".md")
    idx_path = os.path.join(out_dir, stem + ".index.md")
    if os.path.exists(md_path) and not a.force:
        print("已存在，跳过（--force 覆盖）：" + md_path)
        return
    s, e = rng if rng else (1, total)
    body = []
    idx = ["# %s 页码索引（pNNN 为 PDF 物理页码）\n" % stem]
    chars = 0
    for i in range(s - 1, min(e, total)):
        t = texts[i]
        if not t:
            continue
        chars += len(t)
        body.append("<!-- p%03d -->\n%s" % (i + 1, t))
        first = re.sub(r"\s+", " ", t)[:60]
        idx.append("p%03d | %s" % (i + 1, first))
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n\n".join(body))
    with open(idx_path, "w", encoding="utf-8") as f:
        f.write("\n".join(idx) + "\n")
    print("已生成：%s（%d 页有文字，约 %d 字）" % (md_path, hit, chars))
    print("页码索引：%s（%d 行，可直接 grep 章节名定位页码）" % (idx_path, len(idx) - 1))
    print("注意：md 只用于定位与抽文字；教材原图仍需 render + 裁切，不能从 md 还原。")


def main():
    ap = argparse.ArgumentParser(description="教材资源定位/下载/渲染")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("subjects").set_defaults(func=cmd_subjects)

    p = sub.add_parser("library", help="列出本地教材库已下载的 PDF")
    p.add_argument("keyword", nargs="?", default=None)
    p.set_defaults(func=cmd_library)

    p = sub.add_parser("versions")
    p.add_argument("stage")
    p.add_argument("subject")
    p.set_defaults(func=cmd_versions)

    p = sub.add_parser("books")
    p.add_argument("stage")
    p.add_argument("subject")
    p.add_argument("version")
    p.set_defaults(func=cmd_books)

    p = sub.add_parser("download")
    p.add_argument("stage")
    p.add_argument("subject")
    p.add_argument("version")
    p.add_argument("book", nargs="?", default=None)
    p.add_argument("--out", default=None, help="指定下载目录；不传则存入本地教材库（compat.library_root()/textbooks，WorkBuddy 为 ~/WorkBuddy/lesson-kit-library/textbooks）")
    p.set_defaults(func=cmd_download)

    p = sub.add_parser("render")
    p.add_argument("pdf")
    p.add_argument("pages", help="单页 12 或区间 12-18")
    p.add_argument("--out", default="./pages")
    p.add_argument("--dpi", type=int, default=150)
    p.set_defaults(func=cmd_render)

    p = sub.add_parser("outline")
    p.add_argument("pdf")
    p.add_argument("--grep", default=None)
    p.set_defaults(func=cmd_outline)

    p = sub.add_parser("md", help="有文本层的 PDF 转 md（带页码标记）+ 页码索引；扫描版自动跳过")
    p.add_argument("pdf")
    p.add_argument("--out", default=None, help="输出目录，默认 PDF 同目录")
    p.add_argument("--pages", default=None, help="只导部分页，如 42-60；默认整本")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_md)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()

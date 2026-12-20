#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""备课资产（班级 / 课题 / manifest / 修改记录）管理 —— lesson-kit-generator 专用。

本地根目录：由 compat.library_root() 决定（WorkBuddy: ~/WorkBuddy/lesson-kit-library；其它平台: ~/lesson-kit-library；可用环境变量 LESSON_KIT_HOME 覆盖）
  classes.json                          班级注册表（跨会话记忆）
  textbooks/...                         教材 PDF + 同名 .md / .index.md
  备课资产/<班级>/<学科>/<课题>/         一次备课的全部产物（中文目录，按班级管理）
      manifest.json                     配置 + 产物清单 + 修改记录
      教案-<课题>.docx
      课件-<课题>.pptx
      video/*.html
      images/  pages/

用法：
  python3 asset.py class list
  python3 asset.py class add "高一(3)班" --stage 高中 --grade 高一 --subject 英语 --version 人教版 --book "必修 第一册" --size 45
  python3 asset.py path "高一(3)班" 英语 "Unit 3 Sports and Fitness"
  python3 asset.py config <资产目录> --set 课时=45 --set ppt页数=16 --set 教案篇幅=标准 --set 保留模块=课堂小结,作业布置,案例,互动思考
  python3 asset.py show <资产目录>
  python3 asset.py log <资产目录> --target slides --action 修改 --file "课件-xxx.pptx" --detail "第7页标题改为..."
"""
import argparse
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compat import library_root  # noqa: E402

ROOT = library_root()
CLASSES = os.path.join(ROOT, "classes.json")
ASSETS = os.path.join(ROOT, "备课资产")


def _now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def _safe(s):
    """中文保留；只去掉路径非法字符，压缩空白。"""
    s = re.sub(r'[\\/:*?"<>|\n\r\t]+', " ", s).strip()
    s = re.sub(r"\s+", " ", s)
    return s[:60] or "未命名"


def _load_json(p, default):
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:  # noqa
            return default
    return default


def _save_json(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ---------------- 班级注册表 ----------------

def _classes():
    d = _load_json(CLASSES, {"classes": []})
    return d.setdefault("classes", [])


def cmd_class(a):
    if a.action == "list":
        cs = _classes()
        if not cs:
            print("还没有登记过班级。新建：asset.py class add \"高一(3)班\" --stage 高中 --subject 英语 --version 人教版 --book \"必修 第一册\"")
            return
        print("已登记班级（%d 个）：" % len(cs))
        for c in cs:
            print("  - %s | %s %s | %s %s %s | 默认课时 %s 分钟 | 学生特点：%s" % (
                c.get("班级"), c.get("学段", ""), c.get("年级", ""), c.get("学科", ""),
                c.get("版本", ""), c.get("册次", ""), c.get("课时", 45), c.get("学生特点", "未填")))
        return
    if a.action == "add" or a.action == "set":
        name = _safe(a.name)
        cs = _classes()
        cur = next((c for c in cs if c.get("班级") == name), None)
        if cur is None:
            cur = {"班级": name}
            cs.append(cur)
            verb = "已登记"
        else:
            verb = "已更新"
        mapping = {"学段": a.stage, "年级": a.grade, "学科": a.subject, "版本": a.version,
                   "册次": a.book, "课时": a.size, "学生特点": a.trait}
        for k, v in mapping.items():
            if v:
                cur[k] = int(v) if k == "课时" else v
        cur.setdefault("课时", 45)
        _save_json(CLASSES, {"classes": cs})
        print("%s班级：%s" % (verb, name))
        print(json.dumps(cur, ensure_ascii=False, indent=2))
        return
    if a.action == "rm":
        cs = [c for c in _classes() if c.get("班级") != _safe(a.name)]
        _save_json(CLASSES, {"classes": cs})
        print("已移除班级（资产目录不会删）：" + a.name)
        return


# ---------------- 资产目录 / manifest ----------------

def _asset_dir(clazz, subject, topic):
    return os.path.join(ASSETS, _safe(clazz), _safe(subject), _safe(topic))


def _manifest_path(d):
    return os.path.join(d, "manifest.json")


def _load_m(d):
    return _load_json(_manifest_path(d), None)


def cmd_path(a):
    d = _asset_dir(a.clazz, a.subject, a.topic)
    os.makedirs(os.path.join(d, "video"), exist_ok=True)
    os.makedirs(os.path.join(d, "images"), exist_ok=True)
    os.makedirs(os.path.join(d, "pages"), exist_ok=True)
    m = _load_m(d)
    if m is None:
        c = next((x for x in _classes() if x.get("班级") == _safe(a.clazz)), {})
        m = {
            "班级": _safe(a.clazz), "学科": _safe(a.subject), "课题": _safe(a.topic),
            "教材": {"学段": c.get("学段", ""), "版本": c.get("版本", ""), "册次": c.get("册次", ""), "页码": ""},
            "配置": {"课时": c.get("课时", 45), "教案篇幅": "标准", "ppt页数": 16,
                     "保留模块": ["课堂小结", "作业布置", "案例", "互动思考"]},
            "产物": [], "修改记录": [],
            "创建时间": _now(),
        }
        _save_json(_manifest_path(d), m)
        state = "已新建"
    else:
        state = "已存在"
    print(d)
    print("manifest：%s（%s）" % (state, _manifest_path(d)))


def cmd_config(a):
    d = os.path.abspath(a.dir)
    m = _load_m(d)
    if m is None:
        sys.stderr.write("找不到 manifest.json：%s（先用 path 子命令建立资产目录）\n" % d)
        sys.exit(2)
    for kv in a.set or []:
        if "=" not in kv:
            sys.stderr.write("格式应为 key=value：%s\n" % kv)
            sys.exit(2)
        k, v = kv.split("=", 1)
        if k == "保留模块":
            m["配置"][k] = [x.strip() for x in re.split(r"[,，、]", v) if x.strip()]
        elif k in ("课时", "ppt页数", "教案页数"):
            m["配置"][k] = int(v)
        elif v in ("true", "false"):
            m["配置"][k] = (v == "true")
        else:
            m["配置"][k] = v
    for kv in a.textbook or []:
        if "=" in kv:
            k, v = kv.split("=", 1)
            m["教材"][k] = v
    _save_json(_manifest_path(d), m)
    print("已更新配置：")
    print(json.dumps({"教材": m["教材"], "配置": m["配置"]}, ensure_ascii=False, indent=2))


def cmd_log(a):
    d = os.path.abspath(a.dir)
    m = _load_m(d)
    if m is None:
        sys.stderr.write("找不到 manifest.json：%s\n" % d)
        sys.exit(2)
    arts = m.setdefault("产物", [])
    art = next((x for x in arts if x.get("id") == a.target), None)
    type_map = {"plan": "教案", "slides": "课件PPT", "handout": "学案", "video": "动画视频"}
    if art is None:
        art = {"id": a.target, "类型": type_map.get(a.target.split("-")[0], a.type or "产物"),
               "文件": a.file or "", "版本": 1, "更新时间": _now(), "说明": a.detail or ""}
        arts.append(art)
    else:
        art["版本"] = int(art.get("版本", 1)) + (0 if a.no_bump else 1)
        if a.file:
            art["文件"] = a.file
        art["更新时间"] = _now()
        if a.detail:
            art["说明"] = a.detail
    m.setdefault("修改记录", []).append({
        "时间": _now(), "对象": a.target, "动作": a.action or "修改",
        "文件": a.file or art.get("文件", ""), "说明": a.detail or "", "版本": art["版本"]})
    _save_json(_manifest_path(d), m)
    print("已记录：%s v%d %s %s" % (art["类型"], art["版本"], a.action or "修改", a.detail or ""))


def cmd_show(a):
    d = os.path.abspath(a.dir)
    m = _load_m(d)
    if m is None:
        sys.stderr.write("找不到 manifest.json：%s\n" % d)
        sys.exit(2)
    print("班级：%s | 学科：%s | 课题：%s" % (m.get("班级"), m.get("学科"), m.get("课题")))
    tb = m.get("教材", {})
    print("教材：%s %s %s 第 %s 页" % (tb.get("学段", ""), tb.get("版本", ""), tb.get("册次", ""), tb.get("页码", "")))
    print("配置：" + json.dumps(m.get("配置", {}), ensure_ascii=False))
    print("产物：")
    for x in m.get("产物", []):
        print("  [%s] %s  v%s  %s  更新于 %s" % (x.get("id"), x.get("类型"), x.get("版本"), x.get("文件"), x.get("更新时间")))
    hist = m.get("修改记录", [])
    if hist:
        print("修改记录（最近 %d 条）：" % min(len(hist), 8))
        for h in hist[-8:]:
            print("  %s  %s -> %s  %s" % (h.get("时间"), h.get("对象"), h.get("动作"), h.get("说明")))


def main():
    ap = argparse.ArgumentParser(description="备课资产（班级 / 课题 / manifest）管理")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("class", help="班级注册表：list / add / set / rm")
    p.add_argument("action", choices=["list", "add", "set", "rm"])
    p.add_argument("name", nargs="?", default=None)
    p.add_argument("--stage", default=None, help="学段，如 高中")
    p.add_argument("--grade", default=None, help="年级，如 高一")
    p.add_argument("--subject", default=None, help="学科，如 英语")
    p.add_argument("--version", default=None, help="教材版本，如 人教版")
    p.add_argument("--book", default=None, help="册次，如 必修 第一册")
    p.add_argument("--size", default=None, help="默认课时（分钟）")
    p.add_argument("--trait", default=None, help="学生特点 / 教学提示")
    p.set_defaults(func=cmd_class)

    p = sub.add_parser("path", help="创建/查看某班级某课题的资产目录，打印路径")
    p.add_argument("clazz")
    p.add_argument("subject")
    p.add_argument("topic")
    p.set_defaults(func=cmd_path)

    p = sub.add_parser("config", help="写入本次备课配置（课时/页数/篇幅/保留模块/教材页码）")
    p.add_argument("dir")
    p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    p.add_argument("--textbook", action="append", default=[], metavar="KEY=VALUE", help="版本 / 册次 / 页码 / 学段")
    p.set_defaults(func=cmd_config)

    p = sub.add_parser("log", help="登记/更新产物并追加修改记录")
    p.add_argument("dir")
    p.add_argument("--target", required=True, help="plan / slides / handout / video:<slug>")
    p.add_argument("--action", default="修改", help="新建 / 修改 / 重做")
    p.add_argument("--file", default=None, help="相对资产目录的文件路径")
    p.add_argument("--type", default=None)
    p.add_argument("--detail", default=None)
    p.add_argument("--no-bump", action="store_true", help="不升版本号（仅补记录）")
    p.set_defaults(func=cmd_log)

    p = sub.add_parser("show", help="查看资产目录 manifest")
    p.add_argument("dir")
    p.set_defaults(func=cmd_show)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()

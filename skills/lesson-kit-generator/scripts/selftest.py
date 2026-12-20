#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""安装自检：一条命令验证 lesson-kit-generator 装好了、能跑、跨平台路径没写死。

用法：
  python3 scripts/selftest.py            # 全部检查
  python3 scripts/selftest.py -v         # 打印每项细节

退出码 0 = 全部 PASS；非 0 = 有 FAIL。
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import warnings

warnings.filterwarnings("ignore")

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(SKILL_DIR, "scripts")
PY = sys.executable or "python3"
VERBOSE = "-v" in sys.argv

results = []


def check(name, fn):
    try:
        detail = fn() or ""
        results.append((True, name, detail))
        print(f"  PASS  {name}" + (f"  [{detail}]" if VERBOSE and detail else ""))
    except Exception as e:  # noqa
        results.append((False, name, str(e)))
        print(f"  FAIL  {name}\n        {e}")


def run(args, env=None, cwd=None, timeout=60):
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.run([PY] + args, capture_output=True, text=True, env=e, cwd=cwd, timeout=timeout)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


# ---------- 1. 结构 ----------
def t_structure():
    must = [
        "SKILL.md", "README.md",
        "scripts/compat.py", "scripts/textbook.py", "scripts/asset.py",
        "references/textbook-sources.md", "references/lesson-plan-spec.md",
        "references/slides-spec.md", "references/style-presets.md",
        "references/no-ai-flavor.md", "references/question-templates.md",
        "references/asset-management.md", "references/video-link-spec.md",
    ]
    missing = [m for m in must if not os.path.isfile(os.path.join(SKILL_DIR, m))]
    assert not missing, f"缺文件: {missing}"
    return f"{len(must)} 个核心文件齐全"


def t_frontmatter():
    txt = open(os.path.join(SKILL_DIR, "SKILL.md"), encoding="utf-8").read()
    assert txt.startswith("---"), "SKILL.md 缺 frontmatter"
    fm = txt.split("---", 2)[1]
    for k in ("name:", "description:", "version:"):
        assert k in fm, f"frontmatter 缺 {k}"
    assert "name: lesson-kit-generator" in fm
    return "name/description/version 正常"


def t_refs_linked():
    txt = open(os.path.join(SKILL_DIR, "SKILL.md"), encoding="utf-8").read()
    for f in os.listdir(os.path.join(SKILL_DIR, "references")):
        assert f in txt or f.replace(".md", "") in txt, f"references/{f} 没在 SKILL.md 里登记"
    return "全部 references 已被 SKILL.md 引用"


# ---------- 2. 跨平台 ----------
def t_no_hardcode():
    for f in ("asset.py", "textbook.py"):
        s = open(os.path.join(SCRIPTS, f), encoding="utf-8").read()
        assert "from compat import library_root" in s, f"{f} 没接 compat.library_root"
        # 不允许在可执行代码里直接拼 ~/WorkBuddy 路径
        for line in s.splitlines():
            if line.lstrip().startswith("#"):
                continue
            assert not ('"WorkBuddy"' in line and "expanduser" in line), f"{f} 仍写死 ~/WorkBuddy: {line.strip()}"
    return "脚本路径统一由 compat.py 决定"


def t_skill_platform_section():
    txt = open(os.path.join(SKILL_DIR, "SKILL.md"), encoding="utf-8").read()
    assert "平台适配" in txt and "compat.py doctor" in txt, "SKILL.md 缺平台适配章节"
    assert "其它平台" in txt or "其他平台" in txt, "SKILL.md 缺非 WorkBuddy 分支"
    return "SKILL.md 含 WorkBuddy / 其它平台双分支"


def t_compat_doctor():
    rc, out, err = run([os.path.join(SCRIPTS, "compat.py"), "doctor"])
    assert rc == 0, err or out
    d = json.loads(out)
    for k in ("platform", "library_root", "channels", "deps", "tools"):
        assert k in d, f"doctor 缺字段 {k}"
    assert d["platform"] in ("workbuddy", "claude-code", "codex", "cursor", "generic")
    assert set(d["channels"]) == {"doc", "slides", "ask"}
    return f"platform={d['platform']}"


def t_compat_other_agents():
    """模拟没有 WorkBuddy 的干净机器：应识别为通用/其它平台，资产库落 ~/lesson-kit-library。"""
    fake_home = tempfile.mkdtemp(prefix="lk-other-")
    try:
        clean = {k: v for k, v in os.environ.items()
                 if not k.startswith(("WORKBUDDY", "CLAUDE", "CODEX", "CURSOR", "LESSON_KIT"))}
        clean["HOME"] = fake_home
        p = subprocess.run([PY, os.path.join(SCRIPTS, "compat.py"), "doctor"],
                           capture_output=True, text=True, env=clean, timeout=60)
        assert p.returncode == 0, p.stderr
        d = json.loads(p.stdout)
        assert d["platform"] == "generic", f"干净机器识别成了 {d['platform']}"
        expect = os.path.join(os.path.realpath(fake_home), "lesson-kit-library")
        assert os.path.realpath(d["library_root"]) == expect, f"通用资产库位置不对: {d['library_root']}"

        clean["CLAUDECODE"] = "1"
        p = subprocess.run([PY, os.path.join(SCRIPTS, "compat.py"), "platform"],
                           capture_output=True, text=True, env=clean, timeout=60)
        assert p.stdout.strip() == "claude-code", f"Claude Code 识别失败: {p.stdout}"
        return "generic / claude-code 分支正确"
    finally:
        shutil.rmtree(fake_home, ignore_errors=True)


def t_compat_home_override():
    tmp = tempfile.mkdtemp(prefix="lk-home-")
    try:
        rc, out, err = run([os.path.join(SCRIPTS, "compat.py"), "home"], env={"LESSON_KIT_HOME": tmp})
        assert rc == 0 and out == os.path.abspath(tmp), f"LESSON_KIT_HOME 未生效: {out} {err}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return "LESSON_KIT_HOME 可覆盖资产库"


# ---------- 3. 脚本冒烟（全部落临时目录，不碰真实资产库） ----------
def t_asset_cycle():
    tmp = tempfile.mkdtemp(prefix="lk-assets-")
    try:
        env = {"LESSON_KIT_HOME": tmp}
        A = os.path.join(SCRIPTS, "asset.py")

        def ok(args):
            rc, out, err = run([A] + args, env=env)
            assert rc == 0, f"{args[0]} 失败: {err or out}"
            return out

        ok(["class", "list"])
        ok(["class", "add", "自检班", "--stage", "高中", "--grade", "高一", "--subject", "英语",
            "--version", "人教版", "--book", "必修 第一册", "--size", "45"])
        assert "自检班" in ok(["class", "list"]), "class add 后 list 查不到"
        raw = ok(["path", "自检班", "英语", "自检课题"])
        path = next((ln.strip() for ln in raw.splitlines() if ln.strip().startswith("/")), "")
        assert os.path.isdir(path), f"path 输出里没有有效目录: {raw}"
        assert os.path.abspath(path).startswith(os.path.abspath(tmp)), f"资产目录不在库内: {path}"
        ok(["config", path, "--set", "课时=45", "--set", "ppt页数=16", "--set", "教案篇幅=标准"])
        ok(["log", path, "--target", "plan", "--action", "新建", "--file", "教案-自检课题.docx", "--detail", "自检"])
        show = ok(["show", path])
        assert "教案-自检课题.docx" in show, "show 看不到已登记产物"
        m = json.load(open(os.path.join(path, "manifest.json"), encoding="utf-8"))
        assert str(m.get("配置", {}).get("ppt页数")) == "16", "manifest 配置未写入"
        assert m.get("产物") or m.get("artifacts") or m.get("记录"), "manifest 没记产物/记录"
        return "class add → path → config → log → show 全通"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def t_textbook_md_render():
    try:
        import fitz  # noqa
    except Exception:
        raise AssertionError("缺 pymupdf：pip install pymupdf pillow")
    tmp = tempfile.mkdtemp(prefix="lk-tb-")
    try:
        pdf = os.path.join(tmp, "自检教材.pdf")
        doc = fitz.open()
        for i in range(2):
            page = doc.new_page()
            page.insert_text((72, 100), f"Unit {i + 1} Test Page\nline two", fontsize=14)
        doc.save(pdf)
        doc.close()

        T = os.path.join(SCRIPTS, "textbook.py")
        rc, out, err = run([T, "md", pdf])
        assert rc == 0, f"md 失败: {err or out}"
        assert os.path.isfile(os.path.join(tmp, "自检教材.md")), "md 没生成"
        assert os.path.isfile(os.path.join(tmp, "自检教材.index.md")), "index.md 没生成"
        idx = open(os.path.join(tmp, "自检教材.index.md"), encoding="utf-8").read()
        assert "Unit 1" in idx, "index.md 没提取到文字"

        pngdir = os.path.join(tmp, "pages")
        rc, out, err = run([T, "render", pdf, "1-2", "--out", pngdir, "--dpi", "60"])
        assert rc == 0, f"render 失败: {err or out}"
        pngs = [f for f in os.listdir(pngdir) if f.endswith(".png")]
        assert len(pngs) == 2, f"render 输出页数不对: {pngs}"
        return "md 索引 + 页面渲染通过"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def t_textbook_library_cmd():
    tmp = tempfile.mkdtemp(prefix="lk-lib-")
    try:
        T = os.path.join(SCRIPTS, "textbook.py")
        rc, out, err = run([T, "library"], env={"LESSON_KIT_HOME": tmp})
        assert rc == 0, f"library 失败: {err or out}"
        # download 命令的默认落库路径也跟着 LESSON_KIT_HOME 走
        rc, out, err = run(["-c",
                            "import sys;sys.path.insert(0,sys.argv[1]);import textbook;print(textbook.LIB_DIR)",
                            SCRIPTS], env={"LESSON_KIT_HOME": tmp})
        assert rc == 0 and out.startswith(os.path.abspath(tmp)), f"LIB_DIR 未跟随 LESSON_KIT_HOME: {out} {err}"
        return "library / 本地库路径跟随 LESSON_KIT_HOME"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------- 4. 配套技能 ----------
def t_video_skill():
    cands = [
        os.environ.get("HYPERFRAMES_SKILL_DIR") or "",
        os.path.join(os.path.dirname(SKILL_DIR), "hyperframes-motion-video"),
    ]
    d = next((c for c in cands if c and os.path.isfile(os.path.join(c, "assets", "template.html"))), None)
    assert d, "同目录下没找到 hyperframes-motion-video（做动画视频必需）"
    tpl = open(os.path.join(d, "assets", "template.html"), encoding="utf-8").read()
    for kw in ("chapter-bar", "pickVoice", "setStopAt"):
        assert kw in tpl, f"template.html 缺 {kw}"
    assert os.path.isfile(os.path.join(d, "SKILL.md")), "缺 hyperframes-motion-video/SKILL.md"
    return f"位于 {d}"


def t_docs_forbid_ai_flavor():
    txt = open(os.path.join(SKILL_DIR, "references", "no-ai-flavor.md"), encoding="utf-8").read()
    assert len(txt) > 800 and "不是" in txt
    return "去 AI 味规范在位"


def main():
    print(f"\nlesson-kit-generator 自检  ({SKILL_DIR})\n" + "-" * 56)
    check("核心文件结构", t_structure)
    check("SKILL.md frontmatter", t_frontmatter)
    check("references 登记完整", t_refs_linked)
    check("脚本不写死 WorkBuddy 路径", t_no_hardcode)
    check("SKILL.md 平台适配章节", t_skill_platform_section)
    check("compat.py doctor", t_compat_doctor)
    check("其它 Agent 平台识别", t_compat_other_agents)
    check("LESSON_KIT_HOME 覆盖", t_compat_home_override)
    check("asset.py 全流程", t_asset_cycle)
    check("textbook.py md / render", t_textbook_md_render)
    check("textbook.py 本地库路径", t_textbook_library_cmd)
    check("动画视频技能配套", t_video_skill)
    check("去 AI 味规范", t_docs_forbid_ai_flavor)
    failed = [r for r in results if not r[0]]
    print("-" * 56)
    print(f"结果：{len(results) - len(failed)} / {len(results)} 通过" + ("" if not failed else f"，{len(failed)} 项 FAIL"))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())

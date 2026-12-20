#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跨 Agent 工作台适配：探测当前平台、决定资产库根目录与 Office/提问通道。

本技能不写死任何平台：
  - WorkBuddy  -> 资产库 ~/WorkBuddy/lesson-kit-library，文档/PPT/提问走内置技能与工具
  - 其它 Agent -> 资产库 ~/lesson-kit-library，文档/PPT/提问走该平台内置能力，没有就兜底
  - 环境变量 LESSON_KIT_HOME 可强制指定资产库根目录（所有平台通用）

用法：
  python3 compat.py doctor          # 打印平台 / 资产库 / 依赖 / 可用通道（JSON）
  python3 compat.py home            # 只打印资产库根目录
  python3 compat.py platform        # 只打印平台标识
"""
import importlib.util
import json
import os
import shutil
import sys

# 平台标识 -> (文档通道, 课件通道, 提问通道) 说明；仅用于 doctor 输出与文档对齐
CHANNELS = {
    "workbuddy": {
        "doc": "workbuddy-docx（WorkBuddy 内置技能）",
        "slides": "workbuddy-pptx（WorkBuddy 内置技能）+ slidep",
        "ask": "AskUserQuestion",
    },
    "claude-code": {
        "doc": "本平台内置文档生成能力；没有则 python-docx 兜底",
        "slides": "本平台内置演示文稿生成能力；没有则 python-pptx 兜底",
        "ask": "本平台提问/选项卡工具；没有则正文编号列选项",
    },
    "codex": {
        "doc": "本平台内置文档生成能力；没有则 python-docx 兜底",
        "slides": "本平台内置演示文稿生成能力；没有则 python-pptx 兜底",
        "ask": "正文编号列选项，等用户回数字",
    },
    "cursor": {
        "doc": "本平台内置文档生成能力；没有则 python-docx 兜底",
        "slides": "本平台内置演示文稿生成能力；没有则 python-pptx 兜底",
        "ask": "正文编号列选项，等用户回数字",
    },
    "generic": {
        "doc": "本平台内置文档生成能力；没有则 python-docx 兜底",
        "slides": "本平台内置演示文稿生成能力；没有则 python-pptx 兜底",
        "ask": "平台自带提问工具；没有则正文编号列选项",
    },
}


def _home():
    return os.path.expanduser("~")


def detect_platform():
    """按环境标记粗判平台，不依赖网络、不依赖平台私有 API。"""
    env = os.environ
    home = _home()
    if env.get("WORKBUDDY_SESSION") or env.get("WORKBUDDY_HOME") or os.path.isdir(os.path.join(home, ".workbuddy")):
        # 注意：装了 WorkBuddy 的机器上也可能跑别的 CLI，有显式标记优先
        if env.get("CLAUDECODE") or env.get("CLAUDE_CODE_ENTRYPOINT"):
            return "claude-code"
        if env.get("CODEX_SANDBOX") or env.get("CODEX_HOME"):
            return "codex"
        return "workbuddy"
    if env.get("CLAUDECODE") or env.get("CLAUDE_CODE_ENTRYPOINT") or os.path.isdir(os.path.join(home, ".claude")):
        return "claude-code"
    if env.get("CODEX_SANDBOX") or env.get("CODEX_HOME") or os.path.isdir(os.path.join(home, ".codex")):
        return "codex"
    if env.get("CURSOR_TRACE_ID") or os.path.isdir(os.path.join(home, ".cursor")):
        return "cursor"
    return "generic"


def library_root():
    """资产库根目录：环境变量 > WorkBuddy 约定 > 通用位置。"""
    forced = os.environ.get("LESSON_KIT_HOME")
    if forced:
        return os.path.abspath(os.path.expanduser(forced))
    home = _home()
    wb = os.path.join(home, "WorkBuddy", "lesson-kit-library")
    # 已存在（老用户）/ 当前是 WorkBuddy -> 沿用旧位置，数据不搬家
    if os.path.isdir(wb) or detect_platform() == "workbuddy":
        return wb
    return os.path.join(home, "lesson-kit-library")


def channels(plat=None):
    plat = plat or detect_platform()
    return CHANNELS.get(plat, CHANNELS["generic"])


def _has(mod):
    try:
        return importlib.util.find_spec(mod) is not None
    except Exception:  # noqa
        return False


def doctor():
    plat = detect_platform()
    ch = channels(plat)
    return {
        "platform": plat,
        "library_root": library_root(),
        "env_override": bool(os.environ.get("LESSON_KIT_HOME")),
        "channels": ch,
        "python": sys.version.split()[0],
        "deps": {
            "fitz(pymupdf)": _has("fitz"),
            "PIL(pillow)": _has("PIL"),
            "python-docx": _has("docx"),
            "python-pptx": _has("pptx"),
        },
        "tools": {
            "gh": bool(shutil.which("gh")),
            "slidep": bool(shutil.which("slidep")),
        },
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else "doctor"
    if cmd == "doctor":
        print(json.dumps(doctor(), ensure_ascii=False, indent=2))
    elif cmd == "home":
        print(library_root())
    elif cmd == "platform":
        print(detect_platform())
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

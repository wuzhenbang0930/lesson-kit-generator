# 教材原图级备课助手（lesson-kit）

WorkBuddy 插件，内含两个技能：

- `lesson-kit-generator`：按班级管理备课资产，先由用户选学科与教材版本，再从教材 PDF 还原原图，生成标准课时教案（.docx）、逐页可视化课件（.pptx）与可选的课堂动画视频。
- `hyperframes-motion-video`：单文件 HTML 教学动画（16:9 影院舞台、章节播放、同步字幕、女声朗读），被上一技能调用，也可单独使用。

## 依赖

- Python 3 + `pymupdf`、`pillow`（渲染教材页、裁图）
- WorkBuddy 内置 `workbuddy-pptx`、`workbuddy-docx` 技能与 `slidep` 命令行（技能本身也兼容其它 Agent 工作台，见 SKILL.md「平台适配」）
- 联网取教材（TapXWorld/ChinaTextbook）仅本地教材库没有时用到；首次会问用户是否下载存本地

## 数据位置

`~/WorkBuddy/lesson-kit-library/`（非 WorkBuddy 平台为 `~/lesson-kit-library/`）（班级档案、教材 PDF 与 md 索引、按班级/学科/课题归档的备课资产）。

## 自检

`python3 skills/lesson-kit-generator/scripts/selftest.py`（13 项，全 PASS 即装好）

## 版权

教材 PDF 来自公开电子课本仓库，仅限课堂教学使用，不二次分发。

# 教材原图级・教案 + 可视化 PPT 生成助手

给老师用的 AI Agent 备课技能：定好班级、学科与教材版本，从**教材原文与教材原图**出发，一次产出

1. **标准课时教案**（`.docx`，教学规范 9 模块：基本信息 / 三维目标 / 重难点 / 教学方法 / 内容大纲 / 教学过程分分钟 / 板书 / 作业 / 反思栏）
2. **逐页可视化课件**（`.pptx`，教材原图还原、每页 5 要素、4 套画风可选、答案点击才出、可点翻页与视频按钮）
3. **课堂动画视频**（可选，单文件 `.html`，PPT 里点按钮在浏览器播放；**内容大纲由用户提出**，AI 只整理分幕表等确认）

核心原则：**少文字、多图示、教材原图 100% 还原、不编造教材以外的内容、文案去 AI 味**。

> 内含两个技能：
> - [`skills/lesson-kit-generator/`](skills/lesson-kit-generator/SKILL.md) — 备课主技能
> - [`skills/hyperframes-motion-video/`](skills/hyperframes-motion-video/SKILL.md) — 单文件 HTML 教学动画技能（被主技能调用，也可单独用）

## 安装（WorkBuddy）

```bash
git clone https://github.com/wuzhenbang0930/lesson-kit-generator.git /tmp/lesson-kit
cp -R /tmp/lesson-kit/skills/lesson-kit-generator   ~/.workbuddy/skills/
cp -R /tmp/lesson-kit/skills/hyperframes-motion-video ~/.workbuddy/skills/
pip install pymupdf pillow
```

新开会话说「备高一英语人教版必修一 Unit 3 第一节」即可触发。它会先问你：**哪个班 → 学科 → 教材版本 → 哪一册 → 哪一章**（必须你选，不替你定），再问 PPT 页数、教案篇幅、保留板块、画风、要不要动画视频。

### 让任意 Agent 帮你装（一条提示词）

```text
请读取 https://github.com/wuzhenbang0930/lesson-kit-generator 的 README.md 和 skills/lesson-kit-generator/SKILL.md，帮我把这个技能装到本地：
1. git clone --depth 1 https://github.com/wuzhenbang0930/lesson-kit-generator.git 到临时目录；
2. 把 skills/lesson-kit-generator 和 skills/hyperframes-motion-video 两个文件夹放到技能目录——WorkBuddy 放 ~/.workbuddy/skills/（或当前项目 .workbuddy/skills/），Claude Code 放 ~/.claude/skills/，其他平台放进工作区；
3. 检查 python3 -c "import fitz, PIL"，失败就 pip install pymupdf pillow -i https://mirrors.aliyun.com/pypi/simple/；
4. 装好后读一遍 SKILL.md，告诉我第一步要问我什么，然后开始备课。
```

不能联网的 Agent：下载 [最新 Release](https://github.com/wuzhenbang0930/lesson-kit-generator/releases) 里的 `lesson-kit-bundle-v1.0.0.zip` 上传，再贴 [安装说明.md](安装说明.md) 里的提示词。

## 使用流程

| 步骤 | 做什么 |
|---|---|
| Step 0 | 班级 → 学科 → 教材版本 → 册次 → 章节（硬门槛，必须用户选）；本地教材库有就直接用，没有才问要不要下载 |
| Step 1 | 问 PPT 页数（16/12/20/自定）、教案篇幅（标准/精简/详尽）、保留板块（小结·作业·案例·互动）、PPT 画风（活力运动风/手账便签风/深色舞台风/黑板粉笔风） |
| Step 2 | 渲染教材页、裁切本章全部教材原图 |
| Step 3 | 给大纲 + 逐页清单 |
| Step 4 | 动画视频（可选）：问要不要 → 用户填内容大纲 → 分幕表确认 → 才生成，挂在对应页右上角按钮 |
| Step 5–6 | 生成教案与课件并自检（页数、字数、分钟合计、原图数、一致性） |
| Step 7–8 | 交付后问「改教案 / 改课件 / 改视频 / 没问题」；修改只改点名那一处并记账 |

## 目录

```text
skills/lesson-kit-generator/
├── SKILL.md                  # 主流程
├── README.md
├── scripts/
│   ├── textbook.py           # 教材检索/下载/转 md/大纲/渲染
│   └── asset.py              # 班级档案 + 按班级归档的备课资产 + 修改记录
└── references/
    ├── textbook-sources.md   # 教材源与本地库规则
    ├── lesson-plan-spec.md   # 教案规范
    ├── slides-spec.md        # PPT 规范与自检清单
    ├── style-presets.md      # 4 套画风色板
    ├── no-ai-flavor.md       # 去 AI 味写作规范
    ├── question-templates.md # 提问话术（大白话）
    ├── video-link-spec.md    # 动画视频规则
    └── asset-management.md   # 资产与修改追溯

skills/hyperframes-motion-video/
├── SKILL.md                  # 视频规范（章节播放、选声朗读、用户出大纲）
└── assets/template.html      # 零依赖模板

plugin/lesson-kit/            # WorkBuddy 插件包（plugin.json + 图标 + 两个技能）
安装说明.md                   # 安装方式与各平台提示词
```

## 依赖

- Python 3 + `pymupdf`（渲染教材 PDF 页面）、`pillow`（裁图）
- WorkBuddy 内置 `workbuddy-pptx`、`workbuddy-docx` 技能与 `slidep` 命令行；其它平台用该平台可用的 Office 生成工具替代
- 联网取教材：GitHub `TapXWorld/ChinaTextbook`（公开电子课本），匿名 API 限流时可 `gh auth login`

数据落盘在 `~/WorkBuddy/lesson-kit-library/`（班级档案、教材 PDF 与 md 索引、`备课资产/<班级>/<学科>/<课题>/`）。

## 版权与免责

教材 PDF 来自公开仓库，版权归原出版社，仓库无 LICENSE 声明：**仅限课堂教学使用，不二次分发**。
本仓库是给教师备课提效的工具，生成的教案与课件请由授课教师自行复核后使用。

# 教材原图级・教案 + 可视化 PPT 生成助手（lesson-kit-generator）

给老师用的备课技能：**先定班级、学科与教材版本，再按教材原文与教材原图**，一次产出
1. 标准课时教案（`.docx`，学校教学规范 9 模块）；
2. 逐页可视化课件（`.pptx`，教材原图还原 + 4 套配色画风 + 点击式动画互动）；
3. 可选的课堂动画视频（单文件 `.html`，PPT 里点按钮在浏览器播放，**内容大纲由用户提出**）。

核心原则：少文字、多图示、教材原图 100% 还原、不编造教材以外的内容、不许 AI 味。

## 目录结构

```text
lesson-kit-generator/
├── SKILL.md                    # 主流程：Step 0 定教材 → 收配置 → 教材图清单 → 视频（可选）→ 教案+PPT → 自检 → 交付 / 修改
├── README.md
├── scripts/
│   ├── compat.py               # 跨平台适配：探测当前 Agent 平台 / 资产库根目录 / 文档·课件·提问通道（doctor · home · platform）
│   ├── selftest.py             # 安装自检：结构、依赖、跨平台路径、脚本冒烟、视频模板（13 项，全 PASS 即装好）
│   ├── textbook.py             # 教材检索/下载/转 md/大纲/渲染：library · versions · books · download · md · outline · render · subjects
│   └── asset.py                # 班级档案 + 备课资产目录 + manifest 修改记录：class list/add · path · config · log · show
└── references/
    ├── textbook-sources.md     # 教材源仓库（TapXWorld/ChinaTextbook 等）、目录规则、本地库规则、版权口径
    ├── lesson-plan-spec.md     # 教案 9 模块规范、篇幅档位
    ├── slides-spec.md          # PPT 页数/模块开关、内容页 5 要素、画风、动画互动、自检清单
    ├── style-presets.md        # 4 套画风色板：活力运动风 / 手账便签风 / 深色舞台风 / 黑板粉笔风
    ├── no-ai-flavor.md         # 去 AI 味写作规范（禁用句式、正确写法、自查）
    ├── question-templates.md   # 全部向用户提问的大白话话术（含教材实例）
    ├── video-link-spec.md      # 动画视频规则：用户出大纲 → 分幕表确认 → 生成 → PPT 内链
    └── asset-management.md     # 按班级管理资产：目录规则、manifest 字段、修改追溯
```

## 前置依赖

| 依赖 | 用途 | 必需性 |
|---|---|---|
| Python 3（`pymupdf`、`pillow`） | 渲染教材 PDF 页面、裁切教材原图；`pip install pymupdf pillow` | PDF 输入时必需 |
| `hyperframes-motion-video` 技能（本仓另一个目录） | 生成动画视频 | 只要视频时必需 |
| Office 生成能力（平台适配，见下表） | 生成 PPT / Word | WorkBuddy：内置 `workbuddy-pptx` / `workbuddy-docx`（含 `slidep`）；其它平台：平台内置文档/演示能力，没有则 `python-docx` / `python-pptx` 兜底 |
| 网络（GitHub 匿名 API 或 `gh` 已登录） | 联网取教材 PDF | 仅本地教材库没有该册时需要 |
| 可选：`GITHUB_TOKEN` 或 `gh auth token` | 提高 GitHub API 限流额度 | 可选 |

## 跨 Agent 工作台（不写死 WorkBuddy）

开工前跑 `python3 scripts/compat.py doctor`，输出 `platform` / `library_root` / `channels` / `deps` / `tools`，按它走：

| 能力 | WorkBuddy | 其它 Agent 工作台（豆包工作版 / 扣子 / 元宝 / Claude Code / Codex / Cursor 等） |
|---|---|---|
| 教案 `.docx` | `workbuddy-docx` 技能 | 平台内置文档生成能力；没有则 `python-docx` |
| 课件 `.pptx` | `workbuddy-pptx` + `slidep` | 平台内置演示文稿能力；没有则 `python-pptx`（平台做不出放映动画就明说） |
| 问用户选项 | `AskUserQuestion` | 平台自带提问工具；没有就正文编号列选项等用户回数字 |
| 资产库根目录 | `~/WorkBuddy/lesson-kit-library/` | `~/lesson-kit-library/`（`LESSON_KIT_HOME` 可覆盖，全平台通用） |

## 安装自检

```bash
python3 scripts/selftest.py        # 13 项检查，输出「结果：13 / 13 通过」且退出码 0 即装好
python3 scripts/selftest.py -v     # 带明细
```

自检覆盖：核心文件与 frontmatter、references 登记、脚本不写死 WorkBuddy、平台识别（workbuddy / generic / claude-code）、`LESSON_KIT_HOME` 覆盖、`asset.py` 全流程（临时目录，不碰真实资产库）、`textbook.py` md 索引 + 页面渲染、配套动画视频技能与模板特性。

## 数据落盘位置（跨会话保留）

```text
<资产库根目录>/                        # WorkBuddy: ~/WorkBuddy/lesson-kit-library；其它平台: ~/lesson-kit-library
├── classes.json                      # 已登记班级（学段/年级/学科/版本/册次/默认课时）
├── textbooks/<学段>/<学科>/<版本-出版社>/*.pdf   # 教材库；同名 .md / .index.md 为检索索引
└── 备课资产/<班级>/<学科>/<课题>/
    ├── manifest.json                 # 配置、产物版本号、修改记录
    ├── 教案-<课题>.docx
    ├── 课件-<课题>.pptx
    ├── video/*.html                  # 可选
    ├── images/                       # 教材原图裁切
    └── pages/                        # 教材页渲染图
```

## 怎么用（一次备课的完整流程）

用户只需说：**「备高一英语人教版必修一 Unit 3 第一节」**，技能会按顺序问：

1. 哪个班（首次会问班级名 + 学段/年级/学科/版本）→ 学科 → 教材版本 → 册次 → 章节（全部由用户选，AI 不替用户定）；
2. 本地教材库有没有 → 有就直接用，没有再问要不要下载存本地；
3. PPT 页数 / 教案篇幅 / 保留板块（小结·作业·案例·互动）/ PPT 画风；
4. 要不要动画视频 → 要则用户填内容大纲 → 回分幕表确认 → 才生成；
5. 生成教案 `.docx` + 课件 `.pptx`（+ 视频）→ 自检报告 → 交付；
6. 交付后问「改教案 / 改课件 / 改视频 / 没问题」，修改只改点名那一处，并记账 + 版本号 +1。

## 已知限制

- 教材 PDF 多为扫描件，无文本层时 `md` 会自动跳过，靠 `render` 渲染目录页与正文页定位（靠模型读图）。
- 教材源仓库 `TapXWorld/ChinaTextbook` 为电子课本，无 LICENSE 声明：**仅限课堂教学使用，不二次分发**。
- 「原图还原」指从教材 PDF 按页渲染后裁切成 `images/*.png` 并排进 PPT；纯文本输入只能出原图槽位卡。

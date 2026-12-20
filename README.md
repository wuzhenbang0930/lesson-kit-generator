# 教材原图级・教案 + 可视化 PPT 生成助手

给老师用的 AI Agent 备课技能：定好班级、学科与教材版本，从**教材原文与教材原图**出发，一次产出

1. **标准课时教案**（`.docx`，教学规范 9 模块：基本信息 / 三维目标 / 重难点 / 教学方法 / 内容大纲 / 教学过程分分钟 / 板书 / 作业 / 反思栏）
2. **逐页可视化课件**（`.pptx`，教材原图还原、每页 5 要素、4 套画风可选、答案点击才出、可点翻页与视频按钮）
3. **课堂动画视频**（可选，单文件 `.html`，PPT 里点按钮在浏览器播放；**内容大纲由用户提出**，AI 只整理分幕表等确认）

核心原则：**少文字、多图示、教材原图 100% 还原、不编造教材以外的内容、文案去 AI 味**。

> 内含两个技能：
> - [`skills/lesson-kit-generator/`](skills/lesson-kit-generator/SKILL.md) — 备课主技能
> - [`skills/hyperframes-motion-video/`](skills/hyperframes-motion-video/SKILL.md) — 单文件 HTML 教学动画技能（被主技能调用，也可单独用）

## 跨 Agent 工作台（不写死 WorkBuddy）

| 能力 | WorkBuddy | 其它 Agent 工作台（豆包工作版 / 扣子 / 元宝 / Claude Code / Codex / Cursor 等） |
|---|---|---|
| 教案 `.docx` | 内置 `workbuddy-docx` 技能 | 平台内置文档生成能力；没有则 `python-docx` 兜底 |
| 课件 `.pptx` | 内置 `workbuddy-pptx` + `slidep` | 平台内置演示文稿生成能力；没有则 `python-pptx` 兜底 |
| 问用户选项 | `AskUserQuestion` | 平台自带提问工具；没有则正文编号列选项等用户回数字 |
| 资产库根目录 | `~/WorkBuddy/lesson-kit-library/` | `~/lesson-kit-library/`（`LESSON_KIT_HOME` 可覆盖，全平台通用） |

机制：开工前跑 `python3 skills/lesson-kit-generator/scripts/compat.py doctor`，它按环境自动识别平台，输出 `platform` / `library_root` / `channels`，SKILL.md 按输出走对应通道。脚本没有硬编码任何平台路径，Skill 文档只把 WorkBuddy 当其中一个分支。

## 安装

### WorkBuddy

```bash
git clone --depth 1 https://github.com/wuzhenbang0930/lesson-kit-generator.git /tmp/lesson-kit
cp -R /tmp/lesson-kit/skills/lesson-kit-generator   ~/.workbuddy/skills/
cp -R /tmp/lesson-kit/skills/hyperframes-motion-video ~/.workbuddy/skills/
pip install pymupdf pillow
```

### 任意 Agent 工作台（一条提示词，整段复制）

```text
请帮我把「教材原图级・教案 + 可视化 PPT 生成助手」这套技能装到本地并跑通自检。不要问我用哪个平台，你自己判断，按下面做：

【一、装文件】
1. 技能目录按你的平台放：
   - WorkBuddy → ~/.workbuddy/skills/（或当前项目 .workbuddy/skills/）
   - Claude Code → ~/.claude/skills/
   - Codex / Cursor / 其它 Agent → 放你自己的技能或插件目录；没有这个目录就在工作区建 skills/ 放进去，并在每次会话开始时自动读这两个 SKILL.md
2. 拿到文件（二选一）：
   A 能联网：git clone --depth 1 https://github.com/wuzhenbang0930/lesson-kit-generator.git /tmp/lesson-kit
   B 不能联网：跟我说一声，我把 lesson-kit-bundle.zip 传给你解压
   把 skills/lesson-kit-generator 和 skills/hyperframes-motion-video 两个文件夹整体放进技能目录。
3. 装依赖：执行 python3 -c "import fitz, PIL"，报错就执行
   pip install pymupdf pillow -i https://mirrors.aliyun.com/pypi/simple/
   （没有 pip 就 pip3，还不行就告诉我缺什么）

【二、自检，必须过】
4. 跑：python3 <技能目录>/lesson-kit-generator/scripts/selftest.py
   看到「结果：13 / 13 通过」才算装好。有 FAIL 就把完整报错发我，别跳过、别自己改测试。
5. 跑：python3 <技能目录>/lesson-kit-generator/scripts/compat.py doctor
   把输出里的 platform、library_root、channels 三项原样告诉我。

【三、平台规则，别搞混】
6. 这个技能不绑死 WorkBuddy：
   - 在 WorkBuddy 上：教案用内置 workbuddy-docx，课件用内置 workbuddy-pptx（+ slidep），提问用 AskUserQuestion，资产库 ~/WorkBuddy/lesson-kit-library/。
   - 在别的 Agent 上：用你自己的内置文档 / 演示文稿 / 提问能力；你内置的做不到，再用 python-docx / python-pptx 兜底，并在交付时说明。资产库 ~/lesson-kit-library/。
   - 不管哪个平台，都先读 skills/lesson-kit-generator/SKILL.md，按里面的「平台适配」和流程执行，不要照搬 WorkBuddy 的工具名。

【四、装完回复】
只回我三件事：1) 自检结果；2) doctor 的 platform / library_root / channels；3) SKILL.md 里 Step 0 要求我第一步必须先定什么。先别开始备课。
```

离线包（不能联网的 Agent）：下载 [最新 Release](https://github.com/wuzhenbang0930/lesson-kit-generator/releases) 里的 `lesson-kit-bundle-v1.1.0.zip` 上传，贴上面的提示词，第 2 步换成「解压我上传的压缩包，把里面两个文件夹放进技能目录」。完整版提示词见 [安装提示词.md](安装提示词.md)。

## 安装自检

```bash
python3 skills/lesson-kit-generator/scripts/selftest.py       # 13 项，全 PASS 且退出码 0 即装好
python3 skills/lesson-kit-generator/scripts/selftest.py -v    # 带明细
```

覆盖：核心文件与 frontmatter、references 登记、脚本不写死 WorkBuddy、平台识别（workbuddy / generic / claude-code）、`LESSON_KIT_HOME` 覆盖、`asset.py` 全流程（临时目录，不碰真实资产库）、`textbook.py` md 索引 + 页面渲染、配套动画视频技能与模板特性。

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
├── SKILL.md                  # 主流程（含「平台适配」）
├── README.md
├── scripts/
│   ├── compat.py             # 平台探测 + 资产库根目录 + 文档/课件/提问通道
│   ├── selftest.py           # 安装自检（13 项）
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
安装提示词.md                  # 给任意 Agent 的安装/自检提示词（整段复制）
安装说明.md                   # 各平台安装方式与依赖
```

## 依赖

- Python 3 + `pymupdf`（渲染教材 PDF 页面）、`pillow`（裁图）
- WorkBuddy：内置 `workbuddy-pptx`、`workbuddy-docx` 技能与 `slidep` 命令行
- 其它平台：平台内置的文档 / 演示文稿生成能力；没有则 `python-docx` / `python-pptx` 兜底

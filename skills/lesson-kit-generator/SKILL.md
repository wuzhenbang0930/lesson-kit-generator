---
name: lesson-kit-generator
description: 教材原图级・教案 + 可视化 PPT 生成助手。用于教师备课、写教案、做课件/PPT 场景：按班级管理备课资产，输入教材章节（或教材 PDF）、课程名称、授课对象与课时，输出标准课时教案（.docx）与逐页可视化 PPT（.pptx），可选生成动画视频（单文件 HTML，内容大纲必须由用户提出并确认分幕表，时长由内容定，PPT 内点按钮播放）。触发词：备课、写教案、做教案、做课件、做一份课的 PPT、按教材出教案、lesson plan、教材同步课件、改教案、改课件。第一步必须先让用户定学科与教材版本（学段/学科/版本/册次），再问班级、页数、保留板块。
version: 1.1.0
agent_created: true
---

# 教材原图级・教案 + 可视化 PPT 生成助手

核心原则：**少文字、多图示、教材图全还原**。只依据用户选定的教材 PDF 与原文产出成果，不编造教材里没有的图题、数据、结论。

资产落盘位置由 `scripts/compat.py` 决定（班级 → 学科 → 课题）：WorkBuddy 为 `~/WorkBuddy/lesson-kit-library/`，其它平台为 `~/lesson-kit-library/`，设环境变量 `LESSON_KIT_HOME` 可覆盖。跨会话保留，详见 `references/asset-management.md`。

## 平台适配（开工前先跑一次，不写死 WorkBuddy）

```bash
python3 <SKILL_DIR>/scripts/compat.py doctor   # 输出 platform / library_root / channels / deps / tools
```

按输出里的 `platform` 走对应通道；下文说的「文档通道」「课件通道」「提问工具」都指这张表：

| 能力 | WorkBuddy（用现在的内置） | 其它 Agent 工作台（豆包工作版 / 扣子 / 元宝 / Claude Code / Codex / Cursor 等，用平台内置） |
|---|---|---|
| 教案 `.docx` | `workbuddy-docx` 技能 | 平台内置的 Word/文档生成能力；都没有就 `pip install python-docx` 按 `lesson-plan-spec.md` 兜底 |
| 课件 `.pptx` | `workbuddy-pptx` 技能 + `slidep` | 平台内置的 PPT/演示文稿生成能力；都没有就 `pip install python-pptx` 按 `slides-spec.md` + `style-presets.md` 兜底（色块/版式/页码/备注必须落；平台做不出点击动画就照做并在交付时说明「此平台不支持放映动画」） |
| 问用户选项 | `AskUserQuestion` | 平台自带的提问/选项卡工具；没有就在正文里编号列选项（≤4 个），等用户回数字 |
| 技能目录 | `~/.workbuddy/skills/` 或项目 `.workbuddy/skills/` | 平台技能目录（如 `~/.claude/skills/`、`~/.codex/skills/`）；没有就放工作区 `skills/` |
| 资产库 | `~/WorkBuddy/lesson-kit-library/` | `~/lesson-kit-library/` |

- WorkBuddy 上禁止绕过内置技能自拼 python-docx / python-pptx；其它平台优先用内置能力，内置没有再兜底。
- 不假设平台有 `slidep` 或某个技能名：以 `doctor` 的 `channels` 与 `tools` 为准。

## 工作流

### Step 0 定班级、学科与教材版本（硬门槛，没确认不准往下）

**学科 + 教材版本是主锚点，必须用户选，不许自己替用户定。** 先看本地、再看班级档案，都没有才联网问。

0.1 **班级**：`python3 scripts/asset.py class list`
   - 有档案 → 问用户「这节课给哪个班上？」选项列已登记班级（带出默认学科/版本/课时），最多 3 个 + 「新建一个班」。
   - 没有档案或选了新建 → 问班级名（如「高一(3)班」），并问学段/年级/学科/教材版本，然后 `class add` 登记。
   - 班级带出学科+版本后，仍要用户**点头确认**（"这个班用的人教版必修一，对吧？"），因为课可能换教材版本。
0.2 **学科**：没确定就问（`references/question-templates.md` 第 1 条）。
0.3 **教材版本**：`python3 scripts/textbook.py versions <学段> <学科>` → 列全部版本，用提问工具让用户选（全部列正文，选项 4 个）。
0.4 **册次**：`python3 scripts/textbook.py books <学段> <学科> <版本>` → 列册次（大小/分片/坏文件），用户选。
   同时**问章节**：`md` / `outline` 能拿到章节目录就列给用户选（如 Unit 3 第 1/2/3/4 节，带教材页码）；拿不到就让用户说「第几章第几节」。
0.5 **查本地教材库**：`python3 scripts/textbook.py library`（带关键词）。命中 → 直接用，不联网；没命中 → 问「要不要下载存本地」（选项：存到本地（推荐）/ 这次临时用 / 不下载只按原文），确认后
   `python3 scripts/textbook.py download <学段> <学科> <版本> <册次>`（默认落本地库；临时用加 `--out <目录>`）。
0.6 **文本层与 md**：`python3 scripts/textbook.py md <pdf>` → 有文本层就生成 `<书名>.md` + `<书名>.index.md`（之后用 grep/sed 取章节原文与图题，别整本读）；扫描版会自动提示跳过，改用 render 目录页定位。
0.7 **定位章节**：在 `.index.md` / `outline` 里 grep 章节名得起止页；扫描版则 `render <pdf> 1-8 --out <资产目录>/pages` 看目录页。再把正文页 `render <pdf> <起-止> --dpi 200` 渲进资产目录 `pages/`。
0.8 记录：**班级 / 学段 / 学科 / 版本全名 / 册次 / 章节 / 教材页码 / PDF 路径 / md 路径**。

例外：
- 用户直接上传 PDF / 截图 / 贴原文 → 跳过下载，直接用；仍要确认学科 + 版本 + 册次写进基本信息。
- 仓库没有该版本 → 说明缺什么，给替代建议或请用户上传，**不得拿别的版本顶替**。
- 本地库 PDF <100KB → 视为损坏，重新下载覆盖。
- 备源与目录命名见 `references/textbook-sources.md`。

### Step 1 确认本次备课配置（通俗提问，见 `question-templates.md`）

用 1 次提问工具问清（可分批，最多 4 题/批）：
1. **PPT 页数**：16 页（推荐）/ 12 页 / 20 页 / 自定
2. **教案篇幅**：标准（约 5 页，推荐）/ 精简（约 3 页）/ 详尽（8 页以上）
3. **保留板块**：全部保留（推荐：案例+互动+小结+作业）/ 只留小结和作业 / 只留小结 / 都不留
4. **PPT 画风**：活力运动风（推荐）/ 手账便签风 / 深色舞台风 / 黑板粉笔风（`question-templates.md` 第 12 条，色板见 `style-presets.md`）
5. **课时**：默认 45 分钟（来自班级档案），用户没提就按 45，别专门问。

问完后建资产目录并写配置（一次搞定）：
```bash
# 下面的 <SKILL_DIR> 指本技能所在目录（WorkBuddy 为 ~/.workbuddy/skills/lesson-kit-generator）
A=<SKILL_DIR>/scripts/asset.py
python3 $A path "<班级>" "<学科>" "<课题>"
python3 $A config "<资产目录>" --set 课时=45 --set ppt页数=16 --set 教案篇幅=标准 --set 画风=活力运动风 --set "保留模块=课堂小结,作业布置,案例,互动思考" --textbook 学段=高中 --textbook 版本=人教版-人民教育出版社 --textbook 册次="必修 第一册" --textbook 页码=35-37
```
之后**所有产物都写进这个资产目录**（教案/课件在根、动画在 `video/`、教材图在 `images/`、页面原图在 `pages/`），不再往工作区根目录乱放。

### Step 2 教材图清单

从渲染页 / md 里抽出本章所有图：教材页码 → 图号 → 图题 → 核心标注 → 要点；确定要裁切的图（存 `images/`）。这是「原图还原」的唯一依据，裁完对照原页检查边缘没切字。

### Step 3 大纲 + 逐页清单

先在对话里给一份精简「大纲 + 逐页清单」（页码、标题、用哪张教材图），作为后续教案与 PPT 的共同底稿。除非用户说等确认，直接往下走。

### Step 4 可选：动画视频（内容大纲必须由用户提出，AI 不替用户定内容）

在生成 PPT 前处理（问法见 `question-templates.md` 第 9 条，落地规范见 `references/video-link-spec.md`）：

1. **先问要不要做**：「要不要给这节课做个小动画？（单文件网页，PPT 里点按钮就能在浏览器里播，不用联网）」选项：要做 / 不做。**选项里不许带「讲难点/讲亮点」这类内容引导**——内容归用户定。
2. **要 → 只给「填写格式」，不给候选内容**。把下面这份大纲空表发给用户，让用户自己填（可多轮补，用户给自然语言也行）：
   ```text
   这条视频讲什么（你来写，我负责做成动画）：
   ① 标题（一句话）：
   ② 要讲清的一件事：
   ③ 分几步（一步一行，按你想要的顺序）：
   ④ 每步出现的关键词/句子/公式/数字（照教材填）：
   ⑤ 最后落在哪句话上：
   ⑥ 大概多长 / 要分几章（可不填，我按步数估）：
   ```
3. **严禁 AI 先写内容大纲或给「讲哪个点」的候选**。用户没说清就问，不要拿逐页清单里的标题当选项让用户挑——那就是 AI 在定内容。
   - 用户明确说「你帮我拟」→ 只能出一份标了「草案（我拟的，你改定才算数）」的 3-5 行大纲，逐条问「这步留吗 / 改哪句」，**用户改定或明确点头后才能开工**，不得直接拿草案生成。
   - 用户写的大纲超出教材范围 → 只提醒一次（「教材里没这句，是你补充的对吧？」），用户坚持按其写，不擅自改。
4. **整理分幕表回给用户确认**（这一步是确认交付内容，不是创作）：逐行对照用户大纲
   | 幕 | 章节 | 画面 | 字幕一句 | 秒数 |
   - 一步 = 1-2 幕（每幕 4-7 秒），**不许增加大纲里没有的论点/幕/结论**；某步缺字幕可补一句直白字幕，但不加新知识点；缺的关键词/答案标出来问用户，不自己编。
   - 结尾附一句「共 X 幕约 Y 秒，按这个做？」→ **用户确认后才写 HTML**。用户改哪行就改哪行，再确认。
5. 生成后逐幕回对大纲：偏离用户大纲的地方要改回来或报出来。

只有「要不要做」和「大纲确认」两处等用户，不选 → 不留占位。

### Step 5 生成教案与 PPT

- 教案：读 `references/lesson-plan-spec.md`，走「文档通道」生成 `.docx`（WorkBuddy：`workbuddy-docx`；其它平台：本平台内置文档能力，没有则 `python-docx` 兜底）。篇幅按 `配置.教案篇幅`。
- PPT：读 `references/slides-spec.md`、`references/style-presets.md`（按选定画风）与 `references/no-ai-flavor.md`，走「课件通道」生成 `.pptx`（WorkBuddy：`workbuddy-pptx`；其它平台：本平台内置演示能力，没有则 `python-pptx` 兜底）。页数按 `配置.ppt页数`，关掉的模块不出现（教案同步删并重分分钟）。教材原图用 `images/` 的裁切图；有视频按 `video-link-spec.md` 挂按钮。
- 文件名用中文：`教案-<课题>.docx`、`课件-<课题>.pptx`，放资产目录根下。
- 每份产物生成后立刻登记：`python3 $A log "<资产目录>" --target plan --action 新建 --file "教案-<课题>.docx" --detail "标准篇幅"`（slides / video:<slug> 同理）。

### Step 6 自检

按 `references/slides-spec.md` 末尾清单逐项核对并在回复里报结果（页数 = 配置值、分钟合计 = 课时、字数、配图数、教案大纲页码 ↔ PPT 页序、三处一致、无编造；有视频加查：按钮页 ↔ 文件 ↔ 教案环节、href 路径真实存在）。

### Step 7 交付 + 确认修改入口

- 给资产目录路径 + 各产物文件名 + 版本号；简述页数、结构、教材页码。有视频提醒「pptx 与 video/ 同目录整体拷贝」。
- **必做**：用提问工具问「要改哪一块？」选项：没问题，就这样 / 改教案 / 改课件 PPT / 改动画视频（`question-templates.md` 第 10 条）。用户选改 → 进 Step 8。

### Step 8 精确修改（增量，不整份重做）

用户说「改教案第三部分」「第 7 页标题太长」「视频第 3 幕换个说法」之类：

1. **定位**：`python3 $A show "<资产目录>"` 看产物清单，读 `manifest.json` 锁定文件与版本。用户没说清改哪 → 先追问（给该页/该模块当前内容做选项），不猜。
2. **复述**：「现在：X → 改成：Y，对吗？」确认后再动。
3. **只改点名的那一处**：
   - 教案 → 文档通道原位改同一文件（不整篇重写）；
   - 课件 → 课件通道只改指定页，其他页不动；
   - 视频 → 直接改 `video/<slug>.html` 对应幕，时长与其余幕不变。
4. **连带同步（最小范围）**：改结论/答案/知识点 → 同步教案对应行、PPT 对应页与备注、视频对应幕；增删页 → 同步目录页码、页脚、教案大纲页码行；改作业 → 同步 PPT 作业页与教案作业栏。
5. **记账**：`python3 $A log "<资产目录>" --target <plan|slides|video:slug> --action 修改 --detail "第7页标题：A → B"` → 版本 +1。
6. **回报**：改了哪、版本号、连带改了什么、重跑相关自检。

## 输入通道优先级

1. 用户上传的教材 PDF / 截图 → 渲染裁切嵌入，标注「第 X 页 图 X-X」。
2. 用户贴的章节原文 → 教材图输出「原图槽位卡」（虚线占位框）+ 取图动作。
3. 只给版本 + 册次 + 章节 → Step 0 取源后再走 1。

## 硬性红线

- 不编造教材未出现的图题、数据、结论；原文无数据写「教材仅示意，未给出具体数值」。
- 不改写教材结论与公式，公式保留原符号。
- 字数分层：主文案 ≤20 字；要点 ≤3 条；单页正文 ≤100 字（不含备注、图注、来源）。
- 默认页数 = 课时/45 × 12~16；用户指定则按指定值；教学过程分钟合计 = 课时。
- 每页至少 1 张图；内容页 5 要素、结构页 3 要素。
- 问用户一律用大白话，不甩术语（`references/question-templates.md`）。
- **不许 AI 味（最严）**：所有文案（PPT 标题/正文/备注、教案、视频字幕、提问）按 `references/no-ai-flavor.md` 写并自查——禁排比对偶口号、禁「不是…而是…」、禁赋能/闭环/维度/打造类大词、禁 emoji 装饰、禁空标题；读起来要像一个教了多年书的老师写的。
- **PPT 不许做成白底细线的极简样板**：按 `配置.画风` 落大色块，每页 ≥1 个动画，答案用 click 点击出现，至少 1 个可点按钮。
- 版权：标注「教材图示引用自 XXX 版《XXX》第 X 册，仅限课堂教学使用」，不二次分发。

## 资源索引

- `scripts/compat.py`：平台探测与资产库根目录（`doctor` / `home` / `platform`），所有脚本共用。
- `scripts/selftest.py`：安装自检（技能结构、脚本冒烟、跨平台路径、视频模板），一条命令跑完看 PASS/FAIL。
- `scripts/textbook.py`：教材库检索（library / subjects / versions / books）、下载合并（download）、md 索引（md）、大纲（outline）、渲染（render）。
- `scripts/asset.py`：班级注册表（class list/add/set）、资产目录（path）、配置（config）、产物与修改记录（log / show）。
- `references/textbook-sources.md`：教材源结构、版本命名、备源、本地库、md 省 token 用法、版权。
- `references/lesson-plan-spec.md`：教案 9 模块、篇幅档位、格式。
- `references/slides-spec.md`：PPT 页数/模块开关、5 要素、画风、动画互动、文案、自检清单。
- `references/style-presets.md`：四套 PPT 画风色板与版式/动画套路。
- `references/no-ai-flavor.md`：去 AI 味写作规范（禁用句式/词/符号 + 正确写法 + 自查）。
- `references/question-templates.md`：全部提问话术模板（带教材示例）。
- `references/asset-management.md`：班级资产目录、manifest、精确修改协议、班级记忆。
- `references/video-link-spec.md`：动画视频调用、存放、PPT 内链按钮、交付打包。

# 教材资源库定位规则

## 主源：TapXWorld/ChinaTextbook

- 仓库：https://github.com/TapXWorld/ChinaTextbook （86k★，源为国家中小学智慧教育平台，持续更新）
- 目录规则：`<学段>/<学科>/<版本-出版社>/<书名>.pdf`
- 学段目录：`小学`、`小学（五•四学制）`、`初中`、`初中（五•四学制）`、`高中`、`大学`、`学数学最重要的刷习题在这里`
- 高中 18 个学科目录：语文、数学、英语、物理、化学、生物学、思想政治、历史、地理、地理图册、信息技术、通用技术、体育与健康、音乐、美术、艺术、俄语、日语
- 版本目录名带主编信息时照抄全名，例如：
  - `高中/英语/人教版-人民教育出版社/`
  - `高中/物理/人教版-人民教育出版社/`
  - `高中/数学/人教版（A版）（主编：章建跃&李增沪）-人民教育出版社/`
- 英文名示例（已实测）：
  - `普通高中教科书·英语必修 第一册.pdf`
  - `普通高中教科书·英语选择性必修 第二册.pdf`
  - `普通高中教科书·物理必修 第一册.pdf`
  - `普通高中教科书·数学（A版）必修 第一册.pdf.1` / `.pdf.2`（超 35MB 会被切成多片）

### 分片合并
超过约 35MB 的 PDF 被切成 `xxx.pdf.1`、`xxx.pdf.2` … 按序号二进制拼接即可还原（`scripts/textbook.py download` 已自动处理）。

### 文本层（先检测，再决定用 md 还是纯看图）

- 一部分 PDF 有文本层（实测：人教高中英语必修一，133/133 页有字），一部分是纯扫描件。
- 有文本层 → 跑 `python3 scripts/textbook.py md <pdf>`，在 PDF 同目录生成两个文件：
  - `<书名>.md`：带 `<!-- p042 -->` 页码标记的全文（英语必修一约 22 万字 / 约 1.2MB）
  - `<书名>.index.md`：每页首行 60 字的页码索引（约 133 行，十几 KB）
- **省 token 的用法**：先用 `grep` / 读 `.index.md` 定位章节页码，再只读 `.md` 里这一段（用 `sed -n` 按 `<!-- p0XX -->` 截取），**不要整本读**。相比反复 render 页面读图，文字定位便宜得多，且跨会话复用同一份 md。
- **md 不能替代图片**：教材原图还原必须 `render` 出 PNG 再裁切。md 里只有文字，扫描版 PDF 转 md 也只会得到空文件（脚本会自动识别并跳过，不做 OCR）。
- 扫描版 → 跳过 md，直接渲染目录页定位。

### 文本层（旧说明，保留）

这些 PDF 以扫描/图片型电子课本为主，多数**没有文本层、没有图题清单**。定位章节只能：
1. 渲染目录页（前 5-10 页）→ 人工读页码 → 再渲染正文页；
2. 或让用户直接告诉页码范围 / 直接上传截图。

## 备源：GalliumNitride-DL/HighSchoolTextbooks

- 仓库：https://github.com/GalliumNitride-DL/HighSchoolTextbooks （人教版新高中，单文件 PDF，无需合并）
- 文件直接铺在根目录，命名：`学科_必修_第X册.pdf`、`学科_选择性必修X_分册名.pdf`
- 已确认存在：语文、数学（A/B版部分）、英语、物理、化学、生物学、历史、地理、思想政治
- **已知坏文件（133~134 字节，禁止下载）**：`数学A_必修_第一册.pdf`、`思想政治_必修4_哲学与文化.pdf`

## 其它备源（缺版本时）

| 仓库 | 内容 |
|---|---|
| undefinedXD/RenJiaoMathPDF | 2019 人教 A 版高中数学 PDF |
| ShawnZhong/Shanghai-Textbook | 沪教版高中教材 |
| weiyayun925104/Mathematics_Physics_Chemistry_Books | 数理化自学甲种本等老教材 |
| maplexuci/pdf_book_download_from_zxxeducn | 智慧教育平台电子课本下载脚本（Python） |
| MRMZSoft/Jiaocai-Downloader | 同上，免登录下载器 |
| scott20201225/ChinaK12BookDownLoader | 智慧教育平台批量下载器（含历史版本） |
| huang772607830/edu_skills | WorkBuddy/Codex 可直接装的教材下载 skill |

## 本地教材库（优先）

- 路径：`<资产库根目录>/textbooks/<学段>/<学科>/<版本>/<书名>.pdf`（WorkBuddy 为 `~/WorkBuddy/lesson-kit-library/textbooks/…`；其它平台为 `~/lesson-kit-library/textbooks/…`，`python3 scripts/compat.py home` 可查）
- 规则：**每次先查本地**，本地有就不联网、不重复下载；`download` 命令也内置了本地命中直接返回的逻辑。
- 查看：`python3 scripts/textbook.py library`（可带关键词过滤，如 `library 英语`）
- 清理：直接删对应 PDF 即可，脚本下次会重新拉取。

## 定位流程（必须按顺序）

0. `python3 scripts/textbook.py library [关键词]` → 本地已有就直接用，跳到第 5 步。
1. `python3 scripts/textbook.py versions <学段> <学科>` → 列出全部版本，交给用户选。
2. `python3 scripts/textbook.py books <学段> <学科> <版本>` → 列出册次与大小，交给用户选。
3. 问用户是否下载到本地教材库；确认后 `python3 scripts/textbook.py download <学段> <学科> <版本> <册次>`（不传 `--out` 即落库）。
4. 拒绝落盘时：`download ... --out <临时目录>`。
5. `python3 scripts/textbook.py outline <pdf>` 找章节；`md <pdf>` 生成文本索引（有文本层时，之后靠它 grep 定位、抽原文和图题）；无文本层则 `render` 目录页。
6. `render <pdf> <起页-止页> --out <资产目录>/pages --dpi 200` 渲染原图页，裁切后嵌入 PPT。

## 版权与合规

- 教材仅限课堂教学使用，不二次分发、不商用；产物页脚/讲师备注写明「教材图示引用自 XXX 版《XXX》第 X 册，仅限课堂教学使用」。
- ChinaTextbook 仓库无 LICENSE 声明，不得把教材 PDF 原文打包进交付物对外发布。

# 使用说明与接口（scipdf-evidence v1.0.0）

## 依赖与安装

| 依赖 | 必需性 | 版本 | 安装 |
|---|---|---|---|
| Python | 必需 | ≥3.8（评测镜像 scientific-python 已含） | 预装 |
| PyMuPDF | 必需 | ≥1.23（`find_tables` 需 ≥1.23；本地验证 1.26.x） | `python3 -m pip install pymupdf` |
| pdfplumber | 可选 | ≥0.10 | 仅作为备用表格引擎预留，当前核心未调用 |
| tesseract | 可选 | ≥4（含 eng 语言包） | 系统包管理器；评测镜像 ocr-tool 已含 |

无网络调用、无模型调用、无个人文件依赖。所有路径以 SKILL.md 所在目录为根
（评测容器内为 `/skills/weekly-skill/`）。

## 命令接口

### 1) doctor — 环境自检
```
python3 scripts/scipdf_parse.py doctor
```
输出 JSON：python/pymupdf 版本、pdfplumber 可用性、OCR 引擎与二进制探测。
退出码 0=就绪，1=缺 PyMuPDF。

### 2) parse — 解析任意 PDF
```
python3 scripts/scipdf_parse.py parse <paper.pdf> --out <dir> [--ocr auto|force|off] [--render-pages 1] [--max-pages N]
```
stdout 为 summary JSON；`<dir>` 内产出：

| 文件 | 内容 |
|---|---|
| parsed.json | 全量结构化结果（schema scipdf-parse/v1）：source(sha256)/title/pages/columns/blocks/sections/tables/equations/figures/references/artifacts/reading_order/uncertainties/status/versions |
| document.md | 阅读顺序全文，每块带 `<!-- block:id page:n bbox:[...] -->` 锚点；公式 `$$...\tag{n}$$`；表格 Markdown |
| anchors.jsonl | 逐行证据（id/page/bbox/text/size/ocr_conf）+ 逐块证据（kind/line_ids/method/confidence/flags） |
| self_check.json | 行清单/顺序单调/表格矩形/符号审计等自查 |
| summary.json | 计数、每页栏数、状态、耗时、版本 |

退出码：0=success/partial，1=failed（加密/打不开/无正文）。

### 3) run_case — 评测案例一键运行
```
python3 scripts/run_case.py --case /input/case.json --input-dir /input --work /app/work --out /app/output
```
自动：定位 PDF（case.json 引用优先，其次 /input 下最大 PDF）→ parse →
按 `output_contract` 字段名语义映射（title/authors/abstract/sections/tables/
equations/figures/references/full_text/evidence/status/uncertainty/qa…）→
写 `/app/output/result.json`（含 case_id、全部契约字段、sources、evidence、
uncertainty、change_log、run 计时与版本）+ 复制解析产物 + 首页预览 PNG + run.log。
无法机械映射的字段标 `{"status":"requires_agent", "instruction":...}` 并汇总在
`requires_agent_fields`，由 Agent 阅读 document.md 补齐（必须带块 id/页码证据）。

### 4) selftest — 端到端自检
```
python3 scripts/scipdf_parse.py selftest
```
合成一篇双栏样例论文（标题/摘要/两栏正文/编号公式含上标/线框表格/图+题注/
页眉页脚/参考文献），解析后断言 14 项结构事实，输出 PASS/FAIL 清单与样例路径。

## 输出字段约定（result.json）

- `case_id`：原样取自 case.json。
- `status`：success / partial / failed；`reasons` 说明降级原因。
- `sources[]`：PDF 绝对路径 + sha256 + 页数（输入指纹，可复核同一材料）。
- `evidence[]`：块级锚点（block_id/kind/page/bbox/line_ids/confidence）。
- `uncertainty[]`：{page, issue, detail, suggestion}；不可读/低置信/未定位区域。
- `change_log[]`：Agent 每次修改 result.json 追加一条记录。
- 契约字段值：能机械提取的给 {text/rows/..., page, bbox, block_id}；
  材料未报告 → `not_reported`；无法判断 → `cannot_determine` + 原因。

## 适用范围与限制

- 适用：单/双栏科研论文（英文为主，CJK 支持提取与栏检测）、含线框表格、
  编号公式、扫描页（有 tesseract 时）。三栏按同一投影算法处理（最多 2 个谷）。
- 限制：公式不做语义 LaTeX 编译；矢量图区域仅题注锚定；手写体 OCR 不保证；
  加密 PDF 不破解；跨页表格只标记不自动合并；>500 页建议 --max-pages 分段。
- 失败处理：任何异常都落盘诚实状态与 run.log，人工接管位置=页码+区域+bbox。

## 自查方法（复核者）

1. `summary.json.self_check_pass` 应为 true；false 时看 self_check.json 明细。
2. 任取关键数值 → anchors.jsonl 搜原文行 → 核对 page/bbox → 用
   `python3 -c "import fitz;d=fitz.open('x.pdf');print(d[p-1].get_text('text',clip=fitz.Rect(*bbox)))"`
   逐字复核。
3. `reading_order` 与 document.md 页锚点顺序一致；同页同栏 y 单调。
4. 表格 rows 与原文单元格一一对应；empty_cell_ratio 异常高时人工复核。

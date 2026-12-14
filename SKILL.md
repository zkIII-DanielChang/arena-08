---
name: scipdf-evidence
description: "Layout-aware scientific PDF parsing with page/bbox evidence anchors. Use when a case provides a research PDF and asks for faithful text extraction, multi-column reading order, section hierarchy, tables, numbered equations, captions, references, or scanned-page OCR. Produces result.json covering the case output_contract, with verbatim text, per-block page+bbox anchors, honest unreadable/uncertainty reporting, and a deterministic self-check."
---

# scipdf-evidence — 科研 PDF 版面感知解析与证据锚定

把科研 PDF 解析成**可复核的结构化结果**：正文逐字提取、双栏阅读顺序还原、章节/表格/公式/题注/参考文献结构化，每个块带页码+bbox 锚点；读不出的内容如实标注，绝不猜测补齐。核心为确定性 Python 脚本（PyMuPDF），不消耗模型请求即可完成解析；Agent 只负责按契约组装答案与复核。

## 何时使用

案例提供 PDF（`/input/case.json` + `task.md` + 原始 PDF），要求提取全文/章节/表格/公式/参考文献、回答需引用原文位置的问题、或处理扫描件。适用：双栏/单栏论文、含表格公式的版式、扫描页（需 tesseract）。不适用：需要理解图表科学含义的任务（本 Skill 只做结构识别）。

## 运行步骤（评测容器内，预算 64 请求 / 900 秒）

1. **读输入，不臆测**：Read `/input/task.md` 与 `/input/case.json`，确认 `output_contract` 字段与 PDF 路径。禁止依据领域标签补造内容。
2. **环境自检**（1 次命令）：
   `python3 /skills/weekly-skill/scripts/scipdf_parse.py doctor`
   若 pymupdf 缺失：`python3 -m pip install pymupdf`（仅此一个必需依赖；pdfplumber/tesseract 可选）。
3. **一键解析并映射契约**（1 次命令，通常 <30 秒）：
   `python3 /skills/weekly-skill/scripts/run_case.py --case /input/case.json --input-dir /input --work /app/work --out /app/output`
   产出 `/app/output/`：`result.json`（含 case_id 与全部 output_contract 字段）、`parsed.json`、`document.md`（带页码/块锚点的全文）、`anchors.jsonl`（逐行证据）、`self_check.json`、`summary.json`、`run.log`、页面预览 PNG。
4. **补齐 requires_agent 字段**：`result.json` 中 `requires_agent_fields` 列出的字段（如问答类）由你阅读 `document.md` 完成；每个结论必须引用块 id + 页码（可查 `anchors.jsonl` 得 bbox）。材料未报告的写 `not_reported`，无法判断的写 `cannot_determine` 并说明原因；禁止编造。用 Edit/Write 更新 `result.json`，并在 `change_log` 追加一条修改记录。
5. **复核自查**：读 `summary.json` 与 `self_check.json`。`self_check_pass=false` 或存在 `unreadable_pages` 时，把对应问题写进 `result.json` 的 `uncertainty`，`status` 保持 `partial` 并说明人工接管位置（页码+区域）。抽查 2-3 个关键数值：用 `anchors.jsonl` 定位原文行，确认逐字一致。
6. **收尾**：确认 `result.json` 合法 JSON、含 case_id、每个契约字段非空缺；`/app/output` 内保留可编辑产物与预览图。提前落盘、增量改进：第 3 步完成即已有诚实的部分结果，后续步骤只做增强。

## 单独调用解析器（非评测场景）

```
python3 scripts/scipdf_parse.py parse paper.pdf --out out_dir [--ocr auto|force|off] [--render-pages 1]
python3 scripts/scipdf_parse.py selftest   # 合成双栏样例端到端自检
```

## 方法要点（详见 references/method.md）

- **阅读顺序**：x 投影谷检测栏间距 → 跨栏全宽块把页面切成带 → 带内左栏读完再右栏；页眉页脚按跨页重复模式剔除（第 1 页大字号标题豁免）。
- **结构识别**：编号/关键词+字号+粗体判章节；右缘编号+数学符号判公式（保留上下标为 tex_like）；`find_tables` 抽表格并做跨页续表检测；题注正则（Fig/Table/图/表）并与图表区域关联。
- **扫描件**：无文字层或乱码字体（PUA 字符）页面自动转 tesseract OCR（TSV 词框还原行 bbox），低置信度行如实标注；无 OCR 引擎时标记 unreadable 并渲染页面 PNG 供人工接管。
- **核得回**：每行/每块记录 page+bbox+method+confidence；`self_check` 验证 100% 行归属、顺序单调、表格矩形性、符号审计。

## 异常处理

| 情况 | 处置 |
|---|---|
| 加密 PDF | status=failed，reason 注明需要口令，不猜测内容 |
| 无文字层且无 OCR | 页标 unreadable，渲染 PNG，uncertainty 给出人工接管位置 |
| 乱码字体/PUA | 符号审计列出可疑行，OCR 兜底或标注 degraded |
| 表格跨页 | 标记 possible_continuation_of，不擅自合并单元格 |
| 材料缺失/契约字段无对应内容 | not_reported / requires_agent，绝不补造 |

## 限制

公式输出为 tex_like 结构还原（上下标/编号保真），不做 LaTeX 语义编译；矢量图区域仅按题注锚定（标 region_not_localized）；OCR 质量依赖 tesseract；中文文档支持提取与栏检测，断词按 CJK 规则。

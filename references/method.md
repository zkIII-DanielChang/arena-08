# 方法说明（scipdf-evidence v1.0.0）

对应题目四问：提得全 / 排得对 / 拆得清 / 核得回。全部核心逻辑在
`scripts/scipdf_parse.py`（确定性，无模型调用、无网络）。

## 1. 逐行提取与行清单（提得全）

- PyMuPDF `get_text("dict")` 取每行 span：文本**逐字拼接**（不做任何清洗改写）、
  bbox、字号、字体、flags、基线 origin。
- 每行分配全局 id `p{页}-l{序}`，写入 `anchors.jsonl`。
- **行清单审计**：self_check 统计全部行必须 100% 归属（正文块或页面伪影），
  未归属/重复归属都会使 `line_inventory.pass=false` 并进入 uncertainty。
  这保证"不漏行、不丢段"是可验证的，而不是自述。

## 2. 页眉页脚 / 边注 / 脚注分离

- 几何带：y1 < 8.5%H 为顶带，y0 > 92.5%H 为底带；竖排文字（dir 近垂直）归边注。
- 跨页重复模式：把顶/底带文本数字归一化后统计出现页数，≥ max(2, 40%页数) 判为
  running header/footer；非重复的带内行保留并标 `non_repeated_*`（不误删首页信息）。
- **首页标题豁免**：第 1 页顶带中字号 ≥ 1.15×正文主字号的行回到正文（标题/作者）。
- 页码：顶/底带中纯数字或罗马数字行单独归入 `page_numbers`。
- 脚注启发式：正文区下部（y0>80%H）小字号（<0.9×正文）且以数字/符号标记开头的行，
  标 `heuristic_footnote`、confidence 0.6，保留原文不并入正文。

## 3. 栏检测与阅读顺序（排得对）

1. 正文行 bbox 做 x 投影直方图（120 bins，按字符数加权）。
2. 在页面中部 22%–78% 区域找连续低占有谷（< 4.5% 峰值、宽 ≥ 2 bins）。
3. 谷两侧字符量都 > 18% 才认定为栏间距（防止把段落缩进误判为栏）。
4. 输出 `columns_per_page`：count / separators / confidence（谷深越深置信越高）。
5. 排序：跨栏行（横穿间距或宽 > 82%W）为**全宽块**，把页面纵向切成带；
   每带内先左栏（按 y 排序）再右栏；带间按全宽块 y 顺序衔接。
6. self_check 验证同页同栏块 y 单调不减；违例进 uncertainty。

跨页续接：块序列天然按页衔接；表格跨页见 §5。

## 4. 段落与章节（拆得清）

- 段落聚合：相邻正文行同栏、行距 ≤1.45×中位行高、左缘偏移 ≤30pt 才并入同段。
  英文行尾连字符 + 下行小写开头 → 去连字符拼接（标 `dehyphenated`）；
  CJK 行拼接不加空格。拼接只发生在**行→段**层，行原文在 anchors 中保持逐字。
- 标题判定：编号正则（`1.2.3` / 罗马数字）或关键词（Abstract/Introduction/
  Methods/…/摘要/引言/结论/参考文献），结合字号 ≥1.02×正文或粗体 flag。
- 章节树：按编号点号数定层级，栈式构建 `sections[]`（id/level/number/title/
  page/bbox/block_id）；每块带 `section_path`。
- 参考文献：References/参考文献 标题后进入 refs 模式，`[n]`/`n.` 开头为新条目，
  后续段落续接为同一条目（跨行合并），每条带页码+bbox+block_ids。

## 5. 表格

- PyMuPDF `find_tables()`（线框+文本对齐策略）抽取 bbox 内网格 → 矩形化 rows，
  多层表头取 `header.names`；空单元格率 `empty_cell_ratio` 作为质量信号。
- 表格区域覆盖的行从正文流中剔除，插入 `table_placeholder` 块保持阅读位置，
  因此表格文字不会重复出现在正文里（行清单仍 100% 归属）。
- 题注关联：同页 Table/表 题注与表格 bbox 垂直距离 < 60pt 最近匹配。
- **跨页续表**：相邻页、列数相同、左右缘对齐（±12pt）→ 后表标
  `possible_continuation_of:{前表id}`，confidence 降为 0.7；不擅自合并，
  由复核者决定（诚实边界）。
- 输出 Markdown 表格（`|` 转义）+ parsed.json 结构化 rows，可直接比对复用。

## 6. 公式与特殊字符

- 公式行判定：行末 span 为右缘编号 `(n)`/`n` 且行核心含数学符号
  （=<>+−∑∫∂√±×·^_ 希腊字母）；含上下标但无编号的标 `equation_candidate`。
- 上下标判定：PyMuPDF flags bit0（superscript）+ 几何回退
  （字号 <0.92×行主字号且基线上移 >0.18×字号 → 上标；下移 >0.12× → 下标）。
- 输出三轨：`text`（逐字原文）、`tex_like`（`E = mc^{2}` 结构还原）、
  `unicode_hint`（可映射时给 E=mc²，不可映射字符则置 null，不硬凑）。
- 编号保留为 `number` 字段并在 Markdown 用 `\tag{n}` 对照。
- **符号审计**：PUA（U+E000–F8FF）/U+FFFD/控制字符逐行检出进 self_check；
  希腊字母与字母式符号做全文清点 `greek_inventory`，供复核符号保真。

## 7. 图与题注

- 栅格图：image block（面积 ≥400pt²）为图区域；与同页 Fig/图 题注按
  垂直距离 <70pt + 水平重叠 >20% 最近匹配，未匹配标 `no_caption_matched`。
- 矢量图：无 image block 时按题注锚定，标 `vector_or_unknown` +
  `region_not_localized`、confidence 0.5——如实说明区域未定位，不假装精确。

## 8. 扫描件与 OCR 兜底

触发条件（auto）：页正文有效字符 < 40 且存在图像块；或 PUA/替换符行数
> max(2, 5%行数)（乱码字体）。处置链：

1. tesseract 可用 → 200dpi 渲染 → TSV 词框按 block/par/line 聚合成行，
   bbox 反变换回 PDF 坐标；行级平均置信度 <0.6 标 `ocr_low_confidence`。
2. 不可用/失败 → 页标 `unreadable`（或乱码 `degraded`），uncertainty 写明
   "no OCR engine available"，`--render-pages 1` 时输出页面 PNG 供人工接管。
3. 空白页（无字无图无线条）标 `empty_page`，不算失败。

## 9. 自校验与诚实状态

`self_check.json`：line_inventory（100% 归属）、reading_order_monotonic、
tables_rectangular、symbol_audit、equations 编号统计、greek_inventory。
任一 pass=false → 整体 status=partial 并列明原因。
status 语义：success（全部页可读且自查通过）/ partial（部分页不可读或自查
有发现）/ failed（加密、无法打开、无正文）。所有不可读位置都有页码+建议。

## 10. 与基础 Agent 的差异（增益来源）

| 环节 | 基础 Agent（无 Skill） | 本 Skill |
|---|---|---|
| 提取 | 逐页读 PDF/临时脚本，双栏易串读 | 确定性栏检测+带内排序，1 次命令 |
| 顺序 | 无系统保证 | 单调性自查+违例报告 |
| 表格 | 常丢单元格归属 | find_tables 网格+续表检测 |
| 公式 | 上下标常丢失 | flags+几何双轨判定，tex_like 保真 |
| 证据 | 页码多为口头引用 | 每行/块 page+bbox+method+confidence |
| 完整性 | 无法证明不漏行 | 行清单 100% 归属审计 |
| 扫描件 | 直接放弃或猜测 | OCR 兜底+低置信标注+人工接管位 |
| 成本 | 多轮模型请求读全文 | 解析 0 模型请求，Agent 只组装答案 |

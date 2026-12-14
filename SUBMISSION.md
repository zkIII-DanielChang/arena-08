# SUBMISSION — scipdf-evidence（阅读01｜科研 PDF 文档解析）

## 好任务

科研 PDF 的"读得对"是后续一切阅读、翻译、问答、知识提取的地基。真实论文普遍是
双栏版式：朴素提取会串栏、错行、把相邻段落拼成一句；跨页表格错列、公式上下标
丢失、页眉页脚混进正文；扫描件更是直接读不出。更隐蔽的问题是**不可核验**：
解析结果说不出"这句话在第几页哪个区块"，读不出的部分被悄悄猜补。本题把四个
问题——提得全、排得对、拆得清、核得回——做成可被 Agent 调用的 Skill，让平台
固定案例上的解析结果既结构化又句句有出处，这是真实高频且输入输出明确的刚需。

## 好作品

**方案**：确定性解析核心（PyMuPDF，单文件脚本，无模型/网络调用）+ Agent 组装层。

关键流程（评测容器内 3 条命令完成解析，其余请求留给答案组装与复核）：
1. `scipdf_parse.py doctor` 环境自检；
2. `run_case.py --case /input/case.json --out /app/output` 一键：定位 PDF →
   逐行提取（span 级 flags/基线）→ 页眉页脚跨页重复模式剔除（首页大字号标题豁免）
   → x 投影谷检测栏间距 → 全宽块分带、带内左栏先右栏后 → 段落聚合（英文去连字符、
   CJK 不加空格）→ 章节树/参考文献条目/题注正则 → find_tables 表格网格+跨页续表
   标记 → 公式右缘编号+上下标双轨判定（flags bit0 + 基线几何），输出 text/tex_like/
   unicode_hint 三轨 → 无文字层/乱码页 tesseract OCR 兜底（TSV 词框还原行 bbox，
   低置信如实标注）→ 按 output_contract 语义映射写 result.json（含 case_id、
   sources sha256、evidence 锚点、uncertainty、change_log、run 计时）。
3. Agent 阅读 document.md 补齐 requires_agent 字段（问答类），每个结论引用
   块 id+页码；未报告写 not_reported，无法判断写 cannot_determine。

**输入输出**：输入=案例 PDF+case.json；输出=/app/output/result.json（全契约字段）
+ parsed.json + document.md（逐块页码/bbox 锚点）+ anchors.jsonl（逐行证据）
+ self_check.json + summary.json + run.log + 页面预览 PNG。

**适用条件**：单/双栏科研论文、线框表格、编号公式、扫描页（需 tesseract）；
加密 PDF 诚实报 failed，不破解不猜测。

**创新点**（相对基础 Agent 与常见解析方案）：
- 行清单 100% 归属审计：每行要么进正文块要么进伪影清单，漏行/重复可被机器证明；
- 全宽块分带 + 栏内排序的阅读顺序还原，附同页同栏 y 单调性自查；
- 公式上下标 flags+几何双轨判定与 tex_like 结构还原，编号 \tag 对照；
- 跨页续表对齐检测（只标记不擅自合并，诚实边界）；
- 扫描件 OCR 词框级 bbox 反变换 + 行级置信度标注 + 人工接管位置；
- 解析 0 模型请求：把预算留给答案组装，效率增益可计时验证（run 字段）。

## 好效果

- **端到端自检**：`scipdf_parse.py selftest` 合成双栏样例（标题/摘要/两栏正文/
  上标公式(1)/线框表 Table 1/图+题注/页眉页脚/参考文献），断言 14 项结构事实
  （栏数=2、章节命中、表格 3×3 单元格逐字、公式编号=1、左栏先于右栏、页眉页脚
  不混入正文、行清单通过等）。运行记录见 examples/selftest-output.txt（真实输出，
  14/14 PASS）。
- **异常与扫描件实测**（examples/edge-cases-output.txt，真实输出）：
  ① 无文字层扫描 PDF + tesseract 5.4.0 → OCR 兜底成功，3 行文本逐字还原，
  行 bbox 反变换回 PDF 坐标，self_check 通过；② 同一扫描件在无 OCR 引擎环境 →
  诚实标 unreadable/failed，渲染页面 PNG 并给出人工接管位置；③ AES-256 加密
  PDF → 不破解不猜测，failed + 原因说明。
- **对照说明**：平台以相同 3 案例对基础 Agent 与本 Skill 各跑 3 次重复。本 Skill
  的增益机制是确定的：基础 Agent 需多轮模型请求读 PDF 且无顺序/完整性保证；
  本 Skill 一次命令产出带审计的结构化结果，模型请求只用于契约组装。
  正式对照分数由平台生成，本说明不预填任何评测分数。
- **可核验性**：所有关键结果带 page+bbox+method+confidence；复核者可用
  anchors.jsonl 定位原文行逐字比对（usage.md 给出复核命令）。

## 交付清单

- SKILL.md（frontmatter 合规，评测方安装于 /skills/weekly-skill）
- scripts/scipdf_parse.py（解析核心+doctor+selftest）
- scripts/run_case.py（案例运行器，契约映射）
- references/method.md（方法细节）、references/usage.md（接口/依赖/限制/自查）
- examples/（最小调用示例，输出明确标注为示例）
- GITHUB_URL.txt（公开作品链接；若链接尚未就绪会如实注明）

全部为 UTF-8 文本文件，无二进制、无符号链接、无凭证信息。

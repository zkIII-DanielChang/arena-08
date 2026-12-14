# 最小调用示例（本目录所有输出均为示例，非正式案例结果）

## 输入

`scipdf_parse.py selftest` 会在临时目录合成一篇双栏样例论文 `sample.pdf`
（标题、作者、摘要、两栏正文、编号公式 E=mc²(1)、线框表格 Table 1、
栅格图+Fig. 1 题注、跨页页眉页脚、References 两条），作为示例输入。
正式评测输入为平台下发的 /input 原始 PDF，不使用本示例。

## 调用

```bash
# 1) 环境自检
python3 scripts/scipdf_parse.py doctor

# 2) 端到端示例（合成输入 -> 解析 -> 结构断言）
python3 scripts/scipdf_parse.py selftest

# 3) 对任意 PDF 的常规调用
python3 scripts/scipdf_parse.py parse sample.pdf --out demo_out

# 4) 评测案例调用（容器内）
python3 scripts/run_case.py --case /input/case.json --input-dir /input \
        --work /app/work --out /app/output
```

## 示意输出

- `selftest-output.txt`：selftest 的真实运行记录（14 项断言 PASS 清单）。
- `demo-summary.json`：对合成样例 parse 的 summary.json 真实副本（示例输入）。
- `demo-document-excerpt.md`：样例 document.md 的开头节选，展示块锚点格式。
- `edge-cases-output.txt`：扫描件 OCR 兜底、无 OCR 诚实降级、加密 PDF 处置的
  真实运行记录（示例输入）。

summary 关键字段示意（以实际文件为准）：

```json
{
 "schema": "scipdf-parse/v1",
 "status": "success",
 "counts": {"blocks": 20, "sections": 4, "tables": 1,
            "equations": 1, "figures": 1, "references": 2},
 "columns_per_page": {"1": 2, "2": 1},
 "self_check_pass": true
}
```

result.json 契约映射示意（字段名以案例 output_contract 为准）：

```json
{
 "case_id": "<原样保留>",
 "status": "success",
 "title": {"text": "...", "page": 1, "bbox": [72, 66, 540, 84], "block_id": "p0001-b000"},
 "tables": [{"id": "p0001-t00", "page": 1, "rows": [["Method","Acc","F1"], ...],
             "bbox": [...], "method": "pymupdf.find_tables", "confidence": 0.85}],
 "equations": [{"number": "1", "text": "E = mc2", "tex_like": "E = mc^{2}",
                "page": 1, "bbox": [...]}],
 "evidence": [{"block_id": "...", "page": 1, "bbox": [...], "line_ids": [...]}],
 "uncertainty": [],
 "requires_agent_fields": ["answer"]
}
```

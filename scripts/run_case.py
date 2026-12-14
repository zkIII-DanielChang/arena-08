#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_case.py — execute the scipdf-evidence skill on one official case.

Reads /input/case.json (+ task.md and the actual PDF under /input), runs the
deterministic parser, maps results into every field of the case's
output_contract, and writes /app/output/result.json plus inspectable artifacts.

Honesty rules:
  * never invents content: unmapped contract fields are marked
    {"status": "requires_agent", ...} for the agent to fill from document.md;
  * parse failures / unreadable pages are reported in status + uncertainty;
  * every extracted value carries page/bbox evidence anchors.

Usage:
  python3 scripts/run_case.py [--case /input/case.json] [--input-dir /input]
                              [--work /app/work] [--out /app/output]
"""

import argparse
import json
import os
import re
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scipdf_parse as sp  # noqa: E402


def find_key(obj, key):
    """Depth-first search for a key anywhere in a JSON structure."""
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for v in obj.values():
            r = find_key(v, key)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = find_key(v, key)
            if r is not None:
                return r
    return None


def contract_fields(contract):
    if contract is None:
        return []
    if isinstance(contract, dict):
        for k in ("fields", "required", "properties", "schema"):
            if k in contract and isinstance(contract[k], (dict, list)):
                return contract_fields(contract[k])
        return list(contract.keys())
    if isinstance(contract, list):
        out = []
        for x in contract:
            if isinstance(x, str):
                out.append(x)
            elif isinstance(x, dict):
                out.append(x.get("name") or x.get("field") or x.get("key"))
        return [x for x in out if x]
    return []


def find_pdfs(case, input_dir):
    cands = []
    def walk(o):
        if isinstance(o, str):
            if o.lower().endswith(".pdf"):
                cands.append(o)
        elif isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(case)
    resolved = []
    for c in cands:
        for base in (input_dir, os.path.dirname(os.path.abspath(c)), "."):
            p = c if os.path.isabs(c) else os.path.join(base, c)
            if os.path.exists(p):
                resolved.append(os.path.abspath(p))
                break
    on_disk = []
    for root, _dirs, files in os.walk(input_dir):
        for f in files:
            if f.lower().endswith(".pdf"):
                on_disk.append(os.path.abspath(os.path.join(root, f)))
    ordered = []
    for p in resolved + sorted(on_disk, key=lambda p: -os.path.getsize(p)):
        if p not in ordered:
            ordered.append(p)
    return ordered


def front_matter(parsed):
    """Title-page lines between title and first heading (authors/affiliations)."""
    out = []
    started = False
    for b in parsed["blocks"]:
        if b["page"] != 1:
            break
        if parsed.get("title") and b["id"] == parsed["title"]["id"]:
            started = True
            continue
        if not started:
            continue
        if b["kind"] == "heading":
            break
        if b["kind"] == "paragraph":
            out.append(b)
    out.sort(key=lambda b: (b["bbox"][1], b["bbox"][0]))
    return out


def abstract_text(parsed):
    for i, b in enumerate(parsed["blocks"]):
        if b["kind"] == "heading" and re.match(r"^\s*(abstract|摘要)", b["text"], re.I):
            texts = []
            for nb in parsed["blocks"][i + 1:]:
                if nb["kind"] == "heading":
                    break
                if nb["kind"] == "paragraph":
                    texts.append(nb["text"])
            if texts:
                return {"text": " ".join(texts), "page": b["page"],
                        "block_ids": [b["id"]], "method": "section_match"}
    return None


def anchors_of(parsed, limit=400):
    return [{"block_id": b["id"], "kind": b["kind"], "page": b["page"],
             "bbox": b["bbox"], "line_ids": b["line_ids"][:20],
             "confidence": b["confidence"]}
            for b in parsed["blocks"][:limit]]


def map_field(name, parsed, case, md_text):
    n = name.lower()
    ev = lambda b: {"page": b["page"], "bbox": b["bbox"], "block_id": b.get("id")}
    if n in ("case_id", "caseid", "id"):
        return case.get("case_id") or case.get("id")
    if "title" in n and "section" not in n:
        t = parsed.get("title")
        return {"text": t["text"], **ev(t)} if t else None
    if "author" in n or "affiliation" in n or "单位" in name or "作者" in name:
        fm = front_matter(parsed)
        return {"text_blocks": [{"text": b["text"], **ev(b)} for b in fm],
                "note": "front-matter candidates; verify against page 1"} if fm else None
    if "abstract" in n or "摘要" in name:
        return abstract_text(parsed)
    if "section" in n or "outline" in n or "toc" in n or "structure" in n or "章节" in name:
        return parsed["sections"]
    if "table" in n or "表格" in name:
        return parsed["tables"]
    if "equation" in n or "formula" in n or "公式" in name:
        return parsed["equations"]
    if "figure" in n or "caption" in n or "图" in name:
        return {"figures": parsed["figures"],
                "captions": [b for b in parsed["blocks"] if b["kind"] == "caption"]}
    if "reference" in n or "bibliograph" in n or "参考文献" in name:
        return parsed["references"]
    if "reading_order" in n or "order" in n:
        return parsed["reading_order"]
    if "full_text" in n or n in ("text", "markdown", "body", "content", "全文", "正文"):
        return {"format": "markdown", "text": md_text,
                "source_sha256": parsed["source"]["sha256"]}
    if "evidence" in n or "source" in n or "anchor" in n or "citation" in n or "证据" in name:
        return anchors_of(parsed)
    if "uncertaint" in n or "limitation" in n or "不确定" in name:
        return parsed["uncertainties"]
    if n == "status" or "status" in n:
        return parsed["status"]
    if "summary" in n or "摘要概览" in name:
        return {"pages": parsed["source"]["page_count"],
                "blocks": len(parsed["blocks"]), "sections": len(parsed["sections"]),
                "tables": len(parsed["tables"]), "equations": len(parsed["equations"]),
                "references": len(parsed["references"]), "status": parsed["status"]}
    if "artifact" in n or "header" in n or "footer" in n or "页眉" in name or "脚注" in name:
        return parsed["artifacts"]
    if "answer" in n or "question" in n or "qa" in n or "回答" in name or "问题" in name:
        return {"status": "requires_agent",
                "instruction": "Answer from document.md; cite block ids / page numbers.",
                "evidence_index": anchors_of(parsed, limit=60)}
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", default="/input/case.json")
    ap.add_argument("--input-dir", default="/input")
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--out", default="/app/output")
    ap.add_argument("--ocr", default="auto", choices=["auto", "force", "off"])
    args = ap.parse_args()
    os.makedirs(args.work, exist_ok=True)
    os.makedirs(args.out, exist_ok=True)
    log = []
    t0 = time.time()

    def note(msg):
        log.append("[%7.2fs] %s" % (time.time() - t0, msg))

    case = {}
    if os.path.exists(args.case):
        try:
            with open(args.case, "r", encoding="utf-8") as f:
                case = json.load(f)
            note("case.json loaded: keys=%s" % list(case.keys())[:20])
        except Exception as e:
            note("case.json unreadable: %s" % e)
    else:
        note("case.json not found at %s; scanning input dir" % args.case)
    case_id = case.get("case_id") or case.get("id") or os.path.basename(args.input_dir)
    contract = find_key(case, "output_contract") or find_key(case, "outputContract")
    fields = contract_fields(contract)
    note("output_contract fields: %s" % (fields or "(none declared)"))
    pdfs = find_pdfs(case, args.input_dir)
    note("PDF candidates: %s" % pdfs)
    result = {"case_id": case_id, "skill": "scipdf-evidence",
              "skill_version": sp.TOOL_VERSION,
              "status": "failed", "reasons": [], "uncertainty": [],
              "change_log": ["initial deterministic parse"],
              "run": {"started_at_epoch": t0}}
    if not pdfs:
        result["reasons"].append("no PDF found under input dir; material missing")
        result["uncertainty"].append({"issue": "material_missing",
                                      "detail": "no .pdf file located",
                                      "suggestion": "check /input contents"})
        for f in fields:
            result.setdefault(f, {"status": "not_extracted", "reason": "material missing"})
        _write(args.out, result, log)
        return 1
    pdf = pdfs[0]
    parse_out = os.path.join(args.work, "parse")
    try:
        summary = sp.parse_doc(pdf, parse_out, ocr_mode=args.ocr, render_pages=1)
    except Exception as e:
        note("parser crashed: %s" % e)
        note(traceback.format_exc())
        result["reasons"].append("parser exception: %s" % e)
        for f in fields:
            result.setdefault(f, {"status": "not_extracted", "reason": "parser exception"})
        _write(args.out, result, log)
        return 1
    note("parse status=%s timing=%ss" % (summary.get("status"), summary.get("timing_seconds")))
    with open(os.path.join(parse_out, "parsed.json"), "r", encoding="utf-8") as f:
        parsed = json.load(f)
    with open(os.path.join(parse_out, "document.md"), "r", encoding="utf-8") as f:
        md_text = f.read()
    parsed["case_id"] = case_id
    result["status"] = summary.get("status", "failed")
    result["status_detail"] = {"status": result["status"],
                               "reasons": summary.get("reasons", [])}
    result["reasons"] = summary.get("reasons", [])
    result["uncertainty"] = parsed["uncertainties"]
    result["sources"] = [{"path": pdf, "sha256": parsed["source"]["sha256"],
                          "page_count": parsed["source"]["page_count"]}]
    result["evidence"] = anchors_of(parsed)
    result["run"].update({"parse_seconds": summary.get("timing_seconds"),
                          "versions": parsed["versions"],
                          "self_check_pass": summary.get("self_check_pass"),
                          "counts": summary.get("counts")})
    requires = []
    for f in fields:
        v = map_field(f, parsed, case, md_text)
        if v is None:
            v = {"status": "requires_agent",
                 "instruction": "Fill from document.md / parsed.json with page+bbox evidence; "
                                "if the material does not report it, state not_reported."}
            requires.append(f)
        result[f] = v
    if not fields:
        result["full_text"] = {"format": "markdown", "text": md_text}
        result["sections"] = parsed["sections"]
        result["tables"] = parsed["tables"]
        result["equations"] = parsed["equations"]
        result["figures"] = parsed["figures"]
        result["references"] = parsed["references"]
        result["artifacts"] = parsed["artifacts"]
        result["note"] = "case declared no output_contract; default structure provided"
    result["requires_agent_fields"] = requires
    note("contract fields requiring agent reasoning: %s" % requires)
    # copy inspectable artifacts to output
    import shutil
    for name in ("parsed.json", "document.md", "anchors.jsonl",
                 "self_check.json", "summary.json"):
        src = os.path.join(parse_out, name)
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(args.out, name))
    for name in os.listdir(parse_out):
        if name.endswith(".png"):
            shutil.copyfile(os.path.join(parse_out, name), os.path.join(args.out, name))
    # first-page preview for visual inspection
    try:
        fitz = sp._fitz()
        d = fitz.open(pdf)
        pix = d[0].get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
        pix.save(os.path.join(args.out, "preview-page-0001.png"))
        d.close()
        note("page-1 preview rendered")
    except Exception as e:
        note("preview render failed: %s" % e)
    _write(args.out, result, log)
    note("result.json written; status=%s" % result["status"])
    return 0 if result["status"] in ("success", "partial") else 1


def _write(out, result, log):
    result["run"]["total_seconds"] = round(time.time() - result["run"]["started_at_epoch"], 3)
    with open(os.path.join(out, "result.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "run.log"), "w", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")
    print(json.dumps({"status": result["status"],
                      "requires_agent_fields": result.get("requires_agent_fields", []),
                      "out": out}, ensure_ascii=False))


if __name__ == "__main__":
    main()

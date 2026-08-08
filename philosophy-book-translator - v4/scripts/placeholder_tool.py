#!/usr/bin/env python3
"""
placeholder_tool.py — 哲学翻译占位掩码工具（参考实现，v0.1.0）

用法:
  python placeholder_tool.py extract --input book.pdf --output book.txt
  python placeholder_tool.py mask    --input text.txt [--glossary keep_original.txt] [--output masked.txt --mapping placeholders.json]
  python placeholder_tool.py restore --mapping placeholders.json --input final.md --output restored.md
  python placeholder_tool.py verify  --mapping placeholders.json --input final.md

说明:
  - 这是「掩码机制重映射」的参考实现：保护 外文原词/引文/人名/书名/章节引用/数字。
  - 启发式识别，非完美；主流程仍以 LLM 遵循 refs/foreign-term-preservation.md 规则 + 人工复核为准。
  - 希腊/拉丁/德文原词的完美识别依赖 PDF 斜体信息；纯文本场景靠术语库 keep_original + 常见原词表。
"""

import argparse
import json
import re
import sys
from pathlib import Path

# --- 常见哲学家人名（用于 <NAME_N> 识别）---
PHILOSOPHERS = {
    "Kant", "Hegel", "Nietzsche", "Heidegger", "Plato", "Aristotle", "Hume",
    "Locke", "Berkeley", "Leibniz", "Spinoza", "Descartes", "Husserl",
    "Wittgenstein", "Rawls", "Arendt", "Foucault", "Derrida", "Habermas",
    "Marx", "Mill", "Hobbes", "Rousseau", "Searle", "Putnam", "Kripke",
    "Quine", "Davidson", "Rorty", "Nagel", "Williams", "MacIntyre",
    "Nussbaum", "Sandel", "Nozick", "Dennett", "Chalmers", "Socrates",
    "Augustine", "Aquinas", "Anselm", "Frege", "Russell", "Moore", "Austin",
    "Grice", "Anscombe", "Foot", "Singer", "Habermas", "Gadamer", "Adorno",
    "Sartre", "Merleau-Ponty", "Levinas", "Deleuze", "Lyotard", "Baudrillard",
}

# --- 常见希腊语/拉丁语原词（用于 <TERM_N> 识别，可扩充）---
FOREIGN_LEMMAS = {
    # 希腊
    "archē", "aletheia", "eidos", "nous", "logos", "physis", "psyche",
    "ousia", "hyle", "morphe", "energeia", "dynamis", "entelecheia", "telos",
    "aretē", "eudaimonia", "praxis", "poiesis", "theoria", "aporia", "doxa",
    "episteme", "phronesis", "sophia", "katharsis", "ethos", "epochē",
    "noesis", "noema", "pathos", "thumos", "bios", "zoe", "kairos", "polis",
    # 拉丁
    "esse", "ens", "causa sui", "a priori", "a posteriori", "ad infinitum",
    "per se", "qua", "sui generis", "summum bonum", "tabula rasa", "ex nihilo",
    "in re", "ante rem", "de dicto", "de re", "modus ponens", "modus tollens",
    "reductio", "ipse dixit", "prima facie", "cogito", "cogito ergo sum",
    # 德语（若书中保留原词）
    "Dasein", "Geist", "Sein", "Seiende", "Wesen", "Erscheinung", "Begriff",
    "Vernunft", "Verstand", "Urteil", "Vorstellung", "Anschauung", "Grund",
    "Aufhebung", "Sittlichkeit", "Moralität", "Freiheit", "Notwendigkeit",
    "Wille", "Vorurteil", "Lebenswelt", "Sorge", "Geworfenheit", "Angst",
    "Zeitlichkeit", "Existenz", "Mitsein", "Befindlichkeit", "Verstehen",
    "Zuhandenheit", "Vorhandenheit", "Ding an sich",
}

PLACEHOLDER_KINDS = {
    "QUOTE": (r'"[^"\n]+"|“[^”\n]+”|‘[^’\n]+’'),
    "CITE": (r'§\s?\d+\.?\d*|p\.\s?\d+(\s*[-–]\s*\d+)?|pp\.\s?\d+|'
             r'ch\.\s?\d+|vol\.\s?\d+|B\s\d+|A\s\d+|CPR\sB\s\d+'),
    "NUM": (r'\b\d+(?:\.\d+)?\b'),
}

LATIN_GREEK_TOKEN = re.compile(r'^[a-zà-ÿēīōūā][a-zà-ÿēīōūā\-]*$')


def mask_text(text, keep_original=None):
    """按顺序掩码：引文 → 章节引用 → 人名/书名/原词 → 数字。返回 (masked, mapping)。"""
    keep_original = keep_original or []
    mapping = {}
    counters = {k: 0 for k in ("TERM", "QUOTE", "NAME", "TITLE", "CITE", "NUM")}

    def _replace(counter_key, kind_key):
        def repl(m):
            counters[counter_key] += 1
            tag = f"<{counter_key}_{counters[counter_key]}>"
            mapping[tag] = m.group(0)
            return tag
        return repl

    masked = text

    # 1. 引文（最优先，避免嵌套误伤）
    masked = re.sub(PLACEHOLDER_KINDS["QUOTE"], _replace("QUOTE", "quote"), masked)

    # 2. 章节/页码引用
    masked = re.sub(PLACEHOLDER_KINDS["CITE"], _replace("CITE", "cite"), masked)

    # 3. 书名（斜体标记 *Title* / _Title_，含多词）
    masked = re.sub(r'\*[A-Z][^*\n]{1,60}\*|\bthe\s+[A-Z][a-z]+\s+[A-Z][a-z]+', _replace("TITLE", "title"), masked)

    # 4. 人名（术语库 keep_original + 哲学家表 + 大写专名启发式）
    names = sorted(set(PHILOSOPHERS) | set(keep_original), key=len, reverse=True)
    for n in names:
        masked = re.sub(rf'\b{re.escape(n)}\b', _replace("NAME", "name"), masked)

    # 5. 外文原词（术语库 keep_original 的非人名项 + 常见原词表 + 斜体单字）
    for lemma in sorted(set(FOREIGN_LEMMAS) | set(keep_original), key=len, reverse=True):
        if lemma in set(names):
            continue
        masked = re.sub(rf'\b{re.escape(lemma)}\b', _replace("TERM", "term"), masked)

    # 6. 数字
    masked = re.sub(PLACEHOLDER_KINDS["NUM"], _replace("NUM", "num"), masked)

    return masked, mapping


def restore_text(masked, mapping):
    out = masked
    for tag, content in sorted(mapping.items(), key=lambda kv: -len(kv[0])):
        out = out.replace(tag, content)
    return out


def verify(masked, mapping, quote_translate=False):
    """校验：所有占位符都在译文中且可还原；占位符没有被翻译/改写。

    quote_translate=True（★v4 off/auto 模式，引文直接翻译为中文）时：
      - QUOTE 类占位符豁免 missing——引文已被中文译文替换是预期行为；
      - 但译文不得残留 <QUOTE_N> 占位符（残留 = 引文未译 = FAIL）；
      - 译文不得原样残留英文引文原文（mapping 中 QUOTE 值出现在译文 = 引文未译残留 = FAIL）。
    """
    missing = [t for t in mapping if t not in masked]
    leaks = []
    for tag, content in mapping.items():
        # 占位符存在但内容出现在译文中（说明占位符被"解读"过）→ 需人工看
        if content in masked.replace(tag, ""):
            leaks.append(tag)

    quote_untranslated = []
    if quote_translate:
        quote_tags = [t for t in mapping if t.startswith("<QUOTE")]
        # 残留占位符 = 引文没被译出
        quote_untranslated = [t for t in quote_tags if t in masked]
        # 英文引文原文残留在译文中（且不是占位符还原产物）= 引文未译
        for t in quote_tags:
            content = mapping[t]
            if content in masked.replace(t, ""):
                quote_untranslated.append(f"{t}（原文残留）")
        quote_untranslated = sorted(set(quote_untranslated))
        missing = [t for t in missing if not t.startswith("<QUOTE")]

    return {
        "missing": missing,
        "leaks": leaks,
        "quote_untranslated": quote_untranslated,
        "quote_translate_ok": quote_translate and not quote_untranslated,
    }


def extract_pdf(input_path, output_path):
    """PDF 文本层提取（纯标准库参考实现；生产环境建议 pdfplumber/pypdf）。"""
    try:
        from pypdf import PdfReader
    except ImportError:
        sys.exit("需要 pypdf：pip install pypdf（或用带文本层的 txt/md 输入）")
    reader = PdfReader(input_path)
    with open(output_path, "w", encoding="utf-8") as f:
        for i, page in enumerate(reader.pages, 1):
            f.write(f"\f=== PAGE {i} ===\n")
            f.write(page.extract_text() or "")
    print(f"extracted {len(reader.pages)} pages -> {output_path}")


def main():
    ap = argparse.ArgumentParser(description="哲学翻译占位掩码工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("extract")
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)

    p = sub.add_parser("mask")
    p.add_argument("--input", required=True)
    p.add_argument("--glossary", help="keep_original 列表文件（每行一个词）")
    p.add_argument("--output", default="masked.txt")
    p.add_argument("--mapping", default="placeholders.json")

    p = sub.add_parser("restore")
    p.add_argument("--mapping", required=True)
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)

    p = sub.add_parser("verify")
    p.add_argument("--mapping", required=True)
    p.add_argument("--input", required=True)
    p.add_argument("--quote-translate", action="store_true",
                   help="★v4 off/auto 模式（引文直接翻译为中文）：QUOTE 占位符豁免 missing，但残留 <QUOTE_N> 或英文引文原文 = 引文未译 FAIL")

    args = ap.parse_args()

    if args.cmd == "extract":
        extract_pdf(args.input, args.output)
        return

    if args.cmd == "mask":
        text = Path(args.input).read_text(encoding="utf-8")
        keep = []
        if args.glossary:
            keep = [ln.strip() for ln in Path(args.glossary).read_text(encoding="utf-8").splitlines() if ln.strip()]
        masked, mapping = mask_text(text, keep_original=keep)
        Path(args.output).write_text(masked, encoding="utf-8")
        Path(args.mapping).write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"masked {len(mapping)} placeholders -> {args.output}, mapping -> {args.mapping}")
        return

    mapping = json.loads(Path(args.mapping).read_text(encoding="utf-8"))
    text = Path(args.input).read_text(encoding="utf-8")

    if args.cmd == "restore":
        restored = restore_text(text, mapping)
        Path(args.output).write_text(restored, encoding="utf-8")
        print(f"restored -> {args.output}")
        return

    if args.cmd == "verify":
        res = verify(text, mapping, quote_translate=getattr(args, "quote_translate", False))
        if res["quote_untranslated"]:
            print(f"FAIL: 引文未翻译（quote_translate 模式，引文必须直接译成中文）: {res['quote_untranslated']}")
            sys.exit(1)
        if res["missing"]:
            print(f"FAIL: 缺失占位符（被翻译/删除）: {res['missing']}")
            sys.exit(1)
        if res["leaks"]:
            print(f"WARN: 原内容疑似出现在译文中: {res['leaks']}")
        print("OK: 全部占位符保留" + ("，引文已全部译出" if res["quote_translate_ok"] else ""))
        return


if __name__ == "__main__":
    main()

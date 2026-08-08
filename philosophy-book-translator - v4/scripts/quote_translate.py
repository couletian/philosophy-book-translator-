#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
quote_translate.py — 长书引文批量翻译工具（v0.3.0 · ★v4 可选策略工具 · v0.4.1 语义更新）

背景（v0.3.0 新增，★v4 修正定位）：
  《Action, Emotion and Will》全书翻译实践中发现：三步翻译完成后，译文保留了
  上千条英文引文未翻译（用户查验时提出）。v3 曾把"引文双语"设为强制规则
  （SKILL.md 核心原则 3.5），实战对比发现这会推高括号率 +153%、引号率 +46%，
  机械改写文风指纹。★v4 将引文双语改为可选参数 quote_bilingual（off/on/auto）；
  **v0.4.1 定稿：默认 off = 引文直接严格依据原文翻译为中文**——引文在翻译时
  直接译出（QUOTE 占位符被中文译文替换，不还原英文原文，见 SKILL.md 3.5）。
  因此本脚本的适用场景：
  ① quote_bilingual=on（双语对照）——提取全部 <QUOTE_N> 唯一引文 → 生成翻译映射
     JSON → 插入（译文）→ 校验；
  ② auto 触发（查验点用户要求双语后补原文/译文）；
  ③ 旧产物批量补译（v0.4.1 之前的版本，引文已还原为英文原文且未翻译）。

  Step A  extract —— 提取全部 <QUOTE_N> 唯一引文 → 生成待翻译清单
  Step B  apply   —— 读取翻译映射 JSON（{原文引文: 中文译文}）→ 在每章
                     03-chN-polished.md 的每个 <QUOTE_N> 后插入（译文）→
                     重新 verify + restore
  Step C  verify  —— 扫描译文，报告仍无译文括注的 <QUOTE_N>

用法：
  python quote_translate.py extract  --dir <输出目录> [--out quotes_all.txt]
  python quote_translate.py apply    --dir <输出目录> --translations trans.json
  python quote_translate.py verify   --dir <输出目录>

注意：quote_bilingual=off（默认）**不需要本脚本**——引文在翻译时已直接译成中文，
QUOTE 占位符被译文替换（引文翻译覆盖率用 `placeholder_tool.py verify --quote-translate` 校验）；
本脚本用于 on 模式（双语对照）、auto 触发与旧产物补译。

注意事项（实战踩坑记录）：
  1. 翻译映射的 key 必须与 placeholders.json 中的引文原文**逐字符一致**
     （含弯引号 “ ” ‘ ’ 与省略号 …）；不一致则无法命中。
  2. 外文原词引文（法语/拉丁/德语，如 pensées、Sensus in actu、Angst）译文
     只给译意，**不得**在译意中重复原词（禁止 （pensées（思想））双重括注）。
  3. 引文后紧跟的原文出处括注（(Op. cit., 28) 等）是学术引注不变量，
     apply 时**保留在译文括注之后**：<QUOTE_1>（"译文"）（Op. cit., <NUM_6>）。
  4. 嵌套引文（引文内套引文）占位符必须保留：<QUOTE_1>（外层译文）（<QUOTE_2>（内层译文））。
  5. apply 前自动清理占位符后**已存在**的括注，避免重复插入——
     但会保留掩码文本中紧跟引文的权威出处括注（基于 masked 文本重建）。
  6. 不得使用反斜杠式正则批量删除"引文后所有括注"——会误删嵌套引文
     占位符（实战中 <QUOTE_66>/<QUOTE_68> 被误删两次）。所有结构操作
     必须基于 masked 文本（含占位符）而非还原后文本。
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).parent / "placeholder_tool.py"


def collect_quotes(workdir):
    """遍历目录下所有 *.placeholders.json，收集唯一引文及其出现位置。"""
    quotes = {}  # {引文原文: [（章节, 占位符）, ...]}
    for mp in sorted(Path(workdir).glob("*.placeholders.json")):
        tag = mp.name.replace(".placeholders.json", "")
        data = json.loads(mp.read_text(encoding="utf-8"))
        for k, v in data.items():
            if k.startswith("<QUOTE"):
                quotes.setdefault(v, []).append(f"{tag}:{k}")
    return quotes


def cmd_extract(args):
    quotes = collect_quotes(args.dir)
    out = Path(args.out)
    with out.open("w", encoding="utf-8") as f:
        for i, q in enumerate(quotes, 1):
            f.write(f"[{i}] {q}\n")
    total = sum(len(v) for v in quotes.values())
    print(f"唯一引文: {len(quotes)} 条，总出现: {total} 次 -> {out}")
    print("翻译映射格式（JSON）：{\"原文引文\": \"中文译文\"}")


def extract_paren_after(masked, pos):
    """在 masked 文本中，从 pos（占位符后）开始提取紧跟的平衡括注。"""
    j = pos
    while j < len(masked) and masked[j] in " \t":
        j += 1
    if j >= len(masked) or masked[j] not in "(\uff08":
        return None
    open_ch, close_ch = masked[j], (")" if masked[j] == "(" else "\uff09")
    depth, k, in_quote = 0, j, None
    while k < len(masked):
        c = masked[k]
        if in_quote:
            if c == in_quote:
                in_quote = None
        else:
            if c in '"\u201c\u2018':
                in_quote = c
            elif c == open_ch:
                depth += 1
            elif c == close_ch:
                depth -= 1
                if depth == 0:
                    break
        k += 1
    return masked[j:k + 1]


def cmd_apply(args):
    workdir = Path(args.dir)
    trans = json.loads(Path(args.translations).read_text(encoding="utf-8"))
    print(f"翻译映射: {len(trans)} 条")

    for mp in sorted(workdir.glob("*.placeholders.json")):
        tag = mp.name.replace(".placeholders.json", "")
        pol = workdir / f"03-{tag}-polished.md"
        if not pol.exists():
            continue
        masked_path = workdir / f"masked_{tag}.txt"
        masked = masked_path.read_text(encoding="utf-8") if masked_path.exists() else None
        data = json.loads(mp.read_text(encoding="utf-8"))
        txt = pol.read_text(encoding="utf-8")

        quote_keys = sorted((k for k in data if k.startswith("<QUOTE")),
                            key=lambda x: int(x.split("_")[1].rstrip(">")))

        # 1) 清理占位符后已插入的译文括注（避免重复），保留 masked 中的权威出处括注
        for k in quote_keys:
            pat = re.compile(re.escape(k) + r"\s*（[^）]*）")
            while True:
                m = pat.search(txt)
                if not m:
                    break
                txt = txt[:m.start()] + k + txt[m.end():]
            pat2 = re.compile(re.escape(k) + r"\s*\([^()]*\)")
            while True:
                m = pat2.search(txt)
                if not m:
                    break
                txt = txt[:m.start()] + k + txt[m.end():]

        # 2) 插入译文
        inserted = 0
        for k in quote_keys:
            v = data[k]
            if v in trans and k in txt:
                txt = txt.replace(k, k + "（" + trans[v] + "）", 1)
                inserted += 1
            elif k in txt:
                print(f"  ! [{tag}] {k} 无译文映射: {v[:50]}...")

        # 3) 从 masked 文本重建紧跟引文的权威出处括注（追加在译文后）
        if masked is not None:
            for k in quote_keys:
                i = masked.find(k)
                if i < 0:
                    continue
                ann = extract_paren_after(masked, i + len(k))
                if not ann:
                    continue
                pat = re.compile(re.escape(k) + r"（[^）]*）")
                m = pat.search(txt)
                if m:
                    txt = txt[:m.end()] + ann + txt[m.end():]

        pol.write_text(txt, encoding="utf-8")
        print(f"[{tag}] 插入译文 {inserted} 处")

        # 4) verify + restore
        subprocess.run([sys.executable, str(TOOL), "verify",
                        "--mapping", str(mp), "--input", str(pol)], check=False)
        subprocess.run([sys.executable, str(TOOL), "restore",
                        "--mapping", str(mp), "--input", str(pol),
                        "--output", str(workdir / f"03-{tag}-restored.md")], check=False)
    print("apply 完成。请复核 verify 输出（无 FAIL）与 restored 残留（应为 0）。")


def cmd_verify(args):
    """报告仍无译文括注的 <QUOTE_N>。"""
    workdir = Path(args.dir)
    for mp in sorted(workdir.glob("*.placeholders.json")):
        tag = mp.name.replace(".placeholders.json", "")
        pol = workdir / f"03-{tag}-polished.md"
        if not pol.exists():
            continue
        txt = pol.read_text(encoding="utf-8")
        no_ann = re.findall(r"<QUOTE_\d+>(?!（)", txt)
        if no_ann:
            print(f"[{tag}] 无译文括注的占位符: {len(no_ann)} 处")
            for x in no_ann[:10]:
                print(f"    {x}")
        else:
            print(f"[{tag}] 全部 <QUOTE_N> 均带译文括注 ✓")


def main():
    ap = argparse.ArgumentParser(description="引文批量翻译工具（v0.3.0）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("extract")
    p.add_argument("--dir", required=True, help="philosophy-translation-output/{book}/ 目录")
    p.add_argument("--out", default="quotes_all.txt")
    p = sub.add_parser("apply")
    p.add_argument("--dir", required=True)
    p.add_argument("--translations", required=True, help="翻译映射 JSON 文件")
    p = sub.add_parser("verify")
    p.add_argument("--dir", required=True)
    args = ap.parse_args()
    {"extract": cmd_extract, "apply": cmd_apply, "verify": cmd_verify}[args.cmd](args)


if __name__ == "__main__":
    main()

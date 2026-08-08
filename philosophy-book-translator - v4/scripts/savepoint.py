#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
savepoint.py — 长书翻译断点存档工具（v0.3.1）

背景（v0.3.1 新增）：
  无人值守续接机制从"每轮一章"升级为"持续翻译直到全书完成"。每轮结束时
  （上下文空间不足时）需要把断点信息落盘，下一轮从断点无缝接力。
  本脚本负责 savepoint.json 的保存 / 读取 / 清除。

用法：
  python savepoint.py save   --dir <输出目录> [--next chN] [--done ch1,ch2,...]
  python savepoint.py show   --dir <输出目录>
  python savepoint.py clear  --dir <输出目录>

savepoint.json 结构：
  {
    "book": "action-emotion-will",
    "next_chapter": "ch5",              # 下一待译章节（无则 null = 全书完成）
    "done": ["preface1","preface2","ch1","ch2","ch3","ch4"],  # 已完成章节
    "saved_at": "2026-08-08T20:45:00+08:00",
    "round": 3
  }

断点接力规则：
  - 下一轮开始：若 savepoint.json 存在 → 读取 next_chapter 与 done，直接从断点续接；
    续接成功后 clear。
  - 不得重新翻译 done 中已列出的章节。
  - save 前自动扫描输出目录中的 03-chN-polished.md 同步 done 列表（防止遗漏）。
"""
import argparse
import datetime
import glob
import json
import os
import re
from pathlib import Path

CHAPTER_RE = re.compile(r"^03-(preface\d|ch\d+)-polished\.md$")


def scan_done(workdir):
    """扫描输出目录，返回已完成章节列表（有 03-chN-polished.md 者）。"""
    done = []
    for f in sorted(glob.glob(str(Path(workdir) / "03-*-polished.md"))):
        m = CHAPTER_RE.match(os.path.basename(f))
        if m:
            done.append(m.group(1))
    return done


def find_next(done, all_chapters):
    """按给定章节顺序找出第一个未完成的章节。"""
    for ch in all_chapters:
        if ch not in done:
            return ch
    return None


def cmd_save(args):
    workdir = Path(args.dir)
    done = scan_done(workdir)
    if args.done:
        done = [x.strip() for x in args.done.split(",") if x.strip()]
    # 去重保序
    done = list(dict.fromkeys(done))
    all_ch = args.all_chapters.split(",") if args.all_chapters else []
    next_ch = args.next or (find_next(done, all_ch) if all_ch else None)
    sp = {
        "book": args.book or Path(workdir).name,
        "next_chapter": next_ch,
        "done": done,
        "saved_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "round": args.round or 1,
    }
    out = workdir / "savepoint.json"
    out.write_text(json.dumps(sp, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"断点已保存 -> {out}")
    print(f"  已完成: {len(done)} 章: {', '.join(done)}")
    print(f"  下一章: {next_ch or '（无，全书完成）'}")


def cmd_show(args):
    sp_path = Path(args.dir) / "savepoint.json"
    if not sp_path.exists():
        print("无 savepoint.json（无断点或已续接完成）")
        return
    sp = json.loads(sp_path.read_text(encoding="utf-8"))
    if sp.get("cleared"):
        print("savepoint.json 已标记清除（上一轮已续接完成，无待续断点）")
        return
    print(json.dumps(sp, ensure_ascii=False, indent=2))


def cmd_clear(args):
    """清除断点。兼容沙箱环境（回收站不可用时退化为置空标记）。"""
    sp_path = Path(args.dir) / "savepoint.json"
    if not sp_path.exists():
        print("无 savepoint.json 可清除")
        return
    try:
        sp_path.unlink()
        print("savepoint.json 已清除（断点续接完成）")
    except OSError:
        # 沙箱回收站不可用等场景：写入"已续接"空标记，等效清除
        sp_path.write_text(
            json.dumps({"cleared": True, "cleared_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds")},
                       ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print("savepoint.json 已标记清除（断点续接完成；文件保留为空标记）")


def main():
    ap = argparse.ArgumentParser(description="长书翻译断点存档工具（v0.3.1）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("save")
    p.add_argument("--dir", required=True, help="philosophy-translation-output/{book}/ 目录")
    p.add_argument("--next", help="下一待译章节（如 ch5）；缺省自动扫描")
    p.add_argument("--done", help="已完成章节逗号列表（可选，缺省自动扫描 polished 文件）")
    p.add_argument("--all-chapters", help="全书章节顺序逗号列表（如 preface1,preface2,ch1,...）用于自动推断 next")
    p.add_argument("--book", help="书名标识（缺省取目录名）")
    p.add_argument("--round", type=int, help="轮次号")
    p = sub.add_parser("show")
    p.add_argument("--dir", required=True)
    p = sub.add_parser("clear")
    p.add_argument("--dir", required=True)
    args = ap.parse_args()
    {"save": cmd_save, "show": cmd_show, "clear": cmd_clear}[args.cmd](args)


if __name__ == "__main__":
    main()

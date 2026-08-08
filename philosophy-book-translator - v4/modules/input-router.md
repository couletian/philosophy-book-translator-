# 输入路由模块

将用户输入分流到对应解析路径，统一产出**章节切片 + Provenance + 占位掩码**给三步翻译消费。

> **与 academic-translation 的差异**：原版路由面向 PDF/arXiv/LaTeX（公式论文）；本版面向**书籍/长文**（text / markdown / pdf），占位掩码对象从「LaTeX 公式/引用」换成「外文原词/引文/人名/书名/页码」。

## 路由表

| 输入类型 | 识别信号 | 解析路径 |
|---|---|---|
| **粘贴文本** | 字符串，无文件路径 | 段落切片 + 段落序号 Provenance |
| **Markdown / txt** | 以 `.md` `.txt` `.markdown` 结尾 | 按 ATX 标题（`#`/`##`）切章、双换行切段 |
| **PDF** | 以 `.pdf` 结尾 | 文本层提取（`scripts/placeholder_tool.py extract`）→ 段落切片 |

## 输出统一 schema（章节切片）

```yaml
book_meta:
  source_type: "text" | "markdown" | "pdf"
  source_path: "/abs/path" | "paste" | "paste-hash"
  book_slug: "kant-cpr"          # 用于输出目录命名
  language_detected: "en" | "zh" | "mixed"
  total_segments: 47
  pdf_pages: 300                 # 仅 PDF
  has_foreign_lemmas: true       # 是否含希腊/拉丁/德文原词（决定占位严格度）

segments:
  - segment_id: "§2-p3"
    section_path: ["2", "On the Concept of Being"]
    page_range: [41, 41]         # PDF 页码；非 PDF 为 null
    char_range: [5200, 5687]     # 在原文中的字符偏移
    paragraph_kind: "definition" | "argument" | "exegesis" | "critique" | "transition" | "quote" | "list_item"
    raw_text: "To be is to be perceived."
    preserved_tokens:            # 占位保护对象（哲学版不变量）
      foreign_lemmas: ["esse", "ens"]
      quotes: ["\"esse est percipi\""]
      names: ["Berkeley"]
      titles: ["Principles of Human Knowledge"]
      cites: ["§3", "p. 41"]
      numbers: ["41", "1710"]
    masked_text: "To be is to be perceived. <QUOTE_1> <NAME_1>"
```

> `masked_text` 是关键设计：送给翻译模型的版本把不变量替换为 `<TERM_1>` `<QUOTE_1>` `<NAME_1>` `<TITLE_1>` `<CITE_1>` `<NUM_1>` 占位符。Step 3 完成后用 `scripts/placeholder_tool.py restore` 还原，**保证一字不改**。

## 文本 / Markdown 解析路径

```python
import re

def parse_text(text, is_markdown=False):
    segments = []
    section = ["", ""]
    if is_markdown:
        lines = text.splitlines()
        for ln in lines:
            m = re.match(r'^(#{1,3})\s+(.*)$', ln)
            if m:
                section = [m.group(1), m.group(2).strip()]
    # 按双换行分段
    paras = re.split(r'\n\s*\n', text)
    for i, p in enumerate(paras, 1):
        if len(p.strip()) < 30:
            continue
        segments.append({
            "segment_id": f"§{section[0]}-p{i}",
            "section_path": section,
            "paragraph_kind": classify(p),
            "raw_text": p.strip(),
        })
    return segments

def classify(para):
    # 段落类型判断：定义 / 论证 / 注疏 / 反驳 / 过渡 / 引文 / 列表
    if para.startswith(("Definition", "定义", "By '", "By “")):
        return "definition"
    if para.startswith(("However", "But", "Yet", "Objection", "One might")):
        return "critique"
    if para.startswith(("In this chapter", "In what follows", "We now", "Next")):
        return "transition"
    if re.match(r'^["“\'‘]', para):
        return "quote"
    return "argument"   # 默认按论证推进段处理
```

## PDF 解析路径

```bash
python scripts/placeholder_tool.py extract --input book.pdf --output book.txt
```

提取后按文本路径切段；`page_range` 通过页间分隔符（`\f`）推断。

**章节检测启发式**（书的结构与论文不同）：
- 行首匹配 `^(Chapter|Part|Preface|Introduction|Conclusion)\b` 或 `^(序|导论|第一章)\b` → 章节标题
- 行首匹配 `^\d+(\.\d+)*\s+[A-Z]` → 编号章节（`2. On the Concept of Being`）
- 全大写短行 → 可能是标题 / 引文出处

## 占位掩码（哲学版不变量）

掩码调用 `scripts/placeholder_tool.py mask`，识别规则详见 [refs/foreign-term-preservation.md](../refs/foreign-term-preservation.md)。核心对象与占位符：

| 不变量 | 占位符 | 示例 |
|---|---|---|
| 希腊/拉丁/德文原词（斜体或书内原文括注） | `<TERM_N>` | esse, ens, Dasein, Geist |
| 引文（引号内，含出处） | `<QUOTE_N>` | "esse est percipi" |
| 人名 | `<NAME_N>` | Berkeley, Nietzsche |
| 书名 / 作品名 | `<TITLE_N>` | *Critique of Pure Reason* |
| 章节/页码引用 | `<CITE_N>` | §3, p. 41, ch. 2 |
| 数字（年代/页码/编号） | `<NUM_N>` | 1710, 41 |

**送翻译模型的就是 `masked_text`**——模型看不到原词/人名/书名/页码 → 不可能改动它们（TERM/NAME/TITLE/CITE/NUM 是不变量）。**引文例外（★v4）**：`<QUOTE_N>` 在翻译阶段按 `quote_bilingual` 处理——默认 off 直接严格依据原文翻译为中文（占位符被中文译文替换，不还原英文原文）；on 模式保留并后跟译文。Step 3 完成后对不变量部分还原。

> ⚠️ **v3 提示**：`masked_text` 供 Step 1/2/3 使用；**S0 行文风格分析必须用 `raw_text`（掩码前文本）**——占位符会扭曲引文密度、外文原词密度等关键风格信号。因此路由 schema 中 `raw_text` 是 S0 的强制输入，不可省略。

## 输入路由完成后的下一步

1. **（v3）先做 S0 行文风格分析**：把 `book_meta` + 各段 `raw_text`（长书取第 1 章全量 + 中段抽样）交给 [style-profiling.md](style-profiling.md) → 产出 `00-style-profile.md`（Style Profile，含词汇层适配清单 ★v4）；
2. 再把统一 schema（`segments[]`，含 `masked_text`）+ Style Profile 交给 [three-step-translation.md](three-step-translation.md) 的 Step 1 直译入口；
3. **（★v4）三步完成后做 S4 译文风格审校**：还原后的译文交给 [style-profiling.md](style-profiling.md) §六·S4 → 产出 `05-style-review.md`（二次画像对比 + 回改），再进入查验点。

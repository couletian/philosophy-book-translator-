# 外文原词 / 引文 / 人名保留规则（哲学版不变量）

> **本文件替代 academic-translation 的 formula-preservation.md**：原版保护「LaTeX 公式/引用键」，本版保护**哲学文本中不存在译法、或译了会丢失论证含义的元素**。

## 为什么哲学文本需要"不变量"

| 对象 | 为什么不能翻 | 翻了会怎样 |
|---|---|---|
| **希腊/拉丁/德文原词**（esse, ens, eidos, Dasein, Geist…）| 原词本身就是论据——哲学书常靠原词的词源、多义性论证 | 译文读者失去原文线索，无法查证；论证断裂 |
| **引文**（含出处）| 引文是作者对他人文本的引用，是文本事实 | 转译引文 = 二次失真；读者无法对照原文 |
| **人名** | 专有名词 | 音译会引入歧义（同一作者不同译名） |
| **书名 / 作品名** | 作品身份标识 | 读者无法检索；正文一般保留原文或"译名（原文）" |
| **页码 / 章节引用** | 数据事实 | 改动即误导读者去错误位置 |
| **数字**（年代、版本号）| 数据事实 | 改动即错 |

## 掩码机制（继承 academic-translation 的占位符设计）

```
原文：Berkeley argued that "esse est percipi", and in the Principles of
      Human Knowledge (1710) he developed this thesis. (§2, p. 41)

掩码：<NAME_1> argued that <QUOTE_1>, and in <TITLE_1> (<NUM_1>)
      he developed this thesis. (<CITE_1>)

还原：Berkeley argued that "esse est percipi", and in the Principles of
      Human Knowledge (1710) he developed this thesis. (§2, p. 41)
```

模型在 Step 1-3 全程只见占位符，**不可能**改动不变量；Step 3 完成后 `scripts/placeholder_tool.py restore` 还原。

## 识别规则（掩码时按顺序匹配）

1. **引文**：`"..."` / `'...'` / `「...」` 内整段 → `<QUOTE_N>`；引文后紧跟的出处（`(Kant, CPR B 265)`）一并掩码
2. **斜体外文原词**：`*word*` / `_word_` / PDF 斜体段 → 若命中术语库 `keep_original` 或非英文字母串（希腊转写/拉丁/德文）→ `<TERM_N>`
3. **书名**：`*Title*`（斜体且首字母大写多词）→ `<TITLE_N>`；或明确书籍名（the *Critique*…）
4. **人名**：常见哲学家人名表（Kant, Hegel, Nietzsche, Heidegger, Plato, Aristotle, Hume, Locke, Berkeley, Leibniz, Spinoza, Descartes, Husserl, Wittgenstein, Rawls, Arendt, Foucault, Derrida, Habermas, Marx, Mill, Hobbes, Rousseau, Locke, Searle, Putnam, Kripke, Quine, Davidson, Rorty, Nagel, Williams, MacIntyre, Nussbaum, Sandel, Nozick, Dennett, Chalmers 等）+ 首字母大写非句首词 → `<NAME_N>`
5. **章节/页码引用**：`§\d+`、`p\.\s?\d+`、`pp\.`、`ch\.\s?\d+`、`vol\.`、`B \d+`（康德 A/B 版）→ `<CITE_N>`
6. **数字**：`\b\d+(\.\d+)?\b`（年代、页码、编号）→ `<NUM_N>`

> 术语库 `keep_original` 列出的词即使不是斜体也强制掩码（如用户要求 Dasein 保留原词）。

## 还原与校验

```bash
# 还原占位符
python scripts/placeholder_tool.py restore --mapping placeholders.json --input final.md

# 校验（Step 3 收尾必跑）
python scripts/placeholder_tool.py verify --mapping placeholders.json --input 03-step3-polished.md
```

`verify` 失败（占位符缺失 / 数字被改写 / 原词被翻译）→ **阻断输出**，回退 Step 2 重跑（最多 2 次），仍失败 → 标 `manual_review` 并列出具体失败 token。

## 特殊处理：引文的双语策略

- 正文中**引文原文**（作者引用的他人文本）翻译成中文，但原文保留在括号或脚注（默认：`quote_handling: translate_inline`，可在 user-glossary.yaml 覆盖）。
- **原词引文**（如拉丁文座右铭、希腊文断片）按 `<QUOTE_N>` 保留原文，正文只括注译意。
- 掩码阶段引文整体占位 → 翻译阶段在占位符后**追加**译文，如：`<QUOTE_1>（"存在即被感知"）`——占位符本身仍不动，还原后即得"原文+译文"。

## 底线

- 任何一步修改了不变量 = 视为翻译事故，必须阻断并回退。
- 还原后必须逐项核对 `placeholders.json` 中的每一项都回到原文。

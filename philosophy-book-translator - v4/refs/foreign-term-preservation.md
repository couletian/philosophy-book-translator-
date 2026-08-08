# 外文原词 / 引文 / 人名处理规则（哲学版不变量 + 引文策略）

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

## 特殊处理：引文策略（★v4 参数化 · 默认 off = 引文直接严格依据原文翻译为中文）

**所有引文必须翻译为中文，不得只保留原文**。实战（《Action, Emotion and Will》全书）教训：翻译完成后译文保留上千条英文引文未翻译，用户查验时必然提出。以下规则从 Step 1 起强制执行，按 `quote_bilingual` 参数（off/on/auto）决定是否保留英文原文：

- **英文引文**（作者引用的英文原句/短语/词）——**off（默认）**：直接严格依据原文翻译为中文，作为译文正文的有机部分（中文引号“ ”呈现），**QUOTE 占位符被中文译文替换、不还原英文原文**；**on（双语对照）**：翻译成中文 + 原文保留，格式 `原文（译文）`，翻译阶段在占位符后**追加**译文，如 `<QUOTE_1>（"存在即被感知"）`——还原后即得 `"esse est percipi"（"存在即被感知"）`。
- **原词引文**（拉丁/希腊/德语座右铭、断片，如 `pensées`、`Sensus in actu`、`Angst`）：原词是论证要素，**保留原词 + 紧跟译意**，格式 `<QUOTE_1>（译意）`（off 模式也保留原词——座右铭/断片类引文按 keep_original 处理，不因默认"翻译"而丢失原词）；**禁止**在译意中重复原词（`（pensées（思想））` 双重括注 = 事故）。
- **嵌套引文**（引文内套引文）：内外层各自译成中文，保留嵌套结构（off 模式 `“外层译文『内层译文』”`；on 模式 `<QUOTE_1>（外层译文）（<QUOTE_2>（内层译文））`）。⚠️ 清理括注时不得误删内层占位符（实战中 `<QUOTE_66>`/`<QUOTE_68>` 被正则误删两次）。
- **出处括注保留**：引文后紧跟的原文出处括注（`(Op. cit., 28)`、`(Treatise II, 1, 2)`、`(Les Passions de l'Ame, 17–26)` 等）是学术引注不变量，必须**原样保留**在引文译文之后：off 模式 `“译文”（Op. cit., <NUM_6>）`；on 模式 `<QUOTE_1>（"译文"）（Op. cit., <NUM_6>）`。丢失出处 = 读者无法查证。
- **引文翻译要求**：严格依据原文——完整译出、不省略、不意译、不增删、不把引文改写成自己的话；引文是作者引用他人的文本，译文要与作者正文的语气区分（引号保留）。
- **长书批处理**：on 模式（双语对照）下，全书引文可达上千条，逐段翻译易遗漏。使用 `scripts/quote_translate.py`：`extract` 提取全部唯一引文 → 生成翻译映射 JSON（逐条译出，key 与占位符 JSON 中的引文原文**逐字符一致**，含弯引号与省略号）→ `apply` 自动插入译文并保留出处括注 → `verify` 复查无遗漏。off 模式（引文直接译出）用 `placeholder_tool.py verify --quote-translate` 校验覆盖率。
- 覆盖规则：**每一条**引文都必须有中文译文，不允许"短词不重要就不译"。引文翻译覆盖率必须 1.0。

## 占位符后括注禁令（v0.3.0 新增）

**禁止在占位符后添加与占位符还原值重复的括注**：

- ❌ `<NAME_1>（Wittgenstein）` → 还原后 `Wittgenstein（Wittgenstein）`（重复文本，事故）
- ❌ `<QUOTE_3>（"right"）` → 还原后 `"right"（"right"）`（重复，事故）
- ✅ 占位符还原后即原文本身，**无需再加与原文相同的括注**；可加的是**译文/译意**（与原文不同）
- ✅ 例外：外文原词首现允许 `原文 + 译意` 括注（如 `<NAME_67>（Unding，非物）`、`<TERM_1>（a priori，先天）`），keep_original 既定策略；但译意与原文必须不同

> 判断口诀：加括注前先问——"还原后会不会出现两个相同的词？"会 → 删。

## 底线

- 任何一步修改了不变量 = 视为翻译事故，必须阻断并回退。
- 还原后必须逐项核对 `placeholders.json` 中的每一项都回到原文。
- 引文未译 / 占位符后重复括注 / 出处括注丢失，三者都是"还原后可见"的事故，restore 后必须抽检。

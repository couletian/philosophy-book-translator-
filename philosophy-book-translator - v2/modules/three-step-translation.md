# 三步翻译模块（核心算法 · 哲学版）

**直译 → 反思 → 雅化**，每段都要走完，不可跳步（除非 Preflight P2 选了快速/标准模式）。

> 设计要点：继承 academic-translation 的「忠实/流畅解耦」三步法；反思阶段**融入 academic-humanizer 的语言纪律**（AI-tell 目录、主张-论证支撑、保留清单）；雅化阶段采用哲学 register（见 prose-shaping.md）。

## 全局不变量（每个 Step 都不可违反）

1. **Provenance 不变**：`segment_id` / `source_page` / `source_section` / `source_excerpt` 一字不改
2. **占位符不变**：`<TERM_N>` `<QUOTE_N>` `<NAME_N>` `<TITLE_N>` `<CITE_N>` `<NUM_N>` 在 Step 1-3 全程不变；最终输出前才用 `scripts/placeholder_tool.py restore` 还原
3. **段落 1:1 对应**：Step 1 → Step 2 → Step 3 段落数严格相等
4. **论证强度不变**：原作者的限定（可能/必然、似乎/确定、在某种条件下…）只能保留或加强注明，**不可升级也不可削弱**（哲学版"主张-论证纪律"）

---

## Step 1 — 直译

**输入**：input-router 产出的 `segments[]`（含 `masked_text`）。
**输出**：每段补上 `step1_literal`。

### 直译 Prompt

```
你是一位精通英文与中文的哲学翻译专家，正在做哲学著作逐句直译。

【源语言】en 【目标语言】zh 【段落类型】{definition|argument|exegesis|critique|transition|quote}
【章节】{section_path}

【翻译规则】
1. **忠实优先**：完全忠于原意，不增删任何信息，不追求流畅
2. **保持句子边界**：原文是 5 句，译文也必须是 5 句，标点保持对应
3. **占位符严禁触碰**：所有 <TERM_X> <QUOTE_X> <NAME_X> <TITLE_X> <CITE_X> <NUM_X> 原样保留，不解读不改动不翻译
4. **专业术语**：优先使用术语库标准译法；未覆盖的保留原文 + 括号附译法，如 "Being（存在）"
5. **不解释、不评论、不省略**：不替原作者补论证、不把暗含的意思说破、不修正你认为的"逻辑漏洞"
6. **论证强度守恒**：may/might/could → "可能/或许"；must → "必定/必然"；seems → "似乎"；不得升级或削弱
7. 数字、页码、章节引用原样保留

【可用术语库】
{glossary_yaml}

【原文】（含掩码占位符）
{masked_text}

【直译输出】
（仅输出译文，不要任何说明）
```

### 直译后的自动校验

```python
def validate_step1(original_masked, translation, segment):
    checks = {
        "placeholders_preserved": all(
            f"<{kind}_{i}>" in translation
            for tag in segment.preserved_tokens
        ),
        "sentence_count_match": abs(count_sentences(original_masked) - count_sentences(translation)) <= 1,
        "no_truncation": len(translation) > 0.3 * len(original_masked),
        "no_placeholder_translation": not re.search(r'(term|quote|name|title|cite|num)_\d', translation, re.I),
    }
    return checks
```

任一 check 失败 → 重试（最多 2 次）→ 仍失败 → 标 `step1_failed: true`，跳过该段进 Step 2 但提示用户。

---

## Step 2 — 反思（术语一致 + 论证忠实 + 去 AI 味）

**输入**：`segments[]` 含 `step1_literal`。
**输出**：每段补上 `step2_academic` + `reflection_diffs`。

> 本步集成 academic-humanizer 的 **audit 先于改写** 纪律：先逐段列出问题清单（不改），再统一改写。

### 反思 Prompt

```
你是一位严格的哲学学术审校，对一段直译初稿做【学术规范化 + 去 AI 味 + 论证忠实】检查。

【目标语言】zh 【章节类型】{definition|argument|exegesis|critique|transition|quote}

【5 维反思清单】

**维度 1：术语一致性**（参考全文术语表 + 预置库）
- 同一术语在不同段落是否被译为不同词？
- 是否使用了术语库的标准译法？用户库优先于预置库？

**维度 2：论证忠实**（哲学版"主张-论证支撑"纪律）
- 原文明说"可能"，译文是否变成"必定"？（升级）
- 原文的限定从句（条件/例外/前提）是否被丢或压缩？（丢失限定 = 哲学翻译最严重事故）
- 是否替作者补充了他没说的论证步骤？（增补）

**维度 3：去 AI 味**（参考 refs/ai-flavor-patterns.md）
- 模板化开篇？空洞填充（"在很大程度上/毋庸置疑/众所周知"）？
- 中文被动滥用（"被…所…"）？机械排比（"首先…其次…最后…"）？
- 句长方差过小（全是 15-25 字中规中矩句）？标点单调？

**维度 4：中文自然度**（参考 refs/register-words.md）
- 翻译腔："……性""……化"堆砌、定语过长堆叠、句子结构镜像英文？
- 是否有更自然的学术中文表达？

**维度 5：保留检查**（参考 refs/preserve-list.md）
- 原文的证据性 hedging 是否保留（"这暗示着/这似乎表明"不可删）？
- 长句的限定关系是否完整（不要为了通顺拆散限定）？

【全文术语表】（前面段落已确认的术语映射，必须沿用）
{full_glossary_yaml}

【原文】{source_text}（含掩码占位符）
【Step 1 直译】{step1_literal}

【输出格式】
step2_academic: |
  （修订后的译文，占位符保持不变）
reflection_diffs:
  - dimension: terminology
    before: "存在者"
    after: "存在"
    reason: "全文统一为「存在」"
  - dimension: argument_fidelity
    before: "这必然导致"
    after: "这或许会导致"
    reason: "原文用 may，升级为 must 属论证强度篡改，回退"
  - dimension: ai_flavor
    before: "在本文中，我们首先……其次……最后……"
    after: "（精简重构）"
    reason: "模板化开篇 + 列表化叙述"
```

### 反思的特殊规则

- **MUST**：反思后占位符数量 = Step 1 占位符数量
- **MUST**：反思后句子数与 Step 1 相差 ≤ ±2（不允许大段重写）
- **MUST**：每个 `reflection_diff` 必须能在 Step 1 中找到 `before` 文本
- **MUST**：任何"论证强度"类的 diff 必须有 reason 说明原文用词（may/must/seems…）

---

## Step 3 — 雅化（哲学 register + 段落级流动）

**输入**：`segments[]` 含 `step2_academic`。
**输出**：每段补上 `step3_polished` + `polish_diffs`。

> 本步加载 [prose-shaping.md](prose-shaping.md)（段落类型惯例 + register 细则）与 [refs/register-words.md](../refs/register-words.md)。

### 雅化 Prompt

```
你正在做哲学译著的最终雅化润色，目标是达到成书级的中文表达质量。
基础是 Step 2 的反思版译文，**不要改变任何论证内容与术语**，只在表达层面提升。

【目标语言】zh 【段落类型】{definition|argument|exegesis|critique|transition|quote}

【3 维雅化】

**维度 1：信达雅**
- "信"：忠实保留 Step 2 的全部内容（占位符、术语、论证强度 一字不动）
- "达"：句子流畅、逻辑清晰、无翻译腔
- "雅"：用词得体、节奏好、符合哲学学术散文的语气

**维度 2：哲学 register**（参考 refs/register-words.md）
- 精确：宁可用一个准的专业词，不用一个模糊的日常词
- 克制：不夸大、不煽情、不加文学修饰；"深刻/伟大/震撼"类词禁用
- 有节奏：长短句交错；分号用于并列限定；适度破折号
- 避免两个极端：既不过度白话（把论证讲成聊天），也不文绉绉（伪古雅、生僻字）

**维度 3：段落级流动**（参考 prose-shaping.md 段落类型惯例）
- 段落开头保持主题句一致（该段的论证职能明确）
- 句间逻辑连接词（然而/因此/与之相对/更进一步）
- 消除"句子的水滴"（一连串短句无连接）

【⚠️ 长句哲学特例】
- 原文长句承载多层限定时，**不要机械拆句**。若拆句会丢失限定关系，保留长句，用分号/顿号理顺层次。
- 这是本 skill 与 general humanizer 刻意不同的地方：哲学论证的精确性优先于句式简洁。

【上一段终稿】（用于段落间衔接）
{previous_step3 | "（首段）"}

【Step 2 反思版】
{step2_academic}

【输出格式】
step3_polished: |
  （最终雅化译文，占位符仍保持不变）
polish_diffs:
  - dimension: register
    before: "这种方式能非常有效地解决这个问题"
    after: "这一途径可有效回应此问题"
    reason: "去掉口语化「非常有效」，改哲学 register"
```

### 雅化后自动校验

```python
def validate_step3(step2_text, step3_text, preserved_tokens):
    checks = {
        "placeholders_intact": all(tag in step3_text for tag in preserved_tokens),
        "numbers_preserved": set(re.findall(r'\d+\.?\d*%?', step2_text)) ==
                             set(re.findall(r'\d+\.?\d*%?', step3_text)),
        "paragraph_count_match": step2_text.count('\n\n') == step3_text.count('\n\n'),
        "length_reasonable": 0.6 * len(step2_text) < len(step3_text) < 1.4 * len(step2_text),
    }
    return checks
```

任一失败 → 阻断当前段输出，回退 Step 2，提示用户「雅化失败，使用反思版」。

---

## 模式控制（Preflight P2 的"输出深度"映射）

| 用户选择 | 实际执行 | 输出文件 |
|---|---|---|
| **快速** | 仅 Step 1 | `01-step1-literal.md` |
| **标准** | Step 1 + Step 2 | `01` + `02` |
| **精翻** | Step 1 + Step 2 + Step 3 | 全产 |

> ⚠️ **NEVER 跳 Step**：精翻必须三步全跑。即使 Step 1 看起来已很好，也必须走 Step 2 保证术语一致与论证忠实。

## 终段还原（⛔ MANDATORY，交付前不可跳过）

三步完成后，**最后一步**是还原占位符。这是强制步骤：**不还原 = 输出不完整**（交付物中遗留 `<TAG_N>` 视为失败）。

```bash
# 1. 还原占位符 → 原文
python scripts/placeholder_tool.py restore --mapping {chN}.placeholders.json --input 03-chN-polished.md --output 03-chN-restored.md
# 2. 还原后残留扫描：不得出现任何 <TAG_N>（正则 r'<[A-Z]+_\d+>'），出现即阻断交付
python scripts/placeholder_tool.py verify  --mapping {chN}.placeholders.json --input 03-chN-polished.md
```

**规则**：
- `restore` 把占位符逐项替换为 mapping 中的原文；`verify` 通过只代表占位符齐全，**不代表已还原**——两者都必须执行；
- 合并全书、生成 epub/交付文件时，一律使用**还原后**的文本；
- 若在交付文件中发现占位符残留（如 `<NUM_1>`、`<TITLE_1>`），视为翻译事故：立即对相关章节执行还原并重新生成交付物。

## 段落标记剥离（⛔ MANDATORY，交付前不可跳过）

**交付正文不得带 `**p1**` / `**p2**` / `**pN**` 段落编号标记**（也不得用 `p1:` / `p2:` 等其他段号形式）。

- 段落编号仅用于**内部工作稿**：Step 1 直译稿、Step 2 反思稿、与原文逐段对齐的中间产物、双栏对照中**原文侧**的定位信息（如 `§2-p3`）；
- **一切交付物**——`03` 终稿、合并全书、epub、桌面文件、双栏 MD/HTML 的**译文侧**——段落标记必须剥离：段落以自然段呈现，段间空一行，段首不带 `**pN**` 或 `pN:` 头标；
- 合并全书/生成 epub 的脚本必须跳过或删除段号行（形如 `**p\d+**` 单独成行、`^p\d+[:：.]` 行首段号）；
- 若交付物中发现段号残留（正则 `r'^\*\*p\d+\*\*\s*$'` 或 `r'^p\d+[:：.]'`），视为输出不完整：剥离后重新交付。

## 翻译批注剥离 + 人名英文化（⛔ MANDATORY，交付前不可跳过）

**① 交付正文不得含翻译过程性批注**：
- 禁止 `（DOI 元数据，保留原样）`、`（原文如此）`、`（译注：…）`、`（保留拉丁/希腊/法语原词）` 等说明性括注，以及独立 `DOI: 10.xxxx/...` 行；此类内容只进内部工作稿或 06 自检；
- 交付前扫描 `（[^（）]*(元数据|原文如此|译注|保留原样|保留拉丁|保留希腊|保留法语|保留德语)[^（）]*）` 与 `^DOI:`，命中即删除后重新交付。

**② 人名一律保留英文原文，不译成中文**：
- 正文引用人名直接写英文原名（`Descartes`、`Hume`、`Wittgenstein`），**禁止**"中文译名（英文）"括注形式（如 `笛卡尔（Descartes）`），也禁止单独中文译名（如 `笛卡尔`）；
- 中文译名是翻译时的猜测源，易与原文错配（实战中曾出现"比洛克（Descartes）""亚里士多德（Wittgenstein）"等系统性错配）——**以原文拼写为准、人名只出英文**可根除此类错误；
- 复合术语（`笛卡尔主义`=Cartesianism、`詹姆斯—朗格理论`=James–Lange theory、`赖尔讲座`=Ryle Lectures）是术语译名，不在人名之列，可保留中文；
- 交付前扫描常见人名中文译名（笛卡尔/休谟/洛克/亚里士多德/维特根斯坦/罗素/柏拉图/苏格拉底/阿奎那/康德/安斯康姆/吉奇/赖尔/布伦塔诺/奇泽姆/普赖尔/黑尔/胡塞尔/弗雷格/詹姆斯/华生 等），命中即修正为英文后重新交付。

详见 [refs/foreign-term-preservation.md](../refs/foreign-term-preservation.md)。

# 三步翻译模块（核心算法 · 哲学版）

**风格分析（S0）→ 直译 → 反思 → 雅化 → 风格审校（S4）**，每段都要走完，不可跳步（除非 Preflight P2 选了快速/标准模式）。

> 设计要点：继承 academic-translation 的「忠实/流畅解耦」三步法；反思阶段**融入 academic-humanizer 的语言纪律**（AI-tell 目录、主张-论证支撑、保留清单）；雅化阶段采用哲学 register（见 prose-shaping.md）；**v3 在三步之前由 S0（style-profiling.md）提供 Style Profile，三个 Step 的 Prompt 均注入其「翻译适配指令」与「语言习惯清单」；v4 另注入「词汇层适配清单」，并在三步之后由 S4（style-profiling.md §S4）做译文风格审校**。

## 全局不变量（每个 Step 都不可违反）

1. **Provenance 不变**：`segment_id` / `source_page` / `source_section` / `source_excerpt` 一字不改
2. **占位符不变**：`<TERM_N>` `<QUOTE_N>` `<NAME_N>` `<TITLE_N>` `<CITE_N>` `<NUM_N>` 在 Step 1-3 全程不变；最终输出前才用 `scripts/placeholder_tool.py restore` 还原
3. **段落 1:1 对应**：Step 1 → Step 2 → Step 3 段落数严格相等
4. **论证强度不变**：原作者的限定（可能/必然、似乎/确定、在某种条件下…）只能保留或加强注明，**不可升级也不可削弱**（哲学版"主张-论证纪律"）
5. **风格基线不变（v3）**：S0 产出的 Style Profile 是**匹配基准**，不是改造基准——译文只按适配指令**承接**作者风格，绝不"改良"作者风格；冲突时按 论证忠实 > **词汇层红线（register-words 负面清单）> 风格匹配 > 流畅 ★v4** 裁决
6. **引文双语策略（★v4 参数化 · 默认 off = 引文直接翻译为中文）**：按 `quote_bilingual` 参数执行——`off`（**默认**）：引文直接严格依据原文翻译为中文，**QUOTE 占位符被中文译文替换、不还原英文原文**，引文后的出处括注保留；`on`：双语对照，每个 `<QUOTE_N>` 后紧跟中文译文（英文引文 `原文（译文）`；外文原词引文只给译意）；`auto`：先 off，查验点用户提出"要原文对照"再启用 on。**TERM/NAME/TITLE/CITE/NUM 任何模式下 100% 保留还原**；QUOTE 仅 on 模式保留还原（详见 [refs/foreign-term-preservation.md](../refs/foreign-term-preservation.md) 与 SKILL.md 核心原则 3.5）
7. **占位符后括注禁令（v0.3.0）**：禁止添加与占位符还原值相同的括注（如 `<NAME_1>（Wittgenstein）` → 还原后重复）。译文/译意必须与原文不同
8. **脚注编号不变量（v0.3.0）**：`<NUM_N>` 编号必须与原文逐一相同，不得自创/错位/漏抄；verify 缺失时对照原文核对编号序列，不可改号凑数
9. **词汇层红线（★v4）**：连接词/情态词/译名/括注密度按 [refs/register-words.md](../refs/register-words.md) 与 Style Profile「八、词汇层适配清单」执行——**红线优先级高于风格匹配**：原文 therefore → "因此/因而/由此"（不默认"所以"）；原文 should → "应当"（不默认"应该"）；译名沿用术语库，不自由发挥；译文括注密度与原文接近，不擅自加括注

---

## Step 1 — 直译

**输入**：input-router 产出的 `segments[]`（含 `masked_text`）+ **S0 产出的 `00-style-profile.md`**。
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
4. **【★v4 条件】引文处理**（按 quote_bilingual={quote_bilingual}）：
   - `off`（**默认**）——引文**直接严格依据原文翻译为中文**：把每个 `<QUOTE_X>` 译成中文（中文引号“ ”呈现，作正文有机部分），**QUOTE 占位符被译文替换**，不还原英文原文；引文后的原文出处括注（Op. cit. 等）原样保留在译文后；外文原词引文（法/拉丁/德座右铭）保留原词 + 括注译意；不得只留占位符不译也不还原（= 事故）
   - `on`——双语对照：每个 `<QUOTE_X>` 后紧跟中文译文，英文引文格式 `<QUOTE_X>（"译文"）`，外文原词引文只给译意 `<QUOTE_X>（译意）`，译文不得与引文原文相同，引文后原文出处括注保留在译文括注之后
   - `auto`——先按 off（直接翻译为中文），查验点用户提出"要原文对照/双语"后再启用 on
5. **【v0.3.0 强制】占位符后括注禁令**：不得添加与占位符还原值重复的括注（如 <NAME_X>（Wittgenstein）），译文/译意必须与原文不同
6. **专业术语**：优先使用术语库标准译法；未覆盖的保留原文 + 括号附译法，如 "Being（存在）"
7. **不解释、不评论、不省略**：不替原作者补论证、不把暗含的意思说破、不修正你认为的"逻辑漏洞"
8. **论证强度守恒**：may/might/could → "可能/或许"；must → "必定/必然"；seems → "似乎"；不得升级或削弱
9. 数字、页码、章节引用原样保留；脚注编号 <NUM_X> 与原文逐一相同
10. **【v3】遵循 Style Profile**：按下方「语言习惯清单」与「翻译适配指令」直译——原文句式繁复则译文不简化、原文短促则译文不拖长、原文用词朴素则译文不拔高（直译阶段即开始风格承接，不得产出"通用腔"直译）
11. **【★v4】词汇层红线**：按下方「八、词汇层适配清单」选词——连接词/情态词/译名以 register-words 为硬底线（therefore→因此/因而，should→应当，译名不自由发挥）；红线优先级高于风格匹配

【Style Profile 适配指令】（S0 产出，必须遵循）
{style_profile_adaptations}

【词汇层适配清单】（S0 产出，★v4 必守）
{lexical_register_list}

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
    # ★v4：off/auto（默认，引文直接翻译为中文）模式下，QUOTE 占位符被中文译文替换，
    # 不再要求其出现在译文中；TERM/NAME/TITLE/CITE/NUM 仍是硬性不变量。
    quote_mode = "translate" if quote_bilingual in ("off", "auto") else "bilingual"
    def preserved():
        for tag in segment.preserved_tokens:
            if quote_mode == "translate" and tag.startswith("QUOTE"):
                continue
            if f"{tag}" not in translation:
                return False
        return True
    checks = {
        "placeholders_preserved": preserved(),
        "sentence_count_match": abs(count_sentences(original_masked) - count_sentences(translation)) <= 1,
        "no_truncation": len(translation) > 0.3 * len(original_masked),
        "no_placeholder_translation": not re.search(r'(term|name|title|cite|num)_\d', translation, re.I),
        # ★v4 引文翻译校验：
        #   off/auto（默认）：译文中不得残留 <QUOTE_N> 占位符（引文必须已译成中文）
        #   on：每个 <QUOTE_X> 后必须紧跟（译文）括注
        "quotes_translated": (
            not re.search(r'<QUOTE_\d+>', translation)
            if quote_mode == "translate"
            else all(
                re.search(re.escape(f"<QUOTE_{i}>") + r"\s*（", translation)
                for tag in segment.preserved_tokens if tag.startswith("QUOTE")
            )
        ),
    }
    return checks
```

> ★v4：`quotes_translated` **所有模式都生效**——off/auto（默认）要求引文占位符已被中文译文替换（残留 `<QUOTE_N>` = 引文未译 = 事故）；on 模式要求每个 `<QUOTE_N>` 后紧跟（译文）。引文翻译覆盖率不达标时，用 `scripts/quote_translate.py` 批处理补译。

任一 check 失败 → 重试（最多 2 次）→ 仍失败 → 标 `step1_failed: true`，跳过该段进 Step 2 但提示用户。

---

## Step 2 — 反思（术语一致 + 论证忠实 + 去 AI 味）

**输入**：`segments[]` 含 `step1_literal`。
**输出**：每段补上 `step2_academic` + `reflection_diffs`。

> 本步集成 academic-humanizer 的 **audit 先于改写** 纪律：先逐段列出问题清单（不改），再统一改写。

### 反思 Prompt

```
你是一位严格的哲学学术审校，对一段直译初稿做【学术规范化 + 去 AI 味 + 论证忠实 + 风格保真】检查。

【目标语言】zh 【章节类型】{definition|argument|exegesis|critique|transition|quote}

【6 维反思清单】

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

**维度 6：风格保真【v3】**（参考 Style Profile「五、语言习惯清单」与「六、翻译适配指令」）
- 译文是否磨平了作者风格？（短促断言 → 绵软长句？克制 → 煽情？朴素 → 拔高？）
- 原文的破折号插入语、排比、反问、格言式短句是否被削平/添加？
- 人称策略是否错位（原文 we 译成"我"、原文 one 译成"你"）？
- hedging 密度是否偏离原文基线（只保留、不新增、不删除）？

**维度 7：词汇层红线【★v4】**（参考 Style Profile「八、词汇层适配清单」+ refs/register-words.md）
- 连接词：原文 therefore/consequently/hence 是否被译成口语"所以"？（应"因此/因而/由此"）
- 情态词：原文 should 是否被译成"应该"？（应"应当"）；may/might 是否被升级为"必定"？（论证强度守恒）
- 译名：是否偏离术语库决策（如"判准"被自由发挥成"判据"）？
- 括注密度：译文括注/括号是否远超原文密度（如引文后机械加（译文））？
- 中文自然度：翻译腔（"被…所…"、"…性…化"堆砌）是否复发？
- **此维度优先级高于风格保真**：词汇层红线是硬底线，Style Profile 个性层不可推翻

【全文术语表】（前面段落已确认的术语映射，必须沿用）
{full_glossary_yaml}

【Style Profile】（S0 产出）
{style_profile}

【词汇层适配清单】（S0 产出，★v4 必守）
{lexical_register_list}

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
  - dimension: style_fidelity
    before: "这一事实深刻地表明，存在本身在根本上是可被理解的"
    after: "存在本身是否可被理解？"
    reason: "原文为格言式反问短句（Style Profile DIM10 高），直译被拉成空洞长句，回退为短促断言"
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

> 本步加载 [prose-shaping.md](prose-shaping.md)（段落类型惯例 + register 细则）与 [refs/register-words.md](../refs/register-words.md)，**v3 另加载 `00-style-profile.md` 的作者风格个性化层**。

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

**维度 3：段落级流动 + 作者风格个性化层【v3】**（参考 prose-shaping.md + Style Profile）
- 段落开头保持主题句一致（该段的论证职能明确）
- 句间逻辑连接词（然而/因此/与之相对/更进一步）
- 消除"句子的水滴"（一连串短句无连接）
- **按 Style Profile「六、翻译适配指令」复现作者风格**：原文短句收束则译文短句收束；原文排比/反问/格言则译文保留；原文克制则译文不煽情；原文句式繁复则译文用分号/顿号理顺而非拆平——雅化是"让作者用中文写出来"，不是"把作者改写成通用哲学腔"
- **【★v4 红线】词汇层**：连接词/情态词/译名按「八、词汇层适配清单」执行（因此/因而/由此，应当，译名沿用术语库）；**红线优先级高于风格匹配**——即使 Style Profile 建议"复现作者口语化"，也不得使用 register-words 负面清单词（所以/应该/肯定/非常重要等）

【Style Profile】（S0 产出）
{style_profile}

【词汇层适配清单】（S0 产出，★v4 必守）
{lexical_register_list}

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
  - dimension: style_fidelity
    before: "……，这一点是毫无疑问的"
    after: "……。这一点毋庸置疑。"
    reason: "原文以短句收束强调（Style Profile DIM4/10 高分），雅化应保留短句节奏"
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
| **快速** | **S0 轻量版** + 仅 Step 1 | `00`（轻量）+ `01-step1-literal.md` |
| **标准** | **S0 完整版** + Step 1 + Step 2 | `00` + `01` + `02` |
| **精翻** | **S0 完整版** + Step 1 + Step 2 + Step 3 | `00` + 全产 |

> ⚠️ **NEVER 跳 Step**：精翻必须三步全跑。即使 Step 1 看起来已很好，也必须走 Step 2 保证术语一致与论证忠实。
> ⚠️ **NEVER 跳 S0**：所有模式都做风格分析（quick 轻量版、standard/full 完整版）；`style_profiling=off` 仅限用户明确要求快速粗译。
> ⚠️ **NEVER 跳 S4（★v4）**：三步完成后必须做译文风格审校（quick 轻量版 / standard、full 完整版）；`style_profiling=off` 时 S4 一并跳过。

---

## S4 — 译文风格审校（★v4 新增 · Step 3 后、查验点前）

**输入**：`03-step3-polished.md`（还原占位符后的文本）+ `00-style-profile.md`。
**输出**：`05-style-review.md`（审校报告）+ 回改记录。

> 目的（v3 实战教训）：前置画像管不住执行层——v3 译文出现"分析深度下降、口语连接词渗入、括注密度暴涨"而无人发现。S4 把 dhdna 审查后置，形成「画像 → 翻译 → 再审校」闭环。

### S4 审校 Prompt

```
你是一位严格的行文风格审校，正在用 dhdna 12 维框架审查一份哲学译文是否忠实复现了
作者风格（对照 S0 对原文的画像）。

【原文画像】（00-style-profile.md 的 12 维评分 + 语言习惯 + 词汇层清单）
{style_profile}

【译文】（还原占位符后，供审校——只读不改）
{restored_translation}

【审校任务】
1. 对译文做 12 维二次画像（1-10，附证据），与原文画像逐维对比：
   - |译文分 − 原文分| ≥ 2 → 标 OFFSET（偏移）
   - 命中词汇层红线（register-words 负面清单 / 词汇层清单违反：所以/应该/判据式自由译名/括注密度异常）→ 标 REDLINE
2. 对每个 OFFSET/REDLINE 归因：定位段落 + 具体改写（如"原文论证深度 9，译文 7——三段长句被拆成短句堆叠"）
3. 输出回改指令（保留术语与风格基线，只修正偏移）

【输出格式】
offsets:
  - dim: analytical_depth
    score_src: 9
    score_tgt: 7
    severity: OFFSET
    evidence: "译文将三处圆周句拆为短句堆叠，逻辑链断裂"
    fix: "恢复圆周句语序（先条件后结论），用分号理顺"
  - dim: lexical_redline
    redline_word: "所以"
    severity: REDLINE
    evidence: "第 12 段 therefore 译成'所以'（应'因此'）"
    fix: "替换为'因此'，全文扫描同类连接词"
```

### S4 执行规则

- **偏移判定**：|译文分 − 原文分| ≥ 2 → OFFSET；命中词汇层红线 → REDLINE；
- **回改**：按 `fix` 指令回 Step 2/3 修订相关段落（保留术语与风格基线）→ 重新 S4 核对；**回改最多 2 轮**；
- **收口**：2 轮后仍有残留偏移 → 写入 `05-style-review.md` 并标 `manual_review`，交用户查验时定夺；
- **报告落盘**：`05-style-review.md` 记录：对比表（12 维 × 原文/译文/差/判定）+ 回改记录 + 残留偏移；
- **quick 模式**：轻量版——只核对词汇层清单 + 4 个核心维度（论证深度/语言精密/情感处理/直觉断言）；
- **无人值守**：每章 S4 完成后落盘 `05-chN-style-review.md`，与 03-restored 一起供查验。

## 终段还原（⛔ MANDATORY，查验点执行，交付前复扫）

三步完成后进入**查验点**（见 SKILL.md「🛑 查验点」）：还原占位符生成可读文本给用户查验。这是强制步骤：**不还原 = 用户无法查验**（`<TAG_N>` 读不懂）。

```bash
# 1. 还原占位符 → 原文（生成查验主载体 03-chN-restored.md）
python scripts/placeholder_tool.py restore --mapping {chN}.placeholders.json --input 03-chN-polished.md --output 03-chN-restored.md
# 2. 还原后残留扫描：不得出现任何 <TAG_N>（正则 r'<[A-Z]+_\d+>'），出现即阻断查验/交付
python scripts/placeholder_tool.py verify  --mapping {chN}.placeholders.json --input 03-chN-polished.md
```

**规则**：
- `restore` 把占位符逐项替换为 mapping 中的原文；`verify` 通过只代表占位符齐全，**不代表已还原**——两者都必须执行；
- 还原发生在**查验点**（所有模式，无人值守场景落盘为 `03-chN-restored.md` 并标 `awaiting_review`）；
- **最终交付（仅用户主动提出后）**：合并全书、生成 epub/交付文件时，一律使用**还原后**的文本；
- 若在交付文件中发现占位符残留（如 `<NUM_1>`、`<TITLE_1>`），视为翻译事故：立即对相关章节执行还原并重新生成交付物。

**还原后抽检（v0.3.0 新增，restore 后必做）**：
```python
import re
txt = open('03-chN-restored.md', encoding='utf-8').read()
# 1) 占位符残留（已有规则）
residual = re.findall(r'<[A-Z]+_\d+>', txt)          # 必须为 []
# 2) 相邻重复括注（v0.3.0）：还原后出现 "Wittgenstein（Wittgenstein）" 或 "(Op. cit., 28)（Op. cit., 28）" 式重复
dups = re.findall(r'([（(])([^（）()]{1,80}?)([)）])[ \t]*([（(])\2([)）])', txt)   # 必须为 []
# 3) 段内重复出处（v0.3.0 增补）：同一段内同一出处括注出现 2 次以上
#    （注意：占位符编号不同、还原后相同的误配出处也会在此暴露——例如
#    (Op. cit., <NUM_50>)（Op. cit., <NUM_47>）还原后同为 451）
# 4) 引文翻译覆盖率抽查（★v4 默认强制）：off/auto 默认模式——抽 3-5 个引文段，确认译文中无英文引文原文残留、
#    无 <QUOTE_N> 占位符残留（引文已直接译成中文，引文翻译覆盖率须 1.0）；on 模式——确认每个引文后紧跟（译文）括注；
#    全量扫描可用 scripts/quote_translate.py verify（on 模式）或 placeholder_tool.py verify --quote-translate（off 模式）
```
> 任一项命中 → 阻断查验/交付，按 [refs/foreign-term-preservation.md](../refs/foreign-term-preservation.md) 修复后重新 restore。
> **实战教训（v0.3.0）**：出处括注只应出现在译文括注之后一次；"译文括注内出现出处"（嵌套污染）与"两个占位符编号不同但还原后相同"（误配出处）都是事故——修复时对含内嵌括号（如 `（operations）`）的译文需人工检查，正则可能失效。

## 段落标记剥离（⛔ MANDATORY，最终交付阶段执行）

**交付正文不得带 `**p1**` / `**p2**` / `**pN**` 段落编号标记**（也不得用 `p1:` / `p2:` 等其他段号形式）。

> **v0.2.1 执行时机**：剥离在**最终交付阶段**（用户主动提出交付后）执行；查验文本（03-restored / 04 / 07）可保留原文侧定位段号（如 `§2-p3`）便于用户对照提意见，但译文侧一律不含段号。

- 段落编号仅用于**内部工作稿**：Step 1 直译稿、Step 2 反思稿、与原文逐段对齐的中间产物、双栏对照中**原文侧**的定位信息（如 `§2-p3`）；
- **一切交付物**——`03` 终稿、合并全书、epub、桌面文件、双栏 MD/HTML 的**译文侧**——段落标记必须剥离：段落以自然段呈现，段间空一行，段首不带 `**pN**` 或 `pN:` 头标；
- 合并全书/生成 epub 的脚本必须跳过或删除段号行（形如 `**p\d+**` 单独成行、`^p\d+[:：.]` 行首段号）；
- 若交付物中发现段号残留（正则 `r'^\*\*p\d+\*\*\s*$'` 或 `r'^p\d+[:：.]'`），视为输出不完整：剥离后重新交付。

## 翻译批注剥离 + 人名英文化（⛔ MANDATORY，最终交付阶段执行）

> **v0.2.1 执行时机**：与段落标记剥离一致，在**最终交付阶段**执行；查验阶段若用户看到批注/中文人名指出问题，先记录进修改意见，交付时统一修正。

**① 交付正文不得含翻译过程性批注**：
- 禁止 `（DOI 元数据，保留原样）`、`（原文如此）`、`（译注：…）`、`（保留拉丁/希腊/法语原词）` 等说明性括注，以及独立 `DOI: 10.xxxx/...` 行；此类内容只进内部工作稿或 06 自检；
- 交付前扫描 `（[^（）]*(元数据|原文如此|译注|保留原样|保留拉丁|保留希腊|保留法语|保留德语)[^（）]*）` 与 `^DOI:`，命中即删除后重新交付。

**② 人名一律保留英文原文，不译成中文**：
- 正文引用人名直接写英文原名（`Descartes`、`Hume`、`Wittgenstein`），**禁止**"中文译名（英文）"括注形式（如 `笛卡尔（Descartes）`），也禁止单独中文译名（如 `笛卡尔`）；
- 中文译名是翻译时的猜测源，易与原文错配（实战中曾出现"比洛克（Descartes）""亚里士多德（Wittgenstein）"等系统性错配）——**以原文拼写为准、人名只出英文**可根除此类错误；
- 复合术语（`笛卡尔主义`=Cartesianism、`詹姆斯—朗格理论`=James–Lange theory、`赖尔讲座`=Ryle Lectures）是术语译名，不在人名之列，可保留中文；
- 交付前扫描常见人名中文译名（笛卡尔/休谟/洛克/亚里士多德/维特根斯坦/罗素/柏拉图/苏格拉底/阿奎那/康德/安斯康姆/吉奇/赖尔/布伦塔诺/奇泽姆/普赖尔/黑尔/胡塞尔/弗雷格/詹姆斯/华生 等），命中即修正为英文后重新交付。

详见 [refs/foreign-term-preservation.md](../refs/foreign-term-preservation.md)。

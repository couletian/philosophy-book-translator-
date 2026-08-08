---
name: philosophy-book-translator - v2
display_name: 哲学书籍翻译 v2（试验版）
display_name_en: Philosophy Book Translator v2 (Experimental)
description: 严谨翻译英文哲学书籍的试验版 skill。整合 academic-translation 的「直译→反思→雅化」三步法 + academic-humanizer 的去 AI 味纪律，面向哲学论证散文做了 4 项适配：外文原词/引文/人名占位保护、哲学段落惯例、哲学 register 雅化、双栏输出（去 LaTeX）。预置基础哲学术语库，预留用户自定义术语库接口。试验版，暂存于工作空间，未安装。
version: 0.1.0
agent_created: true
category: Education
license: MIT
allowed-tools: [Read, Write, Edit, Grep, Glob, Bash]
---

# 哲学书籍翻译 Skill v2（试验版 v0.1.0）

**直译 → 反思 → 雅化** · 外文原词零损伤 · 哲学 register · 双栏对照

> **本 skill 的谱系**：方法论内核继承自 `academic-translation`（三步法、Provenance、术语一致性、双栏导出），语言纪律继承自 `academic-humanizer`（AI-tell 目录、主张-证据纪律、保留清单）。在两者之上做了 **4 项哲学向适配**：
>
> 1. **占位保护重映射**：把「LaTeX 公式/引用」不变量换成哲学文本的「外文原文词（希腊/拉丁/德文）、引文、人名、书名、页码」不变量（见 [refs/foreign-term-preservation.md](refs/foreign-term-preservation.md)）；
> 2. **段落惯例重写**：IMRaD 论文惯例 → 哲学论证散文的段落类型惯例（见 [modules/prose-shaping.md](modules/prose-shaping.md)）；
> 3. **雅化目标重写**：顶会风格 → 哲学 register（精确、克制、有节奏；长句处理哲学特例），见 [refs/register-words.md](refs/register-words.md)；
> 4. **输出裁剪**：去掉 LaTeX 投稿版，保留 直译稿 / 反思稿 / 雅化终稿 / 双栏 MD / 双栏 HTML / 自检报告（见 [modules/bilingual-export.md](modules/bilingual-export.md)）。

## 工作流概览

```mermaid
flowchart LR
  A[用户输入<br/>text / markdown / pdf] --> P[Preflight<br/>P1 完整性 / P2 三选项 / P3 路由]
  P --> R[输入路由 + 占位掩码<br/>外文原词 / 引文 / 人名 / 书名]
  R --> S1[Step 1 直译<br/>保术语 · 逐句对应 · 不追求流畅]
  S1 --> S2[Step 2 反思<br/>术语一致 + 论证忠实 + 去 AI 味]
  S2 --> CK{精翻模式?<br/>中途检查点}
  CK -->|继续| S3[Step 3 雅化<br/>哲学 register + 段落级流动]
  CK -->|停在 Step 2| OUT
  S3 --> OUT[输出 6 文件<br/>三档对照 + 双栏 MD/HTML + self-check]
```

## 输入参数（结构化契约）

| 参数 | 类型 | 必填 | 默认 | 取值 / 说明 |
|---|---|:-:|---|---|
| `input_kind` | enum | ✅ | 自动检测 | `text` / `markdown` / `pdf`（有文本层）；P1 完整性检查决定 |
| `direction` | enum | 否 | 按输入语言推断 | `en2zh` 英→中（书籍翻译主场景）/ `zh2en` 中→英 / `bilingual` 双向对照 |
| `depth` | enum | 否 | `standard` | `quick`（仅 Step 1，~1×）/ `standard`（Step 1+2，~2.5×，日常推荐）/ `full`（Step 1+2+3，~4×，成书级必选）|
| `glossary_mode` | enum | 否 | `merged` | `builtin` 仅预置哲学库 / `user` 仅用户库 / `merged` 双方合并（**默认推荐**，见 [config/user-glossary.template.yaml](config/user-glossary.template.yaml)）|
| `output_dir` | path | 否 | `philosophy-translation-output/{ISO-time}-{book-slug}/` | 用户可指定，但**绝不**写入用户原始文件路径 |

**输出契约**（详见 §输出）：

| 字段 | 类型 | 默认存在的模式 |
|---|---|---|
| `output_files` | list[str] | quick→{01,06} / standard→{01,02,04,06,07} / full→{01,02,03,04,06,07} |
| `provenance.coverage_pct` | float [0,1] | 全模式存在；理想 ≥ 0.95 |
| `placeholder.verify_passed` | bool | 含外文原词/引文时存在；false → 阻断输出 |
| `terms_hit_rate` | float [0,1] | 全模式存在；术语库命中率 |

## ⛔ Preflight（任何翻译前的开场白）

### Step P1：输入完整性

| 输入类型 | 检查项 | 失败处理 |
|---|---|---|
| PDF 文件 | 路径存在 + 文本层可提取（非扫描件） | 扫描件先 OCR，或在用户接受 `ocr_warning=true` 后才继续 |
| Markdown / txt | 文件存在或粘贴 | 粘贴文本字符数 < 50 时询问是否真的要翻译这么短的内容 |
| 粘贴文本 | 字符数 ≥ 50 | — |

### Step P2：方向 + 深度 + 术语库三选项澄清

成本差异很大，模型不能替用户决定投入。用户没说时给默认值并展示「⚙️ 已应用配置」回退机会。

```
✋ 翻译前请确认 3 个选项：

1. 翻译方向：
   [a] 英 → 中（阅读 / 译书，默认）
   [b] 中 → 英（逆向写作）
   [c] 双向（生成中英对照版）

2. 输出深度：
   [a] 快速（仅 Step 1 直译，约耗 1×时间，适合快速理解原意）
   [b] 标准（Step 1+2 直译+反思，约耗 2.5×时间，日常推荐）
   [c] 精翻（Step 1+2+3 直译+反思+雅化，约耗 4×时间，成书/出版级必选）

3. 术语库：
   [a] 仅用预置哲学库（glossary/philosophy-builtin.md）
   [b] 仅用你上传的自定义术语库（config/user-glossary.yaml）
   [c] 预置 + 自定义合并（默认推荐；你上传的优先）
```

> 若用户选 `2c 精翻`，额外提示："精翻会在 Step 2 → Step 3 之间暂停一次，让你确认术语和直译质量。"
> 若用户**有哲学术语库文件或译名偏好**（哪怕只是口头几条），引导其填写 [config/user-glossary.template.yaml](config/user-glossary.template.yaml) 的 `mappings` 段——这是本 skill 预留的人工术语输入接口，优先级高于预置库。

### Step P3：路由

> **⚠️ 路由 = 加载触发器**：进入对应分支前，**必须**通过 Read 工具读取标 `📖 MANDATORY` 的文件再开始执行。

| 用户意图 | 路由模块 + 加载触发器 |
|---|---|
| "翻译这段/这本书（文本粘贴）" | 📖 **MANDATORY**: [modules/input-router.md](modules/input-router.md) `text` 分支 |
| "翻译这个 Markdown / txt 文件" | 📖 **MANDATORY**: [modules/input-router.md](modules/input-router.md) `markdown` 分支 |
| "翻译这个 PDF" | 📖 **MANDATORY**: [modules/input-router.md](modules/input-router.md) `pdf` 分支 |
| "精翻 / 出版级翻译 / 雅化" | 三步全开 + 📖 **MANDATORY**: [modules/prose-shaping.md](modules/prose-shaping.md) |
| "快翻 / 快速翻译 / 粗翻" | 仅 Step 1（不加载 prose-shaping） |
| "用我的术语库" / "这几个词我习惯译成…" | 📖 **MANDATORY**: [config/user-glossary.template.yaml](config/user-glossary.template.yaml) |
| "校对译文 / review my translation" | 跳 Step 1，从 Step 2 进入 + 📖 **MANDATORY**: [refs/ai-flavor-patterns.md](refs/ai-flavor-patterns.md) |

---

## 核心方法 — 三步翻译法（继承 academic-translation）

把「忠实」与「流畅」解耦：先逐句忠实直译（Step 1），再以全文视角校术语一致与论证忠实（Step 2），最后才追求文笔（Step 3）。中间产物全部保留，便于 diff 和回退。

### Step 1 — 直译（保术语 · 逐句对应 · 不追求流畅）

> 📖 进入 Step 1 前 **MANDATORY** 读取：`glossary/philosophy-builtin.md`（预置哲学库）+ 用户术语库（若 `glossary_mode` 含 user）+ `refs/foreign-term-preservation.md`（占位保护规则）。

**目标**：忠实传达原意，保留所有外文原文词、引文、人名、书名、数字，**不追求流畅**。

**强制规则**：
1. **外文原词 / 引文 / 人名 / 书名 是占位符不变量**：`<TERM_1>` `<QUOTE_1>` `<NAME_1>` `<TITLE_1>` `<CITE_1>` 等掩码原样保留，翻译时绝不解读改动（详见 [refs/foreign-term-preservation.md](refs/foreign-term-preservation.md)）
2. **专业术语**优先用术语库标准译法；术语库未覆盖时**保留原文 + 括号附译法**，如 "Being（存在）"，方便读者反向查阅
3. **哲学概念词绝不自行发明译法**：宁可保留原文，也不造生僻词
4. 数字 / 页码 / 章节引用（§ / ch. / p.）原样保留
5. 段落结构（句子边界）保持 1:1 对应——便于 Step 2 对齐
6. **不解释、不评论、不省略**——尤其不替原作者补论证、不把暗含的意思说破

**输出格式**：每段译文带 Provenance 标注：

```yaml
- segment_id: §2-p3
  source_page: 41          # PDF 页码；文本输入则为段落序号
  source_section: "2. On the Concept of Being"
  source_excerpt: "To be is to be perceived."
  step1_literal: "存在即被感知。"
  preserved:
    terms_kept_en: ["Being"]
    quotes: ["\"esse est percipi\""]
    names: ["Berkeley"]
```

### Step 2 — 反思（术语一致 + 论证忠实 + 去 AI 味）

> 📖 **MANDATORY**: [refs/ai-flavor-patterns.md](refs/ai-flavor-patterns.md) + [refs/preserve-list.md](refs/preserve-list.md) + [modules/prose-shaping.md](modules/prose-shaping.md)（段落类型判断用）。

**目标**：检查直译产生的不自然表达，应用哲学学术规范，确保术语一致——**并且不改变原作者的哲学主张**。

**4 个反思维度**（每段逐项检查）：

| 维度 | 规则来源 | 典型问题 → 修正 |
|---|---|---|
| **术语一致性** | glossary + 用户库 | 同一术语 §1 译"存在"、§3 译"存在者" → 全文统一（哲学概念译名不一致 = 致命伤） |
| **论证忠实**（主张-论证纪律的哲学版） | [refs/preserve-list.md](refs/preserve-list.md) | 原文明说"可能"，译文不能升级为"必定"；原文的限定从句（前提/例外/条件）一个都不能丢 |
| **去 AI 味** | [refs/ai-flavor-patterns.md](refs/ai-flavor-patterns.md) | 模板化开篇、空洞填充（"在很大程度上"）、被动滥用、机械排比、"首先…其次…最后…" |
| **中文自然度** | [refs/register-words.md](refs/register-words.md) | 翻译腔："被…所…"、"…性…化"堆砌、句子结构镜像 |

**两条硬约束**：
- 术语一致性扫描必须**全文级**而非段内——读者跨章节查同一概念时，译法不一致会被误判为两个东西
- 任何修改保留 Step 1 → Step 2 的 diff 可见

### Step 3 — 雅化（哲学 register + 段落级流动）

> 📖 **MANDATORY**（精翻模式）：[modules/prose-shaping.md](modules/prose-shaping.md) + [refs/register-words.md](refs/register-words.md)。

**目标**：在 Step 2 已规范的基础上，提升流畅度、节奏感、可读性，达到成书级——**但不牺牲哲学论证的精确性**。

**3 个雅化维度**：

| 维度 | 规则来源 | 例 |
|---|---|---|
| **信达雅** | 忠实（信）、通顺（达）、得体（雅） | "本研究展示了…" → "本研究表明…" |
| **哲学 register** | [refs/register-words.md](refs/register-words.md) | 精确、克制、有节奏；避免过度白话，也避免文绉绉的伪古雅 |
| **段落级流动** | [modules/prose-shaping.md](modules/prose-shaping.md) | 主题句一致、逻辑连接词（然而/因此/与之相对）、消除"句子的水滴" |

**⚠️ 长句哲学特例**：哲学论证的长句往往承载多层限定，**不要为了"可读性"机械拆句**。拆句的前提是每个子句仍能独立成立且限定关系不丢失；否则宁可在译文中保留长句，用分号/顿号理顺层次。这与 general humanizer 的"拆分长句"规则刻意不同。

**Step 3 收尾自检**：
- ✅ Provenance 仍可追溯到 Step 1 的源段落
- ✅ 外文原词 / 引文 / 人名 / 书名 / 数字 一字未改
- ✅ 用户术语库的强制术语 100% 命中
- ✅ 原作者的论证强度未被改变（may ↔ must、probably ↔ certainly 不可互相升级）
- ✅ `07-bilingual.html` 必须存在（缺失 = 输出失败，见异常表）

---

## 🛑 中途检查点（精翻模式必经）

**触发**：Preflight P2 选了 `2c 精翻`。**位置**：Step 2 完成后、Step 3 开始前。

1. **阻断流程**，不自动进入 Step 3
2. **展示三件物**：
   - 📊 Step 1 → Step 2 diff 摘要（改写段落数 / 术语统一替换数 / 去 AI 味命中条数 / 论证强度校准数）
   - 📋 抽样段对照（2-3 段 `step1_literal` vs `step2_academic`）
   - 📚 术语命中表（本文出现的术语 × 选用译法 × 来源：预置库 / 用户库 / 模型推断）
3. **三选项询问**：
   ```
   ✋ Step 2 完成。是否进入 Step 3 雅化？
      [a] 继续雅化（采用当前术语和直译）
      [b] 修订后再雅化（你给术语/段落级修改意见，我应用后再问一次）
      [c] 就停在 Step 2（不雅化，只输出 01 + 02）
   ```
4. 选项 b 回环最多 3 轮，超出后让用户在 a/c 之间二选一。

---

## 输出 — 三档对照 + 双栏对照（默认全产，无 LaTeX）

> ⚠️ **强约束**：standard / full 模式下 **`07-bilingual.html` 必须生成**——它是双栏对照的默认主交付物。缺失 = 视为生成失败，不允许静默跳过。

| 文件 | 用途 | 必出模式 |
|---|---|---|
| `01-step1-literal.md` | Step 1 直译初稿 | quick / standard / full |
| `02-step2-academic.md` | Step 2 反思规范版 | standard / full |
| `03-step3-polished.md` | Step 3 哲学雅化终稿 | full |
| `04-bilingual.md` | 双栏对照（左原文 / 右终稿）| standard / full |
| `06-self-check.md` | 自检报告（术语命中率 / 占位保留率 / Provenance 完整性 / HTML 状态）| quick / standard / full |
| `07-bilingual.html` | 双栏 HTML（浏览器即开 + 双栏视图切换 + 段落复制）| **standard / full（必出）** |

**生成顺序**：01→02→03 三档 → 04 双栏 MD → 07 双栏 HTML → 06 自检报告。
**收尾断言**：应出文件未出齐时，显式报错「输出不完整：缺少 X」并给补救方案，不沉默交付。
**⛔ 占位符强制还原（交付前的最后一步，不可省略）**：
1. 交付前必须对**每个章节文件**执行还原——`python scripts/placeholder_tool.py restore --mapping {chN}.placeholders.json --input 03-chN-polished.md --output 还原版`（或用等价脚本把 `<TAG_N>` 逐项替换回 mapping 中的原文）；
2. 还原后必须扫描译文，**不得残留任何 `<[A-Z]+_\d+>` 形式的占位符**（正则 `r'<[A-Z]+_\d+>'`，出现即失败）；
3. 占位符还原为原文后，中文译文中的（人名/书名/引文/页码）括注即为原著原文，供读者对照查证；
4. 合并全书/生成 epub 时，必须以**还原后**的文本为准；桌面/交付文件同样不得含占位符。
5. 若交付物中发现占位符残留 = 输出不完整，须立即修复后重新交付。
**⛔ 元信息剥离（合并/交付时必须执行）**：
- 各章终稿文件（`03-chN-polished.md`）**头部允许**保留维护性元信息（`**原著**` / `**章节**` / `**术语决策**` / `**批次**` / `**译法约定**`），仅供译者内部对照；
- 但**合并全书、生成 epub/双栏等一切交付物时，必须剥离这些元信息块**：交付正文只含章节标题（`## 第X章 …`）与译文段落，不得出现"原著/章节/术语决策"等字样；
- 术语决策等元信息只写入 `06-self-check.md` 或 memory 日志，不进入交付正文。
**⛔ 段落标记剥离（交付正文不得带 pN 段号）**：
- 译文正文**一律不出现** `**p1**` / `**p2**` / `**pN**` 这类段落编号标记（也不得用 `p1:` / `p2:` 等其他段号形式）；
- 段落编号只允许出现在**内部工作稿**（Step 1/2 直译反思稿、与原文对齐的中间产物、双栏对照的原文侧定位信息）中，用于译者对齐与回溯；
- **一切交付物**（`03` 终稿、合并全书、epub、桌面文件、双栏 MD/HTML 的译文侧）中段落标记必须剥离：段落以自然段呈现，段与段之间空一行，不带头标、不带头号；
- 若交付物中发现 `**p\d+**` / `^p\d+[:：.]` 等段号残留 = 输出不完整，须剥离后重新交付。
**⛔ 翻译批注禁止（交付正文不得含"（DOI 元数据，保留原样）"等说明性括注）**：
- 交付正文**不得出现**任何翻译过程性的说明性括注，如 `（DOI 元数据，保留原样）`、`（原文如此）`、`（译注：…）`、`（保留拉丁/希腊/法语原词）`、`（此处为元数据）` 等；
- 这类说明只允许出现在**内部工作稿**（01/02/03 的维护性元信息区）或 `06-self-check.md` 中，供译者对照；合并/交付时必须整体剥离，包括 `DOI: 10.xxxx/...` 独立行；
- 交付前扫描：正则 `（[^（）]*(元数据|原文如此|译注|保留原样|保留拉丁|保留希腊|保留法语|保留德语)[^（）]*）` 与 `^DOI:` 命中即视为输出不完整，须删除后重新交付。
**⛔ 人名保留英文原文（不译成中文）**：
- **所有人名一律保留英文原名**（Descartes、Hume、Wittgenstein…），**不翻译成中文**，也不写成"中文（英文）"括注形式；
- 中文译文正文中引用人名时直接写英文原名（如"Descartes 认为……"），首次出现如需括注只括注**全名**（如"Descartes（René Descartes）"仅在确有需要时）；**禁止**写"笛卡尔（Descartes）""休谟（Hume）"这类"中文译名+英文括注"形式；
- 人名以原文（source 中实际出现的拼写）为准——若源文本人名拼写有误（如电子版错印），以原著通行的正确拼写为准，并在自检报告注明；
- 交付前扫描：正文中不得出现常见人名中文译名（笛卡尔/休谟/洛克/亚里士多德/维特根斯坦/罗素/柏拉图/苏格拉底/阿奎那/康德/安斯康姆/吉奇/赖尔/布伦塔诺/奇泽姆/普赖尔/黑尔/胡塞尔/弗雷格/詹姆斯/华生 等），出现即视为输出不完整，须修正为英文后重新交付（复合术语如"笛卡尔主义/Cartesianism""詹姆斯—朗格理论/James–Lange theory"属术语译名，可保留）。
**HTML 渲染契约**：[modules/bilingual-export.md](modules/bilingual-export.md)。

---

## 核心原则

### 1. 不修改用户原文件
读取原文 + 写到独立目录 `philosophy-translation-output/`。即使用户说"在原文上改"，也先产出独立目录再告知。

### 2. Provenance 三维度（防幻觉护城河）
每段译文必须可追溯到：页码/段落序号 + 章节标题 + 原文 excerpt（≥ 30 字）。三维度组合让 hallucination 无处遁形。

### 3. 外文原词与引文是不变量（IDEMPOTENT）
希腊/拉丁/德文原词、引文、人名、书名、页码、数字——这些是哲学文本中"不存在译法"的元素（原词本身即是论据的一部分）。Step 3 输出前用 `scripts/placeholder_tool.py --verify` 校验；失败 → 阻断输出，回退 Step 2 重跑。

### 4. 渐进式披露（按需加载）
本文件只做路由 + 原则 + 三步法概述。详细工作流在 `modules/*.md`，术语库/规则库在 `glossary/` `refs/`，脚本在 `scripts/`。

### 5. 术语库优先级
```
用户术语库（config/user-glossary.yaml）> 预置哲学库（glossary/philosophy-builtin.md）> 模型推断
```
用户库是**预留的人工输入接口**，用户随时可以补充/覆盖；预置库仅为起步基础，不视为权威。

---

## 🚧 异常与边界条件

| 场景 | 触发条件 | 处理动作 |
|---|---|---|
| **PDF 扫描件** | 文本层字符数 < 200 或图像比 > 80% | 阻断翻译，给三选项：[a] 用户提供文本层 PDF [b] 接受 OCR 风险（标 `ocr_warning=true`）[c] 终止 |
| **PDF 加密** | 抛 `PdfReadError` | 询问密码并临时解密到内存，不写回原文件 |
| **`placeholder_tool --verify` 失败** | 译文中占位符未还原 / 数字被改写 / 原词被翻译 | 阻断输出。展示具体失败 token，回退 Step 2 重跑（最多 2 次）；仍失败 → 标 `manual_review` |
| **段落 1:1 对应失败** | 译文段落数 ≠ 输入段落数 | 该段单独重跑 Step 1；连续 2 次失败 → 标 `manual_review` 等用户处理 |
| **术语库加载失败** | YAML 解析错误 / 文件不存在 | 明确提示；冲突时列冲突术语让用户选 keep [预置] / [自定义] / [双语并列]；解析错误 → 退化为不带术语库运行并在 06 标注 |
| **目录重名** | 同 ISO-time 重复触发 | 追加 `-r2 / -r3` 后缀新建，并在 `00-history.md` 写明上次产物路径 |
| **上下文超限** | 单段超 token 上限 | 按句号切分该段为子段，分别翻译后拼接；仍超限 → 标 `manual_review` |
| **`07-bilingual.html` 未生成** | standard/full 模式下缺失 | 视为输出失败。先基于 04 重新渲染一次；仍失败 → 06 顶部红字标注，并提示用户"请明确说『生成 HTML』后我可重试" |
| **输入是诗词/纯韵文** | 押韵诗体 | 本 skill 面向论证散文，韵律诗建议用文学翻译专用工具（scope 外） |

---

## 模块与参考索引

| 类别 | 文件 | 职责 |
|---|---|---|
| 输入路由 | [modules/input-router.md](modules/input-router.md) | text / markdown / pdf 分流 + 章节切片 + 占位掩码 |
| 三步翻译 | [modules/three-step-translation.md](modules/three-step-translation.md) | 直译→反思→雅化算法实现 |
| 散文塑形 | [modules/prose-shaping.md](modules/prose-shaping.md) | 哲学段落类型惯例 + 雅化 register 细则 |
| 双栏导出 | [modules/bilingual-export.md](modules/bilingual-export.md) | 三档对照 / 双栏 MD / 双栏 HTML |
| 预置术语库 | [glossary/philosophy-builtin.md](glossary/philosophy-builtin.md) | 分域哲学概念译名（起步基础，可被用户库覆盖） |
| 用户术语接口 | [config/user-glossary.template.yaml](config/user-glossary.template.yaml) | 人工术语库输入入口（优先级最高） |
| 占位保护 | [refs/foreign-term-preservation.md](refs/foreign-term-preservation.md) | 外文原词/引文/人名/书名不变量规则 |
| 去 AI 味 | [refs/ai-flavor-patterns.md](refs/ai-flavor-patterns.md) | 哲学向 AI 味目录（整合 academic-humanizer） |
| 保留清单 | [refs/preserve-list.md](refs/preserve-list.md) | 不要过度修正的清单（哲学特有项） |
| register 用词 | [refs/register-words.md](refs/register-words.md) | 哲学中文 register、高频误译、AI 味词汇表 |
| 脚本 | [scripts/placeholder_tool.py](scripts/placeholder_tool.py) | mask / restore / verify 参考实现 |

> ⛔ **Do NOT pre-load all refs/ files** —— 按路由触发器逐条加载即可。本文件 + 当前分支所需 2-3 个文件即覆盖任何输入类型。

---

## 🤖 无人值守续接（长书翻译机制）

> 长书（如整本哲学著作）翻译必然超过单回合输出上限、需要分多轮。本机制让翻译**无需用户反复说"继续"**：每轮自动续翻一章，直到全书完成。已在《Action, Emotion and Will》全书翻译（11 章 + 前言）中实战验证。

### 前提：状态必须全部落盘（本 skill 已满足）

每轮结束时，以下状态必须写入工作区（自动化据此无痛续接）：

| 状态 | 落盘位置 | 内容 |
|---|---|---|
| 章节译文 | `03-chN-polished.md` | 每章雅化终稿（占位符 100% 保留） |
| 全书累积 | `kenny-fullbook.md` | 已完成章节合并 |
| 电子书 | 桌面/输出目录 epub | `tools_fullbook_epub.py` 生成 |

> ⚠️ **epub 目录锚点规则（易错点）**：正文标题 id 用段落累计数生成（不连续，如 `c4`/`c35`/`c38`…），目录 nav 必须引用**正文实际生成的 id**（生成时记录 `(标题, hid)` 对），**不可**用章节序号（`c{i+2}`）硬编码——两者会对不上导致目录点击无效。生成后必须校验：nav 中每个 `href="text.xhtml#X"` 的 X 都真实存在于 text.xhtml 的 `id=` 中（实战踩坑：14 条目录 13 条失效）。
| 进度与术语 | `.workbuddy/memory/YYYY-MM-DD.md` | 已完成章节、术语决策、章节行号 |
| 原文文本 | 工作区 `*.md`（epub 提取产物） | 分章切片输入 |

### 自动化配置模板（按需创建/修改）

```
名称：哲学书籍翻译·无人值守续接
类型：recurring · FREQ=HOURLY;INTERVAL=1（每轮一章；可按需调频）
工作目录（cwds）：{工作区绝对路径}
Prompt：
【无人值守哲学书籍翻译·续接任务】
1. 检查状态：读取 {工作区}/kenny-action-emotion-will.md 确认章节范围；列出 philosophy-translation-output/ 下已有的 03-chN-polished.md；读取 .workbuddy/memory/ 最新日志获取术语决策与进度。
2. 判定：找出原书中尚未翻译的章节（未生成对应 03-chN-polished.md 者）。若全部已译 → 仅向今日 memory 日志追加一行"自动化检查：全书已译完，无待译章节"，不做翻译。
3. 若有未译章节：翻译下一章（按最小未译编号）。流程：从原文按行号切章 → 运行 philosophy-book-translator - v2/scripts/placeholder_tool.py 掩码 → 按本 skill 三步法产出雅化终稿（03-chN-polished.md）→ 校验占位符 100% 保留（缺失必须修复）→ **执行 restore 还原占位符并扫描无 `<[A-Z]+_\d+>` 残留** → **剥离段落标记（终稿与合并正文不得含 `**pN**` 段号）** → 以还原后文本合入 kenny-fullbook.md → 运行 tools_fullbook_epub.py 更新 epub → 将术语决策与进度追加到 memory 日志。
4. 纪律：术语沿用 memory 已记录决策；人名/引文/书名/页码/希腊拉丁原词以占位符保护且 100% 保留；哲学 register（精确、克制、无 AI 味）；不询问用户；每轮只处理一章。
```

### 使用流程

1. 用户提供待译长书 → 提取为文本（epub 用 `tools_epub_extract.py` 思路）→ 按本 skill 流程完成**第一章**（建立术语基线）。
2. 创建上述自动化（把 `<占位>` 换成实际路径/书名/行号）。
3. 自动化每小时自动续翻一章，直至全书完成；完成后自动空转（只记日志）。

### 注意事项

- **每轮一章**：质量优先；不要把多章塞进一轮（超限会截断、丢占位符）。
- **术语一致性靠 memory**：每轮结束必须把本章新增术语决策写入 memory，下一轮先读。
- **可管理**：用户可随时查看/暂停/删除/调整频率；项目结束后建议删除自动化。
- 替代方案（未采用，供参考）：子代理并行（快但术语一致性风险高）、续接文件 `CONTINUE.md`（可配合本机制增强断点可读性）。

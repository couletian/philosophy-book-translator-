# 双栏导出模块（输出裁剪：无 LaTeX）

> **本文件对应 academic-translation 的 bilingual-export.md，做了输出裁剪**：去掉 LaTeX 投稿版（`05-bilingual.tex`），保留 直译稿 / 反思稿 / 雅化终稿 / 双栏 MD / 双栏 HTML / 自检报告。

## 输出文件清单

| 文件 | 用途 | 必出模式 |
|---|---|---|
| `01-step1-literal.md` | Step 1 直译初稿 | quick / standard / full |
| `02-step2-academic.md` | Step 2 反思规范版 | standard / full |
| `03-step3-polished.md` | Step 3 哲学雅化终稿 | full |
| `04-bilingual.md` | 双栏对照（左原文 / 右终稿）| standard / full |
| `06-self-check.md` | 自检报告 | quick / standard / full |
| `07-bilingual.html` | 双栏 HTML（默认主交付物）| **standard / full（必出）** |

**生成顺序**：01→02→03 三档对照 → 04 双栏 MD → 07 双栏 HTML → 06 自检报告。
**收尾断言**：应出文件未出齐时，显式报错「输出不完整：缺少 X」并给补救方案，不沉默交付。
**⛔ 占位符强制还原**：04/07 及一切交付物必须基于**还原后**（restore 完成）的译文生成；生成后扫描全文，不得残留任何 `<[A-Z]+_\d+>` 占位符，否则视为输出失败、立即修复。
**⛔ 段落标记剥离**：交付正文（03 终稿、04 双栏译文侧、07 双栏 HTML 译文侧、合并全书、epub）一律不含 `**p1**`/`**p2**`/`**pN**` 段号标记，段间空一行呈现。段号只允许出现在 01/02 内部工作稿或双栏**原文侧**定位（如 `§2-p3`）。生成后扫描：`r'^\*\*p\d+\*\*\s*$'` 或 `r'^p\d+[:：.]'` 命中即视为输出失败，剥离后重新交付。
**⛔ 翻译批注剥离**：交付正文不得含 `（DOI 元数据，保留原样）`/`（原文如此）`/`（译注：…）` 等说明性括注及独立 `DOI:` 行；扫描 `（[^（）]*(元数据|原文如此|译注|保留原样|保留拉丁|保留希腊|保留法语|保留德语)[^（）]*）` 与 `^DOI:`，命中即删除后重新交付。
**⛔ 人名英文化**：交付正文人名一律英文原名（Descartes/Hume/Wittgenstein…），禁止"中文译名（英文）"括注（如"笛卡尔（Descartes）"）与单独中文译名（如"笛卡尔"）；复合术语（笛卡尔主义、詹姆斯—朗格理论、赖尔讲座）除外。生成后扫描常见人名中文译名，命中即修正后重新交付。

## 01 / 02 / 03 — 三档对照

每份文件按段落组织，每段带 Provenance 块：

```markdown
### §2-p3（p.41 · On the Concept of Being）

**原文**：To be is to be perceived. …（原文 excerpt）
**译文**：存在即被感知。……
**保留项**：`esse est percipi`（引文原词）
```

三档之间保留 1:1 段落对应，便于 diff。

## 04 — 双栏 MD

```markdown
| 原文 | 译文 |
|---|---|
| To be is to be perceived. | 存在即被感知。 |
```

- 表格行数 = 段落数，**原文列一字不改**（含原词与引文）
- 外文原词在译文中保留占位还原后的样子（原词保留，必要时括注译名）

## 07 — 双栏 HTML（默认主交付物）

**必须生成**（standard/full 模式）。结构要求：

```html
<!DOCTYPE html>
<html lang="zh">
<head>
  <meta charset="UTF-8">
  <title>{书名} · 译文对照</title>
  <style>/* 双栏布局 + 视口自适应 + 深/浅主题自适应 */</style>
  <script>/* 视图切换：对照 / 仅译文 / 仅原文 */</script>
</head>
<body>
  <header>
    <h1>{书名}</h1>
    <p class="meta">来源：{source} · 模式：{depth} · 术语库：{glossary_mode}</p>
    <p class="banner">⚙️ 已应用配置：英→中 · 精翻 · 预置+自定义合并</p>
  </header>
  <main>
    <!-- 每段：<section class="pair"><div class="src">原文</div><div class="tgt">译文</div></section> -->
  </main>
</body>
</html>
```

要求：
- **双栏对照**：左原文 / 右译文；窄屏自动改上下排列
- **视图切换**：对照 / 仅译文 / 仅原文（一个 JS 按钮组即可）
- **段落复制**：每段译文带复制按钮（便于摘抄）
- 原文与译文中的外文原词以 `<em>` 或斜体呈现，保持原样
- 不依赖外部 CDN（离线可开）

## 06 — 自检报告

每项都给出数值或状态：

```markdown
# 自检报告

- Provenance 覆盖率：{coverage_pct}（理想 ≥ 0.95）
- 占位符保留率：{placeholder_rate}（必须 1.0，含 TERM/QUOTE/NAME/TITLE/CITE/NUM）
- 数字保留率：{num_rate}（必须 1.0）
- 术语库命中率：{terms_hit_rate}
- 术语一致性：全文统一译法统计（列出冲突段落数）
- 论证强度校准：升级/削弱计数（应为 0，或列出 diff）
- HTML 状态：07-bilingual.html ✅ 生成 / ❌ 原因
- 用户术语库：{loaded|missing}（加载的条目数；冲突处理结果）
- 异常标注：ocr_warning / manual_review 段落列表
```

## 异常处理

| 场景 | 处理 |
|---|---|
| 07 HTML 未生成 | 视为输出失败。先基于 04 重渲染一次；仍失败 → 06 顶部红字标注 + 提示用户"请明确说『生成 HTML』后我可重试" |
| 环境不支持写 HTML | 06 顶部红字标注原因，不允许静默跳过 |
| 输出体积异常（译文 > 原文 2×）| 检查雅化阶段是否过度添加解释，提示用户 |

## 目录约定

- 输出目录：`philosophy-translation-output/{ISO-time}-{book-slug}/`
- 绝不写入用户原始文件路径
- 同目录重名：追加 `-r2 / -r3`，并写 `00-history.md` 注明上次产物路径

# Journal Submission Preflight

[English](README.md)

`journal-submission-preflight` 是一个轻量级的学术论文投稿包预检查工具。用户输入目标期刊名称，或直接提供作者指南文件，工具会尝试寻找/读取官方投稿要求，将明确规则抽取为本地 JSON profile，然后根据这个本地规则文件检查投稿包。

这个工具的定位很明确：**只检查，不修改**。它不会替你润色论文，也不会擅自改动文件，而是像投稿前的 checklist 一样，指出明确缺失、格式风险和可能影响投稿系统转换的问题。

## 工作流程

```text
输入目标期刊名称或作者指南
        |
        v
自动寻找或读取官方作者指南
        |
        v
抽取明确投稿要求
        |
        v
生成本地 JSON profile
        |
        v
扫描投稿包并生成检查报告
```

项目不再维护固定的期刊规则库。不同期刊的具体要求应当来自作者指南，并保存为可检查、可编辑、可复用的本地 profile。

## 功能范围

当前版本主要检查常见投稿要求：

- 投稿文件角色是必交、可选、禁止提交还是未知；
- 摘要词数是否超限；
- 关键词数量是否符合要求；
- highlights 是否存在、数量和字符数是否符合要求；
- graphical abstract 是否存在、格式和像素尺寸是否符合要求；
- 图片格式、DPI、像素尺寸和文件大小；
- 图号和表号是否连续；
- 正文中的图表引用是否与图表标题对应；
- 参考文献数量、正文引用范围和 DOI 基本格式；
- 利益冲突声明、数据可用性声明、基金声明和 CRediT 作者贡献声明；
- 英文论文中明显的拼写错误和中英文标点混用问题。

## 安装

在项目根目录运行：

```bash
python -m pip install -e .
```

## 基本用法

根据目标期刊名称自动检查：

```bash
paper-preflight check ^
  --package "D:\path\to\submission_package" ^
  --journal "Journal of the Mechanics and Physics of Solids" ^
  --out "D:\path\to\preflight_report.md"
```

工具会尝试在线寻找该期刊的官方作者指南。如果成功找到，会在本地生成：

```text
generated_profiles/<journal-name>.json
```

有些出版商网站会拦截自动请求。遇到这种情况时，生成的 profile 会记录尝试过的 URL 和错误原因；此时可以用 `--guide` 提供本地 PDF、DOCX、HTML 文件或可访问的作者指南链接。

也可以直接提供作者指南：

```bash
paper-preflight check ^
  --package "D:\path\to\submission_package" ^
  --journal "Sensors and Actuators A: Physical" ^
  --guide "D:\path\to\guide_for_authors.pdf" ^
  --out report.md
```

如果已经生成过 profile，后续可以直接复用：

```bash
paper-preflight check ^
  --package "D:\path\to\submission_package" ^
  --profile "generated_profiles/journal-of-the-mechanics-and-physics-of-solids.json" ^
  --out report.md
```

## 本地 Profile 语义

每类投稿文件在生成的 profile 中会被标记为：

- `required`：必交，缺失会报错；
- `optional`：可选，缺失不会报错；
- `forbidden`：不应提交，检测到会报错；
- `unknown`：作者指南没有明确说明，工具只提示是否检测到，不擅自判错。

示例：

```json
{
  "name": "Example journal",
  "file_requirements": {
    "manuscript": "required",
    "figures": "unknown",
    "highlights": "required",
    "graphical_abstract": "optional",
    "supplementary": "unknown",
    "cover_letter": "required"
  }
}
```

## 投稿包示例

```text
submission_package/
  manuscript.docx
  highlights.docx              # 如果生成的 profile 要求
  graphical_abstract.tif       # 如果生成的 profile 要求或作者主动提交
  supplementary_material.docx
  figures/
    Figure_1.tif
    Figure_2.tif
    Figure_3.tif
```

## 报告格式

输出报告为 Markdown 文件，主要包含：

1. 投稿文件清单；
2. 论文结构清单；
3. 摘要、关键词、图表、参考文献和声明部分的详细检查；
4. 图片诊断信息；
5. 明显拼写或标点问题。

每一项检查会被标记为：

- `[PASS]`：通过；
- `[FAIL]`：明确不符合要求；
- `[WARN]`：存在风险，建议检查；
- `[INFO]`：信息提示，不代表错误。

## 设计原则

这个项目不是论文润色工具，也不是自动改稿工具。它的目标是帮助作者在投稿前发现清晰、可验证的问题。

如果问题明确存在，工具会指出问题和证据；如果作者指南没有给出明确规则，工具不会编造要求。对于不影响投稿的小风格差异，工具也会尽量避免过度挑刺。

## 当前限制

- 作者指南发现和解析仍然是启发式的。重要投稿前，应人工检查生成的 JSON profile。
- 当前优先支持 DOCX 文稿检查，LaTeX 支持还在计划中。
- DOI 元数据在线核验尚未启用，目前只检查 DOI 基本格式。
- 工具不会判断论文的科学内容、创新性或论证质量。

后续计划见 [docs/ROADMAP.md](docs/ROADMAP.md)。

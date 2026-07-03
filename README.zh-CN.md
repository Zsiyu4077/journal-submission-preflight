# Journal Submission Preflight

[English](README.md)

`journal-submission-preflight` 是一个轻量级的学术论文投稿包预检查工具。它会根据目标期刊的作者指南或内置期刊规则，对投稿文件夹进行检查，并生成一份 Markdown 格式的检查报告。

这个工具的定位很明确：**只检查，不修改**。它不会替你润色论文，也不会擅自改动文件，而是像投稿前的 checklist 一样，指出明确缺失、格式风险和可能影响投稿系统转换的问题。

## 功能范围

当前版本主要检查常见投稿要求：

- 投稿文件清单是否完整；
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

使用内置期刊 profile 检查投稿包：

```bash
paper-preflight check ^
  --package "D:\path\to\submission_package" ^
  --journal-profile sensors-actuators-a ^
  --out "D:\path\to\preflight_report.md"
```

也可以提供作者指南文件。工具会尝试从作者指南中提取明确规则，例如摘要词数、关键词数量、highlights 要求、graphical abstract 要求和图片格式要求等。

```bash
paper-preflight check ^
  --package "D:\path\to\submission_package" ^
  --guide "D:\path\to\guide_for_authors.pdf" ^
  --journal-profile elsevier-general ^
  --out report.md
```

目前支持读取 TXT、PDF、DOCX、HTML 和网页 URL 形式的作者指南。

## 期刊文件要求

不同期刊对投稿文件的要求不一样。比如有些 Elsevier 期刊要求 `highlights`，但 `graphical abstract` 只是鼓励提交；有些期刊两者都要求；也有些期刊可能要求作者 biography、cover letter 或补充材料说明。

因此，本工具不会把某一个期刊的要求硬编码成所有期刊通用规则。每类文件在 profile 中可以被标记为：

- `required`：必交，缺失会报错；
- `optional`：可选，缺失不会报错；
- `forbidden`：不应提交，检测到会报错；
- `unknown`：作者指南未明确说明，工具只提示是否检测到，不擅自判错。

自定义 profile 示例：

```json
{
  "name": "Example journal",
  "file_requirements": {
    "manuscript": "required",
    "figures": "required",
    "highlights": "optional",
    "graphical_abstract": "unknown",
    "supplementary": "optional",
    "cover_letter": "required"
  }
}
```

## 投稿包示例

```text
submission_package/
  manuscript.docx
  highlights.docx              # 如果目标期刊要求
  graphical_abstract.tif       # 如果目标期刊要求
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

- 作者指南解析仍然是启发式的。对于重要投稿，建议使用内置 profile 或手动编写自定义 JSON profile。
- 当前优先支持 DOCX 文稿检查，LaTeX 支持还在计划中。
- DOI 元数据在线核验尚未启用，目前只检查 DOI 基本格式。
- 工具不会判断论文的科学内容、创新性或论证质量。

后续计划见 [docs/ROADMAP.md](docs/ROADMAP.md)。

# 怎么读 Audit Passport

`babata report` 写出三份文件，默认在 `reports/`，可用 `--out DIR` 指定目录：

| 文件 | 给谁 | 内容 |
|---|---|---|
| `REPORT.html` | 人 | 单文件审计凭证：结论、五条检查、声明与证据表、哈希链、复核命令、限制 |
| `REPORT.md` | 终端 / GitHub | 同一内容的 Markdown 版 |
| `report.json` | 程序 / CI | `schema: audit-report/1`：`verdict`、`checks`、`claims`、`runs`、`chain`、`findings`、`report_sha256` |

示例：[`docs/sample/REPORT.html`](sample/REPORT.html)（由 `examples/mini_project` 生成）。

## 页面结构

| 区块 | 内容 |
|---|---|
| **刊头与题签** | 工具名、版本、生成时间；右侧竖排「审计凭证」 |
| **结论** | 印章（通过为「验讫」，失败为「存疑」）、`AUDITED` 或 `FAILED`、一句话、四个计数（声明 / 运行 / 文档 / 通过） |
| **印面** | 由链头哈希生成的图形 + `report sha256` 全长值 |
| **中文摘要** | 2 条要点（失败时 1 条） |
| **核查** | 五张检查格：名称、中文注、`✓ PASS` / `✗ FAIL`。失败的格子列出 `问题`、报错原文与 `↳ 位置` |
| **声明与证据** | 每个数字一行：值、kind、run、json_path、输出的 sha、spec 的 sha、在文档中出现的位置、✓/✗ |
| **哈希链** | 每个 run 的 manifest 指纹与计数，加 `HEAD`；`HEAD` 是外部锚 |
| **自行复核** | 两条命令：重跑检查、比对输出哈希 |
| **问题清单** | 仅失败时出现；每条含检查名、消息、位置 |
| **此证不足** | 三条限制 |

## 细节

- **`found_at`**：在 `documents` 列出的文本里逐行搜索该 claim 的 `value`（子串），取首次出现的行，写成 `path:line`；文件在项目内写相对路径，否则写绝对路径；找不到显示 `—`。搜索是文本级包含判断。
- **`report_sha256`**：对去掉 `generated` 与 `report_sha256` 字段后的报告 JSON 做规范化哈希（`sort_keys=True`、无多余空白、UTF-8），所以同一项目状态重复生成得到相同值。完整值在 `report.json`；HTML 页脚只显示前 16 位。
- **失败时**：`report` 退出码为 1，`report.json` 的 `verdict` 为 `fail`、`findings` 非空；页面显示 `FAILED`、「存疑」印，未通过的检查格与表格行标红。
- **版式与主题**：亮色为宣纸、暗色为夜读，跟随系统 `prefers-color-scheme`；嵌入 DeepSeek Harness 侧边栏时由宿主注入 `:root` 变量，跟随宿主主题。
- **打印**：Ctrl+P 输出 A4；`@media print` 改为黑白，隐藏题签、角饰与纸纹，并避免卡片与表格行跨页。
- **离线**：无 CDN、无外链字体、无图片文件、无 JS；纸张纹理、回纹与印章都是 CSS 与内联 SVG。

## 它不能证明什么

1. **tamper-evident，不是 tamper-proof**：能重写整个项目目录的人可以重算整条链。把 `runs/HEAD` 锚到项目外（远端、tag、时间戳）才能提高难度。
2. 它检查的是文档与本项目记录一致，不是世界本来如此；`recompute` 不重新推导统计量。
3. 不能替代预注册，也不做抽样复跑。

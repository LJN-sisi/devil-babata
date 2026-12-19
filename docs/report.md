# 报告怎么读：Audit Passport

`babata report` 生成三份文件（默认写到 `reports/`，可用 `--out DIR` 改）：

| 文件 | 给谁 | 内容 |
|---|---|---|
| `REPORT.html` | **读者** | 单文件审计凭证：打开浏览器即可读，也可打印成 A4 |
| `REPORT.md` | 终端 / GitHub | 同一内容的纯文本版 |
| `report.json` | 机器 / CI | `schema: audit-report/1`，含 `verdict`、`checks`、`claims`、`runs`、`chain`、`findings`、`report_sha256` |

示例：`docs/sample/REPORT.html`（由 `examples/mini_project` 生成）。

## 一、从上往下读

| 区块 | 看什么 | 意味着什么 |
|---|---|---|
| **Masthead** | 工具名、版本、仓库 | `babata · execution-evidence audit` / `devil-babata` |
| **Hero** | 大字 `AUDITED` 或 `FAILED`，一行结论，四个计数 | 全部检查通过才会是 `AUDITED`；失败时显示红色 `FAILED` 并给出几条未过 |
| **指纹** | 右上角图形 + `report sha256` | 图形由链头哈希确定（同样输入 → 同样图形）；指纹是报告自身内容的哈希 |
| **中文摘要** | 3 条要点 | 给中文读者的速览 |
| **Checks** | 5 个检查卡片：✓/✗ + 一句规则 | 每张卡片都写出它检查什么 |
| **Claims → evidence** | 每个数字一行：值、kind、run、json_path、output sha、spec sha、出现位置、✓/✗ | 这是"这个数从哪来"的回执 |
| **The chain** | run 块 + `prev →` 连线 + 红框 HEAD | 哈希链的直观形态；`HEAD` 就是外部锚 |
| **Verify it yourself** | 两条命令 | 复制即可自行复核 |
| **Findings** | 只在失败时出现 | 每条含检查名、消息、位置 |
| **What this does not establish** | 四条限制 | 这份凭证**不能**证明什么 |

## 二、几处细节

- **`found_at`**：报告会在 `documents`（`audit.toml` 里列的发表文本）里搜 claim 的值首次出现的行号，
  写成 `path:line`；找不到则显示 `—`。
- **kind**：`measured` / `derived` / `assumed`。`assumed` 只要出现在发表文本里就会让 `kinds` 报错。
- **`report_sha256`**：对象是去掉 `generated` 与自身后的**规范化 JSON**，所以同样的项目状态连跑两次指纹相同；
  验证方法：看 `report.json` 的 `report_sha256` 是否与 `REPORT.html` 页脚一致。
- **打印**：按 Ctrl+P，A4 单栏；`@media print` 已把配色改成浅色、避免卡片跨页。
- **深浅色**：跟随系统 `prefers-color-scheme`。
- **无外部资源**：没有 CDN、没有外链字体、没有图片文件；整个 HTML 离线可开。
- **失败时**：`report` 退出码为 1，`verdict` 为 `fail`，`findings` 非空。

## 三、它不能证明什么

1. **tamper-evident，不是 tamper-proof**：能重写整个目录的人可以把链重算一遍。
   要把 "改了看得出来" 升级为 "改不了"，需要把 `runs/HEAD` 锚到外部（远端仓库 / 时间戳）。
2. 它检查的是"文档与本项目记录是否一致"，不是"世界是否如此"。
3. `recompute` 比的是"文档值 == 该次运行输出"，不是"该次运行算得对"。
4. 不能替代预注册；本轮也没有抽样复跑。

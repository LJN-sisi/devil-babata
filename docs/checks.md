# 参考：数据模型、五条检查与扩展

这篇文档提供字段与规则，供查阅。设计动机见 [`architecture.md`](architecture.md)，报告页面说明见 [`report.md`](report.md)。

## 数据模型

```
<project>/
  audit.toml
  runs/
    index.jsonl              # 追加型哈希链
    HEAD                     # 最后一条索引记录的哈希
    <run_id>/
      manifest.json
  meta/claims.json           # 数字 -> 运行 的绑定（路径由 audit.toml 指定）
  documents（可选）          # audit.toml 列出的发表文本，kinds 会扫描它们
```

### `audit.toml`

```toml
[paths]
runs = "runs"                       # 默认 runs
claims = "meta/claims.json"
documents = ["published/paper.md"]  # 默认空列表

[state]
reports = "reports"                 # 默认 reports
```

相对路径都相对 `audit.toml` 所在目录解析。

### `manifest.json`

| 字段 | 内容 |
|---|---|
| `run_id` / `ts` / `argv` | 运行标识、UTC 时间、命令行 |
| `spec` / `spec_hash` | 测量定义（判官、锚点、种子……）及其指纹 |
| `inputs` / `outputs` | `[{path, sha256}]`，路径相对项目根 |
| `counts` | `{total, used, excluded: {原因: 数量}}`，可省略 |
| `status` / `exit_code` | 运行是否成功 |

`spec_hash = sha256(规范化 JSON(spec))`；规范化指 `json.dumps(spec, ensure_ascii=False, sort_keys=True, separators=(",", ":"))` 的 UTF-8 字节。

### `claims.json`

```json
{"claims": [
  {"id": "slope", "value": "0.042", "kind": "derived", "run": "r_auc",
   "output": "runs/r_auc/out.json", "json_path": "slope",
   "spec_hash": "<与 manifest 相同>"}
]}
```

| 字段 | 说明 |
|---|---|
| `id` | 声明的名字，出现在 finding 与报告表格里 |
| `value` | 写进文档的值；数值比较带 5e-4 容差，建议写成字符串 |
| `kind` | `measured` / `derived` / `assumed` |
| `run` | 对应的 `run_id` |
| `output` | 该 run 声明的输出文件（相对项目根） |
| `json_path` | 以 `.` 分隔的键路径，在 `output` 的 JSON 里取值 |
| `spec_hash` | 必须等于对应 manifest 的 `spec_hash` |

### 哈希链

`runs/index.jsonl` 每行一条记录：`{seq, run, manifest_sha256, prev}`。

- `manifest_sha256` = 对应 manifest 的规范化 JSON 的 sha256；
- `prev` = 上一条记录的规范化 JSON 的 sha256（第一条为空串）；
- `runs/HEAD` = 最后一条记录的规范化 JSON 的 sha256；
- 以 `runs/HEAD` 作为外部锚：把它提交、打 tag 或加时间戳。

## 五条检查

每条检查是 `Config -> list[Finding]` 的纯函数；只要有一条 `level="error"` 的 finding，该检查即 FAIL。

| 检查 | 读取 | 判定 |
|---|---|---|
| `evidence` | `runs/`、claims | 链完整（见下）；每条 claim 的 run 在索引中；manifest 的 `status == "success"`；claim 的 `output` 在 manifest 的 outputs 中；若该文件存在，其当前 sha256 等于记录值。索引为空也报错 |
| `recompute` | claims、output 文件 | claim 具备 `output`、`json_path`、`value` 时：按 `json_path` 取值；数值差超过 5e-4 报错，非数值按字符串比较；output 不存在或 `json_path` 找不到也报错 |
| `spec` | claims、manifest | 有 manifest 的 claim：`claim.spec_hash == manifest.spec_hash` |
| `conservation` | 全部 manifest | 有 `counts` 的 run：`total == used + sum(excluded)` |
| `kinds` | claims、documents | `kind` 必须是三种之一；`assumed` 的 `value` 只要出现在任一 documents 文件的文本中（子串）就报错 |

`evidence` 报出的链问题包括：索引为空、`prev` 不接、`HEAD` 与最后一条记录不符、manifest 缺失、manifest 在记录之后被改动。claim 指向的输出文件被删除时，`evidence` 不比对该文件；若 claim 有 `json_path`，`recompute` 会报 `output missing`。

## 记录一次运行

```python
from babata.evidence import record_run

record_run(
    ".", "r_auc",
    spec={"judge": "rule-v1", "anchor": "prompt_end", "seed": 0},
    inputs=["data/results.csv"],
    outputs=["runs/r_auc/out.json"],
    counts={"total": 40, "used": 36, "excluded": {"truncated": 4}},
)
```

`record_run` 写入 `runs/<run_id>/manifest.json`、追加一条索引记录、更新 `runs/HEAD`。注意：

- 它固定写入 `<项目根>/runs/`；若把 `[paths].runs` 改成别的目录，需要按上面的格式自行维护 index 与 HEAD。
- 重复对同一个 `run_id` 调用会追加一条新记录，旧记录对应的 manifest 随即变脏，`evidence` 会报「manifest changed after it was recorded」。重跑请换新的 `run_id`。
- 手动写 manifest 也可以，但 `manifest_sha256` 必须按规范化 JSON 计算。

## 加一条检查

1. 在 `src/babata/checks.py` 写 `def check_xxx(cfg: Config) -> list[Finding]`；
2. 把它加进 `CHECKS` 列表；
3. 在 `src/babata/drill.py` 加一个破坏动作和期望的检查名（`drill` 的破坏动作按 `examples/mini_project` 的布局写死路径）；
4. 更新 `README.md` 的检查表和 `docs/report.md` 的方块说明，如有必要更新示例。

## 退出码

| 命令 | 0 | 1 |
|---|---|---|
| `check` | 五条检查全部 PASS | 任一检查 FAIL |
| `drill` | 5 / 5 都被抓到 | 有检查没响 |
| `report` | `verdict == pass` | `verdict == fail`（三份文件仍会写出） |

命令行用法错误由 argparse 返回 2。`--version` 输出 `devil-babata 0.1.0`。

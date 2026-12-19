# 规则与字段：五条检查、schema、怎么扩展

> 这是 **reference**（查规则用）；设计动机见 [`architecture.md`](architecture.md)。

## 一、数据模型

```
runs/
  index.jsonl                # 追加型哈希链，每条：{seq, run, manifest_sha256, prev}
  HEAD                       # 最后一条记录的哈希（外部锚就锚它）
  <run_id>/
    manifest.json            # 见下
meta/claims.json             # 数字 → 运行 的绑定
documents = [...]            # audit.toml 里列的发表文本（kinds 扫描它们）
```

`manifest.json`：

| 字段 | 含义 |
|---|---|
| `run_id` / `ts` / `argv` | 标识、UTC 时间、命令行 |
| `spec` / `spec_hash` | 测量定义（判官、锚点、种子、题集…）及其指纹 |
| `inputs` / `outputs` | `[{path, sha256}]` |
| `counts` | `{total, used, excluded: {原因: 数量}}` |
| `status` / `exit_code` | 是否成功 |

`claims.json`：

```json
{"claims": [
  {"id": "slope", "value": "0.042", "kind": "derived", "run": "r_auc",
   "output": "runs/r_auc/out.json", "json_path": "slope", "spec_hash": "…"}
]}
```

## 二、五条检查的精确规则

| 名称 | 输入 | 规则 | 备注 |
|---|---|---|---|
| `evidence` | `runs/index.jsonl`、`runs/*/manifest.json`、claims | 链：`prev` 相接、`HEAD` == 最后一条记录的哈希、每个 manifest 的规范哈希 == 索引里记的 `manifest_sha256`；每条 claim 的 run 在索引里且 `status=success`；其 `output` 在 manifest 的 outputs 里，且当前文件哈希 == 记录的哈希 | 索引为空报错；manifest 缺失也会报 |
| `recompute` | claims + output 文件 | 按 `json_path`（点分隔）从 output JSON 取值，`|got - value| <= 5e-4`；非数值按字符串比 | `json_path` 缺失报错；`value` 建议写成 3 位小数字符串 |
| `spec` | claims + manifest | `claim.spec_hash == manifest.spec_hash` | `spec_hash = sha256(canonical(spec))`，canonical 为 `sort_keys=True, separators=(",",":")` 的 JSON |
| `conservation` | 所有 manifest | 有 `counts` 时：`total == used + Σ excluded.values()` | 无 `counts` 的 run 跳过 |
| `kinds` | claims + `documents` | `kind ∈ {measured, derived, assumed}`；`assumed` 的 `value` 不得出现在任一 documents 文件文本里 | 字符串包含判断 |

## 三、记录一次运行

```python
from sourceaudit.evidence import record_run, spec_hash

record_run(".", "r_auc", spec={"judge": "rule-v1", "seed": 0},
           inputs=["data/results.csv"],
           outputs=["runs/r_auc/out.json"],
           counts={"total": 40, "used": 36, "excluded": {"truncated": 4}})
```

- `record_run` 会写 `runs/<run_id>/manifest.json`、追加 `runs/index.jsonl`、更新 `runs/HEAD`；
- 自己写 manifest 也可以，但 `manifest_sha256` 必须是对**规范化 JSON** 求的哈希；
- 同一个 `run_id` 重复记录会**新增一条索引记录**（链上就有两次），如果确实重跑，请用新的 `run_id`。

## 四、怎么加一条检查

1. 在 `src/sourceaudit/checks.py` 写 `def check_xxx(cfg) -> list[Finding]`；
2. 加进 `CHECKS` 列表；
3. 在 `src/sourceaudit/drill.py` 加一个破坏动作与期望检查名；
4. 同步 `README.md` 的表格与 `examples/mini_project`（如果想演示）。

> 没有反例的检查不值得信任：至少在 `drill` 里留一个。

## 五、退出码

| 命令 | 0 | 非 0 |
|---|---|---|
| `check` | 五条全 PASS | 有 FAIL（或链断/缺文件） |
| `drill` | 5 / 5 全部抓到 | 有检查没响 |
| `report` | 写出 `reports/REPORT.md` | 写失败 |

# 指标映射报告

对照 `sls_xtrace_apm_metric_reference.md`，将 `2025-06-06/metric-parquet/` 下的真实数据映射为 SLS metricstore 标准 5 列格式，分流输出到三个 metricstore。

## 一、项目目标

将 AIOps Challenge 2025 开源数据（14 列 RED 格式 + infra 宽表格式）转换为符合 SLS metricstore 规范的 5 列标准格式：

| 列名 | 类型 | 说明 |
|---|---|---|
| `__time_nano__` | string | epoch 纳秒时间戳（UTC） |
| `__name__` | string | 标准指标名，如 `arms_app_requests_count_ign_destid_endpoint_prpc_rpc` |
| `__value__` | string | 数值（cast double），保留原始精度 |
| `__labels__` | string | label 集合，`k1#$#v1\|k2#$#v2\|...` 格式 |
| `__topic__` | string | 空字符串 |

- 时间戳：输入数据 `time` 字段为 UTC ISO 8601（如 `2025-06-05T16:00:00Z`），用 `datetime.fromisoformat` 解析为 UTC-aware datetime，`timestamp() * 10^9` 转为 epoch 纳秒，无时区偏移。
- 数值：`__value__` 保留原始 `float` 精度，以字符串写入。
- 映射原则：对照参考文档有明确对应指标名的才映射，没有的跳过并在日志中记录。

## 二、映射结果概览

| Store | 条数 | 来源 |
|---|---|---|
| `metricstore-apm-metrics` | 873,681 | APM RED + infra Host/Container 有对应项 |
| `metricstore-apm-metrics-detail` | 107,962 | APM rrt/rrt_max 延迟分位数 |
| `metricstore-apm-metrics-custom` | 0 | 本数据集中无 OTel 原生指标 |

处理日期：2025-06-06

---

## 三、数据源说明

### 3.1 APM 数据

**路径**：`metric-parquet/apm/pod/*.parquet`、`metric-parquet/apm/service/*.parquet`

**Schema**（14 列固定 RED 格式）：

```
time, object_id, object_type, request, response, rrt, rrt_max,
error, error_ratio, client_error, client_error_ratio,
server_error, server_error_ratio, timeout
```

- `object_type` = `pod` 或 `service`
- `object_id` = 实体名（如 `adservice-0`、`adservice`）
- 其余 11 列为指标值，每列展开为一条 SLS 记录
- `time` 为 UTC ISO 8601

**示例**：
```json
{
  "time": "2025-06-05T16:00:00Z",
  "object_id": "adservice-0",
  "object_type": "pod",
  "request": 658,
  "rrt": 3227.73,
  "error": 6,
  "error_ratio": 0.9
}
```

### 3.2 Infra 数据

**路径**：`metric-parquet/infra/infra_node/*.parquet`、`metric-parquet/infra/infra_pod/*.parquet`

**Schema**（通用宽表，共享元数据列 + 1 个值列）：

```
time, instance, kpi_key, kpi_name, kubernetes_node, namespace,
pod, object_type, device, mountpoint, cf, sql_type, type, <value_column>
```

- `kpi_key` = 指标标识（如 `pod_cpu_usage`）
- `kpi_name` = 中文指标名（如 `CPU使用率`）
- 值位列名 = `kpi_key` 本身（去前缀），由 `_find_value_column()` 动态检测
- `time` 为 UTC ISO 8601

**示例**：
```json
{
  "time": "2025-06-05T16:00:00Z",
  "kpi_key": "pod_cpu_usage",
  "kpi_name": "CPU使用率",
  "pod": "checkoutservice-1",
  "namespace": "hipstershop",
  "pod_cpu_usage": 0.0
}
```

---

## 四、APM 列映射

对照文档 §metricstore-apm-metrics — RED 指标。每行 14 列数据展开为 11 条 SLS 记录，每条记录对一个指标列。

| 原始列 | `__name__` | Store | 类别 | `__labels__` 内容 |
|---|---|---|---|---|
| `request` | `arms_app_requests_count_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED | entity_id, entity_type, metric_category |
| `response` | `arms_app_requests_response_count_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED | 同上 |
| `rrt` | `arms_uni_requests_latency_milliseconds` | apm-detail | Percentile | 同上 + quantile=0.5 |
| `rrt_max` | `arms_uni_requests_latency_milliseconds` | apm-detail | Percentile | 同上 + quantile=1.0 |
| `error` | `arms_app_requests_error_count_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED | entity_id, entity_type, metric_category |
| `error_ratio` | `arms_app_requests_error_ratio_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED | 同上 |
| `client_error` | `arms_app_requests_client_error_count_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED | 同上 |
| `client_error_ratio` | `arms_app_requests_client_error_ratio_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED | 同上 |
| `server_error` | `arms_app_requests_server_error_count_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED | 同上 |
| `server_error_ratio` | `arms_app_requests_server_error_ratio_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED | 同上 |
| `timeout` | `arms_app_requests_timeout_count_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED | 同上 |

**ign 后缀说明**：`_ign_destid_endpoint_prpc_rpc` 表示聚合掉了 destId、endpoint、parentRpc、rpc 四个维度，保留 service/host 级别的 label。这对应真实数据中仅有 `object_id`（entity）和 `object_type`（pod/service）两个维度的情况。

**输出示例**：
```
__time_nano__: 1749139200000000000
__name__:      arms_app_requests_count_ign_destid_endpoint_prpc_rpc
__value__:     658
__labels__:    entity_id#$#adservice-0|entity_type#$#pod|metric_category#$#RED
__topic__:     
```

---

## 五、Infra kpi_key 映射

### 5.1 已映射（对照文档 Host / Container 有对应项）

共 14 个 kpi_key，均映射到 `metricstore-apm-metrics`。

#### Pod → Container 指标

对照文档 §metricstore-apm-metrics — Container metrics (`arms_container_*`)

| kpi_key | `__name__` | 类别 | labels |
|---|---|---|---|
| `pod_cpu_usage` | `arms_container_cpu_total` | Container | pod, object_type, metric_category |
| `pod_memory_working_set_bytes` | `arms_container_mem_usage` | Container | 同上 |
| `pod_network_receive_bytes` | `arms_container_net_in_bytes` | Container | 同上 |
| `pod_network_receive_packets` | `arms_container_net_in_packets` | Container | 同上 |
| `pod_network_transmit_packets` | `arms_container_net_out_packets` | Container | 同上 |

**输出示例**：
```
__time_nano__: 1749225120000000000
__name__:      arms_container_net_out_packets
__value__:     115.88
__labels__:    metric_category#$#Container|pod#$#productcatalogservice-1|object_type#$#pod
__topic__:     
```

#### Node → Host 指标

对照文档 §metricstore-apm-metrics — Host metrics (`arms_system_*`)

| kpi_key | `__name__` | 类别 | labels |
|---|---|---|---|
| `node_memory_MemTotal_bytes` | `arms_system_mem_total_bytes` | Host | node, object_type, metric_category |
| `node_memory_MemAvailable_bytes` | `arms_system_mem_free_bytes` | Host | 同上 |
| `node_filesystem_size_bytes` | `arms_system_disk_total_bytes` | Host | 同上 |
| `node_filesystem_free_bytes` | `arms_system_disk_free_bytes` | Host | 同上 |
| `node_filesystem_usage_rate` | `arms_system_disk_used_ratio` | Host | 同上 |
| `node_network_receive_bytes_total` | `arms_system_net_in_bytes` | Host | 同上 |
| `node_network_transmit_bytes_total` | `arms_system_net_out_bytes` | Host | 同上 |
| `node_network_receive_packets_total` | `arms_system_net_in_packets` | Host | 同上 |
| `node_network_transmit_packets_total` | `arms_system_net_out_packets` | Host | 同上 |

### 5.2 已跳过（对照文档无对应指标名）

#### Node（7 个跳过）

| kpi_key | kpi_name | 跳过原因 |
|---|---|---|
| `node_cpu_usage_rate` | CPU使用率 | 文档有 `arms_system_cpu_user/_system/_idle/_io_wait`，是 CPU 时间占比分解而非整体使用率 |
| `node_memory_usage_rate` | 内存使用率 | 文档 Host 内存指标仅有 `_total/_used/_free/_cached/_buffers_bytes`，无 `_usage_rate` |
| `node_disk_read_bytes_total` | 成功读取的字节数 | 文档 `arms_system_disk_*` 仅有 `_total/_used/_free_bytes` 和 `_used_ratio`，无读/写分离 |
| `node_disk_read_time_seconds_total` | Read time ms | 文档无磁盘读写耗时指标 |
| `node_disk_write_time_seconds_total` | Write time ms | 同上 |
| `node_disk_written_bytes_total` | 成功写入的字节数 | 文档无磁盘写指标 |
| `node_sockstat_TCP_inuse` | TCP_inuse | 文档无 TCP socket 指标 |

#### Pod（4 个跳过）

| kpi_key | kpi_name | 跳过原因 |
|---|---|---|
| `pod_fs_reads_bytes` | 累计读取字节数 | 文档 `arms_container_*` 无文件系统读写指标 |
| `pod_fs_writes_bytes` | 写入字节的累积计数 | 同上 |
| `pod_network_transmit_bytes` | 传输字节的累积计数 | 文档 `arms_container_*` 有 `_in_bytes` 但无 `_out_bytes`，仅有 `_out_packets` 和 `_out_drop` |
| `pod_processes` | 进程数 | 文档 `arms_container_*` 无进程数指标 |

#### TiDB / PD / TiKV（整体跳过，41 个 kpi_key）

| 目录 | 说明 |
|---|---|
| `infra/infra_tidb/` | TiDB 数据库指标（`block_cache_size`、`qps`、`duration_95th` 等 13 个），不在 APM 参考文档范围 |
| `other/infra_pd_*` | PD 集群管理指标（`region_count`、`store_up_count` 等 17 个），不在 APM 参考文档范围 |
| `other/infra_tikv_*` | TiKV 存储指标（`raft_apply_wait`、`rocksdb_write_stall` 等 18 个），不在 APM 参考文档范围 |

---

## 六、运行方式

```bash
source .venv/bin/activate
python src/data_mapper.py data/2025-06-06 -o ./output
```

实现代码：[src/data_mapper.py](../src/data_mapper.py)

## 七、输出结构

```
output/2025-06-06/
├── metricstore-apm-metrics/
│   └── metricstore-apm-metrics_2025-06-06.parquet    873,681 条
├── metricstore-apm-metrics-detail/
│   └── metricstore-apm-metrics-detail_2025-06-06.parquet  107,962 条
└── metricstore-apm-metrics-custom/
    └── metricstore-apm-metrics-custom_2025-06-06.parquet       0 条（空文件）
```

每个 parquet 文件均为 5 列 SLS 标准 schema：`__time_nano__`, `__name__`, `__value__`, `__labels__`, `__topic__`。

## 八、处理统计

| 类别 | 文件数 | 输入行数 | 输出条数 | 说明 |
|---|---|---|---|---|
| APM pod | 29 | ~38,000 | ~424,000 | 每行展开为 11 条 |
| APM service | 11 | ~15,700 | ~172,000 | 每行展开为 11 条 |
| Infra node (已映射) | 9/16 | ~143,000 | ~143,000 | 仅 9 个有对应的 kpi_key 被映射 |
| Infra pod (已映射) | 5/9 | ~261,000 | ~261,000 | 仅 5 个有对应的 kpi_key 被映射 |
| Infra node (跳过) | 7/16 | ~174,000 | 0 | 无对应指标名 |
| Infra pod (跳过) | 4/9 | ~216,000 | 0 | 无对应指标名 |
| Infra tidb / other | ~30 | ~96,000 | 0 | 不在 APM 参考文档范围 |

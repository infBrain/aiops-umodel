# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

AIOps Challenge 2025 故障检测与根因分析数据集项目。基于微服务应用（hipstershop）在 Kubernetes 上的可观测性数据，对 400 个注入故障案例进行根因定位。

**核心任务**：将 `2025-06-06/metric-parquet/` 下的真实数据，对照 `sls_xtrace_apm_metric_reference.md` 中定义的标准指标名进行映射，输出为符合 SLS metricstore 5 列 schema 的 parquet 文件，分流到三个 metricstore。

## Python environment

```bash
source .venv/bin/activate
pip install pyarrow  # parquet 读写，已安装
```

## 数据集结构

### 目录布局

```
<date>/                              # 每天一个目录，如 2025-06-06
├── log-parquet/                     # log_filebeat-server_<date>_HH-00-00.parquet × 24
├── metric-parquet/
│   ├── apm/
│   │   ├── pod/                     # pod_<svc>-<n>_<date>.parquet（14 列固定 RED schema）
│   │   └── service/                 # service_<svc>_<date>.parquet（14 列固定 RED schema）
│   ├── infra/
│   │   ├── infra_node/              # infra_node_node_<metric>_<date>.parquet（通用宽表）
│   │   ├── infra_pod/               # infra_pod_pod_<metric>_<date>.parquet（通用宽表）
│   │   └── infra_tidb/              # infra_tidb_<metric>_<date>.parquet
│   └── other/                       # infra_pd_*, infra_tikv_* 等
└── trace-parquet/                   # trace_jaeger-span_<date>_HH-00-00.parquet × 24
```

跨 18 天（2025-06-06 ~ 2025-06-29，部分日期缺失）。

### 两种数据 schema

**APM 数据**（`metric-parquet/apm/pod/` 和 `metric-parquet/apm/service/`）— 14 列固定 RED：

```
time, object_id, object_type, request, response, rrt, rrt_max,
error, error_ratio, client_error, client_error_ratio,
server_error, server_error_ratio, timeout
```

**Infra 数据**（`metric-parquet/infra/`）— 通用宽表，共享元数据列 + 1 个值列：

```
time, instance, kpi_key, kpi_name, kubernetes_node, namespace,
pod, object_type, device, mountpoint, cf, sql_type, type,
<value_column>  ← 文件名决定列名
```

### 涉及微服务

adservice, cartservice, checkoutservice, currencyservice, emailservice, frontend, paymentservice, productcatalogservice, recommendationservice, shippingservice, redis-cart

### input.json 结构

```json
[{
  "Anomaly Description": "自然语言故障描述 + 时间范围",
  "uuid": "345fbe93-80"
}]
```

### groundtruth.jsonl 字段

| 字段 | 含义 |
|---|---|
| `uuid` | 故障标识，对应 input.json |
| `fault_category` | 故障大类（stress test / network attack / pod fault / node fault） |
| `fault_type` | 细分类型 |
| `instance_type` | 故障层级：`pod` / `service` / `node` |
| `service` | 所属微服务名 |
| `instance` | 故障注入对象（service 名/pod 名/node 名，网络类为 [source, dest]） |
| `source` / `destination` | 网络类故障的源和目标 service |
| `start_time` / `end_time` | 故障持续范围（UTC, ISO 8601） |
| `key_observations` | 关键可观测信号：`{type, subtype?, keyword[]}` |
| `key_metrics` | reason 字段关键词评分依据 |
| `fault_description` | reason 字段语义相似度评分依据 |

### 故障类型速查

| instance_type | fault_type 示例 |
|---|---|
| `service` | network_delay, network_loss, network_corrupt, cpu_stress, memory_stress, pod_failure, pod_kill, jvm-exception, jvm-gc, jvm-latency, jvm-cpu-stress, dns-error, target_port_misconfig, erroneous-code |
| `pod` | cpu_stress, memory_stress, pod_failure, pod_kill, jvm-exception, jvm-gc, jvm-latency, jvm-cpu-stress, dns-error, io-fault |
| `node` | node_cpu, node_disk, node_network_loss, node_network_delay |

## 时区注意事项

- 数据文件名中时间为 **CST（北京时间）**
- 日志数据中时间为 **UTC**（`2025-06-05T16:00:29.045Z`）
- 指标数据中时间为 **UTC**（`2025-06-05T16:00:00Z`）
- 调用链 `startTimeMillis` 为 **毫秒时间戳**

## 指标映射规范

依据 [sls_xtrace_apm_metric_reference.md](sls_xtrace_apm_metric_reference.md)，**所有输出必须为 5 列 SLS metricstore 格式**：

| 列名 | 类型 | 含义 |
|---|---|---|
| `__time_nano__` | string | epoch 纳秒时间戳 |
| `__name__` | string | 标准指标名 |
| `__value__` | string | 数值（cast double） |
| `__labels__` | string | label 集合，格式 `k1#$#v1\|k2#$#v2\|...` |
| `__topic__` | string | 一般为空字符串 |

### 三个 metricstore 输出

| Store | 内容 |
|---|---|
| `metricstore-apm-metrics` | APM RED 指标 + infra Host/Container 有对应的指标 |
| `metricstore-apm-metrics-detail` | APM 延迟分位数（rrt/rrt_max + quantile label） |
| `metricstore-apm-metrics-custom` | OTel 原生指标（当前数据集无此类数据） |

## 指标映射规则

### 映射原则

对照 `sls_xtrace_apm_metric_reference.md` 中的指标名，有对应关系的才映射，没有对应关系的跳过（记日志）。

### APM 14 列 → 标准指标名

| 原始列 | 映射后指标名 | Store | 类别 |
|---|---|---|---|
| `request` | `arms_app_requests_count_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED |
| `response` | `arms_app_requests_response_count_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED |
| `rrt` | `arms_uni_requests_latency_milliseconds` | apm-detail | Percentile (quantile=0.5) |
| `rrt_max` | `arms_uni_requests_latency_milliseconds` | apm-detail | Percentile (quantile=1.0) |
| `error` | `arms_app_requests_error_count_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED |
| `error_ratio` | `arms_app_requests_error_ratio_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED |
| `client_error` | `arms_app_requests_client_error_count_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED |
| `client_error_ratio` | `arms_app_requests_client_error_ratio_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED |
| `server_error` | `arms_app_requests_server_error_count_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED |
| `server_error_ratio` | `arms_app_requests_server_error_ratio_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED |
| `timeout` | `arms_app_requests_timeout_count_ign_destid_endpoint_prpc_rpc` | apm-metrics | RED |

### Infra kpi_key → 标准指标名（仅对照文档有对应的）

**Pod → Container**（对照文档 `arms_container_*`）：

| kpi_key | 映射后指标名 |
|---|---|
| `pod_cpu_usage` | `arms_container_cpu_total` |
| `pod_memory_working_set_bytes` | `arms_container_mem_usage` |
| `pod_network_receive_bytes` | `arms_container_net_in_bytes` |
| `pod_network_receive_packets` | `arms_container_net_in_packets` |
| `pod_network_transmit_packets` | `arms_container_net_out_packets` |

**Node → Host**（对照文档 `arms_system_*`）：

| kpi_key | 映射后指标名 |
|---|---|
| `node_memory_MemTotal_bytes` | `arms_system_mem_total_bytes` |
| `node_memory_MemAvailable_bytes` | `arms_system_mem_free_bytes` |
| `node_filesystem_size_bytes` | `arms_system_disk_total_bytes` |
| `node_filesystem_free_bytes` | `arms_system_disk_free_bytes` |
| `node_filesystem_usage_rate` | `arms_system_disk_used_ratio` |
| `node_network_receive_bytes_total` | `arms_system_net_in_bytes` |
| `node_network_transmit_bytes_total` | `arms_system_net_out_bytes` |
| `node_network_receive_packets_total` | `arms_system_net_in_packets` |
| `node_network_transmit_packets_total` | `arms_system_net_out_packets` |

### 已跳过的指标

对照文档无对应指标名的 kpi_key（如 `node_cpu_usage_rate`、`pod_fs_reads_bytes`、`pod_processes` 等）以及整个 TiDB/PD/TiKV 数据（`infra_tidb/`、`other/`）被跳过。

完整映射报告见 [docs/metric_mapping_report.md](docs/metric_mapping_report.md)。

## 代码结构

```
src/
├── __init__.py
└── data_mapper.py       # 唯一的数据映射模块，包含全部映射逻辑和 CLI 入口
docs/
└── metric_mapping_report.md  # 映射报告：哪些映射了、哪些跳过了
```

### 运行

```bash
source .venv/bin/activate
python src/data_mapper.py data/2025-06-06 -o ./output
```

输出结构：

```
output/2025-06-06/
├── metricstore-apm-metrics/
│   └── metricstore-apm-metrics_2025-06-06.parquet
├── metricstore-apm-metrics-detail/
│   └── metricstore-apm-metrics-detail_2025-06-06.parquet
└── metricstore-apm-metrics-custom/
    └── metricstore-apm-metrics-custom_2025-06-06.parquet
```

每个 parquet 均为 5 列 SLS 标准 schema：`__time_nano__`, `__name__`, `__value__`, `__labels__`, `__topic__`。

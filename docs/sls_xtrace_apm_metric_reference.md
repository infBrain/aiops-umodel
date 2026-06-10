# APM 指标参考

SLS metricstore 里 APM 类指标的清单和字段定义。

---

## 字段 schema

每条记录 5 列：

| 字段 | 类型 | 含义 |
|---|---|---|
| `__time_nano__` | string (epoch ns) | 时间戳 |
| `__name__` | string | 指标名 |
| `__value__` | string (cast double) | 数值 |
| `__labels__` | string | label 集合，`k1#$#v1\|k2#$#v2\|...` |
| `__topic__` | string | 一般空 |

label 解析：

```python
labels = dict(kv.split("#$#", 1) for kv in label_str.split("|") if "#$#" in kv)
```

---

## 三个 metricstore

| store | 用途 |
|---|---|
| `metricstore-apm-metrics` | service 层聚合 metric（不含 endpoint/destId） |
| `metricstore-apm-metrics-detail` | 细粒度 metric（含 endpoint、destId、quantile） |
| `metricstore-apm-metrics-custom` | OTel SDK 原生 metric（HTTP / RPC / JVM） |

---

## metricstore-apm-metrics — 指标清单

### RED (request / error / duration)

| 指标族 | 后缀含义 |
|---|---|
| `arms_app_requests_count_*` | 请求总数 |
| `arms_app_requests_seconds_*` | 请求耗时之和（除以 count 得均值） |
| `arms_app_requests_slow_count_*` | 慢请求数（默认 >500ms） |
| `arms_app_requests_error_count_*` | 错误请求数 |
| `arms_db_requests_count_ign_rpc` / `arms_db_requests_seconds_ign_rpc` | DB 请求 RED |

`_ign_*` 后缀 = 哪些 label 维度被聚合掉：

- `_ign_destid_endpoint_prpc_rpc` — service 维度聚合
- `_ign_destid_endpoint_parent_ppid_prpc` — 同上 + 去掉 parent_ppid
- `_ign_destid_endpoint_parent_ppid_prpc_rpc` — 最粗（推荐 service-level 看板）
- `_ign_endpoint_parent_ppid_prpc_rpc` — 保留 destId

### JVM

| 指标 | 含义 |
|---|---|
| `arms_jvm_mem_used_bytes` / `_committed_bytes` / `_init_bytes` / `_max_bytes` | 堆/非堆内存 |
| `arms_jvm_threads_count` | JVM 线程总数 |
| `arms_jvm_gc_total` / `_delta` | GC 次数（累计/delta） |
| `arms_jvm_gc_seconds_total` / `_delta` | GC 耗时 |
| `arms_jvm_buffer_pool_used_bytes` / `_total_bytes` / `_count` | direct/mapped buffer pool |
| `arms_class_load_loaded` / `_un_loaded` | classloader |

### 线程池（业务级）

| 指标 | 含义 |
|---|---|
| `arms_thread_pool_active_thread_count` | 活跃线程数 |
| `arms_thread_pool_current_thread_count` | 当前线程数 |
| `arms_thread_pool_max_thread_count` | 历史最大 |
| `arms_thread_pool_max_pool_size` / `_core_pool_size` | 池容量配置 |
| `arms_thread_pool_queue_size` | 队列长度 |
| `arms_thread_pool_completed_task_count` | 已完成任务数 |
| `arms_thread_pool_scheduled_task_count` | 排队任务数 |
| `arms_thread_pool_rejected_task_count` | 拒绝任务数 |

### 线程组采样（分组聚合）

| 指标 | 含义 |
|---|---|
| `arms_grouped_thread_count` | 各组线程数 |
| `arms_grouped_thread_runnable_count` | RUNNABLE |
| `arms_grouped_thread_waiting_count` | WAITING |
| `arms_grouped_thread_timed_waiting_count` | TIMED_WAITING |
| `arms_grouped_thread_cpu_time` | 组累计 CPU 时间 |

### 连接池

| 指标 | 含义 |
|---|---|
| `arms_connection_pool_connection_count` | 当前连接数 |
| `arms_connection_pool_connection_max_count` | 上限 |
| `arms_connection_pool_connection_min_idle_count` | 最小空闲 |
| `arms_connection_pool_pending_request_count` | 等待获取连接数 |

### Host metrics

| 指标 | 含义 |
|---|---|
| `arms_system_cpu_user` / `_system` / `_idle` / `_io_wait` | CPU 各维度占比 |
| `arms_system_load` | load average |
| `arms_system_mem_total_bytes` / `_used_bytes` / `_free_bytes` / `_cached_bytes` / `_buffers_bytes` | 内存 |
| `arms_system_mem_swap_total_bytes` / `_free_bytes` | swap |
| `arms_system_disk_total_bytes` / `_used_bytes` / `_free_bytes` / `_used_ratio` | 磁盘 |
| `arms_system_net_in_bytes` / `_out_bytes` / `_in_packets` / `_out_packets` / `_in_errs` / `_out_errs` | 网卡 |

### Container metrics

| 指标 | 含义 |
|---|---|
| `arms_container_cpu_user` / `_total` | 容器 CPU |
| `arms_container_mem_usage` | 容器内存 |
| `arms_container_net_in_bytes` / `_in_packets` / `_in_drop` / `_out_packets` / `_out_drop` | 容器网络 |

### FD / Class

| 指标 | 含义 |
|---|---|
| `arms_file_desc_open_count` / `_open_ratio` | 打开 FD 数 / 占比 |

### Go runtime（Go 服务专用）

| 指标 | 含义 |
|---|---|
| `arms_golang_runtime_uptime` | 进程运行时间 |
| `arms_golang_process_runtime_go_goroutines` | goroutine 数 |
| `arms_golang_process_runtime_go_cpus` | GOMAXPROCS |
| `arms_golang_process_runtime_go_cgo_calls` | cgo 调用数 |
| `arms_golang_process_runtime_go_gc_count` / `_gc_pause_total_ns` / `_gc_pause_ns` | GC |
| `arms_golang_process_runtime_go_mem_heap_alloc` / `_heap_idle` / `_heap_inuse` / `_heap_objects` / `_stack_inuse` / `_stack_sys` | 内存 |

### 系统标识 / 心跳

| 指标 | 含义 |
|---|---|
| `arms_tag_host_entity` | 主机注册标记 |
| `arms_system_metrics_barrier` / `arms_span_metrics_barrier` | 后端写入同步 barrier |

---

## metricstore-apm-metrics-detail — 指标清单

带 endpoint / destId / quantile 维度的版本。

### 核心 RED raw（最细粒度）

| 指标 | 含义 |
|---|---|
| `arms_app_requests_count_raw` / `_seconds_raw` | 全维度 RED |
| `arms_app_requests_slow_count_raw` | 全维度慢请求 |
| `arms_app_requests_error_count_raw` | 全维度错误 |
| `arms_requests_by_status_count_raw` / `_seconds_raw` | 按 status code 分桶 |
| `arms_exception_requests_count_raw` / `_seconds_raw` | 异常路径 |
| `arms_sql_requests_count_raw` / `_seconds_raw` | SQL 全维度 |
| `arms_db_requests_count_raw` / `_seconds_raw` | DB 全维度 |

### percentile（直接看 P50/P90/P99）

| 指标 | label `quantile` |
|---|---|
| `arms_uni_requests_latency_seconds` | `0.5` / `0.9` / `0.99` |
| `arms_http_client_requests_latency_seconds` | 同 |
| `arms_http_requests_latency_seconds` | 同 |
| `arms_grpc_client_requests_latency_seconds` | 同 |
| `arms_grpc_requests_latency_seconds` | 同 |
| `arms_mq_client_requests_latency_seconds` | 同 |
| `arms_kafka_client_requests_latency_seconds` | 同 |

### HTTP / gRPC client / server 分类

| 指标 | 含义 |
|---|---|
| `arms_http_requests_count` / `_seconds` / `_by_status_count` | HTTP server |
| `arms_http_client_requests_count` / `_seconds` / `_by_status_count` | HTTP client |
| `arms_grpc_client_requests_count` / `_seconds` | gRPC client |

### 各种 `_ign_*` 中粒度

`arms_app_requests_{count,seconds,slow_count,error_count}_ign_{parent_ppid_prpc, parent_ppid_prpc_rpc, destid_endpoint_ppid_prpc, destid_endpoint_ppid_prpc_rpc, destid_endpoint_rpc}` — 介于 apm-metrics 和 raw 之间的多种聚合粒度。

---

## metricstore-apm-metrics-custom — 指标清单

OTel SDK 原生命名（HTTP/RPC/JVM 等）。

### HTTP server / client（直方图）

| 指标 | 含义 |
|---|---|
| `http_server_duration_bucket` / `_count` / `_sum` / `_min` / `_max` | server 耗时直方图 |
| `http_server_request_duration_bucket` / `_count` / `_sum` / `_min` / `_max` | 新版命名（OTel spec stable） |
| `http_server_response_size_bucket` / `_count` / `_sum` / `_min` / `_max` | 响应体大小 |
| `http_server_active_requests` | 当前在飞请求 |
| `http_client_request_duration_bucket` / `_count` / `_sum` / `_min` / `_max` | client 耗时 |

### RPC

| 指标 | 含义 |
|---|---|
| `rpc_client_duration_bucket` / `_count` / `_sum` / `_min` / `_max` | gRPC client 耗时直方图 |
| `rpc_server_duration_bucket` | server 端 |

### JVM (OTel 原生命名)

| 指标 | 含义 |
|---|---|
| `jvm_memory_used` / `_committed` / `_limit` | 内存 |
| `jvm_memory_used_after_last_gc` | GC 后驻留 |
| `jvm_gc_duration_bucket` / `_count` / `_sum` / `_min` / `_max` | GC 耗时直方图 |
| `jvm_thread_count` | 线程数 |
| `jvm_class_loaded` / `_unloaded` | classloader |
| `jvm_cpu_count` / `_recent_utilization` | CPU |

### Feature flag (OpenFeature SDK)

| 指标 | 含义 |
|---|---|
| `feature_flag_flagd_impression` / `_evaluation_reason` | feature flag 评估事件 |

### OTel collector 自监控

| 指标 | 含义 |
|---|---|
| `otlp_exporter_exported` / `otlp_exporter_seen` | 导出/接收数 |
| `queueSize` / `processedLogs` | 批处理 queue |

---

## 常用 label 字段

### 通用（apm-metrics + detail）

| label | 含义 |
|---|---|
| `service` | 服务名 |
| `host` / `ip` / `rootIp` / `serverIp` | pod IP |
| `pid` | 进程/agent UID |
| `app_kubernetes_io_component/instance/name` | K8s pod 元数据 |
| `workloadKind` / `workloadName` | K8s deployment |
| `namespace` | K8s namespace |
| `clusterId` | ACK 集群 ID |
| `opentelemetry_io_name` | OTel service.name |
| `agentVersion` | pilot agent 版本 |
| `serviceType` | 协议数字标识（2100=Java, 9101=Go-Kitex） |
| `rpcType` | RPC 数字标识（10=gRPC, 60=SQL, 0=HTTP） |
| `callKind` | `sql` / `http_server` / `rpc_client` |
| `callType` | `mysql` / `redis` / `grpc_client` |

### detail 额外

| label | 含义 |
|---|---|
| `endpoint` | 完整方法路径（如 `/oteldemo.PaymentService/Charge`） |
| `destId` | 下游目标 `<ip>:<port>` 或 service |
| `rpc` | RPC 方法名 |
| `quantile` | 百分位（`0.5` / `0.9` / `0.99`） |

### custom 额外（OTel 原生）

| label | 含义 |
|---|---|
| `service_name` / `service_namespace` / `service_version` | OTel resource |
| `http_method` / `http_status_code` / `http_scheme` / `http_route` | HTTP 维度 |
| `net_host_name` / `net_host_port` / `net_peer_name` | 网络 |
| `k8s_cluster_uid` / `k8s_pod_ip` / `k8s_node_name` | K8s |
| `process_runtime_name` / `_runtime_version` / `_executable_name` | 进程 |
| `telemetry_sdk_language` / `_sdk_name` / `_sdk_version` | OTel SDK |
| `otel_scope_name` / `_scope_version` | OTel scope |

"""
AIOps Challenge 数据 → SLS metricstore 5 列标准格式映射器。

对照 sls_xtrace_apm_metric_reference.md 的字段 schema：
  __time_nano__  — epoch 纳秒时间戳 (string)
  __name__       — 指标名 (string)
  __value__      — 数值 (string, cast double)
  __labels__     — label 集合, k1#$#v1|k2#$#v2|... (string)
  __topic__      — 一般空 (string)

输出直接按此 5 列 schema 写入 parquet，三个 metricstore 各一个文件。
"""

from __future__ import annotations

import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)

# =============================================================================
# Store 标识
# =============================================================================

STORE_APM_METRICS        = "metricstore-apm-metrics"
STORE_APM_METRICS_DETAIL = "metricstore-apm-metrics-detail"
STORE_APM_METRICS_CUSTOM = "metricstore-apm-metrics-custom"

ALL_STORES = [STORE_APM_METRICS, STORE_APM_METRICS_DETAIL, STORE_APM_METRICS_CUSTOM]

# =============================================================================
# 工具函数: label dict → SLS __labels__ 字符串
# =============================================================================

def labels_to_sls(labels: dict[str, str]) -> str:
    """将 label dict 转为 SLS 格式: k1#$#v1|k2#$#v2|..."""
    return "|".join(f"{k}#$#{v}" for k, v in labels.items() if v)


# =============================================================================
# 时间戳转换: ISO 8601 → epoch 纳秒字符串
# =============================================================================

def _time_to_nano(ts: str) -> str:
    """将 ISO 8601 时间戳 (如 2025-06-05T16:00:00Z) 转为 epoch 纳秒字符串。"""
    try:
        import datetime as _dt
        # 处理 Z 后缀
        norm = ts.replace("Z", "+00:00")
        dt = _dt.datetime.fromisoformat(norm)
        return str(int(dt.timestamp() * 1_000_000_000))
    except (ValueError, TypeError):
        logger.warning("无法解析时间戳: %s", ts)
        return ts


# =============================================================================
# APM 14 列 → (metric_name, store, category) 映射
# 对照 sls_xtrace_apm_metric_reference.md
# =============================================================================

_APM_COLUMN_MAP: dict[str, tuple[str, str, str]] = {
    "request": (
        "arms_app_requests_count_ign_destid_endpoint_prpc_rpc",
        STORE_APM_METRICS, "RED",
    ),
    "response": (
        "arms_app_requests_response_count_ign_destid_endpoint_prpc_rpc",
        STORE_APM_METRICS, "RED",
    ),
    "rrt": (
        "arms_uni_requests_latency_milliseconds",
        STORE_APM_METRICS_DETAIL, "Percentile",
    ),
    "rrt_max": (
        "arms_uni_requests_latency_milliseconds",
        STORE_APM_METRICS_DETAIL, "Percentile",
    ),
    "error": (
        "arms_app_requests_error_count_ign_destid_endpoint_prpc_rpc",
        STORE_APM_METRICS, "RED",
    ),
    "error_ratio": (
        "arms_app_requests_error_ratio_ign_destid_endpoint_prpc_rpc",
        STORE_APM_METRICS, "RED",
    ),
    "client_error": (
        "arms_app_requests_client_error_count_ign_destid_endpoint_prpc_rpc",
        STORE_APM_METRICS, "RED",
    ),
    "client_error_ratio": (
        "arms_app_requests_client_error_ratio_ign_destid_endpoint_prpc_rpc",
        STORE_APM_METRICS, "RED",
    ),
    "server_error": (
        "arms_app_requests_server_error_count_ign_destid_endpoint_prpc_rpc",
        STORE_APM_METRICS, "RED",
    ),
    "server_error_ratio": (
        "arms_app_requests_server_error_ratio_ign_destid_endpoint_prpc_rpc",
        STORE_APM_METRICS, "RED",
    ),
    "timeout": (
        "arms_app_requests_timeout_count_ign_destid_endpoint_prpc_rpc",
        STORE_APM_METRICS, "RED",
    ),
}


def map_apm_row(row: dict[str, Any]) -> list[dict[str, str]]:
    """展开一行 APM 数据为多条 SLS 5 列记录。"""
    time_nano = _time_to_nano(row.get("time", ""))
    entity_id = row.get("object_id", "")
    entity_type = row.get("object_type", "")

    records: list[dict[str, str]] = []
    for col_name, (metric_name, store, category) in _APM_COLUMN_MAP.items():
        raw_value = row.get(col_name)
        if raw_value is None:
            continue

        labels = {
            "entity_id": str(entity_id),
            "entity_type": str(entity_type),
            "metric_category": category,
        }
        if col_name == "rrt":
            labels["quantile"] = "0.5"
        elif col_name == "rrt_max":
            labels["quantile"] = "1.0"

        records.append({
            "__time_nano__": time_nano,
            "__name__":      metric_name,
            "__value__":     str(raw_value),
            "__labels__":    labels_to_sls(labels),
            "__topic__":     "",
            "_store":        store,  # 内部路由字段，写 parquet 时去掉
        })

    return records


def process_apm_file(filepath: str) -> list[dict[str, str]]:
    import pyarrow.parquet as pq
    table = pq.read_table(filepath)
    rows = table.to_pylist()
    all_records: list[dict[str, str]] = []
    for row in rows:
        all_records.extend(map_apm_row(row))
    logger.info("APM %s: %d 行 → %d 条", filepath, len(rows), len(all_records))
    return all_records


# =============================================================================
# Infra kpi_key → (metric_name, store, category) 映射
# 仅保留对照 sls_xtrace_apm_metric_reference.md 有对应 Host/Container 指标的
# =============================================================================

_INFRA_KPI_MAP: dict[str, tuple[str, str, str]] = {
    # Pod → Container 指标
    "pod_cpu_usage": (
        "arms_container_cpu_total",
        STORE_APM_METRICS, "Container",
    ),
    "pod_memory_working_set_bytes": (
        "arms_container_mem_usage",
        STORE_APM_METRICS, "Container",
    ),
    "pod_network_receive_bytes": (
        "arms_container_net_in_bytes",
        STORE_APM_METRICS, "Container",
    ),
    "pod_network_receive_packets": (
        "arms_container_net_in_packets",
        STORE_APM_METRICS, "Container",
    ),
    "pod_network_transmit_packets": (
        "arms_container_net_out_packets",
        STORE_APM_METRICS, "Container",
    ),
    # Node → Host 指标
    "node_memory_MemTotal_bytes": (
        "arms_system_mem_total_bytes",
        STORE_APM_METRICS, "Host",
    ),
    "node_memory_MemAvailable_bytes": (
        "arms_system_mem_free_bytes",
        STORE_APM_METRICS, "Host",
    ),
    "node_filesystem_size_bytes": (
        "arms_system_disk_total_bytes",
        STORE_APM_METRICS, "Host",
    ),
    "node_filesystem_free_bytes": (
        "arms_system_disk_free_bytes",
        STORE_APM_METRICS, "Host",
    ),
    "node_filesystem_usage_rate": (
        "arms_system_disk_used_ratio",
        STORE_APM_METRICS, "Host",
    ),
    "node_network_receive_bytes_total": (
        "arms_system_net_in_bytes",
        STORE_APM_METRICS, "Host",
    ),
    "node_network_transmit_bytes_total": (
        "arms_system_net_out_bytes",
        STORE_APM_METRICS, "Host",
    ),
    "node_network_receive_packets_total": (
        "arms_system_net_in_packets",
        STORE_APM_METRICS, "Host",
    ),
    "node_network_transmit_packets_total": (
        "arms_system_net_out_packets",
        STORE_APM_METRICS, "Host",
    ),
}


def _find_value_column(column_names: list[str]) -> Optional[str]:
    meta = {"time", "cf", "device", "instance", "kpi_key", "kpi_name",
            "kubernetes_node", "mountpoint", "namespace", "object_type",
            "pod", "sql_type", "type"}
    for c in column_names:
        if c not in meta:
            return c
    return None


def process_infra_file(filepath: str) -> list[dict[str, str]]:
    import pyarrow.parquet as pq
    table = pq.read_table(filepath)
    rows = table.to_pylist()
    value_col = _find_value_column(table.column_names)
    if value_col is None:
        logger.warning("Infra 未找到值列: %s", filepath)
        return []

    all_records: list[dict[str, str]] = []
    skipped = 0
    for row in rows:
        kpi_key = row.get("kpi_key", "")
        mapping = _INFRA_KPI_MAP.get(kpi_key)
        if mapping is None:
            skipped += 1
            continue

        metric_name, store, category = mapping
        raw_value = row.get(value_col)
        if raw_value is None:
            continue

        # 构建 labels
        label_dict: dict[str, str] = {"metric_category": category}
        for lk, rk in [("node", "kubernetes_node"), ("pod", "pod"),
                         ("object_type", "object_type")]:
            v = row.get(rk, "")
            if v and v != "null":
                label_dict[lk] = str(v)

        all_records.append({
            "__time_nano__": _time_to_nano(row.get("time", "")),
            "__name__":      metric_name,
            "__value__":     str(raw_value),
            "__labels__":    labels_to_sls(label_dict),
            "__topic__":     "",
            "_store":        store,
        })

    if skipped > 0:
        kpi_keys = set(str(r["kpi_key"]) for r in rows if r.get("kpi_key"))
        mapped = kpi_keys & set(_INFRA_KPI_MAP.keys())
        logger.info("Infra %s: %d/%d 行 (映射=%s 跳过=%s)",
                    filepath, len(all_records), len(rows),
                    sorted(mapped), sorted(kpi_keys - mapped))

    return all_records


# =============================================================================
# 天级处理 + SLS 5 列输出
# =============================================================================

def process_day_directory(day_dir: str) -> dict[str, list[dict[str, str]]]:
    import os as _os, glob as _glob
    merged: dict[str, list[dict[str, str]]] = {s: [] for s in ALL_STORES}

    def _append(recs):
        for r in recs:
            store = r.pop("_store", "")
            if store in merged:
                merged[store].append(r)
            else:
                logger.warning("未知 store: %s", store)

    # APM pod
    for fp in sorted(_glob.glob(_os.path.join(day_dir, "metric-parquet/apm/pod/*.parquet"))):
        _append(process_apm_file(fp))
    # APM service
    for fp in sorted(_glob.glob(_os.path.join(day_dir, "metric-parquet/apm/service/*.parquet"))):
        _append(process_apm_file(fp))
    # Infra node
    infra_node_dir = _os.path.join(day_dir, "metric-parquet/infra/infra_node")
    if _os.path.isdir(infra_node_dir):
        for fp in sorted(_glob.glob(_os.path.join(infra_node_dir, "*.parquet"))):
            if _os.path.basename(fp) == "1.parquet": continue
            _append(process_infra_file(fp))
    # Infra pod
    infra_pod_dir = _os.path.join(day_dir, "metric-parquet/infra/infra_pod")
    if _os.path.isdir(infra_pod_dir):
        for fp in sorted(_glob.glob(_os.path.join(infra_pod_dir, "*.parquet"))):
            if _os.path.basename(fp) == "1.parquet": continue
            _append(process_infra_file(fp))

    logger.info("%s 完成: apm-metrics=%d detail=%d custom=%d",
                day_dir,
                len(merged[STORE_APM_METRICS]),
                len(merged[STORE_APM_METRICS_DETAIL]),
                len(merged[STORE_APM_METRICS_CUSTOM]))
    return merged


# =============================================================================
# 写出为 5 列 SLS schema parquet
# =============================================================================

_SLS_SCHEMA_FIELDS = ["__time_nano__", "__name__", "__value__", "__labels__", "__topic__"]

_STORE_DIR_MAP = {
    STORE_APM_METRICS:        "metricstore-apm-metrics",
    STORE_APM_METRICS_DETAIL: "metricstore-apm-metrics-detail",
    STORE_APM_METRICS_CUSTOM: "metricstore-apm-metrics-custom",
}


def write_stores_to_parquet(
    stores: dict[str, list[dict[str, str]]],
    output_dir: str,
    date: str,
) -> dict[str, str]:
    import pyarrow as pa, pyarrow.parquet as pq, os as _os
    written: dict[str, str] = {}
    for store in ALL_STORES:
        records = stores[store]
        subdir = _STORE_DIR_MAP[store]
        dir_path = _os.path.join(output_dir, date, subdir)
        _os.makedirs(dir_path, exist_ok=True)
        filepath = _os.path.join(dir_path, f"{subdir}_{date}.parquet")

        if not records:
            schema = pa.schema([(f, pa.string()) for f in _SLS_SCHEMA_FIELDS])
            pq.write_table(pa.table({f: [] for f in _SLS_SCHEMA_FIELDS}, schema=schema), filepath)
        else:
            cols = {f: [r.get(f, "") for r in records] for f in _SLS_SCHEMA_FIELDS}
            pq.write_table(pa.table(cols), filepath)
            logger.info("写入 %s: %d 条 → %s", store, len(records), filepath)

        written[store] = filepath
    return written


# =============================================================================
# CLI
# =============================================================================

if __name__ == "__main__":
    import argparse, os as _os
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    parser = argparse.ArgumentParser(description="AIOps 数据 → SLS 5 列标准格式")
    parser.add_argument("day_dir", help="日期目录，如 2025-06-06/")
    parser.add_argument("-o", "--output-dir", default="./output",
                        help="输出根目录 (default: ./output)")
    args = parser.parse_args()

    date = _os.path.basename(_os.path.normpath(args.day_dir))
    stores = process_day_directory(args.day_dir)
    paths = write_stores_to_parquet(stores, args.output_dir, date)

    print(f"\n输出: {args.output_dir}/{date}/")
    total = 0
    for store in ALL_STORES:
        n = len(stores[store])
        total += n
        print(f"  {_STORE_DIR_MAP[store]}: {n} 条")
    print(f"  合计: {total} 条")

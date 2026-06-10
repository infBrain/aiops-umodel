# AIOps Challenge 2025 — 指标映射

将 AIOps Challenge 2025 开源可观测性数据映射为 SLS metricstore 标准 5 列格式，分流到三个 metricstore。

## 快速开始

```bash
source .venv/bin/activate
pip install pyarrow

python src/data_mapper.py data/2025-06-06 -o ./output
```

## 项目结构

```
├── data/                          # 原始数据（git ignored，需自行下载）
│   └── 2025-06-06/
│       ├── log-parquet/
│       ├── metric-parquet/        # APM 14列RED + infra 宽表
│       └── trace-parquet/
├── src/
│   └── data_mapper.py             # 数据映射模块（唯一代码入口）
├── docs/
│   ├── metric_mapping_report.md   # 完整映射报告
│   └── sls_xtrace_apm_metric_reference.md  # SLS 指标规范文档
├── output/                        # 映射输出（git ignored）
└── CLAUDE.md                      # Claude Code 项目指引
```

## 核心任务

对照 `docs/sls_xtrace_apm_metric_reference.md` 中定义的标准指标名，将原始数据的列名映射为标准指标名，输出符合 SLS metricstore 5 列 schema 的 parquet 文件。

## 输出格式

每个 parquet 文件均为 5 列：

| 列名 | 类型 | 说明 |
|---|---|---|
| `__time_nano__` | string | epoch 纳秒时间戳（UTC） |
| `__name__` | string | 标准指标名 |
| `__value__` | string | 数值 |
| `__labels__` | string | label 集合，`k1#$#v1\|k2#$#v2\|...` 格式 |
| `__topic__` | string | 空字符串 |

## 三个 metricstore 输出

| Store | 内容 |
|---|---|
| `metricstore-apm-metrics` | APM RED 指标 + infra Host/Container 有对应项 |
| `metricstore-apm-metrics-detail` | APM 延迟分位数（rrt/rrt_max + quantile） |
| `metricstore-apm-metrics-custom` | OTel 原生指标（当前数据集无此类数据） |

## 映射原则

对照参考文档中已有的指标名，**有对应关系的才映射，没有的跳过**。详细映射规则和跳过清单见 [docs/metric_mapping_report.md](docs/metric_mapping_report.md)。

## 数据集说明

数据基于 Google Cloud Platform [microservices-demo](https://github.com/GoogleCloudPlatform/microservices-demo)（Online Boutique）在 Kubernetes 上采集，含 400 个注入故障案例。

### 微服务

adservice, cartservice, checkoutservice, currencyservice, emailservice, frontend, paymentservice, productcatalogservice, recommendationservice, shippingservice, redis-cart

### 数据文件

数据需从 AIOps Challenge 官方下载并放入 `data/` 目录，18 天（2025-06-06 ~ 2025-06-29）。

### 时区

- 文件名时间：CST（北京时间）
- 数据内时间字段：UTC

## License

AIOps Challenge 2025 Dataset © 2025 by Dan Pei is licensed under Creative Commons Attribution-NonCommercial 4.0 International.

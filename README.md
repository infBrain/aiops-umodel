## input.json

`input.json` 包含400个故障案例的开始结束时间，可以作为智能体的输入。

## groundtruth.jsonl

`groundtruth.jsonl` 包含400个故障案例的真实故障原因，故障节点，故障持续时间，故障关键指标等信息。

每个`groundtruth`结构如下：

```
{
   uuid: 故障标识
   fault_category: 故障类型（大类）
   fault_type: 故障类型（细分）
   instance_type: 故障层级，pod，service，node
   service: instance所属的微服务
   instance: 故障注入的对象，值根据instance_type决定
   source: 网络类故障特有，从source发往destination的数据包存在问题
   destination: 网路类故障特有，从source发往destination的数据包存在问题
   start_time: 故障开始时间
   end_time: 故障结束时间
   key_observations: 故障关键指标，分为log，metric，trace三类。
   key_metrics: 用于赛道一 reason 字段关键词的评分，含有对应字段算对
   fault_description: 用于 reason 字段语义的评分，取语义相似度最高值
}
```

说明1：`key_metrics` 和 `fault_description` 是 针对 `reason` 字段评分准备的。

说明2：故障持续时间 由 `end_time` - `start_time` 计算得到。部分故障持续时间可能很短，可以关注 `end_time` 后一段时间内的数据。

说明3：可重点关注 `fault_type`，`instance_type`，`instance`，`start_time`，`end_time`，`key_observations` 字段。

### 故障类型说明

| 故障位置 | 故障类型              | 故障描述        | 故障表征           |
|----------|-----------------------|-----------------|--------------------|
| SERVICE  | network_delay         | 网络延迟        | 指标, 调用链       |
| SERVICE  | network_loss          | 网络丢包        | 指标, 调用链       |
| SERVICE  | network_corrupt       | 网络包损坏      | 指标, 调用链       |
| POD      | cpu_stress            | CPU 压力       | 指标               |
| SERVICE  | cpu_stress            | CPU 压力       | 指标               |
| POD      | memory_stress         | 内存压力       | 指标               |
| SERVICE  | memory_stress         | 内存压力       | 指标               |
| POD      | pod_failure           | pod 故障       | 指标, 调用链, 日志 |
| SERVICE  | pod_failure           | pod 故障       | 指标, 调用链, 日志 |
| POD      | pod_kill              | pod 杀死       | 指标, 调用链, 日志 |
| SERVICE  | pod_kill              | pod 杀死       | 指标, 调用链, 日志 |
| POD      | jvm-exception         | 抛出自定义异常 | 指标, 日志         |
| SERVICE  | jvm-exception         | 抛出自定义异常 | 指标, 日志         |
| POD      | jvm-gc                | 触发垃圾回收   | 指标, 日志         |
| SERVICE  | jvm-gc                | 触发垃圾回收   | 指标, 日志         |
| POD      | jvm-latency           | 增加方法延迟   | 指标, 日志         |
| SERVICE  | jvm-latency           | 增加方法延迟   | 指标, 日志         |
| POD      | jvm-cpu-stress        | 增加 jvm 压力 | 指标, 日志         |
| SERVICE  | jvm-cpu-stress        | 增加 jvm 压力 | 指标, 日志         |
| POD      | dns-error             | dns 故障       | 指标, 调用链, 日志 |
| SERVICE  | dns-error             | dns 故障       | 指标, 调用链, 日志 |
| NODE     | node_cpu              | CPU 压力       | 指标               |
| NODE     | node_disk             | 磁盘故障       | 指标               |
| NODE     | node_network_loss     | 节点网络丢包   | 指标               |
| NODE     | node_network_delay    | 节点网络延迟   | 指标               |
| SERVICE  | target_port_misconfig | service 端口错误 | 指标, 调用链, 日志 |
| SERVICE  | erroneous-code        | 业务代码存在错误 | 指标, 调用链, 日志 |
| POD      | io-fault              | 文件系统读写错误 | 指标, 日志         |


## 下载归档及完整性校验

本项目包含以下压缩包文件及其 MD5 校验和：

| 文件名                 | MD5 校验和                           |
|-----------------------|--------------------------------------|
| `2025-06-06.tar.gz`   | `214fd850d7b4b42ad2ac713c43133e54`   |
| `2025-06-07.tar.gz`   | `cb57089278ee99f3b83dfa9da19d6e1f`   |
| …                     | …                                    |

可以直接下载本目录下的 [`checksums.md5`](./checksums.md5) 来验证。

### 验证方法

1. 从 Git 仓库 clone 或下载文件：
   ```bash
   git clone https://your.repo.url.git
   cd your-repo
   ```

2. 运行校验命令
   ```bash
   md5sum -c checksums.md5
   ```
   
   如果输出类似：
   ```
   2025-06-06.tar.gz: OK
   2025-06-07.tar.gz: OK
   ```
   说明下载完整且未被篡改。

## 温馨提示

数据文件名中含有的时间为 CST 时区，如 `log_filebeat-server_2025-06-06_00-00-00.parquet` 中的时间，表示北京时间2025年6月6号零点零分。

日志数据中的时间格式为 `2025-06-05T16:00:29.045Z`，为 UTC 时区。

指标数据中的时间格式为 `2025-06-05T16:00:00Z `，为 UTC 时区。

调用链数据中 `startTimeMillis` 的时间格式为 `1749139200377`，为时间戳，单位毫秒。

## License
AIOps Challenge 2025 Dataset © 2025 by Dan Pei is licensed under Creative Commons Attribution-NonCommercial 4.0 International. To view a copy of this license, visit https://creativecommons.org/licenses/by-nc/4.0/
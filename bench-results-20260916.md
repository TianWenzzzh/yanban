# 研伴系统 量化基准结果（诚实四指标，2026-09-16 实测）

1. 调研大模型多智能体协作的研究现状，给我摘要与方向建议… → 状态=completed 分解=2 子任务=[('literature', 'failed', 30008), ('writing', 'failed', 30004)] 端到端=195.3s 报告=1106字
2. 检索 knowledge graph embedding 文献 3篇，并整理… → 状态=completed 分解=2 子任务=[('literature', 'Completed', 9717), ('literature', 'failed', 30023)] 端到端=312.4s 报告=1830字
3. 对比 RAG 与微调在医疗问答的准确率，有 1000 条标注数据，请设计实验… → 状态=completed 分解=1 子任务=[('experiment', 'failed', 30003)] 端到端=258.4s 报告=1130字
4. 分析这批实验结果的相关性：```csv
accuracy,latency
0… → 状态=completed 分解=1 子任务=[('analysis', 'Completed', 5129)] 端到端=231.3s 报告=1300字
5. 写一段相关工作：要点1 MCP统一工具接入；要点2 A2A智能体任务委派；要… → 状态=exception 分解=0 子任务=[] 端到端=0.0s 报告=0字
6. 评审这段结论：多智能体系统通过标准化协议实现协作，在两个数据集上实验显示准确… → 状态=exception 分解=0 子任务=[] 端到端=0.0s 报告=0字
7. 调研 MCP 与 A2A 协议互操作的研究现状，给我摘要和方向建议… → 状态=exception 分解=0 子任务=[] 端到端=0.0s 报告=0字
8. 检索 federated learning 医疗影像 文献 2篇… → 状态=exception 分解=0 子任务=[] 端到端=0.0s 报告=0字
9. 设计一个验证多智能体协作提升科研效率的实验，并评审这段写作：协作系统让效率提… → 状态=exception 分解=0 子任务=[] 端到端=0.0s 报告=0字
10. 分析 ```csv
loss,epoch
2.1,1
1.6,2
1.2,3… → 状态=exception 分解=0 子任务=[] 端到端=0.0s 报告=0字

## 诚实四指标（W3：替代旧单一"任务成功率"口径）

| 指标 | 定义 | 数值 |
|---|---|---|
| Task Completion Rate | 全部子任务 completed 的任务 / 总任务 | 1/10 = 10% |
| Partial Completion Rate | ≥1 个子任务 completed 的任务 / 总任务 | 2/10 = 20% |
| RPC Success Rate | completed 子任务 RPC / 全部 RPC | 4/4 = 100% |
| Capability Coverage | completed 子任务 / 计划子任务 | 2/6 = 33% |

跨智能体 RPC 总次数 | 4 |

- analysis 调用 1 次：平均 5129ms / 中位 5129ms
- experiment 调用 1 次：平均 30003ms / 中位 30003ms
- literature 调用 3 次：平均 23249ms / 中位 30008ms
- writing 调用 1 次：平均 30004ms / 中位 30004ms
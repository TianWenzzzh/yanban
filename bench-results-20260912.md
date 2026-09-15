# 研伴系统 量化基准结果（诚实四指标，2026-09-12 实测）

1. 调研大模型多智能体协作的研究现状，给我摘要与方向建议… → 状态=running 分解=3 子任务=[('literature', 'failed', 30015), ('writing', 'Completed', 21860), ('writing', 'Completed', 26539)] 端到端=432.1s 报告=615字
2. 检索 knowledge graph embedding 文献 3篇，并整理… → 状态=completed 分解=2 子任务=[('literature', 'failed', 30008), ('literature', 'failed', 30004)] 端到端=240.4s 报告=1182字
3. 对比 RAG 与微调在医疗问答的准确率，有 1000 条标注数据，请设计实验… → 状态=completed 分解=1 子任务=[('experiment', 'failed', 30003)] 端到端=291.4s 报告=1409字
4. 分析这批实验结果的相关性：```csv
accuracy,latency
0… → 状态=running 分解=1 子任务=[('analysis', 'Completed', 6500)] 端到端=360.5s 报告=515字
5. 写一段相关工作：要点1 MCP统一工具接入；要点2 A2A智能体任务委派；要… → 状态=completed 分解=3 子任务=[('writing', 'failed', 30013), ('literature', 'failed', 30009), ('writing', 'failed', 30005)] 端到端=309.5s 报告=1181字
6. 评审这段结论：多智能体系统通过标准化协议实现协作，在两个数据集上实验显示准确… → 状态=completed 分解=4 子任务=[('review', 'AwaitingInput', 30020), ('analysis', 'AwaitingInput', 21), ('writing', 'Completed', 10044), ('literature', 'failed', 30004)] 端到端=333.5s 报告=1236字
7. 调研 MCP 与 A2A 协议互操作的研究现状，给我摘要和方向建议… → 状态=running 分解=3 子任务=[('literature', 'failed', 30027), ('writing', 'Completed', 22710), ('writing', 'Completed', 24541)] 端到端=360.5s 报告=599字
8. 检索 federated learning 医疗影像 文献 2篇… → 状态=completed 分解=1 子任务=[('literature', 'failed', 30005)] 端到端=291.4s 报告=1678字
9. 设计一个验证多智能体协作提升科研效率的实验，并评审这段写作：协作系统让效率提… → 状态=completed 分解=3 子任务=[('experiment', 'failed', 30013), ('writing', 'Completed', 15539), ('review', 'AwaitingInput', 30007)] 端到端=315.4s 报告=1390字
10. 分析 ```csv
loss,epoch
2.1,1
1.6,2
1.2,3… → 状态=running 分解=1 子任务=[('analysis', 'Completed', 15846)] 端到端=360.5s 报告=510字

## 诚实四指标（W3：替代旧单一"任务成功率"口径）

| 指标 | 定义 | 数值 |
|---|---|---|
| Task Completion Rate | 全部子任务 completed 的任务 / 总任务 | 0/10 = 0% |
| Partial Completion Rate | ≥1 个子任务 completed 的任务 / 总任务 | 6/10 = 60% |
| RPC Success Rate | completed 子任务 RPC / 全部 RPC | 17/22 = 77% |
| Capability Coverage | completed 子任务 / 计划子任务 | 8/22 = 36% |

跨智能体 RPC 总次数 | 22 |

- analysis 调用 3 次：平均 7456ms / 中位 6500ms
- experiment 调用 2 次：平均 30008ms / 中位 30008ms
- literature 调用 7 次：平均 30010ms / 中位 30008ms
- review 调用 2 次：平均 30014ms / 中位 30014ms
- writing 调用 8 次：平均 22656ms / 中位 23626ms
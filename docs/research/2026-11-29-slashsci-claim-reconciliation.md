# 旧报告逐条对账表（2026-11-29 本机核验）

> 配套主报告：`2026-11-29-slashsci-deep-analysis.md`。
> 旧报告 = 另一台电脑（E:\智能体互联，用户 14812）昨晚生成的《研伴_vs_SlashSci_深度分析报告.md》等。
> **谱系更正**：旧报告浅克隆的是公开仓 `TianWenzzzh/yanban@d0aedbc`、`yanban-aip@d0764add`、`SlashSci/slashsci@145ff8d`。这些 commit 在本机旧仓 `D:/AIC智能体互联/code/yanban`（HEAD 6675f4e，2026-10-12，扁平布局）中**不存在**（git cat-file fatal）；当前参赛仓 `yanban-studyhack`（HEAD 0115cfe）更是另一代码库。旧报告结论**既不能精确映射到本机旧仓，也不能映射到当前参赛仓**。
> **证据口径**：「转录复核」= 在另一台电脑转录的原始 grep/命令输出中见到对应行号或结果（静态分析属实，非伪造），但本机无安装包/无该克隆，**不可本地复现**。「本机现读」= 当前仓 file:line 或真实命令。

---

## A. SlashSci 主张

| 主张 | 旧指针 | 转录复核 | 本机裁定 | 等级 |
|---|---|---|---|---|
| SPD_VERSION="2.0"；toDoc 字段 spd/id/lang/meta/blocks/notes/references/attachments/datasets/sources/ingest | kernel.mjs:1087-1104 | 是（L10962/11753-11769） | 公开仓无源码；机制经转录静态复核属实；本机未复现 | A(他机静态)→本机C |
| 稳定块 ID，回答引用 [[b0042]] | mcp.mjs:672；kernel.mjs:1756-1757 | 是（L3016/4687） | 本机公开演示 DOM 见 b0005–b0016（shim 数据），设计原则成立 | A(他机)+C(本机演示) |
| 7 只读 MCP 工具 list_papers/search_passages/read_paper/read_blocks/get_annotations/get_metadata/get_citation | mcp.mjs:654-696 | 是（L2793-2799） | 公开仓零命中；转录静态复核属实；本机未复现 | A(他机)→本机未复现 |
| SQLite WAL + FTS5 trigram（papers_fts/blocks_fts） | kernel.mjs:1107-1148 | 是（L7688-7689） | 同上 | A(他机)→本机未复现 |
| 翻译多引擎、默认并发3(1-8)、AbortController、align | kernel.mjs:1637/1900/2923/6788/6960 | 是（L4568/10813/10852/3797/3969） | 本机 Settings bundle 见引擎清单（C）；并发/取消细节转录属实 | A(他机)+C(本机UI) |
| 译文 hash 失效、公式/引用 token 保护、缺片段显式失败 | kernel.mjs:2723-2753/2833-2929 | 部分（有读取记录，未见原文输出） | 保留为 C/未验证 | C |
| Electron contextIsolation/sandbox:true、nodeIntegration:false | desktop/main.mjs:126 | 是（L2626/6945） | 转录属实；本机未复现 | A(他机) |
| 仅绑 127.0.0.1；Host/Origin 校验；扩展仅 capture | kernel.mjs:7032/6300-6320 | 是（L3586） | 转录属实；本机 bundle 中 127.0.0.1 仅为 DeepLX/Ollama/Magpie 示例端点，非 MCP 监听证据 | A(他机)+C |
| HTTPS+Host 白名单；私网检查+逐跳重定向 | kernel.mjs:1995-2071 | 函数存在复核；逐跳细节 C | 转录属实；本机未复现 | A(他机)/C |
| Ed25519 离线验签激活 | kernel.mjs:6082 OKP/Ed25519 | 是（L4753） | **更正主报告**：非“未验证”，而是转录静态复核属实；release 亦称离线激活；本机未复现算法 | A(他机) |
| API key 明文写 settings.json；原子写 temp+rename(0o600) | kernel.mjs:1642/1704/1735/1751 | 是（L4068/4635-4682） | 转录属实；本机 UI 字符串宣称“密钥只存本机 settings.json”(C)；0o600 权限旧报告未提 | A(他机)+C |
| membership.json 本地存邮箱+激活码 | kernel.mjs:6115 | 是 | 机制描述；**含个人激活信息，已略** | A(他机) |
| 官网宣传 + 在线演示可用 | slashsci.com | 是 | 本机现读官网 + 演示；**演示内核为 demo-shim 录制数据** | B+C |

**A 节总裁定**：旧报告 kernel/mcp/desktop 行号经转录原始输出复核**属实，非伪造**；但证据来源是**安装包静态分析**，不是“官方公开仓库源码”。主报告 §1.1 把“官方公开仓库”列为 SlashSci 源码证据源的说法应更正（转录 L4277 自述 desktop 源码不公开、无 LICENSE/tests/CI）。

---

## B. 研伴主张（全部指向旧仓谱系，与当前 studyhack 无关）

判据：studyhack 中 marked/DOMPurify/project_id/user_id/follow_redirects/FastAPI/Tailwind 均零命中；React 19≠18；单 Deno.serve≠FastAPI 多智能体。

| 旧主张 | 旧指针 | 本机旧仓复核 | 当前 studyhack 裁定 |
|---|---|---|---|
| §3.2 架构 React18+Tailwind+FastAPI+SQLite WAL+vault+SSE+AIP/A2A | webui/package.json；companion/db.py:110；router.py:130 | 命中（react18.3.1/tailwind3.4.15/WAL/SSE） | **不适用**：React19+Vite8+单Function+localStorage |
| P0-1 Markdown XSS | Markdown.tsx:17-23 marked→innerHTML 无净化 | 命中（注释自称 Partner 产出威胁模型） | **不适用**：无 marked；唯一 innerHTML 为已转义 SVG（mindmap.ts:25） |
| P0-2 project_id/user_id 越权 | router.py:518-558；leader.py:45-48 | 命中（user_id 取自路径无认证） | **不适用**：无此接口 |
| P0-3 PDF SSRF | downloader.py:16-18/42-43 follow_redirects=True | 命中，**但已有 %PDF 魔数(:50)/50MB(:11/48)/timeout90(:42)**；旧报告把已有缓解当缺失，夸大 | **不适用**：无 PDF 下载 |
| P0-4 路径穿越 | knowledge.py:17-20；downloader.py:35-62；router.py:561-585 | 命中（KB_ROOT/PDF_DIR 直拼 project_id） | **不适用**：无服务端文件路径 |
| P0-5 引用序号错配 | Companion.tsx:632-672；router.py:376-386 | 指针命中；转录自述“may be real…Need verify”，未动态复现；本机 HEAD 编号方案与公开版不同 | 当前矩阵按 paper.id 匹配 + 未知闸门拒错配（diagnose.ts:110-127），形态不同 |
| P0-6 papers.id 全局主键 | db.py:47-55；paper_memory.py:20-51 | 命中（id TEXT PRIMARY KEY 全局 upsert） | **不适用**：localStorage 项目隔离 + paperKey 归一 |
| P0-7 Leader 内存状态/无持久化 | leader.py:38-48 | 公开克隆成立；**但本机旧仓已有 orchestrator_store.py（“持久化账本(P0)”）+ resume_inflight/_persist_result**；转录从未 grep 该文件 → 沉默论证，可能过时/错误 | **不适用**：无 Leader 后端 |
| §3.1 多智能体/质量闭环/万桥/记忆画像 | leader.py/partners.toml/quality_gate.py/gateway_compat.py | 旧仓命中 | **不适用**：当前无多智能体后端 |

---

## C. 测试数字对账

| 旧数字 | 实际 | 裁定 |
|---|---|---|
| 前端 typecheck/build 通过、chunk>500kB 警告 | 转录 L10219-10320 在公开克隆 webui 实跑 | 属旧仓；当前 studyhack checkDist 无警告，total 131942 B gzip |
| 后端 32 passed | 仅 3 文件（companion_steps/cite_three_states/pdf_span_location），acps-sdk 2.2.0 editable | 属旧仓；**首次 PyPI 2.1.0 跑是 21 passed/11 errors，旧报告未披露** |
| 896 passed/82 failed/3 skipped/2 xfailed（“全套”） | 实为 `pytest tests2 -q --ignore=tests2/test_deploy_precheck_gate.py`；**tests/ 未跑** | “全套”措辞夸大；失败约60缺夹具门禁、约22产品逻辑/跨仓布局；未逐项归档 |
| 当前 studyhack | 854 vitest/76 files；21 e2e 套件/211 场景；5 断言；capture40 | 本机 manifest 20261129T041616Z |

---

## D. 外部矩阵与路线

- 11 产品 URL 见修正版 CSV。**Scite** 旧表标 B/“官方新闻稿”实为第三方财经站 m.hstong.com（可疑，应降 C/二手）；**NotebookLM/Recall** 仅二手博客（C），无官方一手。
- 90 天路线与指标（引用≥99%/定位≥98%/页码≥95%/覆盖≥90%/支持≥95%/矛盾≥90%/完成≥85%/重导入≥99%/跨租户拒绝100%/缓存命中≥80%/7日复用≥40%）均为 **D 级建议且面向旧仓**。
- **边界冲突**：PDF 阅读器、双语全文、长综述、云同步、团队空间均与 studyhack `.qoder/rules/product.md` 冲突，**路线不可套用于当前项目**。可保留的指标口径：引用精确匹配、未知诚实率、证据覆盖率、导出重导入、任务完成率。

---

## E. 另一台电脑实际做了什么 / 不严谨处

**做了**：浅克隆4仓；curl 下载 SlashSci-0.1.3-x64.exe(152MB NSIS)+7zr 解包；静态读 kernel/mcp/desktop/extension；WebFetch 官网/releases/API；in-app 看公开网页演示；建 venv 实跑 pytest 与前端 typecheck/build；派只读子代理；末尾隐私/CSV 审计 PASS、git diff 未改源仓。
**没做**：未安装/启动/激活桌面应用；未动态插桩/破解；未改被审计仓。
**不严谨处**：①“全套”实为 tests2 排除1门禁、tests/未跑；②32 passed 仅3文件、首次21/11未披露；③P0-7 沉默论证（本机旧仓早有持久化账本）；④P0-3 无视已有魔数/50MB/超时；⑤P0-5 自述 may be real 却写定论；⑥Scite 第三方站标官方、NotebookLM/Recall 仅二手；⑦把安装包静态分析说成“官方公开仓库”证据；⑧审计 commit 与本机旧仓谱系不同，结论不能映射到本机旧仓更不能映射到 studyhack。
**凭据**：截图含个人激活信息，已略；转录 L145 有脱敏承诺；membership.json 机制描述含个人激活信息，已略。

---

## F. 对主报告的自我更正

1. §2.4 MCP 七工具、§2.5 Ed25519/安全机制：由“未验证”更正为“**他机安装包静态分析经转录复核属实；本机公开仓无源码、未复现**”。不是伪造，也不是本机可复现的 A 级。
2. §2.3 翻译并发/取消：同上，转录复核属实；本机仅 UI 引擎清单旁证。
3. §5 表“Ed25519 方向可信、算法未验证”更正为“算法经转录静态复核（OKP/Ed25519），本机未复现”。
4. 新增：旧报告 P0-3/P0-7 对其**自身审计对象**也有夸大/沉默论证，不只是对象错配。
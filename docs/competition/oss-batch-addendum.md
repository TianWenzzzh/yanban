# OSS 移植批 · 新轮增补（2026-11-13T194910Z）

> 本增补叠加在历史基线（轮 20261113T144704Z / 云端 20261113T161149Z）之上，不改写历史段落。
> 状态：**本地全绿；用户已授权发布+公开（2026-11-13T20:1xZ）**，待最终组合 verify（verify-final4）绿后执行发布链；见 `oss-batch-release-runbook.md`。评审 15 项发现已修（survey §3.6）。

## 1. 新轮实测读数

| 读数 | 值 | 来源 |
| --- | --- | --- |
| 组合 verify | rc=0；72/72 场景（7 suites）；5/5 编排断言；capture PASS 28 面 | `artifacts/20261113T194910Z-e2e/run-all-summary.json`、`.tmp-rec/verify-final3.log` |
| 单元 | 302/302（31 文件） | `npx vitest run` |
| a11y | 5/5；axe-core light+dark 0 serious/critical | `artifacts/20261113T194910Z-e2e/accessibility/browser-evidence.json` |
| 截图 | 28 面（14 face × 1440/390），domProbe 零溢出；新增 4 面逐张目视 | `artifacts/20261113T194910Z-e2e/capture/capture-manifest.json` |
| 体积 | initial JS 85951 B gzip / total 92722 B gzip（≤200/350 KiB） | verify checkDist |
| 离线归因 | macroP=0.9529（17 填格/25 未知；4 missing 全为拉丁专名 Metagent-P，摘要级出处设计允许） | `artifacts/20261113T191541Z-attribution/report.json` |
| E1/E2 历史影响 | 42 格/17 填格/0 翻格；负控 4/4 | `artifacts/20261113T183629Z-span-impact/` |

## 2. 本批新增能力（开源机制移植，零新运行时依赖）

- 相关度排序（arxiv-sanity-lite search_rank 字段加权＋年份衰减＋无摘要罚；只排序不删除）。
- 摘要批量回填（LocalCitationNetwork 批量 filter=doi＋pyalex 同构解码；fail-closed；**OpenAlex key 政策待云端裁决**）。
- PRISMA 式筛选计数流（PRISMA2020 box+n＋asreview unlabeled 算术；去重不编 n）。
- 故事线视图（argdown 角色链＋open-science arc/信任标签；逐字 span、未知留空、零因果连接词、侧枝折叠）。
- 审读视角列预设（robvis 域模板：测试数据/对照与样本/因果强度/可迁移条件；不占自定义槽、缓存不污染）。
- 形状骨架＋空态 CTA（shadcn/vercel）；cmdk 键盘循环/Home/End；sonner hover 暂停；print 隔离（lobe 机制重写）。
- 证据抽屉：数字与专名三态核对（ALCE precision 串 oracle 下界＋paper-qa 词边界）＋事实卡（默认复制＝条件＋逐字原文）。
- 对照演示腿（paper-verify-read 两轮对照方法论；**构造示例·非真实测量**明确标注）。
- 分享 meta/OG（1200×630 OG 图由首屏 canvas 合成）。
- 闸门 v2：数字/范围词必须出现在**所引证据句**（修子串误放 "12"⊂"123"；句末点号不误拒）；MATRIX_VALIDATOR_VERSION 2。
- axe 门抓到并修复两处存量 serious（命令面板/概览开关 aria-label 不含可见文本）。

## 3. 来源与复核

调研台账：`oss-survey-20261113.md`（10 查询族 68 候选＋4 域代理深取证＋主代理 gh api 复核 18 条引句全命中＋拒绝清单）。
拒绝理由四类：许可证（tldraw 商业、Zotero/Obsidian copyleft）、体积（xyflow 引库 90.6KB gzip）、边界（storm/gpt-researcher 长综述、PDF 全文）、维护（reor/Flowise archived、chatbot-ui 停滞）。

## 4. 未决与闸

- ~~🛑 发布授权~~ **已授权并发布**（2026-11-13T20:35Z）：action `5ecdf9b0-1295-4d57-add1-ff10d250a8a4`、publish op `01a1d69f-247d-7a24-a5ca-8f8f03136980` committed=true、published=true、access_mode=public、host 不变；回滚点 993c11d0。
- **云端未登录验收 RC=0**（轮 20261113T203615Z，headed 匿名）：health compareKey=present；示例 3 篇 8/12＋drawerHasAudit=true；真实检索 12 篇 **emptyAbstracts=0**（基线 8/12 ⇒ OpenAlex 回填生效、**无需 key**，政策裁决落地）；真实比较 **6/16**（基线 5/16，闸门更严反升）；刷新 12 保留；追新无新；3 并发首请求 200 且证据逐字。
- **归因复算**（artifacts/20261113T203831Z-attribution）：macroP=1.0000、macroR=1.0000、80 token 全 span、0 missing；undecidable=2 与 zeroToken=4 已剔/单列（口径见 dev/attribution-report.mjs）。
- 填格 A/B 两轮按 `fillrate-ab-preregistration.md` 执行完毕：新臂 4/8×2＝0.500 ≥ 阈值 0.283（基线宏平均 0.3542）⇒ P2 过；P1/P3 过 ⇒ **不回退闸门 v2**。全表与仪器失败留痕见预注册文档 §6；证据 artifacts/cloud/20261113T204125Z-fillrate/。
- 🛑F 五人 usability / 作者信息 / 🛑G 发帖 / RepoWiki 触发：用户侧动作，步骤见 runbook 与 v2 方案 D8。
- 冻结 11-24；周自检 12-01/08/15 用 28 面 manifest。

## 5. 2026-11-24 摘要-only v3 更正（追加）

§1–§4 的 v2/title+abstract 闸门与 A/B 是历史结果，不改写。当前生产校验器为 v3：模型输入标题与摘要，但 evidence 只认 abstract 连续原文，标题不能作为证据；旧缓存因 validator 版本变化失效。

真实字节负控已证明：把生产 matrix/prompt 植回 title+abstract 时两条新回归精确红，原始 Buffer 还原后 23/23 绿，SHA-256 一致。证据：`artifacts/20261123T235503Z-v5-b6/negative-control.json`。该负控证明校验器会开火，不证明当前模型填格效果；v3 真实 A/B 尚未完成。

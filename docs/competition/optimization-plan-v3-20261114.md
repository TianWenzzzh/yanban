# 研伴 · 优化完善突破方案 v3（2026-11-14）

> 基线：v2＋OSS 批已发布公开（action 5ecdf9b0…），本地 75/75＋304 单元＋28 面＋axe 0 serious/critical，云端验收 RC=0，A/B 0.500≥0.283 不回退。
> 本件只列**尚未做**的突破点；每条带现读证据、改法、验收、工时、闸。评审维度依据 study-plan.md:189（评委时间极短／看板／对比效果／一键预设／Plan B 视频／看「演」出来的完整度）。

## 0. 一页结论

三个突破方向，按「评委可见收益 × 诚实性深度」排序：
1. **诚实性再加深**（差异化护城河）：撤稿标记、边界守卫补全、证据强度校准词。别人做「总结」，我们做「可核对且知道边界」。
2. **评委 30 秒看懂**（评分直接收益）：课题看板（纯 CSS/SVG）、真实裸模型对照（预注册）、一键预设场景×3、公开透明页 /evidence、一键证据包。
3. **工作流闭环**（usability 收益）：引文探索（文本列表）、新手「怎么读」引导、追新 diff、meta CSP。

批次：P0 诚实性 0.8d（无闸）→ P1 评委可见 1.5d（一次发布闸）→ P2 闭环 0.7d（同批）。冻结 11-24 不变；今天 11-14，余 10 天。

## 1. P0 诚实性再加深（无闸，本地）

**B1 撤稿标记（OpenAlex is_retracted）。**
证据：functions/providers/parsers.ts:114 只取 abstract_inverted_index，未读 is_retracted（grep 全仓 0 命中）；paper-qa clients 含 retractions 检查（survey 已取证）。
改法：parseOpenAlex 读 is_retracted→Paper.retracted；crossref 无该字段则标「未核验」；文献卡红色徽标「已撤稿」＋比较选择器禁用撤稿篇（理由文案钉死）；导出 CSV/MD 带撤稿列。
验收：fixture 单测（retracted true→禁选＋徽标）；e2e 断言；未知/未核验不冒充已核验。
工时 0.3d。

**B2 边界守卫补全（中文数字/百分号/负号/版本号）。**
证据：评审 P2 #5 登记为已知限制；attribution.ts tokensOf 仅数字/拉丁大写/范围词。
改法：token 集扩中文数字（一二三…十百千万＋组合）、百分号单位（%↔percent 等价表）、负号边界（-5 不满足 5）、版本号（v1.2 不满足 1.2）；先离线量影响（span-impact 复跑）再定收紧或显式标记。
验收：单测每类正/负控；span-impact 复跑 0 意外翻格或显式标记清单。
工时 0.3d。

**B3 证据强度校准词（open-science 供体）。**
证据：survey §3 拒绝清单注明「只可借其证据强度校准词（single-cohort vs RCT vs contested）」，未实施。
改法：抽屉事实卡加「证据强度」行：从 span 确定性识别设计词（randomized/controlled trial/cohort/case report/pilot/preprint）→ 分级标签＋「未声明设计」兜底；不推断因果。
验收：fixture 单测分级＋兜底；e2e 抽屉断言；文案不夸大。
工时 0.2d。

## 2. P1 评委 30 秒看懂（一次发布闸）

**V1 课题看板（纯 CSS/SVG，零依赖）。**
证据：inspector 仅有覆盖条；study-plan:189 点名「数据可视化看板」。
改法：新「看板」视图：三源贡献条、填格率随检查次数趋势（本地 state 已有 lastCheckedAt/矩阵缓存）、排除理由横条、撤稿/无摘要计数；全部由现有 state 派生，无新存储键。
验收：e2e 断言数值与 state 一致；390px 零溢出；目视。
工时 0.4d。

**V2 真实裸模型对照（预注册，替代/补充构造示例）。**
证据：对照演示现为构造示例（contrast.json 标注）；评审要「对比效果」。
改法：新增「跑一次真实对照」按钮：同一摘要集分别走「无闸门裸 prompt」与「闸门 v2」，各 1 次比较（配额 2 次），并排全表（含失败行/未知行）；结果存 state 并标「真实测量·n=1·日期」；预注册判据写死（裸臂过度概括/补数字计数 ≥ 闸门臂）。
验收：预注册文档先落盘；云端跑 1 轮留 receipts；页面全表不挑两头。
工时 0.4d＋配额 2 次。闸：发布＋配额知情。

**V3 一键预设场景×3。**
证据：现仅 1 个示例；study-plan:189「预设场景一键触发」。
改法：示例入口扩为三预设：推理 agents（现）、跨学科迁移（化学×ML）、撤稿警示（含 1 篇 retracted  fixture）；均冻结快照零请求，标「冻结示例」。
验收：e2e 三预设各打开→矩阵/徽标断言；零 compare 调用断言。
工时 0.3d。

**V4 公开透明页 /evidence。**
证据：诚实性读数散落在 artifacts；评委/用户无法一键查看。
改法：静态路由页（SPA 内 hash 路由 #/evidence）：闸门版本、填格率全表（基线+新臂）、配额与 fail-closed 说明、已知限制清单、撤稿/回填状态、证据包下载链接；数据来自构建时注入的只读 JSON（scripts/build 生成 src/demo/transparency.json）。
验收：e2e 断言页含全表与限制清单；构建指纹入 manifest。
工时 0.3d。闸：发布。

**V5 一键证据包。**
证据：评委复现需翻多个目录。
改法：`npm run evidence-pack`：zip（receipts＋manifest＋verify 日志＋视频＋离线包清单＋transparency.json）→ artifacts/evidence-pack-<stamp>.zip＋sha256；透明页给下载链接（静态托管同包）。
验收：解包 sha256 -c 全 OK；zip 内含视频与全表。
工时 0.2d。

## 3. P2 工作流闭环（同批发布）

**W1 引文探索（文本列表，零图形库）。**
证据：survey oss-lit P3 提案未实施；parsers 未读 referenced_works。
改法：文献卡「找相关」按钮→OpenAlex referenced_works 批量取→本地被引计数排序→文本列表（标题/年/被引数/来源），可一键加入比较（受 4 篇上限）；用户触发、无自动推送。
验收：fixture 单测排序；e2e 断言列表与加入上限；零图形依赖。
工时 0.3d。

**W2 新手「怎么读」引导。**
证据：grep「怎么读/guided/tour」0 命中；v2 C7 未实施。
改法：矩阵标题旁「怎么读」popover（未知规则/填格含义/示例与真实分标/撤稿徽标）＋首跑 3 步高亮（可关、dismissed 存既有单条目 state）。
验收：e2e 首跑出现/关闭后复访不再出现/storage 单条目不变。
工时 0.2d。

**W3 追新 diff 视图。**
证据：追新仅回执文本；state 有 seenKeys 可派生 diff。
改法：追新结果按「新增/仍可见/已排除」分组＋每源 delta 计数；不自动推送不变。
验收：e2e 分组断言；fixture 单测 diff 算术。
工时 0.15d。

**W4 meta CSP 硬ening。**
证据：index.html 无 http-equiv CSP（grep 0 命中）。
改法：加 meta CSP：default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self' https://api.openalex.org（若前端直连则否，现仅 Function）→ 按现网请求面收紧；先 e2e 全绿验证不破坏功能。
验收：e2e 75/75 复跑＋console 0 CSP 违例。
工时 0.15d。

## 4. 不做（护栏）

PDF/全文、账号云同步、自动推送、长综述、QCA/PAT、图形/画布库、Service Worker、i18n、削弱未知规则、刷榜、无闸云资源。V2 真实对照不得改未知规则凑「赢」；预注册跑后不改判据。

## 5. 日历与闸

11-14 P0（B1–B3）→ 11-15–16 P1（V1–V5）→ 11-17 🛑 发布授权＋云端验收＋V2 预注册跑 → 11-18–19 P2（W1–W4）→ 11-20 复验＋材料 → 11-24 冻结 → 11-30 18:00 前 🛑G。
每批验收总门沿用：verify 全绿＋面数增补目视＋负控会红＋体积门＋axe＋证据落盘。
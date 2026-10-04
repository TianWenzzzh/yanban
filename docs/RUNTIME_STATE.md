# RUNTIME STATE（机器可读优先，勿改结构）

run_started: 2026-09-20T22:59+08:00   deadline: 2026-09-21T22:59+08:00（24h 连续执行）
clock: 轮 183—199（2026-10-01 00:0x–13:3x，对标 undermind 的八条 B1—B8 已全部实现并过用例/植入，凡前端有改动的都过了出图（B8 只动后端与文档 ⇒ 出图不适用），轮 189 补的是 B6 验收② 的配对读数（判「未证明」）与部署/漂移对账（RC=0 逐文件一致）；轮 190 补的是 U14 读侧回收站（B4 那条「缺回收站」的缺口收尾）；轮 191 补的是 U9 记忆清单的逐条出处接线（未决第 4 条）；轮 192 补的是套件完整性（24 条被静默盖住的重复用例、测试写进被跟踪的库）与 U9 记忆标签口径统一；轮 192c 是部署之后补的线上真进程读数（那一份 tag 列 GET 出来就在，零模型调用）；轮 193 补的是 U9 未决第 4 条的最后那颗跳转：召回行加一颗「看这一条」，点它切到记忆页、把同一行滚进视口并加 ring 高亮，身份只认库里那行 id）；轮 194 没有新代码，是把 §6 两条遗留**读回实况**：①云端伙伴审计线纠正『未全绿』（五路全部 RC=0，mcp-gateway 本就没有被审计的 /rpc）；②时延那条拆成「已落的一半」与「按构造不可行的一半」；轮 195 是给「证据路径」这条新闸门补的：文档里点名的每个 输出/… 或 docs/… 文件必须真在盘上（tests2/test_doc_evidence_paths.py 三条，植入 4 条各自开火），并把 B1 那条目视判据用新仪器 ui_verify_r195_basis.mjs 重新量了一遍——这次读数落盘了；轮 196 把那条闸门从「只读 RUNTIME_STATE 一份」扩到全部 docs/*.md（23 份），并补上跨仓路径语法——起因是扩面第一轮就报出两条「缺失」，落盘核实那两个文件真在邻居仓 code/mcp-aip-gateway/docs/ 下、mtime 与 git status 都和文档写的一致：是仪器漏了语法，不是文档说谎，于是把引用邻居仓的句子写成带仓名的全路径，裸 docs/ 仍然严格指本仓；新增的第 4 条用例专门盯 code/ 那一支（存在就放过、改个名就咬）。植入 10 条，各自红在真读那件东西的用例上（含逐份文档一条，证明 5 份主要文档都被读到），按字节还原 sha 全 True，读数 输出/_logs/r196c_widen_paths.log 与 输出/_logs/r196_plant_evidence_paths.log；同轮量出这条闸门的一处盲区并已登记为未修：文档里**不带前缀**的裸文件名（实测去重 48 个，如 g113_trail_open.png 这类 g 系列图名）它提不到——也不该靠猜它住在哪个目录去提，约定只能是「证据路径一律带前缀」，裸名那部分读数 输出/_logs/r196_bare_filenames.log；轮 197 给 B8 验收③ 补上缺的那一小段派发层：Leader 上一条**被审计的** POST /rpc（tool_rpc.py）把命名工具名派发到端点函数本身（诚实性闸门都长在函数里面，这条入口没绕开任何一道），可派发集合由 tools.dispatchable() 现算（GET＋非 internal＋返回 JSON 面；实测对外可宣告的 GET 24 颗、其中 20 颗可派发，读数 输出/_logs/r197_dispatchable_tools.log），写类与文件流工具一律拒绝并给理由（整套 API 还没有身份层，§5.5 那条）；新测试文件 tests2/test_tool_rpc.py 九条，第六条首跑就抓到 parse_call 的真缺陷（args 缺省写成 `or {}` ⇒ 空列表被当成「没给参数」、静默把工具跑了），改文档串的同时改了代码；植入十三条各自红在名下用例、按字节还原 sha 全 True（输出/_logs/r197_plant_tool_rpc.log），其中两条是我推错了变异体的**可观察面**——SDK 会把端点函数自己的 TypeError 也翻成 failed＋原文，调用方看到的形状没变；而「无视传入 emitter」那条生成的路径恰好就是用例自己传进去的那个文件名，等于没改（换成「必填理由被抹成一句话」与「连文件名一起换掉」才各自开火，读数留在 输出/_logs/r197_plant_tool_rpc_runB_two_mutants_misderived.log）；植入工装首跑还有个更基本的错：变异体是**累积**打下去的（M2/M3 因此多红一条、M4 直接撞不到锚点），改成每条前先按字节还原才对（那份废读数留在 输出/_logs/r197_plant_tool_rpc_runA_toolbug.log）；本轮只动后端与文档、没动 webui ⇒ 出图不适用；线上那一次真调：sync_cloud 的上线清单里本来没有 tool_rpc.py 与 partner_base.py，而 leader.py 现在 import 前者、前者 import 后者 ⇒ 不加就是「重启即挂而 drift 全绿」，本轮把两颗加进清单（drift 现读，六颗单文件）；线上那一次真调同轮补上了：容器内 POST /rpc 调 list_tools → HTTP 200＋awaiting-completion、amp_access_yanban-leader.jsonl 由 0 条变 1 条、caller 就是我发出去的那个 senderId（输出/_logs/r197_leader_rpc_live.log，LIVE_RC=0），部署走 sync_cloud（先备份 SQLite 含 WAL、改造前后项目数 793→793 对账、探活 /health 200，输出/_logs/r197_sync_cloud.log），漂移从「三颗不同＋一颗线上缺失」的 RC=3 走到逐文件一致 RC=0（部署前那份差值清单留在 输出/_logs/r197_drift_before_deploy.log）；探针第一遍那份 RC=2 是它自己的判线写在了调用之前（审计文件要第一次落记录才创建），那份废读数留在 输出/_logs/r197_leader_rpc_live_runA_instrument.log——视角照实写：容器内发起的入站调用，不是公网打进来；轮 198 是 §7.5 的完成审计轮，没有新产品功能：三条独立只读评审把 §4 每条验收重过一遍，我自己逐条复验，站得住的两条变成了会开火的机器判据（tests2/test_tool_table.py：文档里点名的每条 URL 都要在跑起来的服务上问得到，GET 判 404；tests2/test_cite_three_states.py：true_gap 那句「无支撑」文案必须绑在 status === "true_gap" 上，另配一条「字都在、绑错了 status」的形状对照），两处评审指控被实测否掉并写回理由（「双向对账不比 method」——build 按端点函数名对账，同路径双方法那三颗本来就是不同函数；「trusted 分支零用例」——tests/test_identity_mode_unit.py:69 早就钉着 -32009，那位评审员只搜了 tests2/），五枚植入逐条红在自己名下、四份被改文件按字节还原 sha 全 True（输出/_logs/r198_plant_two_gates_v2.log）；顺带把 8 条过期口径改了口、新增 5 条未决（身份那条理由只走了一半、Leader 的 /rpc 在 trusted 下没验、B6 那把尺子 12 份里 10 份顶在 1.0 已饱和、PDF 两份文档打架已结案且该收窄的是新文档、计数条在勾掉检索那一轮报的是上一轮的数）；重看三张既有截图时抓到的就是最后那条（r187_declined_1280.png：同一屏「本轮没有文献依据」与「引擎返回 2 · 入库 2」并存），取证已跑成读数（探针 REPRO=CONFIRMED、PROBE_RC=1，输出/_logs/r199_basis_staleness_v2.log），修它另起一轮；本轮没动 webui ⇒ 出图不适用。部署：本轮零产品代码改动（companion/ 与 webui/src 都没动）⇒ 不跑 sync_cloud，只把漂移核对当「线上是不是这份树」的回答：首遍 DRIFT_RC=0 却带一句 ⚠️「本地 webui 源码比本地 dist 新」——查出来是植入工装最后按字节还原 Companion.tsx 把 mtime 推新（字节与提交份一致、git status 里 webui 干净），不是产物过期；照轮 192c 那条教训（一次 RC=0 的漂移也能在给旧产物背书）先 `npm run build`（BUILD_RC=0，输出/_logs/r198_webui_build.log）再复跑，第二遍 DRIFT_RC=0 且 ⚠ 计数为 0（输出/_logs/r198_cloud_drift.log 与输出/_logs/r198b_cloud_drift.log）；轮 199 修的是轮 198 坐实那条缺陷：计数条此前把**上一轮**的引擎返回/入库报成「这一轮踩在多少料上」。改法只有一小段——run_search 在真发过一次检索之后给这轮打一颗 turn 级标记（检索抛异常也算发过，那五个读数是真的 0），`evidence_basis` 没见到标记就把那五个本轮级读数返回 None，库内 PDF/摘要两格是项目级、保持真读数；不新增第三种读数，None 就是 B1③ 那条「未记录」。同一支探针改前改后各跑一遍：改前 REPRO=CONFIRMED、PROBE_RC=1，改后 REPRO=NOT_PRESENT、PROBE_RC=0，且 R2 那轮外呼仍是 0 次（读数 输出/_logs/r199_basis_staleness_v2.log 与输出/_logs/r199_basis_after_fix.log）。本轮只动后端读数的装配，webui 一行没改 ⇒ 要看的是那一格**画面上**的形状变了没有，CDP 判据与图同轮补上：CDP 判据 13 条（✓13／✗0）判读：全绿 ⇒ RC=0——勾掉那一轮那五格在**画面上**读成「未记录」且逐格不等于放行轮那几个数，库内两格仍是整数，同屏那句「本轮没有文献依据」还在（读数 输出/_logs/r199_cdp.log，图 docs/screenshots/r199_declined_1280.png 与 docs/screenshots/r199_declined390.png，两张都亲眼看过且字节数不同）；植入 2 枚各自红在名下用例（M1_round_keys_always_read_extra 红在 ['test_a_round_without_search_does_not_report_the_previous_round']；M2_library_counts_blanked_too 红在 ['test_a_clarifying_turn_reads_as_none_not_zero', 'test_a_round_without_search_does_not_report_the_previous_round', 'test_library_counts_abstracts_and_cached_pdfs']）；基线未植入 RC=0 且零红，按字节还原自证 {'dialogue_manager.py': True}，还原后复跑 RC=0 零红（读数 输出/_logs/r199_plant_basis_round.log，PLANT_RC=0）；全量跑过一遍，读数 输出/_logs/r199_g1_final.log（计数以 RUNTIME_STATE 顶部那行权威行为准，此处不抄第二份）；部署链同轮补齐：`sync_cloud.py` SYNC_RC=0（第一步就把线上 SQLite 连 WAL 备份下来，重启后探活 /health 200 共 1 次，项目数对账 793→793，读数 输出/_logs/r199_sync_cloud.log）→ `check_cloud_drift.py` DRIFT_RC=0「逐文件一致」且**警告行 0 条**（轮 192c 那条教训：RC=0 也可能在给旧产物背书，所以这次把 ⚠ 计数一起写下来，读数 输出/_logs/r199_cloud_drift.log）→ `mirror_team_repo.py` 收录 850 个文件（新拷 6、多余 0）与 `mirror_ops.py` 收录 334 个（新拷 1、拒收 1 且未声明 0 个）各自 push 后 HEAD==origin/main。🔴 本轮仪器自错两处都留了痕，不是产品红：① CDP 首跑（RC=3，一条不成立）我把判据写成「在屏上找后端那句『本轮没有文献依据』」，而产品画的是自己那句用户向措辞、后端原句只进 title（`webui/src/pages/Companion.tsx:818-822`）——改判据时顺手把它升级成「那颗徽章的 title 逐字等于**这一轮** SSE 的 search_note」，比「某句文案在场」强；② 第二次跑撞端口：`kill $!` 杀的是 bash 侧的包装 PID，首跑的夹具服务还在听 8191，新服务 bind 失败（winerror 10048）⇒ 那一次 4 条红全打在**上一场残留进程的旧库**上（废读数留在 输出/_logs/r199_cdp_run2_portcollision.log，没删）；换端口 + 起跑前判「端口必须空闲」+关停按 LISTENING 行现取 PID，第 3 跑才拿到 13 条全绿）；轮 198b（2026-10-01，cite 三态目视复跑·零产品代码改动）：轮 183 那条 B2 的旧仪器今天驱动不了这版界面（它把字打进页面上第一个 input，composer 那颗占位符是「说说你想研究什么…」的输入框不是第一个 ⇒ 一次消息都没发出去，12 条红全打在仪器自己身上，废读数留在 输出/_logs/r199b_cite_three_states_run1_instrument_drift.log），重写为 输出/scripts/ui_verify_r199b_cite.mjs：12 条判据全绿、INSTRUMENT_RC=0（读数 输出/_logs/r199b_cite_three_states.log），两张图 docs/screenshots/r199b_cite_grounded_1280.png 与 docs/screenshots/r199b_cite_gap_390.png 都亲眼看过且字节数不同（154660 / 38521）。比旧仪器多钉住的三件事：角标**按前文内容定位**（实测交付三颗 href 全是 #paper-1，按编号点必点回第一句）、三态互斥（同一时刻恰好 1 格 cite-*）、页码那格 cite-page 与 cite-page-missing 恰好一个在场（本轮是「没定位到页」那一支）。夹具起停交给 输出/_scratch/run_r199b_cite.py：端口 bind(0) 现取、收尾 PID 只从 netstat 的 LISTENING 行取、事后复查端口已空。本轮没动 companion/ 与 webui/src ⇒ 不重跑构建、不跑 sync_cloud，漂移核对现读 DRIFT_RC=0「逐文件一致」且警告 0 条（输出/_logs/r199b_cloud_drift.log）。🔴 看图抓到一处排版冗余并登记为未修：true_gap 那一格的前端标题句与后端 note 都以「这句目前没有文献支撑」开头，窄屏连读两次；要消掉它得改被用例逐字钉着的 note 或被形状判据钉着的标题句，属「改判据迁就排版」，交回人判断）。🔴 本轮工装自错一处（当场改掉并写进提交说明）：批量改文档的脚本用 {路径: 待写内容} 存计划，同一份文件的第二个块把第一个块整个覆盖 ⇒ 三处改动只落了两处，而「新文本在场=True」的自证只看了最后那块、照样打 PATCH_RC=0；暴露它的是 git diff --numstat 报 1 插入而预期 2。已改成按顺序累加同一文件的多个块，落盘自证换成「回读与验算逐字节相同」）｜轮 200（2026-10-01 14:0x–14:2x，闸门补强，companion/ 与 webui/src 现役代码零改动）两件：① 上一轮那台 cite 仪器只有「绿」没有「会红」的证据——新植入 `输出/_scratch/plant_r200_cite_instrument.py` 三枚渲染层变异体（逐枚重新构建后再跑），各自红在预期判据上：M1 把 true_gap 的标题句换成接地文案 ⇒ 只红 C5；M2 去掉 `citeEvidence.i === i + 1` 那道门 ⇒ 同一句话在两张卡各摆一格、红 C2+C6；M3 把「没定位到页」那一支换成 null ⇒ 红 C4；基线与还原后各 12 条全绿、还原按字节自证。② 轮 198 只把 true_gap 那句锁在 status 上、misnumbered 一侧漏了同一条判据：补判据 + 新用例，配两枚形状植入（M1 换绑 ⇒ 红新用例与现役形状两条；M2 删文案 ⇒ 只红存在性那条，新判据不许冒充开火），PLANT_RC 各 0。🔴 本轮植入踩到的耦合坑：新判据措辞与原 true_gap 那条共用「没有绑在」字样，使 M1 多红一条、首跑 PLANT_RC=1；换成「没有锁在」（净 0 字符）后才各自精确开火——判据之间共享子串会让负控失去归因。🔴 新登记未决第 14 条：`Companion.tsx:1299-1301` 的 else 分支正是「看起来有依据」那一支，后端给出第四个未知 status 时会被画成接地；本轮只登记未动代码。🔴 另两处仪器账（详见 BORROW 的轮 200 那条，此处不抄读数）：`cmd /c "npm run build"` 整体加引号会拉起交互式 cmd、RC=0 而日志里根本没有 vite 输出⇒ 「构建退出码」的判据应该是日志里那句 `built in`；mtime 型「源码比 dist 新」警告会被按字节还原推后（字节相同而时间戳新），消掉它的正确动作是真重跑一次构建、而不是替它编一个理由。｜轮 201（2026-10-01 16:0x，把未决第 14 条关掉）：`Companion.tsx` 那条三元的**兜底支**原来是接地的标题句——后端今天只出三态所以不发作，但改口那天第四个值会自己宣布「有原文依据」，而同处的 `<mark>` 只认 grounded ⇒「标题说有、正文拿不出」。改法是把 grounded 也写成显式一支、兜底支换成明说「这一格不算依据」的话；先让新判据红一次（改之前 2 failed，红的正是新那条＋现役形状那条）再改代码。三枚植入 PLANT_RC=0：两枚变异各自精确红在那两条上、第三枚是正向对照（兜底支换成另一句「肯说没有」的话必须闭嘴），还原按字节自证。CDP 12 条判据重跑全绿、图两张（`docs/screenshots/r201_cite_grounded_1280.png`、`docs/screenshots/r201_cite_gap_390.png`，都亲眼看过）。🔴 一处仪器账：那台仪器把图写到 `E:\输出\_logs`（按脚本自身位置解析相对目录，越出了工作区），取回 docs/screenshots 之后清掉了那个游离目录。｜轮 202（2026-10-01 16:4x，让 misnumbered 那一态第一次在浏览器里出现）：三态里只有它从没被渲染过——夹具注释与 docs 都写着「renumber 会在交付前改指，misnumbered 拿不到 live 截图」。这条被纯函数探针推翻了（`输出/_logs/r202_probe_misnumbered.log`，PROBE_RC=0）：`renumber_citations` 的 used 挡不许改指到本句已经引过的那篇，所以「一句末尾同时挂 [1][2]、而只有 A 说过这句」里的 [2] 会原样交付。把夹具第 3 句换成那个形状之后，CDP 一跑就抓到两处真缺陷：① `sentenceOfAnchor` 只读紧邻的那一个兄弟节点，而相邻两颗角标之间没有文本节点 ⇒ 送进后端的 claim 退化成「2。」，那一格反过来对**真有依据**的句子报「这句目前没有文献支撑」（与轮 198 相反的假方向）；② markdown 的链接文字吃掉方括号，「[1][2]」在屏上连读成「12」——这条只有看图看得见，DOM 判据一条都不会红。两处都改了：claim 往两边跨节点扩到句末标点为止、链接文字自己把括号带回来。〔实测〕仪器从 12 条判据扩到 17 条（新增 C10 挂错编号那一格、C11 用 Network 域读**浏览器真发出去的请求体**、C12 角标带括号）：改前 RC=3 红在 C10+C11（`输出/_logs/r202_cite_runA_before_fix.log`），改后 RC=0 全绿（`输出/_logs/r202_cite_runC_after_marker_fix.log`），三张图 docs/screenshots/r202_cite_grounded_1280.png／r202_cite_gap_390.png／r202_cite_misnumbered_1280.png 都亲眼看过且字节两两不同。pytest 侧新增两条形状判据与用例，两层植入各自开火：源码形状三枚（`输出/_scratch/plant_r202_claim_shape.py`，PLANT_RC=0，其中一枚是正向对照）与渲染层三枚（`输出/_scratch/plant_r202_cite_instrument.py`，逐枚重新构建后再跑仪器）。🔴 一句如实：改后送出去的 claim 是「3. 这两篇都用到 public graph anomaly benchmarks 这组数据 [1][2]。」——相邻那颗角标的数字会一起进 claim；这一条是量到的（那一格仍判 misnumbered 并点名第 1 篇），不是推的。轮 203（线上真点一次 + 看图抓到闸门只认半种括号）：新仪器 `输出/scripts/ui_verify_r203_basis_live.mjs` 不打夹具、直接打公网部署，9 条判据全绿 LIVE_RC=0（`输出/_logs/r203_live_runE.log`）：可勾控件的 id 在产品自报的 declinable 集里、勾上后 checked=true 且点发送之前一条 /chat/stream 都没出去、浏览器真发出的请求体带 no_search=true、这一轮后端给的 evidence_basis 五个轮级键全 null 而两格项目级是整数（读的是**浏览器真收到的流字节**：导航前把产品自己那条流 tee 一份，不读 DOM）、屏上那一行仍在且恰好七格（五格「未记录」＋两格整数＝同屏正向对照）、那颗徽章的 title 逐字等于这一轮 SSE 的 search_note、1280/390 两档横向溢出 0，两张图字节不同且都看过。🔴 未决第 13 条那句「线上那台浏览器里没真点过一次」就此关闭。🔴 这台仪器前三次红全在仪器自己：① 找 `<textarea>` 而产品的 composer 是 `<input placeholder="说说你想研究什么…">`（Companion.tsx:1021-1025）⇒ 文本没进去、发送一直 disabled；② 数格子用 children.length===1，而每格里先挂一颗「·」的 span（:768）⇒ 七格数成 0 格；③ 一看到 evidence_basis 就收手，后面的 search_note 帧还没到 ⇒ 徽章判据假红。三次都改仪器不动产品。看图看出来的真缺陷：那一轮正文写着「常用数据集【1】【2】【3】」——`_CITE_TRACE`（mentor.py:851）认 [n]、【n】、《》 三种痕迹，而确定性兜底 `strip_dangling_citations`（:832，改前后同一行）只删 ASCII 那一种，模型换成全角括号，一句明说「没有文献依据」的话就照样带着三个看起来能点的编号出厂。改的是代码：一个 pattern 同时覆盖两种括号，新用例 `test_fullwidth_bracket_markers_are_stripped_too` 先红后绿，三枚植入 PLANT_RC=0 各自精确红在名下条目（`输出/_logs/r203_plant_run.log`；正向对照那枚是等价改写，必须闭嘴），还原按字节 + mtime_ns 自证、脚本外另有 `git diff --numstat` 只剩真改动。同类调用点扫过一遍（全库 `\d{1,2}`）：其余 ASCII-only 的几处（renumber 的 used/repl、`_cited`、report 的 cited 集、refine、artifact）都在「分析哪句引了哪篇」这一侧，看不见【n】只会少给可信度、不会多给，方向保守，本轮不动。🔴 评审 r202 另两条口径账同轮改掉：文档曾把 SYNC_RC/DRIFT_RC 挂在不含这两行的日志上（现按来源补记进`输出/_logs/r202_sync_cloud_runB.log` 与 `r202_cloud_drift.log`，补记行自己写明退出码来自调用方 shell），以及权威行那句「728 是采集数」措辞不准（闸门取的是参与数，采集总数是 734）。轮 203 的部署链与部署后复跑：〔实测〕`mirror_team_repo.py` 镜像 859 个文件（新拷贝 7、已相同 852、多余 0）→ `mirror_ops.py` 收录集 336（新拷 3、已相同 332、拒收 1 且未声明 0）→ team-repo push `60d492e..f26d698`，`git rev-parse HEAD origin/main` 同值；yanban 暂存区与镜像两边各单独验过没有 `data/yanban.db`。`sync_cloud.py` SYNC_RC=0（第一步就把线上 SQLite 连 WAL 一起备份、重启后 `/health` 200、项目数对账 797→797、容器内两项自检各命中 2、本地包 1760526 字节，读数 `输出/_logs/r203_sync_cloud.log`）→ `check_cloud_drift.py` DRIFT_RC=0「逐文件一致」且 ⚠ 警告行 0 条（`输出/_logs/r203_cloud_drift.log`，那条 mtime 型警告这次没出现是因为本轮没动 webui，不是替它编的理由）。🔴 部署之后给同一台线上仪器加了第 10 条判据 L9 并复跑：10 条全绿 LIVE_RC=0（`输出/_logs/r203b_live_after_deploy.log`，L9 读数 ascii=0 全角=0 死锚点=0，前提取同一轮 SSE 的 `search_stored=null`），图 `docs/screenshots/r203b_live_after_deploy_1280.png`／`docs/screenshots/r203b_live_after_deploy_390.png`（223244／56673 字节，两张都亲眼看过且字节不同）。L9 自己的开火能力单独验：把它的计数式打在轮 203 从截图里抓到的那句原文（…常用数据集【1】【2】【3】。）上，全角计数=3 ⇒ 判红；剪干净的同句计数=0 ⇒ 放行。🔴 但要把这次为什么绿写清：这一轮模型根本没写角标，所以 L9 证明的是「部署后的线上正文里没有悬空角标」，不是「兜底当场剪掉了三个」——后者的因果证据是 pytest 那条新用例加三枚植入。🔴 同一次看图抓到第二处更重的洞，登记为未决第 15 条（本轮只登记未动代码）：同一屏明写「这轮你勾掉了检索，下面的话没有文献依据」，正文却给出 Cora 2,700 节点／5,429 边／27 类别、CiteSeer 331 类别、PubMed 19,717 节点这些具体统计——`ungrounded_number_sentences`（mentor.py:797）第一道过滤就是「这句得有 ASCII 角标」，而零证据轮在交付前角标已被 :832 那道剪光 ⇒ 数字闸门对整段回复一句都不看。与「闸门只认半种括号」同族：判据挂在某一种呈现形态上，形态一换就整条闭嘴。轮 204（关掉未决 15：零证据那一轮的编造统计量，并当场改掉新闸门自己的误杀）：先测量再写闸门——探针 `输出/_scratch/probe_r204_zero_evidence_numbers.py` 跑 g92 夹具 149 句，PROBE_RC=0，读数 `输出/_logs/r204_probe_zero_evidence.log`：复用 `RESULT_RE` 那一版对线上真实缺陷形状（数据集规模「2,708 个节点」）**一句都不命中**，而放得更宽的两版会删掉「先看 3 篇」「30 分钟」这类建议性数量 ⇒ 判据换成数字本身的形状（千分位／≥3 位／带小数），并排掉三类不该动的：角标本身、四位年份 1900—2099、字母-数字专名（CIFAR-100／YOLOv8），再加学生自己给过的量（n=161、两块 3080）——因为 `no_echo` 要求接住它们，两道闸门不许互斥。接线在 `repair()` 兜底链最后一环，只在 `papers` 为空时动手，有卡的时候归 `strip_ungrounded_numbers` 管。🔴 新闸门第一次上真通道就把整条回复删空过：取证 `输出/_scratch/probe_r204_mock_strip.py`（PROBE_RC=0）量到触发 token 是 `0.31`，来源是**我们自己**拼进提示词的那行「我对这次任务的理解度：0.31」——模型复述我们给它的数，不是它编的。改法是判据加 `context` 一路：`strip_ungrounded_scale` 与 `ungrounded_scale_sentences` 各收一份喂给模型的上下文，其中的数字进已知集，同屏对照用例钉住「同一句不带 context 时照删」，免得放行它是因闸门坏了；而第一版实现只改了签名没往下传（`mentor.py:880` 那一行），是自家用例先红的，不是我看出来的。四枚植入 `输出/_scratch/plant_r204_scale_gate.py` ⇒ PLANT_RC=0：摘接线只红「接线」那条、闸门空转红三条、context 断在半截红三条（含两条走 ask() 真通道的旧用例），第四枚等价改写（for/update 换成集合推导）必须全绿。🔴 残留的口子登记在未决第 16 条：模型把上下文里的数**挪去**支撑一个新断言（拿「理解度 0.31」当某篇的 F1），这一版不会删——它的判据是「这个数我们给过吗」，不是「这个数用对地方了吗」。轮 204 的部署链与部署后复跑：〔实测〕`输出/_scratch/finish_r204_chain.sh` CHAIN_RC=0（yanban 提交 e1eea25b3 → 镜像 861 个文件新拷 4 → team-repo push `41350f5..1231f1b` 且 HEAD==origin/main；两处暂存清单逐行验过没有 `data/yanban.db`。🔴 这条链新加了一步机器化的「最高指令 6」自查：`git diff --numstat` 里 mentor.py 的删除行数必须为 0，且五道兜底函数（violations / strip_unverified / strip_ungrounded_numbers / strip_dangling_citations / strip_empty_numbering）逐个 grep 仍在册——本轮只加不改不删）→ `sync_cloud.py` SYNC_RC=0（先备份线上 SQLite 含 WAL，项目数 798→798，探活 200）→ `check_cloud_drift.py` DRIFT_RC=0 且 ⚠ 0 行（53 个 .py 逐文件一致）→ 线上仪器 `输出/scripts/ui_verify_r203_basis_live.mjs` 10 条判据全绿 LIVE_RC=0（`输出/_logs/r204_live_after_deploy.log`：勾掉那颗控件在产品自报的 declinable 集里、点发送之前 0 条 /chat/stream、请求体真带 no_search=true、这一轮 SSE 五个轮级键全 null 而两格项目级是整数、屏上那一行仍恰好七格＝五格「未记录」+两格整数、徽章 title 逐字等于 SSE 的 search_note、正文 [n]／【n】／#paper-* 死锚点全 0、1280/390 两档横向溢出 0、两图字节不同 241168／58701）。图 `docs/screenshots/r204_live_declined_1280.png`／`docs/screenshots/r204_live_declined_390.png`（两张都亲眼看过）。🔴 看图看出的新账，登记为未决第 17 条（本轮只登记未动代码）：学生气泡逐字写「用一句话说明…，不要展开。」，回的是 5 条编号步骤加 3 篇文献标题的长清单——现读 grep：mentor.py 里「展开」零命中，`no_echo` 只要求接住学生的**数量**，没有任何一层要求接住**显式的形态要求**，所以这不是闸门放过，是根本没有这道闸门；补它要先测量，且与 §5 第 1 条「不为像谁而压长度」不是一回事（这条要的是接住学生自己说过的话）。轮 202 的部署链（那一份的记录，勿与本轮混读）（最高指令 4：碰云端前先备份线上 SQLite）。〔实测〕`mirror_team_repo.py` MIRROR_RC=0（镜像 857 个文件：新拷贝 7、已相同 850、多余 0）→ `mirror_ops.py` OPS_RC=0（收录集 335：新拷 2、已相同 332、拒收 1、多余 0、未声明 0）→ team-repo push RC=0 且 `rev-parse HEAD origin/main` 同值；yanban 暂存区与镜像两边都单独验过没有 `data/yanban.db`（§3）。🔴 这条链第一次是断的：`sync_cloud.py` 我用 `code/yanban/.venv/Scripts/python.exe` 起 ⇒ SYNC_RC=1、`ModuleNotFoundError: No module named 'paramiko'`（`sync_cloud.py:14`）——那次连第一步备份都没走到，所以线上字节没被碰过；换 `/d/anaconda/python` 才跑得动，这个解释器选择是本项目的固定事实，不是本轮才发现的。〔实测〕第二次 SYNC_RC=0（`输出/_logs/r202_sync_cloud_runB.log`）：先备份线上 SQLite 含 WAL、项目数 793→793、容器内两项自检各命中 2、重启后 `/health` 200；`check_cloud_drift.py` DRIFT_RC=0「逐文件一致」且警告行 0 条（`输出/_logs/r202_cloud_drift.log`）。🔴 为什么特意数警告行：轮 192c 实测过一次 RC=0 却带「本地源码比 dist 新」的漂移检查是在给旧产物背书；本轮因为还原植入之后又重跑了一次构建，dist 与源码同源，所以那句这次没出现——是量出来的，不是推的。〔实测〕不靠漂移脚本的外部同向对账：`GET http://47.114.38.125:8041/` ⇒ 200、1,403 B，其中引用的 bundle 名与本机 `webui/dist/index.html` 所引用那颗逐字符相同（哈希不抄进本文，现读那两份文件）。 轮 205（U9 最后一格·线上真点一次）：不打桩、不打夹具，CDP 无头 Edge 直接打公网部署 `http://47.114.38.125:8041/?page=companion` ⇒ `输出/scripts/ui_verify_r205_memory_focus_live.mjs` **15 条判定全绿、LIVE_RC=0**（读数 `输出/_logs/r205_live_memory_focus_v3.log`，图 `docs/screenshots/r205_live_focus_1280.png`／`docs/screenshots/r205_live_focus_390.png` 两张亲眼看过）——记忆由产品自己的面板当场写入、两轮都勾掉检索（请求体 `no_search:true` 读的是浏览器真发出的字节）、召回清单里那颗按钮的 `data-event-id` 与屏上高亮行 id 与后端 `all` 清单里那一行**三源同为 4124**。本轮**没有改任何产品代码**（只加仪器与文档），所以 G1 采集数不变、不需要重新部署。🔴 三次红全在仪器（项目出生顺序／`busy` 时那颗按钮叫「停止」／公网一次 `fetch failed`），逐条记在下面那条轮 205 收尾链里；看图另抓到一格真缺陷并登记为未决 18：390 档蓝框那行贴在视口下沿，而当时那条判据只查 `offsetParent` 查不出来（收紧方向是加严，留给下一轮连同植入一起修）。轮 207（未决 16 第一格关闭）：零证据规模闸门在真实模型上开火一次——线上那台浏览器勾掉检索发一轮、提问文本机器自证零数字，上一版模型自己编出的规模数字被删干净（读数只写命令与日志路径，不抄在这里），两张图亲眼看过；四次起跑前三次红在仪器自己（正则内插多补一个 /g、等气泡被 5 字占位行提前收工、提示条文案绑错字串），改的都是仪器不是判据。产品代码一行没动 ⇒ 采集数不变、不需要重新部署。🔴 同条未决里「把上下文里的数挪去支撑别的断言不删」那一半仍未修未测。轮 208（未决 9 关闭）：`tool_rpc.install` 的 trusted 那一支补上三条用例（放行／伪造 senderId 拒成 -32009／无证书拒成 -32008），并把这颗默认值从 False 翻成 True 与伙伴侧对齐（fail-closed），另加一条静态门钉「两颗默认值一致且为 True」；植入三枚各红名下（默认值翻回去只红那条门、转发处丢掉开关只红两条拒绝、等价改写一条都不红），采集数 734→738 同轮改权威行。改了产品代码 ⇒ 走部署与漂移核对。轮 206（未决 18 已修并线上复验）：`MemoryPanel.tsx:154` 命中那一趟不再给清单打 46vh 的帽子、改由外层面板体滚，配 1 条静态判据 + 植入 2 枚各红名下、1 枚等价改写闭嘴（PLANT_RC=0）。390 档那条线上判据没按「这一行恰好看得见吗」收，改成量机制（清单盒子自身可滚像素须为 0）——改前那次红在这条自己名下、同屏的结局判据却是绿的，正好证明旧尺子没有分辨力；部署后复跑全绿，两张图亲眼看过。全量重跑绿（采集数与 `^G1 pytest=` 权威行的对账由 `tests2/test_doc_g1_count.py` 当场做，数字不抄在这里）。轮 209（未决 17 的提示词层那一半上了，模型真接住与否仍未测）：先量后判——`输出/_logs/r209_probe_form_requests.log`（PROBE_RC=0）给出三个读数：六类形态要求的尺子自检 4/4 且对线上真打字过的那句原话命中 2 类；本地 235 轮学生话 0 命中（这个项目的语料全是探针/夹具文体，「占比」在没有真学生输入前测不到真值）；SYSTEM 里「以学生这轮要的形态为准」0 行、而第 3 条硬写「必须先给 3—5 条」。据此判**删句闸门不上**（0 命中的人群意味着它永不发红，又撞 §5.1），改上提示词层：`companion/conversation/mentor.py:130` 那一行 + 3 条静态判据 + 4 枚植入（整行改软三条全红、整行搬到 SYSTEM 末尾只红顺序那条、摘掉「不让位」半截只红第三条、等价改写一条都不红），读数 `输出/_logs/r209_plant_shape_priority.log`。轮 210（未决 17 的最后一格量到了，量到的是违例）：线上真浏览器逐字打学生那句「用一句话…不要展开」（勾掉检索、`no_search=true` 读浏览器真发的请求体），六条辅助判据全绿，主角那条判红——屏上正文 6 句、481 字、四条「做｜用｜量｜完成判据」编号步骤 ⇒ 轮 209 加的提示词那句**没被听进去**，「接住形态要求」光靠提示词层不成立。看图另抓到一条新的自相矛盾（零检索轮正文里有【本轮检索统计】块、同屏计数条报未记录）登记成未决 19。仪器 `输出/scripts/ui_verify_r210_shape_live.mjs`，日志 `输出/_logs/r210_shape_live.log`，两张图亲眼看过。本轮不动产品代码与测试 ⇒ 不走部署、权威行不动。；轮 211 关的是未决 19 的闸门那一格：先拿产品函数 `build_prompt` 打两遍证明「有论文才拼检索统计块」（⇒ 零论文轮屏上出现该块只可能是编的），再落 `strip_fabricated_search_stats`（`companion/conversation/mentor.py:901`，块头常量 :887、切块 :890、接线 :1035 排在规模闸门之前），配 4 条用例与 4 枚植入（`输出/_logs/r211_plant_stats_gate.log`，PLANT_RC=0：拆接线只红「真出口」那条、抄第二份块头只红「同源」那条、等价改写不红）。本地语料 82 条回复里该块 0 次，🔴 线上真开火的读数仍未取（轮 210 那张图是闸门上线前抓的）。本轮动的是产品代码 ⇒ 走部署；用例数与权威行的对账由 `tests2/test_doc_g1_count.py` 当场做，数字不抄在这里。；轮 212 补轮 211 欠的那半格——同一台线上把同一个提问逐字重放一次（0 次检索，请求体自证），交付后的正文里块头 0 次、块内字段 0 次，图两张亲眼看过（LIVE_RC=0，七条判据全 ✓）⇒ 读成「改前有块、改后无块」的 n=1 配对；🔴 分不清模型没吐还是闸门删了（原始正文不落日志），这一格仍未闭合，另把未决 17 的违例数从 1 记到 2（同场景又是四条编号步骤）。本轮只动文档与 `输出/` 里的仪器 ⇒ 不走部署。轮 213—215（2026-10-02 01:2x–02:1x，未决 17 的因果改口 + 非破坏性修法）：r213 量到「按形态删」会把带依据的句子清空（D1 100%／D2 97%／D3 78.8%，判线 20%，`输出/_logs/r213_probe_shape_deletion.log`）⇒ 删除型闸门判不上；r214 量到一句合规短回答被自家 `no_substance` 判红、而它的纠正语正是「先给 3—5 条」，同一屏那份四条步骤回答全不判红（`输出/_logs/r214_probe_gate_vs_shape.log`）⇒ 屏上那四条是程序重采样要求出来的，不是模型没听提示词；r215 落的是「让位」不是「删除」，一条已生成的内容都不碰。；轮 216（2026-10-02 02:5x，删除链开火可见化）：把 `repair()` 收尾的清洗抽成 `mentor.strip_chain` + `mentor.note_deletions`，每条删除闸门各自删掉的字数记进 `intent.extra["clean_deletions"]`，键＝闸门函数名，随既有 meta 事件透到前端 ⇒ 未决 19 后半截与未决 20 的天花板从「根本没有通道」改成「通道已在、线上读数还没取」；3 条用例 + 3 枚植入各红名下（I1 删了不记账／I2 空字典不写／I3 键名写死别名），等价改写（`update` 代替下标）静默，PLANT_RC=0。本轮动的是产品代码 ⇒ 走部署；用例数与权威行的对账由 `tests2/test_doc_g1_count.py` 当场做，数字不抄在这里。；轮 217（2026-10-02 02:2x—02:3x，线上读到删除链记账那一格）：新仪器 `输出/scripts/probe_r217_clean_deletions_live.py` 直连 IP:8041 打三趟零检索轮（请求体 `no_search=true`，不花检索配额），预登记 n=3 且逐样本 try/except：3/3 轮的响应里 `intent.extra["clean_deletions"]` 键都在，且 3/3 非空（前两趟 `{"strip_dangling_citations": 9}`，第三趟再加 `"strip_empty_numbering": 11`），同屏正文「【本轮检索统计」0 次 ⇒ LIVE_RC=0（`输出/_logs/r217_clean_deletions_live.log`）。🔴 三条限制如实记：① 三趟都停在 `state=CLARIFY`，读到的是澄清那一轮的正文，不是 SEARCH 之后的作答轮；② 伪造统计块那条闸门（`strip_fabricated_search_stats`）这 3 轮都没开火，未决 19 点名的那个块仍未被当场抓到「写了又删」；③ 学生明说「一句话／不要展开」，三趟回的都是三条建议的清单 ⇒ 形态让位那一格（未决 20）在屏上还是没验到，且这是「模型自己想列」的新证据，不是闸门在拉。本轮只动文档与 `输出/` 里的仪器 ⇒ 不走部署；另产生 3 个探针项目（线上项目数会 +3，按 §5.6 不删）。；轮 218（02:3x—02:4x，把读数从澄清轮挪到交付轮）：`输出/scripts/probe_r218_delivery_round_live.py` 一句话里同时给足主题并说「直接给结果，别问了」（判据用产品函数 `interview_agent.wants_results` 判，不写第二把尺），配 `no_search=true`，n=3 全部走到 `state=DISCOVER`、`papers=0`，三趟正文 41/33/42 字、0 个换行，`clean_deletions` 键 3/3 在场但 3/3 为空，`gate_fires` 里 `no_substance`／`no_quantity`／`plan_dropped` 一条没开火（两趟记的是 `false_memory` 重采样 1 轮）⇒ 形态让位在线上交付轮第一次有 n=3 的正面读数：短是一句本来就这么短，不是被闸门删出来的、也不是被「多给东西」拉长的。🔴 两处如实记：① 统计块那道闸门这 3 轮仍没抓到开火（模型这几轮根本没吐块，未决 19 后半截照旧）；② 本仪器第一版把 L4 写成「正文里要有那句诚实提示」，3/3 判红、报了个 RC=3 的假产品结论——重读代码确认它落在独立字段 `search_note`（`companion/conversation/dialogue_manager.py:444`），改判字段后 3/3 ✓；两份原始响应已落 `输出/_scratch/r218_sample_*.json` 供复核。本轮零产品代码 ⇒ 不走部署，只同步仪器与文档。；轮 219（02:5x—03:0x，第一次把「屏上那一格」量出来）：照跑现成仪器 `输出/scripts/ui_verify_r210_shape_live.mjs --base http://47.114.38.125:8041 --port 9489 --outdir tmp_r219_live --prefix r219` ⇒ `VERIFY_RC=3`，日志 `输出/_logs/r219_shape_screen.log`：✓ 预检 形态尺子自检 4/4，S0/S1/S2/S4/S5/S6 六条齐（S2 由仪器读浏览器真发出的 postData 证请求体带 `no_search=true`，S5 的 declined 文案在场），🔴 红在 S3「形态接住」——句数=11、正文 788 字（判据 ≤2 句、≤200 字）⇒ 轮 215/218 在 API 层读到的「学生显式给了形状就只回一句」在浏览器这一面**没接住**，屏上回的是「以下是我为你准备的三条建议」加两段编号列表；图 `docs/screenshots/r219_shape_1280.png`（247120 B）与 `docs/screenshots/r219_narrow_390.png`（57147 B）已亲眼看过，两档横向溢出 0。🔴 同一条 S3 打的 `列表行=0` 与这两张图直接矛盾，回头对 `输出/_logs/r210_shape_live.log` 确认那次同样是 `列表行=0`（句数=6／481 字）而图里也是编号步骤 ⇒ 这一子判据在浏览器面从来没有过一次非零读数＝没有分辨力，S3 的红只由句数／字数两子承担；登记未决 22，并把仪器注释里那句「改前那张图列表行=5」（与 r210 日志不符）改口。看图另抓到一处呈现缺陷：编号在屏上出现两次（`1. 1. Graph Neural Networks for Anomaly Detection in Noisy Data`），同样记进未决 22。本轮零产品代码 ⇒ 不 `sync_cloud`；另产生探针项目（线上项目数会增加，按 §5.6 不删）。；轮 220（03:1x，给未决 22 那把尺子做静态夹具、并把判据换成有分辨力的形状）：`node 输出/scripts/probe_r220_list_ruler_static.mjs --port 9491` ⇒ `PROBE_RC=3`（这个 3 是「预登记的两种机制解释都不成立」，不是夹具坏了），读数 `输出/_logs/r220_probe_list_ruler.log`：F1 复刻屏上的 `<ol><li>` 形状 ⇒ innerText 是 「好的，以下是三条建议：\n\n1. Alpha\n2. Beta\n3. Gamma」、文本尺数出 3 行、`<li>` 也是 3；F2 正文自带编号 ⇒ 文本尺 3 行、`<li>` 0；F3 一句话（负控）⇒ 两者 0。⇒ 「`::marker` 不进 innerText」与「注入字符串把换行折掉」其中「注入把换行折掉」被实测排除；而「`::marker` 不进 innerText」轮 220 判成也被排除——**这条判错了，轮 221 撤回**（夹具没隔离编号来源，见轮 221 段与未决 22）；剩下的未知收窄成一件：**线上那口气泡的真实 DOM 形状**（仪器从来不落 raw，所以看不见）。本轮改两处仪器：S3 的清单子判据从「文本行 =0」换成「文本行 ∪ `<li>` 元素 =0」的并集（正/负对照就是上面 F1／F2／F3，两把尺各自都数得出、单用文本尺会在 `<li>` 形状上恒 0），并把 innerText 的行数与前 400 字落进 `outdir/<prefix>_bubble_raw.json` 供下一轮定位。🔴 未决 22 不收：新判据还**没有在线上跑过一次**，`node --check` 只证明这份仪器语法完好。零产品代码、零模型调用（探针只开本地无头 Edge 的 about:blank）⇒ 不 `sync_cloud`。；轮 221（03:1x—03:2x，在新判据下重跑线上仪器，把未决 22 的尺子判死并撤回轮 220 一处错判）：`node 输出/scripts/ui_verify_r210_shape_live.mjs --base http://47.114.38.125:8041 --port 9492 --outdir tmp_r221_live --prefix r221` ⇒ `VERIFY_RC=3`，日志 `输出/_logs/r221_shape_screen.log`：S3 这次同时打出三样——句数=12、字数=434、**列表行=0 而列表元素=3**、innerText 行数=13。落盘的 `输出/_scratch/r221_bubble_raw.json` 逐行可核对：三条列表项在 innerText 里的行首分别是「你可以查阅…」「我会为你解释…」「为了检查你的理解度提升…」，**都没有数字**，而屏上（亲眼看过 `docs/screenshots/r221_shape_1280.png`，201726 B，横向溢出 0）躺着 1.／2.／3. 三个号。⇒ 根因判死：编号是 `<ol>` 的 CSS `::marker` 生成内容，**不进 innerText** ⇒ 文本尺只对「正文自己写编号」那种清单开火，对 marker 型清单恒 0；轮 220 换的并集判据正是为堵这个洞，本轮是它**第一次在线上开火**（同一条读数里 0 与 3 并存）。🔴 撤回轮 220 的错判：那句「Blink 的 innerText 会给出编号」不成立——静态夹具 F1 把「正文自带 1. Alpha」和 marker 混在同一格，我读到的是正文本体的数字，不是 marker（夹具设计缺陷，已记进未决 22）。另：轮 219 屏上的「1. 1.」双重编号本轮没复现（这次模型正文没自带编号）⇒ 它是**概率性**呈现缺陷，机制＝marker 与正文自带编号叠加，仍未修。未决 22 前半（判据没分辨力）关闭，后半（双重编号）保持未决。本轮零产品代码（只动仪器与文档）⇒ 不 `sync_cloud`；另产生 1 个探针项目（§5.6 不删）。；轮 222（03:2x，§6 那条线取一份**新鲜只读**读数，不重建任何容器）：`PYTHONUTF8=1 /d/anaconda/python -u 输出/scripts/amp_volume_snapshot_r189d.py` ⇒ `VOL_RC=0`，日志 `输出/_logs/r222_amp_volume.log`：先跑读数器自检（`selfcheck：5 例分桶与手算一致`，不过就不出线上数），再把读数器 `docker cp` 进各容器就地数 `amp_access_*.jsonl`，五路各落一份 `输出/_scratch/r189d_volume_<svc>.log`。🔴 两处过期口径改口：① 目标 §6 那句「caller 全是 yanban-leader/leader/a2a-client」不再成立——literature 那份数出「计入 78 条｜内部 51／**未知 27**／外部 0」，未知桶是 caller 既不在内部名单、AIC 也不含平台前缀 `BUPT` 的记录（推断：多半是轮 197/217 那几次自派发审计调用，本轮没逐条核到 caller 原文，故只标推断）；② 「外部调用 0 次」这句现在有了带时间戳的新证据（五路同一时刻各数一遍，且按被调方点名 `yanban-literature` 只被调 1 次、外部 0 次）。⇒ B8③ 的那一半（被平台上别的智能体真调到）**仍未达成**，且不在这台机器能推进的范围内：要涨它必须别的团队的注册智能体发起调用，交回拍板/等外部。本轮没有跑 `deploy_partners_audit.py literature`：§6 那条「第二次重建没拿到结论」已被轮 194 的五路 RC=0 读数取代，为一个已有结论重建容器只会重启线上服务而拿不到新证据。零产品代码、零模型调用 ⇒ 不 `sync_cloud`。；轮 223（03:3x—03:4x，未决 22 后半：双重编号在 webui 里修掉，并配闸门 + 植入）：〔实测〕根因先钉住——`marked` 把正文里自带编号的 `1. 1. X` 解析成**列表套列表**（`<li><ol><li>X</li></ol></li>`），外层号 + 内层号就是屏上那两个号（轮 219 看图所见）。改法：`webui/src/components/Markdown.tsx` 新增 `dedupeListMarkers`（正则 `DUP_LIST_MARKER` 只存在于这份源码里，用例从源码抠出来跑，不留第二把尺），在 `marked.parse` 之前把「列表项行首紧跟的第二个标记」折掉，第二个标记必须后跟空白 ⇒ `3.14` 这类小数不会被吃掉。构建：`输出/_scratch/build_webui_r223.py` ⇒ `BUILD_RC=0`（日志 `输出/_logs/r223_webui_build.log` 里有 `✓ built in 34.48s`、dist 时间戳从 20:07 变到 03:32；顺带记一次本机坑：`cmd /c npm run build > log` 只写了 Windows 横幅、退出码还是 0＝假成功，必须走 subprocess 分参数并**按日志内容与 dist 新鲜度**判跑过）。闸门：`tests2/test_markdown_list_marker_dedupe.py` 6 条（钉正则只有一份、钉 parse 调用点接了线、拿产品自己的 marked 跑四格夹具并断言**列表项里不再套列表**）。植入负控：`输出/_scratch/plant_r223_double_marker.py` ⇒ `PLANT_RC=0`（M1 摘调用点→红在接线那条；M2 正则换成永不匹配→红在 double_numbered 那条；M3 摘掉 g→红在「只有一份」那条；P 等价改写（回调代替 "$1"）静默；植入前后 sha256 一致 ad2c27e2b463a9f6）。🔴 这条闸门的形状是**跑了一次植入才定下来的**：第一版判据只看 `<li>` 文本，M2 没红在名下（`PLANT_RC=3`；🔴 首跑那份日志没落盘，盘上只有修好判据后的重跑 `输出/_logs/r223_plant_double_marker_gate.log`）——原因后来单独在盘上复现：同一把正则换成永不匹配喂给真 marked（`输出/_logs/r223_never_pattern_nested.log`，RUNNER_RC=0），外层 `li` 文本仍是「查阅公开数据集列表／解释选择原因」两条干净条目，而 `li` 里面套着 `ol`；改成断言「嵌套」之后三枚才各红名下。这一步已写进未决 22，别把它说成一次到位。部署链：全量重跑 `PYTEST_RC=0`（`输出/_logs/r223_full_pytest_C.log`，计数以顶部权威行为准）→ 提交 → `sync_cloud.py` `SYNC_RC=0`（容器重启后 `/health` 200、项目数 820→820，`输出/_logs/r223_sync_cloud.log`）→ `check_cloud_drift.py` `DRIFT_RC=0`「✅ 逐文件一致」（`输出/_logs/r223_cloud_drift.log`）。🔴 同一份读数里还有一条「本地 webui 源码比本地 dist 新」的 ⚠️，这次做了实测才定性为假警报：mtime 是植入脚本按字节还原时推后的（盘上那份 src 与已提交那份 sha 逐字节相同，也是 build 时吃进去的那份），而线上 index.html 引用的主 bundle 里能逐字搜到那把双重编号正则（压缩后标识符改名，正则体原样在场）⇒ 访客拿到的确实是新逻辑。屏面复验（看图确认只剩一个号）仍留给下一次线上跑。另记一条我自己撞的坑：本段原先写的那条「首跑日志」是凭记忆起的名字、盘上并不存在，是证据路径闸门把它判红的 ⇒ 闸门又一次比我的记忆可靠。屏面这一格回看图取准了两件事（`code/yanban/docs/screenshots/r219_shape_1280.png`、`code/yanban/docs/screenshots/r221_shape_1280.png`）：r219 那张的第二段清单**每行确实是两个号**（行首号 + 正文里又一个号），这就是双重编号的线上实拍、也就是「改前」；r221 那张是单号（那一轮模型没把号写进正文）。所以「改后线上复验」缺的不是对照图，而是模型再自然写一次双号的那一轮 ⇒ 未决 22 后半仍记未闭合。（轮 224 续）仪器 `输出/scripts/ui_verify_r210_shape_live.mjs` 加了这一子 S3b：数「列表项里又套出一层列表」（`li ol, li ul`，那正是屏上多一个号的形状），并配两枚**页内字面量夹具**做尺子自检（嵌套夹具必须 >0、平铺夹具必须 =0），自检不过走**独立 RC=4**（仪器红，不与 2/3 混）。线上跑一次：`LIVE_RC=3`（红的只有 S3 形态＝未决 20 那子，句数=14 字数=544），S3b 自己绿：尺子自检 1/0、触发=是（列表元素=4）、嵌套=0；图亲眼看过 `code/yanban/docs/screenshots/r224_shape_1280.png`（每项只剩一个号）。🔴 但这轮**不判闭合**：DOM 上的「嵌套=0」在两种成因下同形——模型写了双号被这轮的新逻辑剥掉，或模型这轮本来就只写一个号；两者读数一模一样，绿的那子没有分辨力。要闭合必须拿到**模型产出的原始 markdown**（剥之前那份）与屏面并排比 ⇒ 登记为这一子的前置条件。本轮只动仪器与文档（无产品代码）⇒ 显式跳过部署，漂移对账沿用轮 223 那次 `DRIFT_RC=0`。（轮 225—226 补，全程只读、0 次模型调用）轮 225 的库里取数（`输出/scripts/probe_r225_raw_marker.py`，`PROBE_RC=3`）先否掉了轮 224 那次绿的读法：屏面那一条（msg#2571）原文里双号行=0 ⇒ 那轮的 S3b 绿确实是「没触发」不是「修好了」；同一次取数顺带给出种群事实——**最近 60 条助手消息里有 6 条原文带双号**（如 msg#2567：`1. 1. `、`2. 2. `）⇒ 这个形状线上真实存在、不是夹具编的。轮 226（`输出/scripts/probe_r226_live_marker_pair.py`）就拿那条**生产原文**做改前/改后成对读数：`PAIR_RC=0`，A 臂（产品源里那份现役正则）嵌套列表=0、li=6；B 臂（把这一步拿掉＝永不匹配）嵌套列表=3、li=9；P4 钉住「条目一条不少」：A 的 li==源清单行数(6)，B 比 A 多出的 li==双号行数(3)。🔴 这一子的 P4 第一版写成「两臂 li 数相同」，跑出来 A=6/B=9 判红——那是**判据形状错**（改前多出的那 3 个 `li` 正是重复号套出的子项，本来就该消失），换成「对源文本算」的不变量后同时钉住两件事，没放宽任何一条。闭合链条：线上原文带双号（轮 225 取数）→ 过产品自己那份正则不再套出第二层列表（轮 226 A 臂）→ 线上 bundle 逐字含该正则（轮 223 实测）→ 改前实拍屏上每行两个号（`code/yanban/docs/screenshots/r219_shape_1280.png`）⇒ 这一子的机制链已齐；**仍记未闭合**（缺「同轮双号原文 + 改后截图」的同框证据，已登记为闭合前置条件）。（轮 227）未决 20 从「两张截图」量成一份分布：`输出/scripts/probe_r227_shape_volume.py` `MEASURE_RC=0`，全程只读 SQL（只有 SELECT）、0 次模型调用。线上库里**学生这一轮提了形状要求**的问答对有 n=23（门槛 ≥10），其中「回超过 2 句」占 **0.61（14/23）**，句数中位 6、字数中位 329、最大 19 句（读数 `输出/_logs/r227_shape_volume.log`）⇒ 按跑前写死的判线（≥0.5 系统性 / <0.2 偶发）定性为**系统性**，不是偶发。🔴 同一趟的 D3 尺子自证先把我拦下过一次：三句夹具我写成「甲。乙。丙。」，被 `len>1` 的噪声过滤吃光 ⇒ 数出 0 句、分布当场作废（RC=2）；夹具换成与真实文本同形的多字句后 自证 1/3 才通过。教训：**自证夹具必须与它要测的过滤同域**，否则测的是过滤器不是分句。下一步（未决 20 的修法）：给 mentor 加一条 shape 违约闸门——学生点名形状而正文超形状 ⇒ 进 repairs 重写一轮，阈值取自本分布（2 句），并配植入；本轮没动产品代码 ⇒ 跳过部署。留下的残差如实记：没有再抓到一次「线上现场写双号 + 改后浏览器同框」的截图（轮 224 那轮模型没写双号），改后的屏面证据是 r224（单号、非双号原文）+ 这条成对读数，不是同一轮的同框。全量 `pytest` 见权威行；本轮改了产品（webui）⇒ 走部署 + drift 对账；另产生 0 个探针项目（没发对话请求）。；轮 228（2026-10-02 04:4x）把未决 20 从『只有一条轶事』做成了一条硬闸门：mentor.violations 新增 over_shape（学生点名形状而正文超形状 ⇒ 进 repairs 重采样一轮），形态尺 _SHAPE_REQUEST 拆成短式／条数／呈现三段（逐字钉住旧口径，等价对照用例一条），阈值 2 句取自轮 227 的线上分布而非拍脑袋；新增用例 7 条（G1 采集数 760→767）。植入六枚（M1–M5 五枚变异＋E1 一枚等价重写）全部只红名下：M1 2 条、M2 1 条、M3 6 条、M4 1 条、M5 1 条、E1 0 条，PLANT_RC=0，还原自证 sha 相等=True、MUTANT 令牌残留=False、mtime 差 0.000ms（输出/_logs/r228_plant.log 与 输出/_logs/r228_chain.log）。M3 那枚（摘掉「只认学生原话」这条前提）除红在名下负控外，还同时咬住五条既有 repair 用例（它们钉 len(calls) 与 calls==[]）⇒ §5.1「不为像它而压长度」在成本层本来就有人守。本轮改了产品代码 ⇒ 同轮部署。已知限制两条：闸门只在终止标点（。！？）上切句，整篇没有句号的纯清单会漏判；线上真开火（模型交超形状、闸门重采样后变短）还没验，要一次真检索长跑，所以未决 20 仍记未闭合。；轮 229（2026-10-02 04:5x）零产品代码改动，收上一轮欠的两格：①把轮 228 的读数落进 UNDERMIND_BORROW.md（未决 20 那行的「修法…未做」改口为「已落地、线上开火未验、仍未闭合」）；②清掉 drift 那条 ⚠️「本地 webui 源码比本地 dist 新」——实测 newest src（webui/src/components/Markdown.tsx）比 newest dist 新 394 秒，成因是轮 223 植入脚本按字节还原时把 mtime 推到构建之后；正解是真跑一次 npm run build 而不是替警告编理由：BUILD_RC=0（✓ built in 36.08s），复跑 check_cloud_drift.py 警告归零且仍 DRIFT_RC=0 逐文件一致（重出的包与线上内容相同 ⇒ 没重部署，本轮只动 docs 与产物时间戳），读数 输出/_logs/r229_build_fresh.log。G1 采集数不变（本轮零新增用例），权威行不动。；轮 230（2026-10-02 05:0x）线上形态回合第一次判绿，同时抓到一条读数通道缺口：供给体检从 code/yanban 起 ⇒ SUPPLY_RC=0（活的源 3 个：crossref/arxiv/openalex，semantic_scholar 429），起跑线上仪器 ui_verify_r210_shape_live.mjs ⇒ **LIVE_RC=0**：S3「形态接住」句数=2、清单(文本行∪<li>)=0、字数=73，S5 同屏「这轮你勾掉了检索，下面的话没有文献依据」在场，S6 两档截图（docs/screenshots/r230_shape_1280.png 147865 B ｜ r230_narrow_390.png 57153 B，横向溢出 0，两张都亲眼看过）；S3b 双号子判据本轮**未触发**（模型没写清单，列表元素=0）⇒ 未决 22 后半那格仍缺同框图。🔴 新登记的缺口：屏上折叠条写「上一版（按核对结果改写过）」只证明**发生过重写**，不证明是 over_shape 触发的——去线上库找归因（probe_r230_gate_fires.py 只读 SELECT，0 次模型调用）实测：那条正文在库里（msg#2573、34 字、pid 436003cf），而往回 12 行 research_intents 里**带 gate_fires 的 0 行** ⇒ PROBE_RC=2，`note_gates` 写进 intent.extra 的台账没有随 intent_json 落库（或落库早于写台账），所以「哪条规则在线上开过火」事后答不出——轮 180 建台账时承诺的那件事在**线上这一路**没兑现。未决 20 因此只关掉一半：屏面效果=实测，闸门归因=未证（要先修读数通道）。本轮零产品代码改动 ⇒ 跳过部署。；轮 231（2026-10-02 05:3x）修轮 230 登记的那条读数通道（只动后端，无前端面 ⇒ 出图不适用）：成因不是「台账没记」而是**回复路径没把 intent 写回库**——`finalize_turn` 只 `add_message`，`note_gates`/`note_deletions` 写的 `intent.extra` 因此只在内存活到进程结束（轮 230 那句「带 gate_fires 的 0 行」）。修法取最小一处：消息入库后补 `save_intent(turn["intent"])`，外面 `except Exception: pass`——台账写不进去不等于回复失败。新用例 3 条（`tests2/test_gate_ledger_persist.py`：闸门台账落库／删除链台账落库／写库抛异常也不能吃掉回复）；植入 `输出/_scratch/plant_r231_ledger_persist.py` ⇒ **PLANT_RC=0**：M1 摘掉那行调用只红名下 3 条、E1 等价改写（提成局部变量再调）只红名下 0 条，还原自证 sha 相等 / MUTANT 无残留 / mtime 差 0.000ms；全量 `pytest -q` ⇒ G1_RC=0（采集数见顶部权威行，本段不抄数）。🔴 M1 的红数是 3 不是 2：第三条的 `assert calls` 本来就是挡「桩根本没被调到」的，摘掉调用必然红 ⇒ 记进名下并写理由，不放宽断言。🔴 仍未闭合：通道修好了，但**线上还没读到过一次 `gate_fires.by_rule` 含 over_shape**——未决 20 的「闸门归因」这一格照旧记未证。本轮改产品代码 ⇒ 同轮部署（sync_cloud → check_cloud_drift）；部署链的读数文件名待日志落盘后补进本段——不预先点名还没生成的日志（这条由 `tests2/test_doc_evidence_paths.py` 拦）。；轮 231c（同轮补读数，零代码改动）部署链 **DEPLOY_RC=0**（sync_cloud 自印「部署源 = code\yanban @ 本轮提交」，并先备份线上 SQLite 含 WAL）、**DRIFT_RC=0** 逐文件一致（`输出/_logs/r231_deploy.log`、`输出/_logs/r231_drift.log`）。线上形态回合 `输出/scripts/ui_verify_r210_shape_live.mjs` ⇒ **LIVE_RC=0**：S3 句数=1、清单(文本行∪<li>)=0、字数=56，S5 同屏「这轮你勾掉了检索，下面的话没有文献依据」在场，S6 两档图 `docs/screenshots/r231_shape_1280.png` 146541 B ｜ `docs/screenshots/r231_narrow_390.png` 55312 B（横向溢出 0，两张亲眼看过），S3b 双号子判据**未触发**（模型没写清单 ⇒ 未决 22 后半仍缺同框图）；读数 `输出/_logs/r231_shape_live4.log`。🔴 紧接着只读探针 `输出/scripts/probe_r230_gate_fires.py` ⇒ **PROBE_RC=0**：往回 12 行 `research_intents` 里 1 行带台账，`gate_fires={"rounds": 2, "by_rule": {"false_memory": 1, "over_shape": 2}}` ⇒ 轮 231 修的落库通道在线上读得到，且这一轮的形状违约**归因到 over_shape**（读数 `输出/_logs/r231_gate_fires_probe4.log`）。未决 20 因此闭合（n=1：只证「闸门会在线上开火、且事后能归因」，不证开火率，也不外推 §5.1 的长度判断）。两次参数坑记着：这台仪器的 `--base` 必须含 `:8041`、`--port` 是**本地 CDP 端口**——第一次漏传 ⇒ RC=2「必须给 --base 与 --port」，第二次 base 少端口 ⇒ RC=2「公网页没挂载」，都是没起跑而不是线上结论。；轮 232（2026-10-02 05:3x，同轮把 n=1 换成读数并顺手抓到一条真漏判）连跑 8 次线上形态回合（`输出/scripts/ui_verify_r210_shape_live.mjs` 同支仪器，勾掉检索 ⇒ 零外呼检索）：**改前屏面接住 4/8**（逐样本 LIVE_RC=3,0,3,3,0,3,0,0，落 `输出/_logs/r232_tally.log`）；收尾只读探针 **PROBE_RC=0**：往回 12 行 `research_intents` 里**带 gate_fires 的 9 行**（轮 231 之前同一支探针是 0 行），列出的行里 5 行 `by_rule` 含 `over_shape`，且有一条 `{"rounds": 0, "by_rule": {}}`⇒ 零开火也会记账，「没开火」与「没记账」这两桶从此分得开（读数 `输出/_logs/r232_probe_after.log`）。🔴 样本 1 **LIVE_RC=3** 不是仪器假红：读数行「句数=1、字数=81、列表行=0、**列表元素=3**」＋我亲眼看过的截图 `tmp_r232_live/r232s1_shape_1280.png` 都对上——学生点名「用一句话…不要展开」，**本轮最终正文本身就是三条编号列表**（1. KDD Cup 99／2. Enron Corpus／3. CIC IDS 2012），折叠条那句「上一版（删了 3 处查无依据的论文名）」是上一版、不是这一版。成因在闸门自己：`mentor.over_shape` 的「一句话」那一族只按终止标点切句，整篇不带句号的清单被数成 1 句 ⇒ 判「没超形状」、不开火——这正是轮 228 写在 docstring 里那条「宁可漏判」的已知限制第一次在线上撞见。修法按根因：那一族把「有没有清单」与句数并列成同一条界（`sentence_count > 2 or 有列表标记`），另一族（学生自己点的条数）一字未动；新用例 3 条（`tests2/test_shape_list_r232.py`，含一条正向对照「真一句话不许判」与一条「N 条那界没被顺带动到」）。全量 `pytest -q` ⇒ G1_RC=0（采集数见顶部权威行）。本轮欠账两条，写清不粉饰：①这条新分支**没做单独植入**（§0.7 要求新闸门配负控——它是既有闸门的界扩张，下一场补一枚「把 or 改回只看句数」的植入并钉在它自己名下）；②改后**线上还没重跑过**这一型 ⇒ 屏面效果未验。本轮改产品代码 ⇒ 同轮部署。；轮 233（2026-10-02 05:4x，只动仪器与文档 ⇒ 零产品代码改动，跳过部署并写明）：把轮 232 自己登记的那格欠账补上——新界当时没有植入（§0.7）。`输出/_scratch/plant_r233_shape_list.py` ⇒ **PLANT_RC=0**：M1（摘掉 `or bool(_LIST_ITEM.search(...))`、退回只看句数）**只红名下 1 条**（`test_a_list_without_periods_still_breaks_a_one_line_request`）；E1（等价改写：先算标记再判、把 or 两侧换序）一条不红 ⇒ 红的是这半界在不在，不是写法。还原自证 sha相等=True、MUTANT 残留=False、mtime 差 0.000ms；读数 `输出/_logs/r233_plant.log`。 改后同一支仪器重跑 n=8 ⇒ **接住 7/8**（逐样本 LIVE_RC=0,0,0,3,0,0,0,0，`输出/_logs/r233_tally.log`），收尾只读探针 **PROBE_RC=0**；与改前 4/8 同场景并排，这一格从〔未测〕转成〔实测〕。限定语：n=8 只是点估计，没算 CI，也不构成 §5.1 的反证。；轮 233（2026-10-02 05:4x，只动仪器与文档 ⇒ 零产品代码改动，跳过部署并写明）：把轮 232 自己登记的那格欠账补上——新界当时没有植入（§0.7）。`输出/_scratch/plant_r233_shape_list.py` ⇒ **PLANT_RC=0**：M1（摘掉 `or bool(_LIST_ITEM.search(...))`、退回只看句数）**只红名下 1 条**（`test_a_list_without_periods_still_breaks_a_one_line_request`）；E1（等价改写：先算标记再判、把 or 两侧换序）一条不红 ⇒ 红的是这半界在不在，不是写法。还原自证 sha相等=True、MUTANT 残留=False、mtime 差 0.000ms；读数 `输出/_logs/r233_plant.log`。（跑批中途已读到一条新成因：样本 4 折叠条在场＝闸门这次**开火了**，但两轮重采样后正文仍是三条列表（句数=2、列表元素=3、221 字，`输出/_logs/r233_s4_live.log`）⇒ 「没开火」修成了「开火但不收敛」，那是 `REPAIR_ROUNDS=2` 的天花板，与轮 232 那一型不同因，已单独登记为未决；比率按预登记等跑批结束再落。）；轮 234（2026-10-02 06:0x，把轮 234 那批读数落档＋复核归因键＋登记未决 23 与 24；🔴 零产品代码改动 ⇒ 显式跳过 `sync_cloud`，原因：本轮只动文档与 `输出/` 里的两支新仪器，线上跑的仍是轮 232/233 那次部署的同一份产物）：改后第二批 n=8 的逐样本 LIVE_RC 现读 `输出/_logs/r234_tally.log`；接住率、与轮 233c 合并后的点估计、「开火但不收敛」累计例数、未决 24 的占比读数都只在 `docs/UNDERMIND_BORROW.md` 的轮 234 节写一份，本行不抄第二份（抄本必漂）。归因键从「长度相近＋时间戳顺序」换成硬键实测：`输出/scripts/probe_r234_attrib_key.py` 两批各 ATTRIB_RC=0；占比读数 `输出/scripts/probe_r234_table_share.py` MEASURE_RC=0。🔴 同轮拍板两格：未决 24 走**①认它合格**（不动 `over_shape` 的判据形状，也不新增用例/植入）；未决 23 定**先攒样本、不动重采样**，预登记＝下一批同判据跑 n=8（累计 24），再出现 ≥1 例「开火但不收敛」才做只压形状的那一轮，0 例则判 2/16 为小样本波动——判据在看到数据之前写死，本轮仍零产品代码 ⇒ 不部署。
     轮 253（2026-10-03 07:1x–07:2x）：可追溯/呈现——把轮 252b 那把派生尺挪到**注入侧**（`_mentor_kwargs` 的 `memory_ctx`，`companion/conversation/dialogue_manager.py:343-345,364`）：`输出/scripts/probe_r253_inject_dup.py` ⇒ INJECT_RC=0 ⇒ ①含派生对的项目 16/16、②被覆盖注入行 32/53=0.604、③含 project_created 16 对／不含 0 对；🔴 前置 K1a 先用同一把尺重算面板侧、逐字复现轮 252b 的 (17,58,17,34)，K1e 再钉住"同一 source 不配"（证明我没把配对条件放宽成另一把尺），K4 改一个字必让那对消失⇒ 判读落在预登记第一支：**注入侧也重复** ⇒ 未决 39 的「只动面板」实测留着一份真开销，而"不含 pc 的对 = 0"说明处置③在这份种群能一次消掉两侧（选不选仍交拍板）；另申报两处口径差：面板 58 行 vs 注入 53 行不同形（**不许相减**）、`[:400]` 规划档切掉 4 行（只写数值，不推成"模型因此没看见"）；零产品代码 ⇒ 不 sync_cloud、全量 pytest 本轮不重跑（轮 252 刚整跑过）。
     轮 254（2026-10-03 07:3x–07:4x）：可追溯——把轮 253 那句「面板 58 行 vs 注入 53 行不许相减」换成逐行归因（`输出/scripts/probe_r254_gap_attribution.py`，`GAP_RC=0`，副本上跑、被跟踪库 sha+mtime 跑前后逐字相等）：5 行差全部落在 ④「两侧 query 不同形」，①`_just_said`/②blocklist/③`[:5]` 各 0 行，而三道机制的牙逐条两向都开过火；乙有甲无 0 行、未归因 0 行（不唯一或未归因都会让本轮归因作废，判据写死在跑之前）。顺带撤回轮 252b 我给错的一层名：`_used_memory` 读的是已过滤＋`[:5]` 的 `memory_items`（`companion/conversation/dialogue_manager.py:378-384`，调用点 `:436`/`:491`）⇒ 那 58 行是**检索候选池**不是面板显示，未决 39 的面板层证据改引轮 253 的 16/16 与 32/53，未决 39 的结论不变、但「只动面板不动注入」这支处置的含义随之收窄。仪器侧三处修：跨层行身份 60→160 字、『在/不在』改 Counter 按重数配平、新增唯一性闸门 N1d（首跑因 60 字键撞车把 ① 判成假红，读数留在 `输出/_logs/r254_gap_attribution_run1_rc2.log`）。本轮零产品代码 ⇒ 显式跳过 `sync_cloud`。
     轮 255（2026-10-03 07:5x）：可追溯——把轮 254 那格 ④ 推进到「产品那侧空 query 到底给什么」（`输出/scripts/probe_r255_empty_query.py`，`EMPTY_RC=0`，副本上跑、被跟踪库 sha+mtime 跑前后逐字相等）：`top_k` 只收正分（`companion/memory/retriever.py:36-41`）⇒ `intent.topic or ` 那句在 topic 为空时**17/17 项目返回 0 行**，没有"取最近 k 条"这种兜底；预登记判线**没触发**（空 topic 1/17＝0.059 < 1/4）⇒ 不写"该修"，但如实登记**未决 40**（理由分开写：这条不是判线登记的，是"云端频次未知而它决定记忆到不到模型"）。四颗牙逐条开火（甲 独特串必排第 1／乙 同一行在空 query 下必不出现／丙 笔记那一路植入臂取回、测量臂取不到／丁 同 query 两遍逐字同序＋植入行 160 字键不撞）。申报另核一处：库里 372 条 `user_note` 全在伪 project_id `t-memory-cap`（`tests2/test_dialogue_llm.py:1366`，不在 projects 表、0 conversations，去重后只剩 1 种 summary，`输出/_scratch/diag_r255_note_window.py` DIAG_RC=0）⇒ 真实项目里"笔记优先"在真流量生不生效＝未测。本轮零产品代码 ⇒ 显式跳过 `sync_cloud`。
     轮 256（2026-10-03 08:1x）：可追溯＋呈现——开第三条面 `GET /memory/{pid}/all`（工具名 `list_project_memories`，`companion/api/tools.py:42`；它无去重、`text` 截 200、`ORDER BY id DESC LIMIT 40`、`total` 就是 `len(out)`），`输出/scripts/probe_r256_list_surface.py` `LIST_RC=0`（副本上跑、被跟踪库 sha+mtime 跑前后逐字相等）。读数：读法对账 17/17 成立、0 个 404、0 个零行（伪 id `t-memory-cap` 打过去确为 HTTP 404）；真种群 **2/17 项目出现逐字相同的两行**，归因核完＝**不是重复写入**，是同一条迁移在 2 秒内真走了两次（中间夹一次反向转移，id 与 created_at 都不同，`输出/_scratch/diag_r256_dup_rows.py`、`输出/_scratch/diag_r256_state_detail.py` 双 DIAG_RC=0）⇒ 与未决 39（`project_created` 派生）**不同成因、不并条**，登记**未决 41**（三条处置：认它忠实／呈现折叠标 ×2／把 `total` 改名 `returned`，全未实现、没动 router）。四颗牙各带反向对照（甲 连写两条⇒n+2 且删后回基线／乙 202⇒恰 200、199⇒不截／丙 41⇒恰 40 且小于真数、撤到 4⇒相等／丁 含空格原文能挡住、剥空格那串挡不住⇒本面不剥空白，与轮 254 注入侧那道分开记）。申报：本面截窗与 200 字截断在真种群从未触发（events 最大 8、原文最长 115）⇒ 只由植入证明机制在。天花板：当时按 *.html/*.js 找"前端消费者"＝扫描域选错（UI 是 .tsx），轮 257 已更正：MemoryPanel.tsx:26 打的正是这颗 /all、它就是记忆抽屉的数据源，那句"没找到"作废；本轮确实没看图，所以下面那句自我限制保留 ⇒ 读数只到"接口与工具面"这一层，不说面板；本轮零产品代码 ⇒ 显式跳过 `sync_cloud`。
     轮 257（2026-10-03 08:3x–08:4x）：可追溯——把未决 41 那句「两次真转移」推到调用侧，问「同一次动作能不能造出同文两行」（`输出/scripts/probe_r257_transition_pair.py`，`TRANS_RC=0`，副本上跑、被跟踪库 sha+mtime 跑前后逐字相等）：唯一写点 `transition()`（`companion/conversation/dialogue_manager.py:81-95`，事件在 `:92`）的守卫让同态/非法转移不留事件，而 `多源检索`/`候选论文待筛选` 各恰好 1 次作为 `transition` 实参、同属 `run_search`（`:237` 起）体内（倒退 `:265`、前进 `:302`，行偏移 29/67、中间是检索本体没有用户交互点）⇒ 把状态钉成 `SCREEN` 后**一次** `run_search` 新增**恰 2 条**、第 1 条逐字就是那句倒退（papers=8）⇒ 登记**未决 42**（判线跑前写死，本轮落在 H5 那一支；H1 那半不成立——真种群那两行之间各夹 1 条 user 消息，所以轮 256 的「两次真动作」归因不被本条取消，两条同形不同因、不并条；两条处置：①`:264-265` 不倒退 ②认它忠实，全未实现，没动 `transition`/`run_search`、没加幂等键）。申报：全库乒乓对 4 对/2 项目、同文重复组 2 组（不设阈值）；转移表 `companion/conversation/state_machine.py:22-31` 里 `SCREEN→SEARCH` 合法（注释自陈为「换词再查」的回退）、`SCREEN→FORMULATE` 不合法，这条解释了序列里为什么没有那行；`state_change` 字面全树 4 处而写点 1 处（H3b 单独钉住"谁写的"这条前提，其余是读侧标签）。仪器自错两次都留档（`TRANS_RC=2`：run1 把 docstring/流程图/路由里的**散文**当调用点数、run2 三行窗口把 `:265` 数了两遍，第 3 遍改按括号配对抠完整调用文本，判据实质没放宽），两次各花掉一次真检索 ⇒ 配额账：1 次供给门（`输出/_logs/r257_supply.log`，活源 3）＋3 次真检索，全在副本上。一条更正（本轮现读源码推翻轮 256 一句话）：那句"这条面的前端消费者没找到（按 *.html/*.js 零命中）"错了——UI 是 .tsx，"扫不到"被我写成"不存在"（同族第四次），`grep -rn "memory/" webui/src --include=*.tsx --include=*.ts` 命中 `webui/src/pages/MemoryPanel.tsx:26` 正是这颗 /all ⇒ 未决 41 三条处置的落点从此是真面（`load()` 的 `onCount?.(ms.length)` 说明面板那颗计数同样是本页条数），且 `MemoryPanel.tsx:13` 注释自陈「身份只认库里那行 id：文本相同是巧合」＝处置①前端早已写下、折叠与它相反（只作新证据交拍板，本轮零代码）；渲染层没逐行读完、没出图 ⇒"面板画两行"仍是强线索不是目视证据，四处落点已就地改口。天花板：云端同形占比未测、屏面会不会被读成"搜了两次"未测（零产品代码、无新图）。本轮零产品代码 ⇒ 显式跳过 `sync_cloud`。
     轮 258（2026-10-03 09:1x–09:2x）：呈现＋可追溯——先把记忆面板的**渲染层**读通再数屏上的行（`输出/scripts/probe_r258_panel_surface.py`，`PANEL_RC=0`：`items.map` 一条、无 filter/slice/sort ⇒ 前端不折叠；17 项目逐个「面板面行数==接口面行数」不符 0 个；同文两行 2 对分布在 2/17 个项目、**都在同一分钟**；牙：植入臂两轮真转移⇒行数 +4 且不可区分对 0→2、按重复组各撤一条⇒回 3 行/0 对；主库 sha＋五张表行数跑前后逐字相等）＋**出图亲眼看**（`ui_memory_panel_server_r258.py`＋`ui_verify_r258_memory_panel.mjs`，`UI_RC=3`＝读数成立：两行整行文字逐字相同、只有 DOM 里 `mem-source-<id>` 不同，图 `docs/screenshots/r258_memory_1280.png`/`r258_memory_390.png`，390 档需先点「论文·知识库」，两档无横向溢出）⇒ 未决 41 措辞按预登记判线升级为「学生在面板上拿到两行除顺序外完全不可区分的记录」，🔴 零产品代码、零配额（只桩检索、LLM 走产品自带 `LLM_MOCK`、被跟踪库 `git status` 空），三条处置①②仍全部未拍板；收窄照写：照片那一对是「记住」点两次造的，那两个 `state_change` 行没有照片，"必然同形"是推断不是照片。
     轮 259（2026-10-03 09:3x–09:4x）：呈现轴——把轮 258 那句「是推断不是照片」补成照片（`输出/scripts/ui_state_pair_server_r259.py`＋`输出/scripts/ui_verify_r259_state_pair.mjs`，`UI_RC=3`：被跟踪库的 `sqlite3.backup` 副本＋**只两处桩**（检索＋`prepare_context` 的 pid 首轮 None→TARGET，`dialogue_manager.py:162-168` 是 pid 唯一解析点、`setProjectId` 唯一写点 `Companion.tsx:377`）；W2 落点自证＝屏上 `data-testid` 含那两枚库内行 id 116/113；W3 两行整行 innerText 逐字相同（61 字，**含出处栏**，轮 258 没比过这一维）；W4 同屏正对照 11 行归 10 组、重复组恰好 [[116,113]]；图 `docs/screenshots/r259_statepair_1280.png`/`r259_statepair_390.png` 已亲眼看）⇒ 🆕 新事实：那两行**不相邻**（y=670 与 940，中间隔着 `SCREEN→SEARCH` 与 `意图更新`，三行同写 09-21 20:11）⇒ 未决 41 那条收窄（「state_change 两行没有照片、必然同形是推断」）按预登记判线**就地撤掉**，呈现代价升级为目视证据；🔴 零产品代码、零配额，三条处置①②③仍全部未拍板；天花板：第二个同文项目 `f7651dd2e4c5` 没拍、390 档第二行落在图外（只由 DOM 证明）、云端占比未测。
     轮 260（2026-10-03 10:0x–10:1x）：呈现＋可追溯——同文两行「隔多远」量出来了（相邻 0／被隔开 2、位次差 3），并拿到一条机制读数：相邻的同文 state_change 两行在产品通道上不可构造（`transition` 的 `cur is target` 守卫）；补拍轮 259 漏掉的第二个项目（UI_RC=3，两张图亲眼看）；零产品代码、零配额
     轮 261（2026-10-03 10:4x–10:5x）：呈现轴——把"隔多远"换成"不滚动时看不看得见"：三档容器可用高度 [285, 644, 1016] 下判读 [false, true, true]（1400 档压线可见、下沿余量只剩 20 像素；620 档整条掉出可视区、要滚 341 像素才露出来），两颗牙各咬一个方向（加 400 像素外边距 true→false→true／滚一下 false→true）；并把轮 260 那句"行距 90 是反推"换成实测边界（[90, 106] 并存，末尾两行行高 100）；键宽窄回扫 GAP_RC=0（宽窄同解）；零产品代码、零配额（副本上跑），仪器自错三处全留档
     轮 262（2026-10-03 11:1x–11:3x）：呈现轴——把轮 261 的“视口高度是因”落到因上：`MemoryPanel.tsx:154` 的 `max-h-[46vh]`（全仓唯一一处）＝盒子高度，A1 五档 Δ=0.00px、比值恒 0.46、A2 clientH=min(0.46·H, scrollH)，封顶点 scrollH/0.46；宽度这一维量完：390 与 1280 三档判读逐值同形 [false,true,true]、620／1400 档余量逐值相同（−339／+20），只有 2400 档因窄屏多折一行差 16px；🔴 抓到并修掉一次 **VP_RC=0 的假绿**（窄屏整棵右栏是默认收起的抽屉 `Companion.tsx:230/:746-749/:1044`，零几何让“完整可见”空真通过、两颗牙双双跳过），仪器往严加 V1b/V2b/V5c/V6b 四条后 1280 那一跑逐值复现轮 261；键的宽窄回扫 GAP_RC=0（宽窄两把键数到同一批组）。零产品代码、零配额 ⇒ 不走部署；线上分母仍未测（`check_cloud_drift.py` 自轮 248 起连不上，本轮按止损规则没再试）。
🔵 轮 275 指针（只追加，不改上面那行的当时读数）：`check_cloud_drift.py` 自轮 274 起前置已解除；本轮 S1 已把线上只读档真跑，两条线上分母见 `输出/_logs/r275_s1_run2.log`（`probe_r243_mark_prevalence.py`／`probe_r243_zero_mark_bucket.py` 各一条，第 3 台 `probe_r242_db_vs_response.py` 记「够不着（夹具 `tmp_r242_live/` 不在盘上）」）——「可达」只到逐文件一致＋只读 SQL 为止，不等于任何一条线上行为量过。
     轮 263（2026-10-03 13:0x–13:1x）：呈现轴——量 `MemoryPanel.tsx:154` 那个三元的另一支：命中态帽子确摘（644px→none、clientH==scrollH、改视口高两次读数相等），并把轮 206 那句「由外层面板体来滚」收窄成两档（宽屏＝整页滚／窄屏抽屉＝面板体滚）；仪器补 Q0b 页面侧编译自证与 Q7b 切走自证；本轮零产品代码、零配额
     轮 264（2026-10-03 21:5x–22:0x，零产品代码、零配额）呈现轴补上「学生从头就在窄屏上点『看这一条』」那一格：窄屏臂 390×1400 开抽屉之后焦点行 top=1332 bottom=1432 超出视口 32 像素、scrollTop=0 ⇒ 按 v23 预登记判线登记为**未决 43（未修）**，三条处置交回拍板、没动 MemoryPanel/Companion；机制现读＝`MemoryPanel.tsx:50` 那一滚依赖 `[focusHit, items]`，而跳转那一刻右栏整棵 `hidden`（`Companion.tsx:1044`）⇒ 空操作，开抽屉不改依赖 ⇒ 不重跑；宽屏臂同仪器另一份副本完整可见（bottom=1372≤1400）⇒ 轮 206 那句「已修」就地收窄成两档（未决 18 标题已改）。另两处更正：轮 263「唯一出口是刷新」被 N7a 收窄（刷新丢的是 projectId，`focusN==0` 是零几何空真）、N7b 证切 tab 命中态跟过去（`setMemFocus` 只有 :872 一个写点）。🔴 事件：`输出/_scratch` 与 `输出/_logs` 被用户手工清空（不可再生），308 条历史证据指针失效 ⇒ 闸门改「逐条冻结名单」豁免（`docs/EVIDENCE_SWEEP_20261003.txt`＋新用例守形状/承重/不扩面，植入 I1/I2/I3 各自红名下、等价改写静默 ⇒ PLANT_RC=0），落为**未决 44**。仪器首跑更正三处都留了失败日志。
     轮 265（2026-10-03 23:5x，零产品代码、零配额）呈现轴把跳转链另一面「点了但那条不在清单里」量到屏上：S3 先读到这一支在本地种群**不可自然构造**（目标全在 40 条窗口内 16/16，含窗口外 0/16；机制＝召回取 100 条 vs 面板取 40 条，全库无一个项目事件数 >40）⇒ 按产品机制在副本上造窗口已饱和的项目，两臂各一趟读到缺失提示**恰好 1 颗、焦点行 0 颗**，正向对照（换点窗口内那颗）翻成 1/0，两颗互斥牙都咬住；窄屏补救前提示 rect 全零（抽屉没开，不派看得见）、开抽屉后 clientH 0→644 且提示完整落在视口内；判线走「有一句话」那一半 ⇒ 未决 43 处置③代价按两态重报，另登记未决 45（首帧会先画缺失提示，标〔推断〕）；S4 键宽窄回扫 GAP_RC=0（V=2 N=2 不分岔）；公开一处仪器缺陷：S3 首跑把预登记的牙丙漏接成装饰，复跑改成独立 RC=3 并两份日志都留档
     轮 269（2026-10-04 01:2x–01:5x）：诚实性＋可追溯——把轮 268 那个「乙＝上界」拆成「断言面对得上谁」（`输出/scripts/probe_r269_yi_assert_face.py` ⇒ YI_RC=0，逐值 `输出/_scratch/r269_yi_assert_face.json`）：屏面族 14 条里的乙桶 4 条，提及 11 行全在注释／文档串（代码 0 行），按「提及所在作用域有没有断言」拆成 **乙1 0／乙2 2／乙3 2**：2 条所在作用域连断言都没有，2 条有断言（`test_the_honesty_gates_do_not_yield_to_the_shape_request`、`test_sweep_exemption_is_narrow_and_load_bearing`）但两条判决都判不同源 ⇒ 未决 46 的代价收到「连源码级断言都对不上」（源码级阅读，真跑仍未做）。🔴 公开三处仪器自错（`cands` 初始化成 dict 就 append ⇒ RC=1 崩；W4 固定反例原本按构造必红——`render(` 有 43 处多是 Python 调用 ⇒ 换成「每处归到定义或调用＋该文件无浏览器面设施」这条更严的判据；③落档脚本的行尾 bug——抄模板只抄「写时 \n→\r\n」、漏了「读时 \r\n→\n」⇒ RUNTIME 911 行行尾翻倍成 \r\r\n，而 P3「count(\r\n)==count(\n)」翻倍后仍相等＝自证没分辨力，靠 git diff --numstat 912/911 暴露 ⇒ `输出/_scratch/fix_r269_runtime_eol.py` FIX_RC=0 逐字节修回，P3 改成「\r\r\n 必须为 0」）＋一次跑前作废：按 v28 预登记问法跑出的 `r269_s1_run2.log` 判 YI_RC=3（三档只落一档＝尺子没分辨力），改的是**判据的单元**（行→作用域）而非阈值，作废读数留档不覆盖。S4 重跑 `probe_r260_gap_readout.py` ⇒ GAP_RC=0（宽窄组数仍为 2）。零产品代码、零新用例、零配额 ⇒ 权威行不动、不部署。
     轮 270（2026-10-04 01:5x–02:2x）：诚实性＋可追溯——把轮 269 剩下的「丙＝上界」量成「有没有一条链会跑它」（`输出/scripts/probe_r270_instrument_liveness.py` ⇒ LIVE_RC=0，逐值 `输出/_scratch/r270_instrument_liveness.json`）：屏面族 14 条名下现读 30 台仪器，分档 **A 活且被引用 0／B 活但无引用 8／C 跑不起来 0／D 无证据 22**——🔴 **A＝0 台**：A 族 71 份 .py＋配置 35 份里代码引用 0 条，全仓唯一一处 A 族提及是 `tests2/test_doc_evidence_paths.py:57` 的注释行；语法轴 30 台逐台有结论（不执行正文），证据留存严格 1／只宽口径 7／都没有 22 台 ⇒ 未决 46 的代价补第三档「即便语法上活着也没有一条链会在回归里跑它，而且 22 台连名下产物都不在了（未决 44 量成实测）」。🔴 启动轴本轮〔未测〕（现读 0 台带 argparse，argv-only 起了＝跑正文）。公开三处仪器问题＋一次假绿：run1 生成式 NameError；run2 把 docs 命中并进「代码引用」判出 A=2 却打印 LIVE_RC=0（机制＝`docs/RUNTIME_STATE.md:4` 那条 34226 字物理行里恰好有 `subprocess` 字样，而行级 token 判据在 markdown 上没有域；v29 预登记的 S3 固定反例没接成断言 ⇒ 没人拦下它）；run3 我自己那条三层相加的自证算术错（严格 ⊆ 宽口径）⇒ 判 RC=2；三次都只改取数域/算术，判据与阈值一字未放宽。S4 重跑 `probe_r260_gap_readout.py` ⇒ GAP_RC=0（宽窄组数=2/2）。零产品代码、零新用例、零配额 ⇒ 权威行不动、不部署。
     轮 271（2026-10-04 03:0x–03:2x）：诚实性＋可追溯——把轮 270 那句「屏面族没有一台被链跑」换成分母更近的「硬闸门自己的 12 条规则键有没有断言面认得」（`输出/scripts/probe_r271_rule_assert_face.py` ⇒ FACE_RC=0，逐值 `输出/_scratch/r271_rule_assert_face.json`）：现读 `violations()` 键集 12 条**全部判 R1**（R2/R3/R4 各 0）、与 `_REPAIR_SUFFIX` 对称差为空；三面并集 106 处命中，pin 分解双向 10／只正向 2／只负向 0 ⇒ 新增**未决 47**（`fake_title`、`multi_question` 的「过判」侧没人拦）。🔴 尺子在读数之后改了两次并公开撤回：run1 RC=3 是地板拿「档数≥2」当分辨力代理（同质群体必然只落一档），换成**内存植入一条真键⇒同一个 classify 必须判它出 R1**的四颗牙（锚点 1 次／植入键被 X0 读到／落 R4／撤销后逐字回到 12 条 R1）；run2 RC=0 却报「bad_axes 只钉负向」，回读 `test_dialogue_llm.py:1856-1857` 发现那条正向 pin 走的是跨语句别名 ⇒ 我跑前写的天花板③（有就申报）没实现＝预登记没兑现成读数，补 X4⑤ 别名面（104→106）；同趟抓出 X5 里一条 `or (fn or "") != ""` 的**装饰性判据**（函数名恒非空＝永远过）。本轮零产品代码、零新用例、零配额 ⇒ 权威行不动、显式跳过 `sync_cloud`；S4 `输出/_logs/r271_s4_gap.log` GAP_RC=0。
     轮 272（2026-10-04 03:3x–04:0x）：诚实性轴——把轮 271 那句「断言面认得这条键」从 ast 级阅读升级成真跑级拦得住，并把「比别名更深的形状有几处」量成读数（S1 DEEP_RC=0 见 `输出/_logs/r272_s1_run2.log`、S2/S3 PLANT_RC=0 见 `输出/_logs/r272_s2_run2.log`；逐值 `输出/_scratch/r272_deep_shape.json` 与 `输出/_scratch/r272_gate_bites.json`）——三面之外深链 0 处、W1 0 处（A 族 71 份／函数 1043 处，五档相加＝总数）；24 枚两侧植入＋12 枚值恒等对照（对照全不红）⇒ 两侧都红 8/12、只一侧 2、两侧都无人拦 2；无关红 90 条不算收益；末了全量 772 passed＋2 xfailed＝采集数 774 与权威行同形（零新用例，权威行不动）；公开三次自家取数／算术错（D2 分档对象、复测另起一把尺、P6 把 passed 当采集数），三份坏档全留；未决 46/47 各按真跑级改写口径；零产品代码净改动（逐枚还原 sha 相等＋git 空外证）⇒ 跳过 sync_cloud。
     轮 273（2026-10-04 04:1x–04:3x）：诚实性轴——把轮 272 那句「改反了没有断言红」拆成「没红」与「没跑到」，并把跨文件那一半补成真跑读数（S1 `输出/scripts/probe_r273_three_way.py` ⇒ THREE_RC=0 见 `输出/_logs/r273_s1_run2.log`；S2 `输出/scripts/plant_r273_fill_D.py` ⇒ FILL_RC=0 见 `输出/_logs/r273_s2_run1.log`；逐值 `输出/_scratch/r273_three_way.json` 与 `输出/_scratch/r273_fill_D.json`）——全 24 侧四档 A 5／B 17／C 0／D 2（恒等式＝24），装饰 6 侧 A 2／B 2／D 2；`fake_title` 两侧落 D（断言面横跨 2 份文件，轮 272 每枚只跑一个文件），补跑后恒不判侧仍无人拦、恒判侧被键名面之外 2 条账本断言拦住（基线全绿证明因果）⇒ 🔴「无关红」＝不在三面名单内、不等于与这枚植入无关，轮 272 的「两侧都红 8/12」改记为**下限**；公开一次自家取数错（把 `1/143 tests collected` 的 143 当选中数），坏档留；S4 固定项重跑 `probe_r260_gap_readout.py` ⇒ GAP_RC=0（宽窄组数 2/2，与轮 265–272 同形）；本轮零渲染产物 ⇒ §0.8 看图不适用；锚点与植入体逐字复用轮 272 推导路径（sha 相等／mtime 差 0／`_r273_mutant` 残留 False／git numstat 空）⇒ 零产品代码净改动，末了全量采集数 774 与权威行同形（零新用例，权威行不动），跳过 sync_cloud。
          轮 280（2026-10-04 08:5x–09:2x）：诚实性＋可追溯——把未决 48 那句「要么把内层改成 mode=ro 再上、要么永久不在线上跑」升成**会红的机器闸门**（`输出/scripts/probe_r274_instrument_tiers.py` 新增 T11：危险＝取数面「要线上通道」∧ 连库档 ∉ {物理只读, 不碰库}，必须为空否则 RC=2 并逐台点名）；两台真凶改物理只读三件齐（连库档逐台差现读 {"probe_r236_plan_echo.py": ["产品写连接", "物理只读"], "probe_r242_db_vs_response.py": ["名义只读", "物理只读"]}），其中 `probe_r236_plan_echo.py` **在线上真跑过**（RO_SELFTEST=OK｜mode=ro＋query_o…＋判读：读数成立（这次线上测量没写库，且护栏当场挡住过写） ⇒ GUARD_RC=0，跑前跑后 3 件库文件 sha 逐字相等）；`probe_r242_db_vs_response.py` 形状同源但**线上拒写这一半仍未测**（现读它的批量目录只有 0 份，要补 n=8 真检索＝模型配额＝本轮未授权）；`输出/scripts/ui_state_missing_server_r265.py` 按设计**显式不修**（它写的是 sqlite3.backup 出来的副本、造夹具必须写）并把这条边界写成断言守住；仪器复跑 TIERS_RC=0，途中抓到**仪器没兑现自己文件头判据**的一处（入口档那条判据写着「申报了可以继续」，代码里却没有申报通道）⇒ 补 T1b 声明式漂移白名单＋T13 五枚牙，逐枚咬到。零产品代码、零新用例 ⇒ 权威行一字未动。
          轮 281（09:3x–10:0x）：诚实性＋可追溯——两台「每轮必红」的仪器改由机器通道申报取代（分档仪器新增 T14 四件同时成立 ＋T15 九枚牙，豁免不改变计数：TIERS_RC=0），现算出豁免名单 源集 308／名单 303／差集 5 并把轮 275 漏申报的 2 条补齐（名单注释改成 `# 修剪申报｜…` 机器可读形，差集==申报集、名单内活条目 0 条）；新未决 52（修剪申报这条对账没有常驻尺子，且分档池看不见新建仪器）。零产品代码、零模型调用、零新用例。
          轮 282（2026-10-04 10:20）：仪器轴——未决 52 走处置②：守恒式闸门上线（名单 303＋申报 5＝源集 308、申报必须回盘、来源 sha256[:12]＝6ed196bd10df 必须对得上），新用例 test_sweep_trim_declarations_are_exact_and_alive 绿＋六枚植入各红自己名下（I4 等价改写不红）⇒ PLANT_RC=0；本轮内自己抓到并修掉「Path 当 bool」的谓词接错（反向自证拦下）；采集数现读 780；零产品代码、零配额 ⇒ 不 sync_cloud
          轮 283（2026-10-04 10:53）：可追溯＋诚实性——未决 48(b) 从「未测」改口成线上实测（容器 yanban-leader-1 内 `RO_SELFTEST=OK`、8/8 行响应逐字==库内交付正文，DBRESP_RC=0；带检索批 SEARCHLIVE_RC=0、两类漏量 0/0 各 0）；新登记未决 54（8/8 撞检索上限 8 ⇒ 命中分布这一维看不见）；零产品代码、零新用例（采集数现读 780）⇒ 不跑 sync_cloud
          轮 284（2026-10-04 11:3x–11:4x）：可追溯＋诚实性——新建一台零模型调用的线上物理只读探针（`输出/scripts/probe_r284_supply_ceiling.py`，`R284_RC=0`），把「检索上限夹住多少交付轮」从 8 条的批扩到全库分母（deliver=558、撞上限=457、饱和率=0.819；项目级另列 20/498 超上限）；未决 54 的处置②被**实测驳回**（库里没有上限之外的命中字节），本机干跑还咬出仪器两处盲区（族词漏 `count`、kind 写入点只取一条）并都补进文件头＋未知 kind 显式申报。零产品代码。
          轮 285（2026-10-04 12:1x–12:2x）：可追溯＋诚实性——新建一台零模型调用的线上物理只读探针（`输出/scripts/probe_r285_clarify_marker.py`，`R285_RC=0`），把「反问轮（`kind=clarify`）却挂了角标」这一族从轮 243 的一句附注升成常驻读数：全库分母 clarify=736、带角标=36＝0.049（窄尺=36，两把尺在这批行差集 0）；编号落地分档 现读点不出=25／落到别轮的卡=11（对账 5 个项目逐值相等）；🔴 机制实测：把角标**降级**成同样裸数字后产品 `violations(text, papers=[])` 整本字典逐键不变 35/36，反向牙（交付形状、papers 非空）会翻转 ⇒ 这一族是「闸门跑了却结构看不见」（`thin_citation` 的 `bool(papers)` 门）；干跑与首跑咬出仪器三处盲区（sys.path／`messages` 无 `project_id`／删除式 strip 把数字删掉）都已补进文件头，被驳回的那份线上日志留着不删。新增未决 56（三条处置交回拍板）。零产品代码。
     轮 286（2026-10-04 05:0x–05:1x）：呈现轴——想给轮 285 那条〔推断〕补照片，结果夹具**造不出**「clarify ∧ 带角标」这一形态（两条文本通道都桩了、落库正文角标仍为 0，屏上 `a[href^="#paper-"]`＝0 颗；两趟 RC=2＝仪器够不着，不产产品结论）⇒ 未决 56 的处置③ 记**未测**，本轮不新增台账条目；读数 `输出/_logs/r286_s2f_screen_1280.log`。
     轮 287（2026-10-04 13:2x–13:3x）：诚实性＋可追溯——把轮 286 那句『夹具造不出 clarify ∧ 带角标』的成因量准：`mentor.strip_dangling_citations` 在 `papers=[]` 时摘掉 `[1]`（98→95 字），`papers=[1 篇]` 逐字不动；`violations` 两形状都空⇒删除不记闸门键；🔴 并改口轮 286 ②（`_template_fallback` 只在 repair 返回空时才登场，本轮 repair 返回非空）⇒ 未决 56③ 仍是未测但成因换成这一句（`输出/_logs/r287_s1b_repair.log`，`PROBE_RC=0`；零产品代码、零模型调用、不建库连接）。另一处更正：轮 286 那行的时刻 `05:0x–05:1x` 用的是 UTC（实测其提交时间 2026-10-04T13:16:34+08:00，`git log --format=%aI`），与邻行的本地时刻不同制；本轮不改动那一行，指针留在这里
     轮 288（2026-10-04 13:5x）：形状轴＋诚实性——把轮 287 的机制读数钉成回归用例`test_dangling_anchor_removal_leaves_no_gate_ledger_r288`（含两条分辨力牙），三枚植入各自红名下（I1 no-op 删／I2 让闸门看见／E1 同义改写不红，`PLANT_RC=0`）；🔴 顺带量到新事实：`violations` 对摘掉角标之后的那句会开 `no_substance` ⇒ 轮 287 那句「删除不记账」只覆盖『带角标原文』那一侧，未决 56 那族的严重性按这条收窄（它不是『出厂完全没人看见』）；新增 1 条用例 ⇒ 同轮把 `^G1 pytest=` 换成本轮现读采集数；产品代码零改动 ⇒ 未部署
     轮 289（2026-10-04 14:1x–14:2x）：可追溯＋诚实性——逐行回放答「那 36 行的角标为什么留着」：v2 `probe_r289b_clarify_badge_formdates.py`（`R289B_RC=0`）按**形态各自的上线时刻**判档，H=%s／X=0（X＝当时已覆盖却仍在库里＝绕过通道）；🔴 同时公开撤回本轮 v1 的误判（`R289_RC=1`，拿「函数引入时刻」当判线，而 `【n】` 是轮 203 才进 pattern 的）；新登未决 57（合并形态 `[1, 2]`/`【1, 2】` 清洗今天也不认，全库占比未量）；§0.4 备份先行＋物理只读＋原件 sha/mtime 逐字相等；零产品代码、零模型调用、零新用例（⇒ 权威行不动）
     轮 290（2026-10-04 14:2x–14:3x）：可追溯＋诚实性——三把尺覆盖面矩阵先量再判（`--rulers` 档 `R290_RC=0`），据此改口轮 289 未决 57 那句「窄尺认合并形态」（实测 False）；线上全库普查给未决 57 拿到产品口径分母＝deliver 83/558 → 率=0.149（靶族主体是《篇名》，清洗 pattern 不认、闸门看不见），宽尺那格含 `[系统]` 等中文标签 ⇒ 只作上界；新仪器 `输出/scripts/probe_r290_citation_form_census.py` 已进 ops/；§0.4 备份先行＋物理只读＋原件逐字自证；零产品代码、零模型调用、零新用例（⇒ 权威行不动）
     轮 291（2026-10-04 14:5x–15:0x）：可追溯＋诚实性——`probe_r291_deliver_title_attribution.py` 把靶族逐枚归因到档（①命中本项目篇目 70／②a 只在别的项目 2／②b 全库没有 1／③零依据 0；候选 73 枚、去重 21），未决 57 的分子按这一格收窄成 ②+③=3 枚，①那 70 枚归到「可追溯没接上」而不是「编造」；归因判线跑前写死（先 isalnum 归一化、再逐字相等或 ≥6 字符互为子串），四颗档位牙＋通道牙都咬住；首跑 R291_RC=2 停在自家对账尺上（产品那侧 norm 吃的是整个 dict），诊断台 R291B_RC=0 量到差集为空并证明原件与 -wal/-shm 逐字未动 ⇒ 修尺不修判据；新登未决 58；两台仪器在分档池外；§0.4 备份先行＋物理只读＋原件逐字自证；零产品代码、零模型调用、零新用例（⇒ 权威行不动）
     轮 292（2026-10-04 15:0x–15:1x）：可追溯＋诚实性——`probe_r292_no_pair_shapes.py` 给那 36 行逐行归因（甲0／乙0／**丙36**／丁0／戊0 ⇒ 因＝仪器自设的 60 字上限，不是产品没写篇名，登记未决 59）；未决 58 按出路①关闭（⓪ 重定义并同轮两条自洽断言：靶族 83＝47＋36、候选 73 枚全有归属；轮 291 那台仪器字节不动）；分档与轮 291 逐值一致；四颗分类牙含通道外牙；备份先行＋物理只读＋原件与 -wal/-shm 逐字自证；零产品代码、零模型调用、零新用例（⇒ 权威行不动）
     轮 293（2026-10-04 15:1x–15:2x）：可追溯＋诚实性——`probe_r293_pair_len_dist.py` 量未决 59 的号内长度分布（线上全库、四牙先咬、`E293_RC=0`）：成对《…》756 枚／293 行全在 deliver 档，p50=82/p90=120/p95=127/p99=141/max=164，五档敏感性 60→挡 562、100→189、150→6、200/300→0 ⇒ 建议档=150（本轮未改任何判据）；🔴 枚级读数不等于行级，「候选从 73 变多少」留未测；E6 最长 5 枚字面像复述用户原话 ⇒ 新登未决 60；§0.4 备份先行＋物理只读＋原件逐字自证；零产品代码、零模型调用、零新用例（⇒ 权威行不动）
     轮 294（2026-10-04 15:2x–15:3x）：可追溯＋诚实性——`probe_r294_target_rows_by_cap.py` 补上未决 59 的**行级**那一格（五档上限×两把轴，`F294_RC=0`）：靶族 83 行、候选 73→226 枚（150 档全覆盖、200/300 只多 1 枚 ⇒ 饱和 150–200，轮 293 建议档正好在饱和点）；🔴 同时驳回轮 293 那句「长《…》＝复述用户原话 ⇒ 抬上限只纳入噪声」——靶族内新增 89 枚逐枚落 ①，未决 60 按靶族收窄；轴A＝轴B（含换行的对都在靶族外）；与轮 292 的 cap60 读数逐字相等（脚本内断言）；§0.4 备份先行＋物理只读＋原件逐字自证＋本机合成行逻辑自检；零产品代码、零模型调用、零新用例（⇒ 权威行不动）
     轮 295（2026-10-04 15:4x–15:5x）：可追溯＋诚实性——`probe_r295_user_text_containment.py` 把未决 60 的①跑完（同会话 user 行逐字包含，五档分档）：全库 756 枚里 **乙前=0／乙后=0／丁=0** ⇒ 「长《…》＝复述用户原话」在字面包含这一层**不成立**（模型转述口吻），未决 60 的①关掉；靶族 227 枚＝甲 221／丙 6，与轮 294 的 ①/非① 逐值相等（断言过）；🔴 本轮 `G295_RC=1`＝自己预登记的判读线把上一轮结论引用错了（红保留、不改口径、不把红洗成绿）；另抓到甲=双向包含对长号过宽 ⇒ 新登未决 61；备份先行＋物理只读＋原件逐字自证＋合成行自检；零产品代码、零模型调用、零新用例（⇒ 权威行不动）
     轮 296（2026-10-04 16:0x）：可追溯＋诚实性——`probe_r296_bing_bucket_and_jia_split.py` 把甲/① 拆成甲全等／甲子集／甲嵌段三份（全库 747＝721/3/23，靶族 221 里嵌段只 1 枚）⇒ 未决 61 的机制成立但分子很小，长号绝大多数是「号内逐字==长标题」；整段硬键的代价作**敏感性一行**申报（747 → 724，掉 23 枚，仍等拍板）；未决 60 的②出丙档 9 枚逐枚原文（同日 2026-09-22、窄尺全是《），仍不下「是什么」的结论；🔴 首跑判读行 KeyError ∧ H6 把甲嵌段读成 0（真 23 枚）⇒ 补同轮自证 H6z「日历日之和==计数器」后重跑，崩掉那份另存 `…_fail1.log` 不覆盖；与轮 295 逐值复现（断言）；备份先行＋物理只读＋原件逐字自证＋合成行自检；零产品代码、零模型调用、零新用例（⇒ 权威行不动）
     轮 297（2026-10-04 16:3x）：可追溯＋诚实性——`probe_r297_cross_title_fragments.py` 把未决 57 的分子从「计数」补成「逐枚原文」（cap150 的 ②a5＋②b1＝6 枚，全在 2026-09-22 的 3 行；个位数不写率）；🔴 ②a 读成**分裂**：F5 逐项目对量归一化交集，一对有 1 篇公共标题、另一对 6×6 零交集 ⇒ 后者才是「依据不属本项目」那一族的第一次逐枚字面；第一趟差点把「papers 数相同」写成「同一批论文」，停住后追加两块申报（F5/F6，未动判据）再跑一趟，两跑逐值相等；另抓到 MIN_SUBSTR=6 把真短名挡在 ① 外 ⇒ 新登未决 62，「②b＝凭空造篇名」作废；尺子＝轮 294 逐字复用、九行合成自检逐值等于手算期望；备份先行＋物理只读＋原件逐字自证；零产品代码、零模型调用、零新用例（⇒ 权威行不动）
轮 279（2026-10-04 08:0x–08:3x）：可追溯＋诚实性——把仪器分档的**第二根轴「连库方式」**并进`输出/scripts/probe_r274_instrument_tiers.py` 本身（判据 T9 跑前写死，危险档优先），并给它配了自己的植入（合成 6 枚 S1–S6＋真文件 2 枚 R1/R2，OK  T10 S4 等价对照：三串只在散文里 ⇒ 尺子不许读散文：合成源码判成「不碰库」｜实判 不碰库｜证据 [] 是「三串只在 docstring 里⇒仍判不碰库」那条等价对照）。第一跑就拦到两件事〔实测〕：一台「要本地服务」档的屏面仪器内层走**产品写连接**（       [产品写连接] ui_state_missing_server_r265.py              ?mode=ro×1; sqlite3.connect×4; 写连接函数 get_conn/_conn×2），另一台 `probe_r236_plan_echo.py` 内层是 `dm._conn()`；两轴恒等式 OK  T9 恒等式：连库四档相加＝30＝存档台数（每台一档、一台不漏）｜在表 30｜产品写连接 2｜名义只读 7｜物理只读 5｜不碰库 16，交叉表逐格相加＝30，零配额 14 台逐台实跑四态各计（四态并列（🔴 不相加成率、不互相替换；RC=3 是「本地没有自然对象」的设计态，不是坏）：绿 9｜红 4｜没跑起来 0｜设计态RC3 1｜另 16 台今天没跑（非零配额档））。🔴 尺子自己红了两次都在本轮修掉并留档：run1 的 T6 申报算术漏了一处 `r274` 字面量（实质「未申报＝0」一直 OK，改的是漏网字面量不是判据）；run2 漏认 `_conn()` ⇒ 代码没兑现文件头写死的判据，补 S6 这枚专牙后 run3 TIERS_RC=0。真文件植入的还原另存了仪器外的改前 sha（E 盘 mtime 粒度 1 秒，"mtime_ns 差 0"在这里是弱证据）。顺路抓到一支仪器的 ✅ 判定行说谎（对着只有一件的备份目录宣称 db/-wal/-shm 相等），已收窄成「共 N 件相等」，坏措辞留在原日志当证据。S2 线上表格首列长度量了：E2 分母：含表格的 assistant 消息 6 条（门槛 ≥10）｜首列读数 表头 6 ＋ 正文 10 枚 ⇒「判读：分母不足（6 < 10）⇒ RC=3 独立退出码，这份分布不充当读数」（FIRSTCOL_RC=3），🔴 未决 50 第二格仍记未测，不读成「6em 没问题」。固定项 GAP_RC=0／DRIFT_RC=0（体内「逐文件一致」）；本轮零产品代码 ⇒ 跳过 sync_cloud 并写明原因；零新用例 ⇒ 权威行一字未动（777 passed＋2 xfailed == 现读 779）。
     轮 278（2026-10-04 07:2x–07:3x）：呈现轴——量轮 277 那记定宽修法的下游风险（未决 50 第一格＋第三格），结论是**没有一条修法能全绿 ⇒ 一行产品代码都没改**。① 派生多列夹具 `输出/scripts/ui_multicol_table_server_r278.py`（2/3/4/5 列各一张，5 列那张塞一格 URL）＋只读量尺 `输出/scripts/ui_r278_multicol_table_shape.mjs`（M0–M2＋逐表 B1–B4 跑前写死）⇒ 判读：修法引入的新坏 2 处 ⇒ RC=3（未决 50 第一格成立，轮 277 的定宽在多列上把 AUTO 不坏的那几格弄坏了）｜表#3(5列)@390 B2 撑破；表#3(5列)@1280 B2 撑破：现役 5 列表有 1 枚**撑破**（长串被定宽困住，两档都是），反推改前的 AUTO 臂没撑破但**表宽超容器** 409.7>213 ⇒ 归因到本轮修法。② 六条候选逐条量（N0–N4＋WK1–WK4，两颗牙同趟现读：BASE 必须读到撑破、AUTO 必须读到 0 枚）⇒ run1 四条全不中、追加 W5/W6 两条「两维一起改」再跑仍「判读：没有一条候选两档四格全绿 ⇒ RC=3（取舍要人拍板，本轮不动产品代码）」：W5 输在超容器，W6 把前两格压回 0 却把一字一行顶到 5 枚（「2023」断 4 行）⇒ 登记未决 51 交回拍板，🔴 不静默选一维。③ 仪器自己先红一次：列数用 `tr:first-child` 计数被 thead/tbody 各数一遍⇒ M1 读到 [3,4,8,10]、RC=2、整份作废，改成「文档顺序第一个 tr」后才是有效读数（坏档留着，判据强度一字未动）。④ 看图：`输出/_scratch/r278_multicol/r278mc_FIX_390.png` 亲眼看过（4/5 列表头折成两行）。固定项 GAP_RC=0／DRIFT_RC=0（体内「逐文件一致」）；本轮零产品代码 ⇒ 跳过 sync_cloud 并写明原因；零新用例 ⇒ 权威行一字未动（777 passed＋2 xfailed == 现读 779）。
     轮 277（2026-10-04 06:5x–07:0x）：呈现轴——先只读量六种候选修法再动产品代码：现役构建的 r247 夹具上基线 390 档量到 **2 枚**「行盒数==字数」（表头「形状」2/2＋正文「一句话」3/3，后者是轮 276 那把 J1 没覆盖的格），六条候选里 C1/C2/C4 两档四格全绿、C3/C5/C6 声明落地却修不动 ⇒ 按量到的 C1 改 `index.css`（`.report-prose table` 定宽＋首列 6em，作用域不外溢）。新闸门 5 条＋四枚植入逐枚精确红名下（PLANT_RC=0），🔴 植入当场抓到两条装饰判据：作用域那条原本只读测试里的常量、另一条把「声明在不在」和「作用域对不对」耦在一起，都改成读盘上字节后才对。`--postfix` 档复验两档逐格 0 枚、r247 那把 J1 尺从 RC=3 翻 RC=0，两档图亲眼看（改后 390 图与轮 276 注入修复那张逐字节相同）。碰了产品代码 ⇒ build＋sync_cloud＋drift 逐文件一致；新增 5 条用例 ⇒ 权威行同轮按现读采集数改成 779。公开两处自己的账：CSS patch 首跑被自家逆操作断言拦下（纯追加那条不变式对「改写一行」不成立）、一次 npm 重定向目标目录算错导致整条命令没起跑。
     轮 276（2026-10-04 06:1x–06:2x）：呈现＋可追溯——把轮 275 欠着的两格一次补掉：①「要本地服务」那档 8 台里本轮先跑两对夹具（条 24/36 与条 34/35），逐台四态各计不相加 ⇒ r247 那对 **VERIFY_RC=3 产品红**（判读行原样在 `输出/_logs/r276_run2_r247_table_narrow.log`）、r246 那对 **绿**；被跟踪库 sha 前后逐字相等（W1 被跟踪库跑后 sha=967e055882696332｜前后相等=True），5 张新图全部亲眼看（`W6 本轮新图（字节>0）：['r276_r246_cards_1280.png', 'r276_r246_cards_390.png', 'r276_r247_table_1280.png', 'r276_r247_table_390.png', 'r276_r247_table_390_fixed.png']`）；条 33 名下没有本地服务档仪器 ⇒ 那一格显式记未测，不从这两对外推。②未决 48 那 3 台「名义只读、内层其实走产品写连接」的仪器改成物理只读（mode=ro＋query_only＋当场验一次写被拒），并在容器里真跑：三台全见 RO_SELFTEST=OK、线上库 db/-wal/-shm 三件跑前跑后逐字相等（R276_S2_RC=0），备份目录与线上同源（BAKCHECK_RC=0，Y1 命中本轮备份目录：/tmp/r276_bak_20261004_061723）；顺手第一次量到现网「形状轮里表格占比」5/76＝0.0658。公开两处自己的账：S1 首跑把仪器申报的**带路径**落点读成未申报 ⇒ `R276_S1_RC=2` 坏档留着；S2 首跑走 uv 临时环境卡在拉依赖（python 根本没起来）⇒ 换本机 python 重跑，判据一字未放宽。每轮固定项：GAP_RC=0、DRIFT_RC=0。零产品代码、零模型调用、零真检索、零新用例。
     轮 275（2026-10-04 05:4x–05:5x）：可追溯＋诚实性——把轮 274 那行「线上可达、前置解除」变成读数：只跑内层带 mode=ro/query_only 的 3 台线上只读仪器（前置三件按序：服务器侧备份 `/tmp/r275_bak_20261004_054332` 含 -wal/-shm、供给体检 SUPPLY_RC=0、逐台跑前跑后线上库 sha 逐字相等 `f31d2ff94700…`），结果 **2 绿 1 够不着、不相加成通过率**；绿的两台第一次交出两条线上分母（判读行原样在 `输出/_logs/r275_run2_s1_probe_*.log`），够不着那台的成因是夹具 `输出/_scratch/tmp_r242_live/` 不在盘上、不是线上坏。🔴 顺量出轮 274 分档缺的第二根轴：7 台「要线上通道」里 3 台内层其实用产品 `dm._conn()`（写连接）⇒ 落成新未决 48，本轮没把它们送上线。S2 旧天花板措辞现读 总计=22 处｜已带指针=0 处｜待改口=22 处｜超长行(>2000 字)=1 处，逐处只追加指针（合计追加 20 处｜豁免 2 处，历史读数一字未改，`git diff --numstat` 侧证 20 insertions / 0 deletions）。仪器跑动把 2 条历史日志带回盘上 ⇒ 豁免名单第二次自证过期，按自家闸门指令 现读名单 305 条｜地板 300（从测试源码现读）｜回到盘上 2 条 ['输出/_logs/r243_mark_prevalence.log', '输出/_logs/r243_zero_mark_bucket.log']（判据与地板未放宽）。每轮固定项：`probe_r260_gap_readout.py` GAP_RC=0、`check_cloud_drift.py` DRIFT_RC=0（退出码写进日志体内）。公开一处自己的账：首跑 `run_r275_s1_cloud.py` 因我 R4 写盘归因尺判错（把仪器自己申报的 LOG 算成未申报、把「夹具不在」读成「仪器坏」）判 RC=2，坏档 `输出/_logs/r275_s1_run1.log` 留着。零产品代码、零模型调用、零新用例。
     轮 274（2026-10-04 05:0x–05:5x）：诚实性＋可追溯＋呈现——把「这枚植入造成的红」从**按名字算**换成**因果口径**（该趟红集 − 基线红集，只在基线全绿且值恒等对照不红时才可用）：`输出/scripts/probe_r274_causal_attribution.py` ⇒ CAUSAL_RC=0（权威日志 `输出/_logs/r274_s1_run2.log`；run1 `r274_s1_run1.log` 是我自己的两处尺错、坏档留）。两个分母并列、不相加不互替：面内口径两侧都红 8/12，因果口径 **9/12**（多出来的是 false_memory），「只被面外拦住」2 个键共 fake_title/恒判、false_memory/恒不判、false_memory/恒判 侧，15 条面外承重断言逐条取到盘上 assert 原文。S3 补轮 273 欠的仪器侧（`输出/scripts/probe_r274_instrument_tiers.py` ⇒ TIERS_RC=0，`输出/_logs/r274_s3_run2.log`；run1 TIERS_RC=2 是尺子少一格、坏档留）：轮 270 那 30 台按取数面分档＝零配额 14／要本地服务 8／要线上通道 7／要模型配额 1，只跑零配额档、逐台一次，四态各计各的不相加成通过率＝绿 9｜红 4｜没跑起来 0｜设计态 RC=3 1；跑动窗口实测写盘，未申报变动 0 项，被跟踪库 sha 前后相等。跑动把 3 条历史日志重新生成（r235_doc_line_refs.log、r235_final_gap.log、r242_thin_citation_replay.log），因此触发本仓豁免名单的自证甲：全量 pytest 首跑 PYTEST_RC=1 于 `tests2/test_doc_evidence_paths.py:135` ⇒ 按该闸门自己的处置指令修剪名单（`输出/_scratch/trim_sweep_list_r274.py` TRIM_RC=0，308→305 条、地板 300 现读守住、逐条给写入者归因，判据与地板一条没放宽）。S4 现读：`probe_r260_gap_readout.py` ⇒ GAP_RC=0；`check_cloud_drift.py` ⇒ **DRIFT_RC=0 逐文件一致**（这台仪器自己不打 RC 行，退出码由重定向方写进日志本体，两者同屏才算）——自轮 248 以来第一次线上可达，此前所有「线上分母未测」的前置条件从本轮起解除（改口与未清落点数见 `## 轮 274 追加`）。零产品代码、零配额、零新用例 ⇒ 不走部署、`^G1 pytest=` 权威行不动。
     轮 268（2026-10-04 00:5x–01:2x）：诚实性＋可追溯——把轮 267 那把「零覆盖」尺用到**整个屏面族**（`输出/scripts/probe_r268_screen_family_visibility.py` ⇒ VIS_RC=0，逐值 `输出/_scratch/r268_visibility.json`）：台账里标题含屏面词的开着的未决 14 条（排除未决 46 自身＝元层，NOKEY=0）分桶 **甲 0／乙 4／丙 10／丁 0**⇒ 未决 46 的代价从「一条矛盾没人拦」补全成「整个屏面族没有一条有能咬人的回归层」（乙只是某份 pytest 提过轮号＝上界，丙只是留下过一次性仪器文件名＝不在 pytest 链上）。🔴 跑前公开作废 v27 预登记的那条退化问法（轮 267 已把它量成恒等式，正负对照读成同一个数），换成分层尺并加反退化断言（非空桶 ≥2）＋注入翻面牙（丙→甲、撤销回基线）。🔴 同时公开更正轮 267 的计数措辞：那句「A 族 71 份里读渲染面的 0 份」把**合取**写成了**单侧**——只按标记扫其实有 1 份 `code/yanban/tests2/test_artifact.py`（它自己定义的 Python 函数 `render()`，产 HTML 字符串、不是浏览器渲染面）⇒ 结论不变但那句强度超了它自己的证据；8 处落点已改口，只有 commit `8ab4a4a` 的标题改不了（改历史更坏，已在文档点名）。另公开本轮三处仪器自错（同一族文件 glob 数到 70 而 walk 数到 71、`V2b` 拿合取当单侧比、轮键取标题第一个把未决 43 误判进丁）＋一处预检阶段抓到的边界 bug（末条正文会把整份文件剩余部分吞进去，14 万字）：失败日志 `输出/_logs/r268_s1_visibility_run1.log` 留着。S4 固定项重跑 `输出/scripts/probe_r260_gap_readout.py` ⇒ GAP_RC=0（宽窄两组数仍为 2，未分岔）。零产品代码、零新用例、零配额 ⇒ 不部署、权威行不动。
     轮 267（2026-10-04 00:2x–00:5x）：诚实性＋呈现轴——把轮 266 那道同屏矛盾从「这一格没人拦」量成「没有任何一层看得见」：只读普查 `输出/scripts/probe_r267_contradiction_coverage.py` COV_RC=0（A 族 71 份里「同时提到那两句且读渲染面」的 0 份——轮 268 更正：单侧带标记的有 1 份 `tests2/test_artifact.py`，命中的是它自己定义的 `render()`，产 HTML 字符串不是浏览器面；结论不变；6 份 `.mjs` 仪器全在 pytest 链外，`mentor.py` 没有 DOM/innerText 引用）⇒ 登记未决 46，三条处置交回拍板；另把 390 那一帧的可见性补上〔实测〕（同一支仪器加 `--open-drawer`，延迟帧里两句同时在场 29/30 帧、缺失提示 rect h=36、照片 `docs/screenshots/r267n3_frame_open_390.png` 亲眼看），轮 266 天花板③就地关闭；S4 固定项重跑 GAP_RC=0（宽窄两把键组数都是 2，未分岔）。🔴 公开三处仪器自错并留失败日志：K2 植入 needle 用错（RC=2）、G1 把抽屉权威取在按构造必为 null 的 `boxClientH` 上（RC=2）、argv 解析器吞掉 `--delay` 让「标称 4000」实跑 1800（两张 PNG 作废）⇒ 仪器申报的常数必须与它跑时用的常数同源。零产品代码、零新用例 ⇒ 不部署、权威行不动。
     轮 266（2026-10-04 00:0x–00:2x）：呈现＋诚实性轴——把未决 45 那一帧「清单还没加载」量到屏上：仪器侧用 CDP 拦 `*/companion/memory/*/all` 压 ~1.8s（零产品代码、零新用例、零配额），两档宽度各一趟，「这条不在当前清单里」与「还没有记忆」同屏矛盾已〔实测〕（宽 6/7 帧、窄 14/15 帧），三条处置交回拍板；顺带公开两处仪器自错——F3b 把「窗口内」的权威取在没挂载的 DOM 上（首跑 RC=2），以及 `_frame_` 那张照片其实拍在放行之后（两臂各两张 PNG 逐字节相同才发现，改后两张哈希不再相同）
     轮 252（2026-10-03 06:5x–07:0x）：可追溯/呈现——把未决 38 那格〔未测〕做成反事实检索：`输出/scripts/probe_r252_pc_counterfactual.py` ⇒ COUNTERFACT_RC=0（三份 sqlite backup 副本：基线/治疗/空操作；被跟踪库 sha+mtime 跑前跑后逐字相等；基线逐字复现轮 251 的 (17,58,17,13)；空操作臂面板与基线逐字相同 + 改一个字必判不同）⇒ ①第 1 格换内容 13/17、②机械判「真相关」13/13、③代价面板 58→44 行（14/17 变短、0 变空）；🔴 `输出/scripts/probe_r252b_derived_dup.py` ⇒ DUP_RC=0 实测 17/17 项目面板里 `project_created` 与 `user` 两行互为派生（34/58=0.586 行被覆盖；构造性根因 `dialogue_manager.py:165` `name=user_text[:24]` + `:46` 摘要）⇒ 排掉它**换不来新信息**、只把标签从 [新建项目] 换成 [你说过的话]；未决 38 的收益主张据此收窄，新增未决 39（面板把同一句话以两种出处计成两条，三条处置待拍板）；🔴 另：目标提示词 §1 那条旧「列未决台账」grep 现读只命中 2 行、而台账编号有 36 个（本轮第一版误归因给接棒件，第三刀已改口：接棒件自轮 237 起已是正确形态、无需改）；本轮补跑全量 `pytest -q`（自轮 245 后第一次整跑，日志 `输出/_logs/r252_full_pytest.log`，结果 PYTEST_RC=0、采集数与 `^G1 pytest=` 现读值逐字同形）；零产品代码 ⇒ 不 `sync_cloud`。
     轮 251（2026-10-03 06:3x–06:4x）：可追溯/呈现——面板「各自来自哪里」兑现到标签还是兑现到跳转：`probe_r251_memory_promise.py` MEMPROMISE_RC=0（17 项目 58 行**逐行都有出处标签**、植入一条必被抓；但「看这一条」只覆盖 19/58=0.328，聊天行按设计没有 id ⇒ 申报不判红）；另数到 `project_created` 每项目必现且 13/17 排第 1 ⇒ 登记未决 38，「是否挤掉相关条目」明确记未测；首跑崩在猜的列名，新增 G0d 现读 schema；只读自证＝跑前后被跟踪库 sha+mtime 相等
     轮 250（2026-10-03 06:1x–06:2x）：可追溯轴第三格——面板「参考了 N 条记录」逐条对账到 prompt：`probe_r250_used_memory_reach_v2.py` USED_RC=0（覆盖面 5/5 命中、抽一行必被抓、等价对照不报），文本分岔那型（`.strip()[:160]` vs `[:160]`）实测存在于代码但真库分母为 0 ⇒ 登记未决 37 交拍板；规划阶段只带 `memory_ctx[:400]`（2/5）申报为差异不判缺陷；零产品代码、零调用、无新图，线上仍未测
     轮 249（2026-10-03 05:4x–05:5x UTC+8）：呈现轴第五格——把轮 248 字节层的两型残迹换成屏面实测：默认 CSS 把 B 型折成一格（读者看不出删过角标、但仍留一个游离空格）、A 型仍占一个空格（VIS_RC=0，三源同一行：屏面 innerText/textContent + 库内台账 6 字节 + 起跑门现调 strip_chain 的离线预测）；两次 RC=2 的根因各修一处（夹具文本被产品判成反问轮 ⇒ 新增起跑门 probe_r249_text_gate.py；选择器找不到孙层就 || host 静默回退 ⇒ 改成不回退 + 显式判据腿 V1a），屏面判据一条没放宽；零产品代码 ⇒ 跳过 sync_cloud，云端读数照旧记未测）
     轮 245（2026-10-02 22:5x–23:0x UTC+8，收尾跨到 10-03 上午）：零产品代码的呈现轴首测——本地静态夹具（LLM 走桩、闸门与清洗照跑、三篇桩论文编号全在范围内）把四种引用形态渲到屏上量：只有 `[1]` 是链接（点了出 grounded 面板），`[1, 2, 3]`/`【2】`/《篇名》三格与正文同级且无可点祖先⇒ 未决 32 那句「气泡里点不动」从〔推断〕升成〔实测〕，另抓到 390 窄屏合并形态被折行切成两半（n=1）。仪器事故一处并当场改口：首跑按 DOM 顺序抓输入框抓到别的 `<input>` ⇒ 发送按钮恒 disabled ⇒ 静默不发（RC=2），改成按『与发送按钮同容器』定位并加 R0 前置自证后 RC=0。线上 build 对账本轮够不着（drift RC=2，不判线上坏），本地 dist 新鲜度用 find -newer 现量＝0 个文件更新。
     轮 246（2026-10-03 02:5x–03:0x UTC+8）：零产品代码的呈现轴第二格——新仪器 `输出/scripts/ui_card_anchor_server_r246.py` + `ui_verify_r246_card_anchor.mjs` 量到卡面 0/4 露出编号、切「按被引」后 id→标题绑定不变而 DOM 顺序变、前端「被引 ≥10」一开正文那颗 `#paper-4` 变悬空（点它把别篇的依据面板收掉：宿主 paper-3→null、body −287 字、屏上零解释），并用 `输出/_scratch/diag_r246_fixture_db.py` 把「交付版少一整句」归因到 `clean_deletions={"strip_ungrounded_numbers":46}` 而 `gate_fires` 零开火（未决 31 的第一例字节对）；新登记未决 34/35，处置全部交回拍板。CARDS_RC=0（run3；作废样本 run1 退出码 127、run2 假绿都留档）、ATTRIB_RC=0、两档图亲眼看。🔴 线上 drift 本轮一次现读仍 RC=2（socket 量到 22/8041 握手通而零应用层字节＝本机出不去，不是线上坏），未量线上产物。
     轮 247（2026-10-03 03:3x–03:4x UTC+8）：零产品代码的呈现轴第三格——先把轮 240 那 16 张没看的图逐张看完，再用新仪器 `输出/scripts/ui_table_narrow_server_r247.py` + `ui_verify_r247_table_narrow.mjs` 在现役构建上实测「窄屏表格首列被压成一字一行」（TABLE_RC=3：390 档首列 47.0 px／行盒数 2==字符数 2，注入定宽后回 1；1280 档 64.0 px／1 行）；新登记未决 36，未决 24、34 各挂 ↳；本地库种群为零（22 条助手消息里 ≥2 颗角标的 0 条）⇒ 未决 34/35 的分母只能在云端量，本轮 drift RC=2 未测。
     轮 248（2026-10-03 05:2x–05:3x，呈现轴第四格：机制实测「删掉角标留下什么」——零屏面、零模型调用）：把「删角标留残迹」从看图换成机制实测——形态矩阵 11 例直接跑产品 `strip_chain`（零模型调用），出厂残迹只有 A「空白+句读」与 B「连续空白」两型、由标记前后各一个字符决定（RESIDUE_V2_RC=0，`输出/_logs/r248_residue_matrix_v2run2.log`），两次驳回留档（`..._run2_predictorbug.log` 的二分预测、`..._v2run1_predictorbug.log` 的尾随空白预测——它被 `strip_empty_numbering` 的 rstrip 吃掉，台账两键同时在场就是凭据）；顺带把未决 32 的「四处窄尺」数成**五处**（删除链也看不见合并形态 `[1, 3]`）；本轮零产品代码、零屏面改动 ⇒ 不出图，`check_cloud_drift.py` 按止损没试第四次
     本轮（189 B6②＋部署）逐条的证据与读数都在下面那条采集数权威行的轮 189 段里，此处不抄第二份（抄本必漂）。
     轮 189b（§6 云端伙伴审计线·literature 容器第二次重建）：RC=0｜一次入站 /rpc = 一条 access 记录，且 caller 是我发出去的真实 senderId；`镜像 128011b22771 → df9502580bc0｜状态 Up 1 second`；`新增记录: {'amp_access_yanban-literature.jsonl': 1}`；`最后一条：caller=1.2.156.3088.1.9999.R182CHK.SELFTEST.0001 callee=1.2.156.3088.1.BUPT.BNN2UD.V1R7FH.U8O0NE.05BB`；第 1 次 verify RC=2 → 第 2 次 verify RC=0（第一次是容器刚起 1 秒、端口还没听＝仪器时序，按语义不读成产品结论）。仪器换法（§6 这条线第三次被 SSH 通道咬）：阻塞版把 `docker compose build` 挂在一条 paramiko 通道上等，实测**远端镜像已产出、build 进程也不在了，本地通道仍不返回**——「通道没返回」不等于「远端没做完」。改用 `输出/scripts/partners_rebuild_detached.py resume literature`（只做 up→verify，端口交给 verify 自己扫候选端口，不由我猜），才拿到上面那份读数。 读数全文在 `输出/_scratch/r189c_resume_literature.log`；被通道挂死的那次只剩 `输出/_scratch/r189_partners_literature.log` 的 283 字节头。 B3 验收③ 复跑（轮 189b，补上独立日志）：改主题前后各测一次检索段耗时——改前中位 19464ms（逐对 13812, 26978, 19464）｜改后中位 15380ms（逐对 26701, 15380, 10587）；起跑前置体检活的源 3/4；n=3 只报形状不下「变快/变慢」的结论，且与轮 180 容器里那个 7.66s **不可比**（那段含中文主题英译，本探针按 P2 口径用纯英文主题、一次模型调用都不发）。日志 `输出/_scratch/r189_search_ms.log`，探针 `输出/scripts/probe_search_ms_r184.py`。 植入复跑（轮 189b）：B1 验收③ 3 条各自开火；B2 验收③ 5 条各自开火，日志 `输出/_scratch/r189_replant_basis.log`、`输出/_scratch/r189_replant_cite.log`，两份都 PLANT_RESULT=PASS 且按字节还原自证一致。
     轮 189d（§6 云端伙伴审计线·五个伙伴容器，**未全绿**）：review build/up=0/0 验证 RC=0，port_fail＝build 完但仪器没够到被测端口/模块 ｜ analysis build/up=0/0 验证 RC=0，port_fail＝build 完但仪器没够到被测端口/模块 ｜ experiment build/up=0/0 验证 RC=0，port_fail＝build 完但仪器没够到被测端口/模块 ｜ writing build/up=0/0 验证 RC=0，port_fail＝build 完但仪器没够到被测端口/模块 ｜ mcp-gateway build/up=0/0 验证 RC=2，mod_fail＝build 完但仪器没够到被测端口/模块。仪器缺陷一条（实测不是猜）：批量脚本按 `<svc>_partner` 猜模块名、又假设每个伙伴模块都定义 PORT，实测远端是 `partner_review.py` 这种前缀命名且只有 literature_partner 有 PORT ⇒ 四个服务 build/up 都 rc=0、验证却被我自己的 port_fail 挡在门外；改成从容器 PID 1 的 cmdline 取模块、端口取不到就退回 `docker port`，并用 `resume` 单独补验（逐服务读数 `输出/_scratch/r189d_resume_<svc>.log`，远端批量日志取回 `输出/_scratch/r189d_batch.log`）。§6 要的调用量冻结也落了一份：`输出/scripts/amp_volume_snapshot_r189d.py` 先跑 `wutong_call_volume.py --selfcheck`（不过就不出线上读数），再逐容器现数 `输出/_scratch/r189d_volume_<svc>.log`——**外部桶仍是空**，'未知'那几颗是我自己的自测 senderId，不是平台上的别的智能体。落盘前自查（最高指令第 6 条）：mentor.py 区间 diff 为空、INJECT_FOLLOWUP 仍 False。
     轮 189e（B8「网关与 AIP 从同一份清单取」·口径纠正，未做代码改动）：现读推翻了我上一版的假设——🔴 网关侧**不存在**第二份写死的工具表：`gateway/registry.py:238` 的表来自 `await session.list_tools()`，A2A 上游走 `:227` 的 `skills_to_tool_shells(card.skills)`，目录键统一加 `{ns}__` 前缀（`:265`）⇒ 「单一清单」这个机制在网关侧本来就成立，我要去重的对象根本没影子。真正缺的是**上游指向**：`gateway/config.container.toml` 里 `ns = "yanban"` 的唯一上游是随镜像内置的 `demo_mcp_server.py`，它对外那两颗工具（`literature_search` / `summarize_paper`）返回的是 f-string 拼出来的假条目（该文件 16—30 行），与 2.0 那份清单零关系；`git grep companion.api.tools` 在整个 `code/mcp-aip-gateway` 命中 0（该仓自身 git 树，命令与输出形状都写进了脚本 evidence()）。⇒ B8 这一半记**未做**，不写「已同源」；修法要人拍板（把 2.0 的 `GET /companion/tools` 起成一路 MCP/A2A 上游登记进网关配置，让注册表按发现机制读到，而不是在网关里再抄一份名字）。落盘前自查（最高指令第 6 条）：mentor.py 区间 diff 为空、INJECT_FOLLOWUP 仍 False。回扫二手文档：`docs/TOOLS.md`「谁该读这份表」补了一句实况——`yanban` 这一路今天指着 `demo_mcp_server.py`（假条目），没读这张表；登记成上游仍未做。
     轮 190（U14 读侧回收站·B4 缺口收尾）：写侧 rejected 态早就有，缺的是读侧。后端 `GET /companion/paper/{pid}` 收一颗 `?status=`（`companion/api/router.py:194`→`paper_memory.list_papers:60-71`，status=None 时不过滤、每行带 status/user_feedback）；前端计数**只问后端**（`Companion.tsx` 的 loadExcluded），开关 `已排除 N 篇`、卡片按状态换按钮（rejected→恢复）、回收站条目带「当时写的：理由」与恢复键。用例 7 条 `tests2/test_trash_view.py`（后端 3 + 前端判据 4，含「计数不许从 papers 自己数」的反抄本断言与「本轮没结果也要有入口」）。植入 5 枚 `输出/_scratch/plant_r190_trash.py` ⇒ PLANT_RC=0：基线未植入 RC=0/0 失败，五枚各自红在自己名下那条（RC=1 失败 1 条），按字节还原 sha 一致（90b0db11765c）。CDP 出图 `输出/scripts/ui_verify_r190_trash.mjs` + 夹具 `ui_trash_fixture_server_r190.py`（只桩检索/LLM，闸门与 paper_memory 状态机照跑）⇒ VERIFY_RC=0、21 条判据全绿，图三张 `docs/screenshots/r190_trash_1280.png`／`r190_trash_restored_1280.png`／`r190_trash_390.png`（1280 与 390 都亲眼看过：回收站框、理由回读、恢复后按钮分布、0 篇空态、横向溢出 0）。🔴 仪器自己错过两次、都留了痕：① 首跑把开关（它自己就是那颗 `<button>`）交给「在容器里找按钮」的点法 ⇒ 列表从未展开、10 条判据被一起带红（假红，不是产品红）；② 判据写成「池子 + 回收站 == 3」，而默认名单本来就含 rejected 那几篇 ⇒ 同一行算了两遍。两处都换成「与后端同口径对账」（恢复的那篇在全量名单里 status 变了、全量里 rejected 数 == 回收站条数）后才绿。
     轮 190b（把「排除到底排掉了什么」从读码推断改成实测）：新探针 `输出/scripts/probe_rejected_scope_r190b.py`（复用 r190 夹具桩，零模型调用、不碰线上库）⇒ **RC=0，十个落点全部量到**，读数 `输出/_scratch/r190b_rejected_scope.log`。〔实测〕排序那条**确实**排掉了：被排除的那篇经 `_intent_feedback`+`_attach_reasons` 得 0.05 分、理由含「你之前标过不相关，已降权」，恢复之后回到 0.6 分、那句理由消失（回收站里「恢复 = 重新参与下一轮排序与推荐」这句因此不是装饰）；〔实测〕但结果表默认名单、前端那颗不带 status 的 CSV/RIS/BibTeX 导出、导图料集（`plugins.filter_papers`）、报告可引用清单（`report.citable_papers`）四条**都还含着它**，同一条导出 URL 加 `status=recommended` 就从 3 行变 2 行（后端能力早就有，是前端没传）；再跑一轮不会把状态冲掉（`save_many` 命中同标题只 continue）。🔴 第一版探针有两条判据是我写坏的（不是产品红）：P5 去 mermaid 文本里数标题（导图走关键词分组 + `_safe()` 截断，标题本来不保证逐字出现）⇒ 改成数**喂进去的那批料**；P7 靠「再跑一轮聊天看 recommendation_reason」（夹具桩把 `engine.search_for_intent` 整个换掉，而 `_attach_reasons` 正是它内部 engine.py:439 才调的那一步，桩吃掉了排序 ⇒ 读数只能为空）⇒ 改成绕开检索直接喂同一批料给那两个产品函数。首跑那份坏判据的日志留在 `输出/_scratch/r190b_rejected_scope_run1_badinstrument.log`（RC=3），没删。
     轮 191（U9 记忆清单逐条出处·未决第 4 条收尾）：库里其实一直有出处，缺的是没读——`/memory/{pid}/all` 当初 SELECT 没带 `detail_json`。改法三处且只有一处装配：`episodic_memory.source_label(kind, detail)` 是唯一那张「谁写的」表、router 用它填 `source`、`MemoryPanel.tsx` 每行印「出处：…」；库里查不到的行如实印「无出处记录」，不编一句。〔实测，只读测量 `输出/_scratch/measure_r191_event_detail.py` RC=0〕本地库当日 1161 条里 357 条带 detail，`user_note`/`decision`/`project_created` 三类全空 ⇒ 大多数行现在如实显示「无出处记录」；`episodic_memory.record` 生产调用点为 0，那 105 条 `decision` 是历史/测试遗留。判据 8 条 `tests2/test_memory_source.py`（其中一条断言「标题在 summary 里截到 40 字、出处里必须是全文」，这样它不可能从 summary 抄来）；植入 5 枚 `输出/_scratch/plant_r191_memory_source.py` PLANT_RC=0（编造出处／掉完整标题／掉学生原话／面板不印出处／前端抄一份后端文案，逐枚红在自己名下、按字节还原 sha 一致）；CDP 22 条 `输出/scripts/ui_verify_r191_memory_source.mjs` VERIFY_RC=0——含 tamper：改临时库里那一行的 `detail_json.title`，屏上出处跟着换、还原后跟着回，这才叫「来自库里那一份」而不是写死。图 `docs/screenshots/r191_memory_1280.png`／`r191_memory_no_source_1280.png`／`r191_memory_390.png`。🔴 两处仪器账记在这里：CDP 前三跑的红全是仪器（一条把 \S 当成字面量反斜杠的正则、一条在面板还没读到清单时就判 0 行），改仪器后第 4、5 跑全绿；我自己目视认定「无出处那行被划了删除线」，加判据实测 `strike=none` —— 看错了，判据留下，防下一轮再靠眼睛下结论。🔴 本轮 191b 改口：我上一版把"本轮想起哪几条记忆"写成"没有透到 SSE/前台"，那是没核实现状就下结论——现读
     `_used_memory`（`companion/conversation/dialogue_manager.py:376-380`）随 SSE 发 `used_memory`，
     `Companion.tsx:464` 接住、`:844-852`／`:1383-1387` 渲染成「研伴这轮参考了 N 条记录」且逐条能「不再引用」，
     **召回侧早就透到前台了**。真正还开着的是两处口径不一致：那里的 `source` 只有 kind、没走本轮新加的
     `source_label`，且不带事件 id 所以跳不到面板同一行——见 UNDERMIND_BORROW 未决第 4 条。
     轮 192（套件完整性 + U9 记忆标签口径统一）：两件事都是**先测量、后动手**，测量脚本 `输出/_scratch/measure_r192_kinds_v2.py`／`measure_r192_dup_tests.py`／`measure_r192_dup_span.py` 全 RC=0。〔实测 A〕`tests2/test_dialogue_llm.py` 里 L1155..1689 与 L1750..2284 **逐行相同**（535 行、24 个 `def test_`），Python 让后一份把前一份静默盖住 ⇒ 收集数看不出来（本来只收集一次），所以 `^G1 pytest=` 一路绿着，而文件看上去比实际多一倍覆盖；`git log -S` 查到是「provider 层失败穿到前端」那一轮带进来的。删掉重复块：133 → 109 个 def test_、2440 → 1913 行，删前断言两份逐字节相同、删后断言全文件无重名。〔实测 B〕同文件那条记忆用例直接拿 `db.get_conn()`（进程级单例）写库 = 写进**被 git 跟踪**的 `data/yanban.db`：整套件每跑一次落 7 行，库里累计 756 行、全在 `t-memory-cap` 名下（该项目连 `projects` 表都不在）。改走 tmp_path 之后用 sha256 前后对账：跑 117 条用例（含这条）⇒ 库 `224b7aa01acde81e` / 756 行 / 1200 events **一字未动**。🔴 这条同时把轮 191 那份出处普查的分母打了折：当时数到的 648 条 `user_note` 里 648 条全是这条测试写的，「大多数行显示无出处记录」在**真实数据**上没被证明——登记在下面第二份记忆里。新闸门 2 条 `tests2/test_suite_integrity.py`（重名 def test_ / 写库没重定向 DB_PATH），植入 2 枚 `输出/_scratch/plant_r192_suite_integrity.py` ⇒ PLANT_RC=0（各自红在自己名下、拔除后复跑绿、tests2 目录逐名还原自证）。〔实测 C〕面板同一行里两个口径：`MemoryPanel.tsx` 顶部另有一张 6 键 `KIND_LABEL`，而它下面那句「出处」来自后端 `SOURCE_WHO`——4 个 kind 措辞不一致（前端「意图变化」vs 后端「研伴从你这轮话里抽取」），另外 3 个 kind（commitment/profile_learned/project_created）前端表没覆盖 ⇒ 徽标直接露英文；对话区「研伴这轮参考了 N 条记录」更是打 `[user_note]`。改法：`episodic_memory.SOURCE_TAG` 成为唯一一张表（kind→短标签，认不出退回原始 kind；messages 行按 role 分成「你说过的话」/「研伴说过的话」），清单接口加 `tag`、召回载荷加 `tag`/`event_id`（聊天行 event_id=None，不拿 0 冒充），前端那张表删掉。判据 8 条 `tests2/test_memory_tag_single_source.py`（含**双向对账**：表里的键集合必须等于代码里真写的 kind——它当场咬出我自己抄进来的一颗死条目 `search_error`，那个只在 messages.detail 与 intent.extra 里、events 表 0 行）；植入 8 枚 `输出/_scratch/plant_r192_memory_tag.py` ⇒ PLANT_RC=0（少一个 kind／多一个死 kind／编一句标签／把 user 与 assistant 混成一句／清单不给 tag／聊天行编 event_id=0／前端长回一张表／后端出现第二份表，逐枚红在自己名下、4 个被改文件按字节还原 sha 一致）。CDP `输出/scripts/ui_verify_r192_memory_tag.mjs` 11 条判据 VERIFY_RC=0：屏上 8 行徽标逐行 == 后端 `tag`、已知 kind 露英文 0 处、召回首行渲染成「· [你让我记住] 我导师只认中文核心期刊」且与面板同一句标签、390 档横向溢出 0。图 `docs/screenshots/r192_memory_tag_1280.png`／`r192_recall_tag_1280.png`／`r192_memory_tag_390.png`（三张都亲眼看过：面板徽标已是「阶段切换/你让我记住/意图更新/新建项目」，「新建项目」那行出处如实写「无出处记录」）。🔴 仪器自己错过三次、都留痕：① 第一版测量把前端表按「键带引号」匹配 ⇒ 报「前端覆盖 0 个」（假的，实际 6 个）；② 首跑 CDP 两张图逐字节相同 ⇒ 召回清单在 `<details>` 里默认收起，DOM 读得到但不等于画面上看得见，加了「展开后 offsetParent 非空」这条判据才量到；③ 同一次跑「屏=7 后端=9」是清单只在挂载/刷新时读，仪器该点产品自己给的「刷新」而不是把陈旧快照判成产品缺陷。已知限制：夹具的 tamper 只能改 detail_json 改不了 kind，「库里 kind 换成认不出的值时徽标退回原始 kind」这条界面上没量到，由后端用例覆盖；图上「引擎返回 3 · 入库 0」与橙色「这轮文献检索没成功」仍是夹具桩产物，不是产品读数。落盘前自查（最高指令 6）：mentor.py 未被本轮触碰（`git diff --stat` 里没有它）、`INJECT_FOLLOWUP` 仍 False。     🔴 只把一条**跨轮都会踩**的口径留在最前面：轮 184 量到的检索段 12.6s 与下面轮 180 的 7.66s 不可比
     轮 192c（部署之后的线上真进程读数·只读探针）：本机 CDP 那次验的是**本地夹具**，不是线上那份。新探针 `输出/scripts/probe_cloud_memory_tag_r192c.py` 经 `run_cloud_probe.py` 送进 yanban-leader 容器跑⇒ **PROBE_RC=0，14 条判定全绿**，读数 `输出/_logs/r192c_cloud_tag2.log`。〔实测〕E 认路先比字节：容器里 episodic_memory.py / router.py / dialogue_manager.py 的 sha256 各等于本机提交份（affc76f0… / 50e4e444… / 9e66c6ad…），不等就直接 RC=2 不给读数。〔实测〕P 路由由容器里那份应用自己报（`router.routes`），不靠我猜前缀。〔实测〕H 组：真 HTTP 打 127.0.0.1:8041 的 `/companion/memory/5c86d3bf1c8c/all` ⇒ 200、17 行，每行 `tag` 都等于容器那张表算出来的（不一致 0 行）、已知 kind 的 tag 全部含汉字且不等于英文技术名（泄露 0）；去重读数 6 对：state_change→阶段切换 9、commitment→台账 2、profile_learned→画像 2、intent_updated→意图更新 2、paper_feedback→论文标记 1、project_created→新建项目 1。〔实测〕N 尺子会红：喂未登记的 kind 原样退回自己（证明 tag 是查表不是恒绿）。〔实测〕U 召回侧在容器里那份 `_used_memory`：事件行给 tag+整数 event_id，聊天行给角色翻的 tag 且 event_id=None。〔实测〕R 只读自证：/app/data/yanban.db 的 mtime_ns+size 前后逐位相同（1790803309545562592 / 12414976）。🔴 两处口径记在这里防下一轮踩：① 探针里那颗 llm 装雷**只护得住探针进程**，uvicorn 是另一个进程——所以「那次 GET 没花模型」的证据是 R（库字节没动）+ 该端点只做 SELECT（用例已钉），不是这颗雷，探针头已这样写；② 首跑 RC=1 是我自己写坏仪器（`from companion import llm`，实际是顶层 `/app/llm.py`），那次只跑到 E 就崩、没落任何产品结论，日志留在 `输出/_logs/r192c_cloud_tag.log` 没删。部署链同轮补齐：`mirror_team_repo.py` MIRROR_RC=0（13 新拷贝）→ team-repo push RC=0（HEAD==origin/main）→ `sync_cloud.py` SYNC_RC=0（先备份线上 SQLite 含 WAL，项目数 787→787）→ `check_cloud_drift.py` RC=0 逐文件一致。🔴 drift 首跑虽 RC=0，却带一句 ⚠️「本地 webui 源码比本地 dist 新」——查实 `MemoryPanel.tsx` 08:51 > dist 08:50（提交前那次按字节修 `const byId` 的行没进包）。重跑 `npm run build` RC=0 再同步一次，第二遍 drift 才没有那句警告：**一次 RC=0 的漂移检查也可以在给旧产物背书**，警告行不是装饰。
     轮 193（U9 那颗跳转锚点·实现→用例→植入→全量→出图一条链）：轮 192 留下的「锚点字段到位、跳转交互没做」闭合了。`Companion.tsx` 召回清单里每条带库内 event_id 的行多一颗「看这一条」——聊天行的 event_id 如实是 None，所以这颗按钮按「必须是数字」决定摆不摆，不给点了没反应的假控件；点它同时置 focusId 与切到记忆页。`MemoryPanel.tsx` 收 focusId，**身份只认库里那行 id**（`m.id === focusId` 一处决定 ref／testid／ring 高亮），文本相同是巧合不是同一条——「不再引用」正是按文本挡的，两处口径不许混；命中才 scrollIntoView 到视口中线，清单里没有这一行时不静默：明说「这条不在当前清单里」并给出两种可能（本轮刚产生、或不在最近 40 条之内）。7 条新用例（`tests2/test_memory_focus_link.py`：按钮要有真 event_id、点了要切页、挂载与声明各恰好一处、身份按 id 不按文本、缺目标要说话、这套逻辑只许活在这两个文件、外加一条「源码真读过了」的防空转判据）；7 条植入全红在自己名下、字节还原 sha 一致（`输出/_scratch/plant_r193_focus_link.py`，PLANT_RC=0，正向对照 7 passed）。🔴 植入首跑 FAIL 过一次，红因在植入脚本自己：join 时尾部多带一个换行 ⇒ 锚点形状与实际文件差一个 CRLF，第一次 debug 又从缩进中间切片、打印出假的「命中 1 次」——那是切片不是证据，逐字节量出来才改对。CDP 13 条判据 RC=0（`输出/scripts/ui_verify_r193_memory_focus.mjs`，第 5 跑全绿，日志 `输出/_logs/r193_cdp5.log`）：期望值全部来自面板之外的一次 GET（不拿前端那份 JSON 给自己作证），逐行对上「屏上高亮行的 id == 按钮带的 event_id == 后端那一行」（读数 id=39，换一颗之后 id=34，同一时刻高亮恰好 1 个），高亮是算出来的 boxShadow 而非 none，该行 rect 在视口内（top=524 bottom=608 vh=1505），390 档仍可见且横向溢出 0。🔴 三条仪器账（都在出数之前抓到、都不是产品红）：① 标签页文字带计数（记忆 6／论文 3），按「文字精确等于论文」与严格正则一起 miss ⇒ 改判「当前激活页」（bg-primary-600）在点前点后各量一次；② 390 档没有 tab 栏，可见控件叫「论文·知识库」，我照大屏的假设点了「收起面板」⇒ 自己把面板收掉，判据读到的那片空是仪器造的；③ 一次 find 不过滤会命中隐藏的重复同名节点 ⇒ 一律加 offsetParent 非空。两张图亲眼看过（最高指令 8）：`docs/screenshots/r193_focus_1280.png`（236,573 B：「研伴这轮参考了 4 条记录」下两颗「看这一条」、记忆页为激活态、被点那条带 ring 高亮）、`docs/screenshots/r193_focus_390.png`（52,116 B：抽屉拉开、横向溢出 0，两图字节不同）。🔴 天花板两条：一、取证仍是本地夹具（检索与 LLM 是桩）⇒ 目视证明的是「跳转与高亮指着同一行」这条契约，不证明线上召回质量；二、面板清单只取最近 40 条，跳的那条不在这 40 条内时走那句「不在当前清单里」——这是现状不是缺陷，但「点了看不到」的体验还开着。落盘前自查（最高指令 6）：`git diff companion/conversation/mentor.py` 为空（0 行）、`dialogue_manager.py:25` 的 INJECT_FOLLOWUP 仍 False。同轮部署链（上面那段写完**之后**跑的，逐条现读）：`mirror_team_repo.py` MIRROR_RC=0（842 个文件：新拷 7、已相同 835、多余 0）→ team-repo push RC=0 且 HEAD==origin/main → `sync_cloud.py` SYNC_RC=0（第一步就把线上 SQLite 连 WAL 备份下来，之后探活 200、六路伙伴全在、项目数对账 787→787，日志 `输出/_logs/r193_sync.log`）→ `check_cloud_drift.py` DRIFT_RC=0「逐文件一致」，且这次警告行（⚠）计数为 0——对照轮 192c 那次「RC=0 仍带 ⚠️」：本轮 `webui/src` 两颗 .tsx 是 09:25、dist 是 09:27，产物不比源码旧，所以那次的教训这次没有复现（日志 `输出/_logs/r193_drift.log`）→ `mirror_ops.py` OPS_RC=0（工务收录 331：新拷 1、已相同 329、拒收 1 且属**已声明**排除项，ops/ 目标树 G5 复扫零命中，日志 `输出/_logs/r193_ops.log`）。🔴 一条只在同步日志里看得见、与本轮改动无关的实况：重启前后容器都返回过旧哈希件 `/assets/index-CwgxErXd.js` 200——线上 dist 留着历次构建的全部哈希件（漂移检查自己就写明「线上多出的是旧哈希件，index.html 只有一份，认当下这份」），所以那格 200 只说明**还有用户握着旧 index.html**，不说明新包没上去（新包已逐文件对上）。这格留在这里当下次有人问「线上怎么还是老界面」时的第一落点。
     轮 194（§6 云端伙伴审计线·**口径纠正**，零新代码、零新线上动作）：现读把上一场那句「未全绿」纠正成实况。证据是**已经落盘的那批 resume 日志**（轮 189d 补验时留下的，我当时只点了文件名、没把读数收进结论里）：`输出/_scratch/r189c_resume_literature.log` 与 `r189d_resume_{review,analysis,experiment,writing}.log` **五份末端都是「判读：RC=0｜一次入站调用 = 一条记录，且记的是真实调用方」**——上一版把它写成 「port_fail＝build 完但仪器没够到被测端口/模块」，那是**修仪器之前那份批量脚本**的读数，改成从容器 PID 1 的 cmdline 取模块、端口取不到退回 `docker port` 之后，四路都拿到了 RC=0。🔴 唯一那份红是 `r189d_resume_mcp-gateway.log` 的 RC=2（没有任何候选端口在听），而它**不该被算成一次失败**：本机 grep 证到 `add_audited_rpc_router` 只出现在 `partner_base.py:42`、`partner_base.py:188`（四个研枢 partner 经它）与 `literature_partner.py:182,184`——`code/mcp-aip-gateway` 整仓对 `partner_base`／`add_audited_rpc_router`／AMP 计数零命中，所以网关那一路**按构造就没有会计数的 /rpc**，我那台仪器去打它的端口本来就打不到东西；`wutong_call_volume.py` 那份冻结也没有 mcp-gateway 的逐容器文件（只有五路 partner 加 selfcheck）。⇒ §6 这条线今天的实况：五路伙伴容器的入站调用可审计性**已验证**（RC=0），mcp-gateway 的调用量若要数，缺的是**给它另接一条计数通道**（那是网关侧的活，在 `code/yanban` 之外，本轮不动，登记未决）。🔴 与 B8③ 的关系要说清、不许顺手合并：B8③ 要的是「拿 2.0 工具表里一颗命名工具从外部真调一次并留下 `amp_access_*`」，它的前置（入站会计数）这轮确认成立，但**网关/AIP 侧改成读那份表**与**公网域名侧的路由**两处仍未接，所以 B8③ 保持未做，不因这条线变绿而升格。🔴 §6 第三条（时延串行）同一轮拆成两半，两条都是现读代码不是推测：一、「把首字押在完整份计划上」这半**已经落过**——`mentor.py:1010 plan_prefix` 流式读规划、actions 一闭合就收手，流式入口 `ask_stream`（`mentor.py:1058`）走的就是它，函数注释里留着当初的动机读数（规划调用 19.8s、正文首字 0.7s）；找那次提交用 `git -C code/yanban log -S 'async def plan_prefix' -- companion/conversation/mentor.py`（提交号不抄进本文档，会漂）。二、「检索 ∥ 规划」按构造**不可行**：`plan_prompt` 在 `mentor.py:450` 就把论文块喂进规划，`normalize_plan` 在 `:534-535` 只接受 `1 <= i <= n_papers` 的 evidence 编号——并发会让编号指向一份还不存在的清单，正是 §6 自己划的那条红线。⇒ §6 原文里那两个数（检索 7.66s、规划 9.76s）是轮 180 时代的读数，今天剩下的依赖链「检索 → 规划 actions → 正文」是**必要串行**；还能不能再省，只有一个办法回答：拿现成的 `输出/scripts/probe_stream_latency_split.py`（按 SSE 的 id+status 分桶、自带 `--selfcheck` 手算样例，不新造指标）跑一次**当前**分段中位。本轮**未跑** ⇒ 这条记未测，登记在未决里，不拿旧数当现状。🔴 另补一条**不靠漂移脚本**的外部对账（本轮现跑）：从公网直接 GET `http://47.114.38.125:8041/` ⇒ 200、1,403 B、text/html，里面引用的 bundle 名是 `/assets/index-Chue41Wf.js`——与本机 `webui/dist/index.html` 所引用那颗哈希逐字符相同（那颗 bundle 里就装着本轮两颗新串与 data-event-id，已在 dist 上 grep 命中）；同场 `GET /companion/tools` ⇒ 200、application/json、8,079 B。⇒ 「线上给外部的那份就是本地这份」这件事，除 `check_cloud_drift.py` 的逐文件比对之外，从外面也拿到了一次同向证据。落盘前自查（最高指令 6）：`git diff companion/conversation/mentor.py` 为空、`dialogue_manager.py:25` 的 INJECT_FOLLOWUP 仍 False（本轮没碰代码，这条是照例复核）。
     轮 235（形状回合第三批 n=8 的读数 + 一条机制缺陷·零产品代码）：屏面接住 4/8（逐样本 LIVE_RC 现读 `输出/_logs/r235_tally.log`），四个红样本按硬键分两型：顶到上限仍不收敛累计 4/24（未决 23）、交付的那一版没过量尺累计 2/24（新登记未决 25）；三条读数 GAP_RC=0、GAPR3_RC=0、DVG_RC=0，未决 21 的只读测量 REF_RC=0。
     轮 236（只读测量·抓到提示词与形状闸门对冲）：计划字段复读占比现网形状轮 10/57、全体 10/80（ECHO_RC=0，`输出/_logs/r236_plan_echo.log`）；登记未决 27，三条处置交回拍板；本轮零产品代码 ⇒ 不部署。
     轮 237（二手文档回扫·仪器上线＋现役接棒件换版·零产品代码）：新仪器 `输出/scripts/probe_r237_doc_drift.py` 第一次给 `输出/` 这一层做判据（改前 DRIFT_RC=3 抓到四条，其中 §1 那条「现读未决台账」的 grep 在 25 条台账里只取到 1 行）；现役接棒件换到轮 237 那份并逐条改口，旧那份首行打「已归档」；新登记未决 28（归档层的过期路径要不要修，两选一）与未决 29（yanban README 还是 1.0 门面并抄着基准数）。读数 `输出/_logs/r237_doc_drift_before.log`、`输出/_logs/r237_doc_drift_after.log`；逐轮细节看 `docs/UNDERMIND_BORROW.md` 的轮 237 节，此处不抄第二份。
     轮 238（第四批 n=8 的预登记读数 + 屏面尺把呈现条数进了正文·零产品代码）：预登记那一批跑完（驱动 `输出/_scratch/run_r238_batch.py`，判读行跑前写死）⇒ `输出/_logs/r238_tally.log` 8 个样本全有效、屏面判红 3 个；分型按硬键：第 2 型 +2 例（pid 30da1d14／fbd8c298，`probe_r234_attrib_key.py` 各 RC=0）⇒ 累计 6/32，第 3 型 +1 例（pid a4b4be96，同仪器 RC=3 而「K3 窗口对齐：True」，`probe_r238_delivered_vs_gate.py` DVG_RC=0 三个红样本的库里正文全判 over_shape）⇒ 累计 3/32；A3 那条处置**不执行**（轮 235 已连同未决 25 交回拍板，本轮没有新授权）。本轮最大的一条缺陷在仪器自己身上：`ui_verify_r210_shape_live.mjs` 把折叠条与提示条数进了正文，7/8 个样本各 +1 句／+39 字（`输出/_logs/r238_ruler_inflation.log` RULER_RC=0），而 S3 上界恰好 ≤2 句 ⇒「两句正文」会被判成红；改成按 DOM 定位两条非正文、在 Node 侧用同一把尺剥掉再数，S3 同屏印新旧两把尺（`输出/_logs/r238v_instrument_after_fix.log` V_RC=0：正文 1 句／34 字 vs 整气泡 2 句／73 字，两张图亲眼看过）。过去三批回算（`输出/_logs/r238_rescore_past_batches.log` RESCORE_RC=0）：可重算 22/24、旧尺 6 红 → 剥条后 6 红、翻转集 0 ⇒ 未决 23/25 的计数不动。负控三枚变异体各自红在预检（RC=2、零模型调用）、等价改写不红、按字节还原自证（`输出/_logs/r238_plant_ruler_strip.log` PLANT_RC=0）；顺带修掉仪器红路径自己一条：预检原先在 `spawn(EDGE)` 之后，红时 node 在 Windows abort（0xC0000409）拿不到退出码 2 ⇒ 两台纯字符串预检搬到开浏览器之前。另登记一条仪器上限未修：S2 数的容器（最后一个 `.justify-start` 行，本轮 285 字）与 S3 数的容器（答案气泡，73 字）不是同一个。未决 21 的分诊一并落地：现役 0／历史 12／拿不准 2。本轮零产品代码 ⇒ 不走部署，镜像 + `mirror_ops` + push 照跑。
     轮 239（2026-10-02）：撤回轮 238 那句写错的机制（S2/S3 其实是同一个选择器）；只读量出「同一趟里 S2 读数 8/8 不等于交付版读数」（第一版判据被驳回 ⇒ ROWID_RC=3，收窄后 ROWID2_RC=0）；S2 的完成判据改成等『新长出的那一行』稳定并移到 post.ready 之后，新增 S2b 同行断言；夹具补到 6 条后植入 PLANT_RC=0（第一版放过一枚变异）；线上两条：一条崩在改名留下的孤儿引用、一条 LIVE_RC=0；新增未决 30（红路径分流未执行过）。
     轮 241（2026-10-02）：新只读回放探针 `输出/scripts/probe_r241_delivered_vs_honesty.py` HON_RC=0——最近两批共 16 轮的**交付版**经产品自己的 `mentor.violations` 现判，`fake_title`／`multi_question`／`false_memory` 三条 0/16 违规（false_memory 适用范围经 `dialogue_manager.py:170/171` 的顺序核实为 16/16）；J5 那格里 `over_shape` 台账记过 16 行、交付版仍红 3 行且 pid 与轮 238 屏面红三条逐一对上（第 2 条独立通道，两把尺不共用判据），三条 rounds 全==2＝交回的正是没量过那一版 ⇒ 未决 25 首次拿到「没量过且确实有害」的线上证据；诚实性那 0 例不许读成闸门效能（循环后还有 `strip_chain`/`rewrite_false_memory` 两道兜底，读数同形）⇒ 新登记未决 31，两条处置交回拍板；本轮零产品代码 ⇒ 不 sync_cloud、权威行不动。
     轮 244（2026-10-02 22:0x–22:3x UTC+8）：零产品代码的只读测量轮——`probe_r244_zero_mark_mechanism.py`（MECH_RC=0）把轮 243 那 46 行「交付轮有依据却零角标」按机制拆开：**37 行带着闸门认得的《篇名》痕迹**（36 行名字出自本项目论文集）、真·两把尺都读不到的只有 9/46；于是上一轮那句读法被我自己收窄（轮 242 那条『先问尺子认不认得 X 的形态』在全库尺子上复现）。`probe_r244_renumber_eats_marks.py`（REN_RC=0）排掉「renumber 悄悄删号」与「删除链吃掉痕迹」两条候选（真删会记账，线上那行是**空字典**＝一条没删），把 id=2679 那格『台账说第二轮不薄、盘上却零痕迹』钉到未决 25 那一型（第 3 型，可追溯轴第一例 n=1）。台账可见性按记账上线日现分档：44/46 行早于它 ⇒「没台账」不许读成「没记账」。仪器改法三处（分辨力判据换成常量+方向+噪声地板、布尔腿拆「键在」/「字数」、主机制腿换成纯文本『无痕迹』），三版作废跑批留盘当负样本。)
     轮 243（2026-10-02 13:2x–13:4x UTC+8）：零产品代码的只读测量轮——两支宽尺探针（PREV_RC=0 / BUCKET_RC=0，库 mode=ro）把「有依据却整篇零角标」从项目级 0.420 收到轮级主格 46/273＝0.168，登记未决 33；合并形态自然流量 0/392＝0.000（唯一一例是轮 242 自造批量）⇒ 未决 32 有分母了；仪器侧三处返修：代理尺 wants/shape 没分辨力判过 RC=3、上传前本地 compile 护栏（负控 GUARD_RC=0）、打印里一处写死断言改成现算
     轮 242（2026-10-02 12:4x–13:0x UTC+8）：带检索交付轮 n=8 落档——SEARCHLIVE_RC=0（有效 8/8、悬空角标 0、编造标题 0）、DBRESP_RC=0（交付版措辞授权）、MARKFORMS_RC=0（换版角标尺：旧尺盲区 1/8、四处产品解析器只认单号）、THIN_RC=3（s2 三源同一格）；新登记未决 32（合并形态角标），未决 25/31 各推一句；零产品代码 ⇒ 跳过 sync_cloud
     轮 240（2026-10-02）：第五批 n=8（改尺后第一批）跑完 ⇒ 屏面判红 0/8，逐样本 LIVE_RC 现读 `输出/_logs/r240_tally.log`；新只读对账探针 `输出/scripts/probe_r240_screen_vs_db.py` SCREENDB_RC=0 证明这 8 条绿不是「量在截断的中间态上」（6 条库里字数==屏面正文字数、2 条表格在 +20 松弛内，8/8 交付版 `mentor.over_shape`=False）；V5 第一次单列「闸门为形状开火 8/8、顶到上限 3/8」；分栏规则：尺版本变了就不与那 32 个样本合并成一个率；未决 23/24/25/30 各推一句，处置仍全部交回拍板；本轮零产品代码 ⇒ 不 sync_cloud、权威行不动。
     🔴 本块 195—234 曾断更（那 40 轮没留逐轮行；不回填＝不凭记忆编读数），轮 235 起已续写两行 ⇒「本轮做了什么」现读块内最后一行 `     轮 NNN`；是否把每轮一行定成收尾硬格见未决 26。
       （源数与是否含英译两处都不同）；以后拿时延做判断之前先核对这两项。
     旧一轮 轮 180—180d（2026-09-30 13:1x–14:2x，时延第一次被拆成段；顺手把"看不见"的对比度量出来并修到合格）——下面 ①—⑤ 全部属于轮 180，不属于轮 184：
     ① `probe_stream_latency_split.py`（g185b，n=9，走产品流式路径）把 TTFB 拆开：
       **准备 0.21s（1%）｜检索 7.66s（41%）｜规划到首字 9.76s（52%）**，TTFB 中位 18.68s、整段 46.95s。
       ⇒ 轮 93 那句"慢在链路结构还是这一场运气"有了答案：**结构**（A7 判线 ≥15s 命中），
       而且首字之前的钱全花在"检索 + 规划"两段串行上，抽取与记忆只占 1%（不是嫌疑）。
     ② 新闸门台账 `intent.extra["gate_fires"]`（`mentor.note_gates`）当场兑现：9/9 有记录、
       3/9 被退回重采样，**开过火的收尾中位 41.1s vs 没开火 2.42s**（分母 3 与 6 ⇒ 只作方向性对照）。
       规则计数 `no_quantity 3 / no_citation 3 / too_long 1 / fake_title 1`；
       同场正文中位 895 字，而简报的上限是 700（内联论文时放宽到 850，`companion/conversation/mentor.py` 里 `SYSTEM` 第 5 条那句长度要求）实测分布（同一份证据离线重算，零模型调用）：**9/9 超 700、8/9 超 850、1/9 超 1200**⇒ 简报那两档实际都不生效，闸门只咬到 1/9，中间 350 字地带无人管。
       🔴 轮 180e 更正本行首版（原写「超简报 450—700」，漏看了那句 850）：站得住的是**两个上限没有同源关系**——模型被告知 850，闸门 `too_long` 判的是 1200（同文件 146 行）；把闸门线压到与简报一致会立刻增加重采样 ⇒ 先量代价再动。
     ③ 交互侧欠账还上：`ui_contrast_r180.mjs`（WCAG AA 4.5:1，自检用三组手算对 21.00/4.48 不过/4.54 过）
       第一份线上读数 **45 处可打分文本里 24 处不合格（1.47—2.54:1）**——全是 gray-300/400 当次要文字。
       两遍修完（97 处改 500 + 5 处 gray-100 底上改 600），复测三档 0 不合格、最低 4.63，并亲自看了图。
     ④ 仪器自纠两处（都在出数之前抓到，没让假读数出门）：祖先链透明时**不许默认白底**（改成"底色取不到"另计），
       以及档位之间必须在**应用自己的 origin** 上清主题偏好（首版"亮色档"其实量在暗色上）；
       另记一条结构性事实：暗色主题是全局 `filter: invert(0.94) hue-rotate(180deg)`（`webui/src/index.css:163`），
       **computed 色 ≠ 渲染色** ⇒ 暗色档的数值要像素采样才作数，本轮只对亮色（默认）主题下结论。
     ⑤ 更正两条旧记录：轮 88/90 的"规划不吃 papers"错（`mentor.plan_prompt` 里 `cand = papers_block(...)` 那两行 收了论文块，
       依赖是 `evidence` 编号与标题引用两处）；"arXiv 恒 406 / 只有 2/4 源可用"是档口读数，
       本轮云端体检实测 **3/4 活**（arXiv 1312ms 回 3 条）——供给要现量，别引用任何一天的数。
     ⑥ 顺手修掉一处深链语义不一致：`?dark=0` 以前压不过已存的 `yanban-dark=1`（`App.tsx` 里是 `||`），分享"浅色"链接的人自己先掉进暗色。改成 **URL 显式给值就以 URL 为准**，与同一份文件里 `page` 参数的既有语义对齐。冲突用例两向前后各跑一次（`输出/_scratch/diag_dark_r180.mjs`）：修前 stored=1 + `?dark=0` ⇒ 仍是 dark（🔴），修后 ⇒ 浅色 ✓，另一向 `?dark=1` 两版都 ✓。🔴 一处未决：这么改之后 URL 会**覆写**存储里的偏好（实测 stored 从 1 变 0）——如果更想要"偏好优先、深链只影响这一次"，得改成不落盘，那要人判一次。
     ⑦ 🔴 本轮收尾派了一次**只读独立评审**，它抓到三条 P1，全部已修：(a) 我写进文档的对比度比值是手算抄错的（真值 4.83/4.63/6.87，我写 5.33/5.05/7.87——而仪器自己打出的最低 4.63 与真值逐位吻合，说明尺子对、抄本错）；(b) 三处 chip 没写自己的文字色、继承父级 gray-500 压 gray-100 = 4.39:1（`Companion.tsx` 矩阵自定义列、`ToolsPanel.tsx` 译入/译出方向键）——**我的对比度仪器只量得到首屏渲染面**，交互之后才出现的面它看不见，所以「三档 0 不合格」这句话的适用范围要写清；(c) 五处 `mentor.py:433-435` 这类**行号引用在我自己加代码之后就失效了**（真位置在 450—452），已全部改成不漂的符号指针（`mentor.plan_prompt` 里 `cand = papers_block(...)` 那两行）。另记一条未修的 P2 盲区：`repair()` 不在「用户停止生成」与「LLMError 降级」两条分支上，那两种情况没有 `gate_fires` 记录 ⇒ 台账的口径是「走到 repair 的轮次」，不是「所有轮次」。
     上一轮 轮 179（2026-09-30 12:2x–12:4x，H4 的堵点被量成"料不对"而不是"抽取器不行"；顺手修掉它暴露的一个真缺陷）
     ① 先做分解而不是先改代码：`probe_pool_readiness_local.py` 复跑中文池 352 条 ⇒
       放行 12、`ready_for_search` 8、confidence 直方图 **0.25—0.52 档 27 条**、<0.25 档 75 条、
       **一个槽位都没填上 242 条**；缺得最多的五个槽位全是 `user_background.*_level` /
       `research_constraints.compute` / `paper_preferences.*` —— 学生第一句话本来就不会说这些。
     ② 🔴 结论与队列里那条"抬放行率"的设想相反：**这批料撑不起 POOL_MIN=46**，
       242/352 是"没在讲研究处境"的评论（考研吐槽、组会经验），任何抽取器都救不了；
       能靠抽取器动的只有那 27 条 near-miss，全捞过来也只有 39 条 < 46。
       ⇒ 不降放行线（那是把垃圾主题送去检索）、不硬加模板（轮 152 量过代价：
       `(在)做 X$`/`熟悉 X` 会捞回 '项目了'/'环境'/'实验室的服务器'）。
       要真做 H4 得**换料**：去采"带着研究处境说话"的中文原话，而不是再跑一场普查。
     ③ 但普查顺手暴露一个**真缺陷**：`课题是否有意义` 被窗口切成 **'否有意义'** 当主题送去检索
       （`diag_near_miss.py` 逐条摊出来才看见）。按 TDD 走：先把三条**构造**负例进夹具
       （🔴 不粘真人原话——料池许可是"仅本地离线评测"，粘进受镜像跟踪的夹具文件就是外发），
       语料仪器当场红在 1/27 误捕、RC=2「不许用误捕换覆盖」；再在 `extractor._topic_ok`
       加一条按语义类的残渣判据（以 是否/会不会/能不能/有没有/是不是 开头），
       复跑 T2 误捕 **0/27**、T1 覆盖 **14/16 不变**。
     ④ 收紧的同时钉一条"不该红的照旧绿"：`不确定性量化`、`没有标注的数据集`、`不可靠通信下的感知`
       必须仍被放行（`^不`/`^没` 故意**不收**进残渣表）。
       已知窄处写进用例注释：`^否` 是前缀判，真以"否"开头的术语会一起被拦——
       352 条里没见过这种词，等真出现再按词表放行，不现在猜。
     ⑤ 顺手清掉自己写坏的两处：把判据塞进 `if ... \` 反斜杠续行里（Python 语法当场炸，
       `py_compile` 抓到）；Edit 时把相邻函数的 `def` 行覆盖掉（跑测试才抓到——
       教训：**改完相邻代码要重读那一段**，别信"替换成功"）。
     ⑥ 新用例 4 条（1 条判据 + 3 条 parametrize 负例）；G1 见 ^G1 pytest= 权威行。
  上一轮 轮 178（2026-09-30 11:3x–11:5x，g183 把轮 174 开在**写路径**上的桥撤掉；顺带证伪评审清单里一条）
     ① 先承认对照写错了：g183 首跑要求"换一批不相干论文集时，经桥改指必须恒 0"，
       结果 5/8 份"失败"。逐字想过机制才知道这条把两件事混成一件事——同一产品里的报告主题本来就近
       （钓鱼检测↔图神经网络），错配池里也可能**真的**有一篇撑得住某句话，那种改指字面尺碰上同样的
       词重合一样会做。恒 0 量的是我的假设，不是桥。改成**同一份错配池两侧都跑**再比。
     ② g183 复跑（8 份线上中文报告，只读）：错配池上 Σ字面改指 6、Σ经桥 **12**，3/8 份变多，
       最坏一份 3→7。多出来的那些"依据"只由翻出来的通用研究词撑住 ⇒ **桥确实在制造改指**，
       而改指是改写学生看见的出处，判错方向不可接受 ⇒ 撤回轮 174 开在写路径上的两处
       （`clean_report_with_ledger` 的 `bilingual=True`、反证闸门的三处 coverage）。
     ③ 为什么 P6 没挡住这件事（必须写清，否则下一场还会拿它当护身符）：P6 量的是
       "整份报告的覆盖率会不会随池序轮转塌陷"（0.743→0.128，塌了）；而改指动的正是
       **被引那篇得分 0** 的那批句子——那时桥找的是"池里任何一篇"，覆盖率的判别力管不到它。
       一条特异性证据只覆盖它测过的那个动作。
     ④ 保留的：`/cite/context`（只展示依据片段，不改写）与所有**显式声明** `bilingual=True` 的
       只读读数；`renumber_citations(..., bilingual=)` 这个开关本身留着——撤的是产品里的调用点，
       不是能力，能力没了下次复测就得重写一份尺子（那才是真的对不上账）。
       代价照实说：撤回后报告侧那 25.9% 的中文句子在改指这一环又看不见了，这是**明知有代价的选择**，
       因为"错改出处"比"漏改"更坏。
     ⑤ 判据跟着翻案：`test_report_bridge.py` 整份重写（10 条：写路径必须字面／不许再出现 gloss_map／
       两侧同一把字面尺／桥的能力仍在且只读侧在用／消费者清单逐文件点名），
       并删掉 `test_bilingual_gloss.py` 里那条与新清单同义的旧判据（留两份迟早各说一套——
       本轮它就漂了一次：还写着 report.py 有两处调用）。
       扫描型判据一律先剥注释再比（`code_only`）：这轮第二次栽在"注释里举的旧形状"上。
     ⑥ 评审清单里那条"artifact 在流式路径恒空"**被证伪**：`test_stream_plan_gates.py` 新增一条
       走 `plan_prefix` 桩 + 真流式链路，台账里 artifact 与 situation 都是计划原值。
       同时它也暴露"流式路径其实不写台账"是假象——第一次跑没写，是因为夹具那句短消息停在
       CLARIFY（没到出计划的态），不是产品缺陷；换成 DELIVER 情境就写。
     ⑦ 轮 177b 顺带补上 320px 一档：跟进卡整块在视口内（top 164／bottom 535／vh 700）、
       横向溢出 0、卡上 8 颗按钮没有一颗小于 24×24；暗色对比度 4.5:1 **仍未量**（→ 轮 180b/180c 已量并修，见下面 clock 第③条）。
     ⑧ G1 见 ^G1 pytest= 权威行。g183 两份 raw 冻结在 `docs/evidence/g183_*`。
  上一轮 轮 177（2026-09-30 10:0x–10:4x，g181 把"把清单端进提示词"这一腿判成不留下，于是按自家判线关掉它）
     ① 读数（40 对 = 32 resume + 8 offtopic，两臂各两轮真调用，沙箱 DB，build = 轮 173 之后）：
       S1 哨兵绿（B 臂 ctx 最小 205 字／A 臂最大 0）；
       S3 主判据 跟进率 B 18/32=56.2% vs A 17/32=53.1% ⇒ 差 **+3.1pp**、CI [-21.9,+28.1]、
         不一致对 7:6、符号检验 p=0.500 ⇒ **收益未证明**（n=32 本来就只分辨得了 30pp 级）；
       S4 特异性对照 B 37.5% vs A 37.5%（差 +0.0pp）⇒ g176 那条"转向时也更爱扯清单"（+25pp）这次没有；
       S5 冒领 A 2／B 0；S6 闸门开火总数 **A 16／B 23**；描述量：平均耗时 A 50.9s／B 50.6s，
         平均字数 A 403／B 334。
     ② 处置：按预登记的 S6 判线（"B 明显更高 ⇒ 不留下"，仪器自己印的 RC=1），
       把 `followup_ctx` 注入**默认关掉**（`dialogue_manager.INJECT_FOLLOWUP = False`）。
       没关掉的三件：台账照记、学生一句话/按钮照结、跟进卡照旧显示——这三件没有测到伤害；
       也没关掉 `open_items`：**false_completion 那道硬闸门靠它才知道"这句是不是在替学生宣布完成"**，
       专门配了一条用例钉"关掉注入不许顺手关掉闸门"。
     ③ 🔴 仪器自己的一个第二份抄本被这次读数抓出来：探针里 `premature_claims` 是自己抄的一份
       （整条回复 ±14 字窗口、**没有**"按句切"与"问句不算冒领"的收窄），
       所以 S5 量的量与闸门执行的量不是同一个——A 那 2 条"冒领"在闸门眼里 `viol=[]`。
       改成直接调产品那一份（删掉抄本与 CLAIM_RE），`--selfcheck` T1—T20 在同场复跑仍全绿。
       g181 的 S5 因此只能读成"宽尺下 A 2／B 0"，不能读成"闸门放过了 2 条"。
     ④ 一条诚实的限制：S3 的 +3.1pp 在 n=32 上不可能分辨（要判 10pp 级需 n≈76，
       而现有题池只有 40 对 ⇒ 扩样本得先新写 36 对情境，本轮没做）；
       "注入不留下"是**按 S6 的预登记判线**下的结论，不是因为"没测到收益"就顺手否定收益。
     ⑤ 上一轮遗留的读数：g180 的 P6（经桥尺轮转 0.743→0.128）与 25.9% 占比已冻结进
       `docs/evidence/g179_*.txt`、`g180_*.txt`；g181 的 raw 在 `docs/evidence/g181_followup_ab_raw.txt`。
     ⑥ 新用例 4 条（含改口后的两条方向）；G1 见 ^G1 pytest= 权威行。
  上一轮 轮 176（2026-09-30 08:5x–09:2x，独立评审对 172—174 的复查：一条 P0 是我自己把口径说大了；
       176b 又把"接了监听"接成了"接对对象"）
     ① 🔴 P0（文档口径，不是代码）：轮 174 的提交信息与 §4 写着"报告侧 coverage 自本 build 起
       是经桥口径"。按行读代码：经桥的只有**闸门内部**三处 coverage 与机械改指；
       面向学生与读数的 `router.py:647`、`artifact.py:364`、`refine.py:53,59,98`、`evidence.py:231`
       一把都没换。已把两处文档改口为"闸门换了尺，读数没换"，并写明两把尺并存的后果
       （程序可能把角标改指到"经桥才接得住"的那一篇，而面板上仍显示"没依据"——是**低估**不是高估，
       方向安全但不一致）。旧读数 g68/g92/g160 与**面板现在显示的数**同尺，仍然可比。
     ② P1（真缺陷）：`cited_ok`（"模型自己把局限句的编号挂上了吗"）以前在**清洗之后**的句子上判，
       而 `clean_report` 里含机械改指 ⇒ 模型挂错、程序替它改对 ⇒ 闸门给自己发合格章。
       改成看清洗前的 `raw_sentence`，并配一条行为用例（夹具喂 [3]，实测程序确实会挪到 [1]）。
     ③ P1（真缺陷）：新写那句的桥词以前还按 `needs_gloss(sentence)` 逐句放行——提示词要求那句
       逐字照抄英文词，中文常不足 20 字 ⇒ `cov_new` 是混合尺却与经桥的 `cov_old` 比大小
       （评审实测同一句缺键 0.0、有键 0.333）。改成整份开了桥这句就跟着开。
     ④ P1（仪器自欺）：`test_counter_evidence` 的成本断言"5 批"组成是我编的——桩返回 `{"items": []}`
       ⇒ 全程 `gm={}`，那条"新句补一批"的代码在 18 条用例里执行 0 次（评审用 `inspect.stack` 归因到
       真实三处调用点）。本轮改法：桩换成**会返真词**的一份（词面取自被引那篇摘要），
       于是桥确实进了判定；成本断言从单边 `≤5` 改成**双向区间**（上限防失控、下限防"根本没调桥"
       被读成省钱），区间的具体上下界与每批来源只写在那条断言的注释里，文档不抄第二份。另外在 `test_report_bridge.py` 用 `gloss_used`
       钉住"表非空 ≠ 用上了"。
     ⑤ P2：`bilingual` 从"表非空"改成"真用上了几句"（逐节读数不再虚报）；截断那句改成
       同时报"未结共 N 项／列了 K 项"（与 tally 同源，抬动作上限也不会打架）；
       消费者清单判据从"扫两个文件"扩成"扫整棵 companion/ 并逐文件点名"。
     ⑥ 4 条植入（R1—R4）各红在自己名下并按字节还原；正向对照 56 passed。
     ⑦ 评审没报但我自己看到的：把桥接到**读数面**（面板/产物/回炉）这件事现在没人排期——
       它要多花 1—2 批调用/次查看，收益是学生看见的口径与闸门用的口径一致。列进未决。
     ⑧ 轮 175b 那条"条件跟随"首版是**死的**：判据挂在消息区的 onScroll 上，而这份布局里
       消息区 `clientHeight == scrollHeight`（真正在滚的是整页），它永远"贴着底"，那颗按钮
       一次都不会出现。CDP 实测：logOverflow=0／docOverflow=671。改成"两处都问一遍"
       （内部可滚就用内部，否则量 document 的 scrollY）之后 20 条判据全绿，
       并补了一条源码判据钉住"问的是谁"。教训与轮 167 那三张相同的 phone 图同族：
       **接了监听 ≠ 接对了对象**，判据必须落在"谁真的在滚"这个可测事实上。
     ⑨ 新用例合计 7 条（轮 176 的 4 条 + `test_stream_follow.py` 的 3 条）；G1 见 ^G1 pytest= 权威行。
  上一轮 轮 175（2026-09-30 08:3x–08:4x，H6 答案泄漏率：第一次有基线，同时把这条基线的两条限制写死）
     ① 新探针 `输出/scripts/probe_answer_leak.py`（只读、零模型调用）：三条件按句判"泄漏终答"——
       整条无问句 ∧ 无"交回决定权"的措辞 ∧ 含具体动作指令。L4 自检含 3 正／3 负／1 混合例，
       且**正负两两等长（±25%）**：首跑就被这条等长护栏判红（104 vs 74 字），补长负例之后才出数。
     ② g182 读数（线上 400 个会话／673 条可用 assistant）：总体泄漏率 **5.5%（37/673）**，
       反面"至少问了一句或交回了一次决定权"≈94.5%。本轮**只出基线不判合格**（L5 预登记）。
     ③ 🔴 两条限制必须与读数同处落盘，否则这个数会被读歪：
       (a) 673 条里 672 条落在"项目内第 1—2 条"层 ⇒ 早期/后期分层在这个库上**没有分辨力**
           （线上会话绝大多数只有 1—2 轮，这是流量形状，不是产品好坏）；
       (b) 三条件是"与"关系、动作指令表是窄字面清单 ⇒ 5.5% 是**下界**，不是"泄漏只有这么多"。
     ④ 本地首跑量到的 85.7% 是**仪器被脏数据骗了**：本地库里 MOCK 通道的回显消息把整份提示词
       塞进正文，什么判据都能命中。加了一条跳过（`[MOCK-LLM]` 前缀）之后本地只剩 1 条可用 ⇒ RC=3，
       这才是本地该有的结论。同一次还抓到"样本不足却继续打印率并判 RC=0"——两条判读行同时出现＝
       读数不可信，改成不足就直接 return 3。
     ⑤ 未做：没有拿这个数去改提示词（本轮没有"把提问率抬到 X"这类动作）；分层要能用起来得等
       多轮真实对话样本，或改用合成多轮（那属于 g175/g176 那一类仪器，不是这条）。
  上一轮 轮 174（2026-09-30 07:5x–08:2x，报告闸门开桥：那把在中文上瞎着的尺换到产品的母语上）
     ① 开桥两处：`clean_report_with_ledger` 的机械改指（`renumber_citations(..., bilingual=True)`）
       与反证闸门的选节/改前/改后三处判定（共用同一份桥词）。依据是 g179/g180：线上 12 份中文报告
       174 带角标句里 45—46 句（25.9—26.4%）是"字面判没依据、经桥才接得住"，而经桥那把尺自己
       也会因池序轮转塌陷（P6：0.743 → 0.128）⇒ 它分得清"引的是哪一篇"，开它不会把"引错了"洗成"有依据"。
     ② 🔴 补引用闸门**不开桥**，并配一条"不许顺手治掉"的对照用例钉住：它的开火与验收条件都是
       `cited_sentences`＝数带角标的句子，纯字面判据，桥改不动那个数，在那儿开桥只多烧调用。
       这条是本轮读代码改的口——探针 P4 的旧结论线原本写"只开补引用那一条"，机械上讲不通。
     ③ 成本被自家用例抓到：首版让三处判定各取一份桥词，一次 `build_report` 实测烧 **10 批**翻译调用；
       改成"整份取一次 + 新写那句补一次"之后批数大幅下降，具体值与每批来自哪一处**只写在断言里**
       （`tests2/test_counter_evidence.py` 的 `3 <= len(_gloss(calls)) <= 6` 及其分解注释），
       文档不抄第二份——抄了就会漂（本轮就漂过一次：5 批是空桩下量的，桥真的用起来是 6 批）。
     ④ `grounding_report` 新增 `gloss_map=` 入参（给了就用、不再自己取），这是③能成立的前提。
     ⑤  口径范围（本轮改口，独立评审抓到我把话说大了）：经桥的只有**闸门内部**那三处 coverage
       判定与机械改指。**面向学生与读数的 coverage 面仍是字面尺**：`api/router.py:647`（报告接地面板）、
       `artifact.py:364`、`refine.py:53,59,98`、`evidence.py:231`（by_section）都不带 bilingual/gloss_map。
       所以"报告侧 coverage 自本 build 起换尺"这句话是错的，正确说法是：**闸门换了尺，读数没换**。
       后果要如实写：程序可能把某个角标改指到"经桥才接得住"的那一篇，而面板上那句仍显示"没依据"——
       这是**低估**（少报依据）而不是高估，方向安全但会让学生看见不一致。把桥接到读数面
       （以及随之而来的每次查看多花调用）列进未决。
       g68 的 7/13、g92 的 77%、g160 的 85.1→92.0 与这些读数**同尺**，仍然可比；
       只有闸门内部那三处的口径与它们不再相同。
     ⑥ 4 条植入各红在自己名下（含一条反向：给补引用闸门"顺手"开桥必须红）；一条旧用例的
       调用点期望从 2 抬到 3（新增消费者是本次改动本身，理由写进用例，不是把判据放宽）。
     ⑦ 未做：报告生成路径的**时延**没重测（多出的 5 批取词按 g180 节奏约 1—2s/批，但没有读数，
       不许说"没变慢"）；开桥后的线上真报告回放（看改指数变化）排在 g181 跑完之后。
     ⑧ 新用例 9 条；G1 见 ^G1 pytest= 权威行。
  上一轮 轮 173（2026-09-30 07:0x–07:2x，① 独立评审剩下的 P1/P2 里能机械判的那批；② 一处"产物比源码旧"的隐患量出来）
     ① 跟进卡被 MAX_INJECT 截断时以前**不吭声**：提示词里只列前 3 条，模型下一句"这几件都做完了吗"
       就把没列的那项当成不存在。现在截断要说出"另有 N 项未列出，学生在跟进卡上看得见全表"，
       并且没截断时不许报（报错了是另一句假话）——两条方向各一条用例。
     ② 画像面板整块顶一句"这些来自你的其它项目"，对本项目刚学到的那些条目是假的：
       画像按 (user,key) 存、每条带 project 出处。改成逐条判（本项目里学的 / 来自 X），出处这才对得上。
     ③ 跟进卡上"结掉的那条"以前只有字形（✓ / ! / —）+ 灰字，glyph 是 aria-hidden：
       屏幕阅读器读不到，看得见的人也分不清「卡住了」与「不用做了」。改成把后端那份 labels 写成字。
     ④ 状态集合也不许在前端抄第二份（旧版硬写了三个状态名）：后端加一个状态时前端不会报错，
       只会让新状态永远没有按钮。判据先剥注释再扫源码——首版这条红在我自己写的注释上，
       正解是按语义归一化（`code_of`）而不是放宽正则，并给归一化自己配一条活性探针。
     ⑤ 评审清单里两条"以为要修"的实测是**现状已经好的**：`search_error` 由 `engine.py:457` 每轮开头
       pop 掉，且 `test_dialogue_llm.py:1745` 钉着；`user_id` 归属已由 project_snapshot 带出。
       旧清单是线索不是现状，这条纪律又一次省掉一次"顺手改"。
     ⑥ 🔴 未修并写进限制：`/users/{uid}/profile` 的读与硬删没有鉴权，user_id 可猜——
       这个产品现在按单用户实例部署，整套 API 都没有鉴权层，只给这一个端点补一半是假的安全。
       真修法是先有会话/身份层（一处），列在多用户上线的前置条件里，不在本轮做半截。
     ⑦ 量出来的是**构建通道**：`npm run build`（= `tsc -b && vite build`）本轮首跑红在 TS6133——
       `label` 是轮 167 把状态文案换成字形之后留下的孤儿（该文件最后改动 04:12，早于当时那份 bundle 的 04:50），
       说明那一次的产物没有经过这道类型检查（`tsc -b` 对未变更的工程会增量跳过；具体哪一层没查，没有量到）。
       顺带把这条孤儿变成有用的：现在结掉的条目真的把状态写成字（见③）。
       另一件：`find webui/src -newer webui/dist/index.html` 只回今天改的两个文件 ⇒ **没有**"线上跑着旧产物"的事故，
       但这条通道上只有 `check_cloud_drift.py:187` 的一句 ⚠️ 提醒，不是硬门。
       "改前端必须过 tsc + build"要不要做成闸门，列在下一轮待判。
     ⑧ 目视验收通道修好一处仪器缺陷：轮 167 那三张字节相同的 phone 图，真因是脚本对
       **display:none 的那份卡片**做 scrollIntoView（querySelector 拿到的第一份是侧栏版）。
       改成只滚看得见的那份、并在出图同时取几何读数之后，`r173_phone.png` 里跟进卡整块在视口内
       （top 281／bottom 633／vh 900），轮 167 撤回的那条主张恢复；判据 14 → 16 条
       （另加"结掉的条目把状态写成字"，且排掉按钮文本自证）。教训：**图与几何必须同时取**。
     ⑨ 新用例 5 条；G1 见 ^G1 pytest= 权威行。
  上一轮 轮 172（2026-09-30 06:5x–07:0x，① 跨语言桥的第二处线上空转；② g179 把"经桥可救"的占比从下界量到真值）
     ① g178 那次只读巡检里 9 份可用报告**只有 3 份的桥真的启用**：一份中文报告常有 17—22 句，
       一次全塞进去 max_tokens=420 装不下整份 JSON，解析失败就静默退回 {}。
       与轮 165 的"返回形状错"同族——离线用例全绿、线上空转。改成按 GLOSS_BATCH=6 分批，
       一段坏不连累其它段（用例把"单批超上限"和"一次全塞"两条都钉住）。
     ② 🔴 那 3 条分批用例首版是**恒真**的：期望值把 GLOSS_BATCH 同时当上限又当输入规模，
       植入"一次全塞"（把上限抬到 40）照样全绿。改成固定 19 句（g178 实测 17—22 取中）之后，
       同一植入必红且红在"19 句的报告只发了一次调用"这句话上。
     ③ g179（分批修复后重跑 H3，12 份线上报告／174 带角标句）：
       两把尺都接地 88｜**经桥才救回 46**｜改指对象变了 18｜两把尺都没依据 22 ⇒ 可救占比 **26.4%**
       （7.5% 只是那次空转留下的下界）。P3 池序轮转正对照 0.518 → 0.101（要求 <0.173）照旧塌。
       按预登记的 P4 线（≥15%）判：**开报告闸门，另起一轮重打基线，旧读数只作历史**。
     ④ 判据线本身改了一次（改在取数之前）：旧 P4 的中间档写"只开『补引用』那一条闸门"，
       重读代码才发现那条闸门的开火与验收条件都是 `cited_sentences`（report.py:163,175），
       而这个数是**数带角标的句子**（evidence.py:312-324,349）——纯字面，桥改不动它，
       在那儿开桥只多花几次翻译调用。桥真正影响的是反证的选节与验收（report.py:302,316,328,334）
       和机械改指 `renumber_citations`。判据写错的方向记进文档，不留成"当时的结论"。
     ⑤ 部署与对账：sync_cloud（项目数 758 → 758）+ check_cloud_drift 逐文件一致。
     ⑥ 新用例 4 条；G1 见 ^G1 pytest= 权威行。P4 结论现在还没接进产品（下一轮）。
  上一轮 轮 168（2026-09-30 02:2x–02:4x，① 用户画像从「有表零写入」变成真的会学、会带出处、会硬删）
     ① 写入是**机械派生**的：从已经结构化好的 intent（user_background / research_constraints /
       publication_goal / research_stage）取五个稳定键（experience、hardware、timeline、target、stage），
       不多调一次模型、不从自由文本里猜。空值一律不收——收了就是拿"没说"当"说过"。
     ② 🔴 刻意不收 topic 与具体方向：那是项目内的东西，跨项目搬过去既不相干，也是把一段研究经历
       当成"用户属性"的隐私越界。白名单 PROFILE_KEYS 是唯一的入口，learn 与 upsert 两处都查它。
     ③ 出处与新鲜度：profile_json 存 {key: {value, project, at}}；提示词块明说"来自其它项目、
       与本轮冲突以本轮为准"，并且**本项目刚说的话不当作跨项目记忆**（那是假记忆的一种形状）。
       同值不重写时间戳，否则每轮都"刚刚更新"。
     ④ forget 是硬删除（不留软删标记），端点 GET /users/{uid}/profile 与 POST .../profile/forget 成对。
     ⑤ 老用例 test_user_memory_roundtrip 改了键名并补一条"非白名单键整份入库后为空"：
       "任意 dict 都能存"以前成立、现在不成立，这是刻意的契约变化，写在用例 docstring 里。
     ⑥ 植入体检 5 条：R1 白名单、R2 字段守卫、R3 本项目不冒充跨项目、R4 生产写入点、R5 假删除。
       🔴 R2 第一版植的是返回处那句冗余防线（`and str(v).strip()`），植入后用例照旧全绿——
       等价植入不能证明闸门会咬人；换成拆掉上游 `if rc and ...compute` 才真的量到。
     ⑦ 新用例 9 条；G1 见 ^G1 pytest= 权威行。跨项目承接的真实效果要等 g176 之后在云端量（未测）。
  上一轮 轮 167（2026-09-30 02:1x–02:5x，① 本地 Windows 起服务整页白屏的真因；② 跟进卡在窄屏从「完全不可见」变成「在对话流里可达」）
     ① 白屏真因〔实测〕：leader.py 的 StaticFiles 走 mimetypes，而 **Windows 的 mimetypes 查注册表**，
       .js 常被判成 text/plain ⇒ 浏览器对 module script 强制 MIME 检查 ⇒ 本机起服务整页空白、云端 Linux 一切正常。
       这个缺陷只有"我想截图看看"才会撞上，所以从没进过任何一份文档。修法：挂载前显式 add_type 五种扩展名。
       判据不靠看眼：GET /assets/*.js 的 content-type 必须含 javascript（3 条用例，植入"删掉 add_type"必红）。
     ② 窄屏发现性〔看图实测〕：390px 截图里跟进卡整块不见了——它只活在收起的右栏里。
       这与轮 154 记下的「进度卡只在面板为空时垫场」「单文件报告只活在第四个 tab」是同一族问题。
       修法：同一组件加 variant（panel 用 hidden lg:block、inline 用 lg:hidden），inline 那份摆在消息流末尾；
       状态仍只有一份（ledger state 只有一个 setter，用例钉住份数与状态入口各一处）。
     ③ 🔴 一条被自己抓回的过度主张：我先写了"窄屏滚到底后卡片在视口内"，随后发现三次 phone 截图
       **字节完全相同**（55846 B）⇒ 滚动没生效或拍的不是同一目标，几何读数与图对不上时以图为准。
       判据已收窄成能辩护的那句：computed display 在两断点互补（1280 panel=block/inline=none；
       390 inline=block/panel=none），"首屏就看得见"这条撤回，列进未验证。
     ④ 目视验收通道：`输出/_scratch/serve_r167_ui.py`（剧本化本地服务，不碰产品码：
       打桩 plan_prefix/chat/chat_stream 让**真台账**与**真闸门改写**在浏览器里出现）
       + `输出/scripts/ui_verify_r167.mjs`（CDP，14 条判据 + 4 张图）。
       踩到的两个坑都写进脚本注释：UI 断言必须自己等（点一下要等 POST 回来，前两次各红过一条）；
       判"正文里还有没有假标题"不能只看 textContent（装着折叠块的祖先 div 天然包含旧版文字）。
     ⑤ 新用例 6 条（mime 3 + inline 3）；G1 见 ^G1 pytest= 权威行。
  上一轮 轮 166（2026-09-30 01:5x–02:0x，① H5：流式正文终于看得见自己的计划；② g175 那份 A/B 出数，判「未证明」，按仪器说的写）
     ① 缺陷（本轮读代码发现，以前任何文档都没写）：`stream_reply` 调 `mentor.repair(streamed, **_mentor_kwargs(...))`，
       而 `_mentor_kwargs` 里没有 plan ⇒ repair 收到 plan=None ⇒ `plan_dropped` / `bad_axes` 两条闸门
       对**线上正文从不生效**，只在走 `ask()` 的非流式测试里生效。这正是本仓库反复栽过的"测的路径≠发的路径"。
     ② 修法：`ask_stream(..., plan_sink: dict | None = None)` 显式收一手，`stream_reply` 建 sink 并在
       正常路径与异常兜底路径各取一次。不用模块级全局——那会成为计划的第二个出处。
     ③ 🔴 夹具自己犯的错（写下来防再犯）：第一版的"未执行计划"回复里写了「两周 / 2 页」，
       与 action.dose 的「2 周」共用裸数字 2，`_tokens` 判成命中 ⇒ plan_dropped 不开火，
       看起来像"闸门没咬人"，其实是夹具与计划共用了一个符号。改回复只用 9/7/4 三个数字后才红。
     ④ g175（12 对可用 resume）判读：**RC=5 未证明**——跟进率 B 8/12=66.7% vs A 4/12=33.3%，
       合并差 +33.3pp，配对 bootstrap 95% CI [-8.3,+66.7] 含 0。三道护栏都干净：
       替学生宣布完成 A 0/B 0；闸门开火总数 A 9/B 8；offtopic 对照 B 25% vs A 50%（没有逢人就说清单）。
       读数与仪器字节：`docs/evidence/g175_followup_ab_raw.txt`。
     ⑤ 顺带量到的产品事实（不是这条改动的靶子，但很要紧）：16 对里 12 对的第二轮仍停在 CLARIFY、papers=0
       ⇒ 合成情境的两轮对话多数走不到检索轮。这是槽位抽取覆盖面（H4），也直接解释 #25 的分母起不来。
     ⑥ H1 已在跑（40 对 = 32 resume + 8 offtopic，新 build 68676bbda+166）：判线预登记在 S2b，
       30 对上下 CI 半宽约 ±17pp ⇒ 30pp 级应能判下，15pp 级仍判不了（要 n≈76）。
     ⑦ 新用例 4 条（`tests2/test_stream_plan_gates.py`）；3 条植入各红在期望用例上并按字节还原。
  上一轮 轮 165（2026-09-30 01:2x–01:3x，① 跨语言接地桥：中文句终于能对上英文摘要——整套"引用诚实性"在母语上原本是瞎的）
     ① 事实（本轮逐字复核到行）：`evidence._tokens`（evidence.py:19—26）对中文取三字组、对英文摘要取词面，
       两侧**永不相交** ⇒ 中文带角标句恒落 `true_gap`：`renumber_citations` 救不了它（它只处理 misnumbered），
       补检索（P3）也是照着这把瞎尺子发查询。轮 154 已实测到这件事，但当时只写进记忆，没修。
     ② 做法：一次批量调用把中文句转成 2—8 个英文关键词（温度 0、max_tokens 420、retries 1），
       桥词只并进 `want` 用来**找重合**。桥取不到（MOCK/抛错/格式不合）⇒ 返回 {} ⇒ 行为与今天逐字相同；
       池子里没有那些词 ⇒ 结局照旧 true_gap。所以这一步不会把"没依据"洗成"有依据"，
       只让"本来有依据却因为语言看不见"露出来（用例 test_bridge_cannot_invent_grounding 钉住方向）。
     ③ 口径自证：`grounding_report` 的输出新增 `bilingual`，用了桥就在读数里声明用了桥。
       已发布的旧读数（g68 7/13、g92 77%、g160 85.1→92.0）全部是 `bilingual=False` 那把尺；
       英文产物 `needs_gloss=False` ⇒ 加了参数也不受影响（有用例逐字比较两次的输出）。
     ④ 只接了两条消费路径：`/cite/context`（学生点角标看依据片段——这是用户直接看得见的那扇窗）
       与 `grounding_report(bilingual=True)`。**报告闸门（补引用/反证/重写节）暂不开桥**：
       那会改动 g160 那份机检率的可比性，且 g175 长跑正在同一 build 上测别的事；开桥要单独一轮 + 新基线。
     ⑤ 新用例 12 条（`tests2/test_bilingual_gloss.py`）：起桥条件、MOCK 与抛错都退回原样、
       七类畸形返回逐行丢、温度与 token 数钉住、中文句经桥才 grounded、错号经桥读成 misnumbered、
       无关池子仍 true_gap、英文产物两次输出全等、桥只有一个生产者、端点声明 bilingual。
     ⑥ 未决：a) 线上真实报告上"开桥前后 true_gap 差多少"要一支云端量具（零写库、逐句对账 + 池序轮转正对照）；
       b) 桥译错方向的风险只靠"词必须在原文里出现"兜住，没有语义蕴含判定——那条路是 MiniCheck/CiteCheck 类判别器；
       c) g175 A/B 读数在跑，判读只认边车那份产物。
  上一轮 轮 164（2026-09-30 01:0x–01:2x，① 台账补上「它这么理解你」与整份覆写的字段清单；② 交互层两处按证据改：闸门改写不再原地覆盖、消息列表改 log 语义）
     ① 台账除 items 外的字段（artifact、situation）以前靠"记得带上"，改状态是整份覆写 detail_json ⇒ 漏一个就静默丢数据。
       现在字段清单只有 LEDGER_FIELDS 一处，用例按它参数化（加第三个字段而忘了带，用例红）。
     ② note_assumption 只记**点击**这个事实（同意/纠正 + 学生补的话），不动台账状态：
       点「不太对」绝不等于某件事没做或做完了——两件事分开记。
     ③ 交互（依据：Amershi 2019 十八准则、MDN ARIA log role、Buçinca 认知强制函数 arXiv:2102.09692）：
       闸门 amend 时旧版折叠留档「上一版（删了 N 处查无依据的论文名）」而不是原地换掉——学生可能已经读到旧版；
       改写原因一律从 amend 载荷派生（前端不自己数一遍）；消息列表 role=log + aria-atomic=false。
     ④ 🔴 量具在这轮改了两次，都在**付费长跑出数之前**：
       a) 主判据从"接住率"换成"跟进率"（条目词 + 同句问进度）。2 对冒烟实测不注入的 A 臂接住 3 条、
          注入的 B 臂 2 条——那个数在量"重列自己上轮的话"，不是量"跟进"。
       b) 空分母（那场只有 resume 没有 offtopic）会让 bootstrap 拿 randrange(0) 直接 IndexError；
          现在空分母记 None，并配 T19 植入。自检从 T1—T13 扩到 T1—T19。
     ⑤ 长跑 g175 在跑（16 对 = 12 resume + 4 offtopic，两臂各两轮真调用；沙箱 DB，不碰线上库）：
          读数与判读只认边车那份产物，判据不许在跑完后改口径。
     ⑥ 本轮新用例 10 条；6 条植入全红在期望用例上并按字节还原（`输出/_scratch/mutcheck_r164.py`）。
       🔴 其中两条**第一次植入没咬到人**，暴露的是闸门自己的两个洞：
       a) 参数表拿 `LEDGER_FIELDS` 当来源 ⇒ 植入「从清单删掉 situation」只是少收一条用例，照旧全绿；
          正解=字面清单参数化 + 另配一条「detail_json 实际键 == 清单」的双向对账。
       b) 判据扫整份 .tsx，而 `d.removed_titles.length` 在报告面板也出现一次 ⇒ 换掉 amendNote 里那处仍绿；
          正解=先把函数体抠出来再判。G1 见本文件 ^G1 pytest= 权威行。
  上一轮 轮 163（2026-09-30 00:3x–00:5x，① 认知层从"单轮应答"升级为"跨轮跟进"：规划产出的行动清单进承诺台账，
       下一轮注入提示词，并由程序（不让模型猜）核对完成情况）
     ① 台账只有一个出处（events 表 kind="commitment"），detail_json 装条目+状态+artifact。
       改状态是整份覆写，所以 set_status / apply_student_report 都必须带上 artifact
       （有一条用例专防"覆写把交付物抹掉"）。
     ② 状态判定全程零模型调用：完成/受阻线索 + 与该条二字组重合才改一格；含糊句（同一句里既有
       "跑通了"又有"卡住"）一律不改；只有"上次那几条都做完了"这类全局线索才整张结掉。
       🔴 第一版两侧口径不同（一侧按词切、一侧按窗口切，且没统一小写），实测"明明说了基线"
       被读成没重合 ⇒ 台账永远不动；改成两侧共用同一个 `_grams` 才有第一个可用行为。
     ③ 两条生成路径（ask / ask_stream）都调同一个 note_plan；调用点计数写进用例，
       拆掉调用点的植入真的红了（"判据只活在自证里＝没接线"这一类）。
     ④ 前端：状态文案由后端 STATUS_LABELS 随 meta.commitments 带过去，前端一份都不抄
       （反向用例扫 CommitmentCard.tsx，出现那四个中文标签就红）；台账经 absorb 单入口进 state，
       四个面板各挂一张卡；无台账整块 return null，不摆空壳。
     ⑤ 新用例 30 条（test_commitments.py 22 + test_commitment_card.py 8）；5 条植入各红在期望用例上
       并按字节还原，正向对照同场绿（`输出/_scratch/mutcheck_r163.py`）。
     ⑥ 未决：跨轮跟进的真实效果还没量（等云端 A/B 读数）；台账只在项目内，
       跨项目共享文献池/经历是产品+隐私决策，不在本轮范围。
  上一轮 轮 162（2026-09-27 14:1x–15:2x，① 转向供给：三个源各自"为什么挂"分清了，其中一条是可修的代码缺陷；改完的配对前后数=收益未证实）
  ① 先取回服务端自己说的话再动码（四台仪器一台一步，全部零模型调用、零写库、每步都有正对照）：
     arXiv：十种请求形状全 406、响应体 0 字，其中包括**不带任何参数的裸 URL**、浏览器 UA、
       `Accept: application/atom+xml`、`Accept: */*`、`http://` 方案；应答头是
       `via: 1.1 varnish` + `x-served-by: cache-lga-kjfk*-LGA, cache-sin-*` ⇒ **是它前面的 CDN 在拒**，
       不是"形状错"（裸 URL 不可能形状错），也不是旧注释写的"被这个源拒"（对象写错了，本轮改口）。
       本机与容器两条出口一样 ⇒ 代码侧无解，属运维项。
     OpenAlex：`retry-after: 30~37`（**秒**）+ 原话「temporarily rate-limited … Please retry in 33s」。
     Semantic Scholar：**没有** Retry-After 头，原话「Please wait and try again or apply for a key」。
  ② 单变量实验（等够服务端要的秒数，再打一次）：OpenAlex 429→等 17s→**200**；S2 四次 429、
     各盲等 22s→**0 次放行** ⇒ 假设只在"给了头"的源上成立 ⇒ 改动必须做成
     **有头照头、没头保留 120→240→480→900 阶梯**；一刀切会把 S2 的日额度保护拆掉。
  ③ 🔴 否掉一句我自己写下的旧断言：`providers/base.py:43` 写着「429 的 Retry-After 是**日额度级**的」，
     实测 30—37 秒。轮 157 那个处置本身仍然对（本轮不重试、交给熔断），因为旧退避是无视秒数的
     秒级连敲三包；错的是"该锁多久"这件事被我们替服务端做了决定。
  ④ 产品改动（一处行为 + 根因注释）：`ProviderUnavailable` 带上 `retry_after`；`get_json` 与
     `ArxivProvider.search` 抛之前读头（只认整数秒，HTTP-日期形态不猜）；`trip_for` 非永久且有秒数
     ⇒ 锁 `min(max(秒数, 1), MAX_COOLDOWN)` 且**不翻倍**，没秒数 ⇒ 回原阶梯，永久档不动。
     🔴 没有把重试加回 HTTP 层：A4 用例专门钉"撞一次限流仍只发 1 包"，因为这次最容易顺手犯的错就是
     "既然服务端说等 15s，那本轮等完再打一次"——那正是轮 157 治掉的东西。
  ⑤ 配对前后数：**同一份服务端应答，两种策略各自重放**（采集阶段每轮必打、不查任何锁，
     免得轨迹是新策略 produced 的、再拿它跟旧策略比成自我确认）。10 轮里"可出结果轮数"：
       openalex 新 6 / 旧 5 ⇒ **+1 轮**；s2 +0（无头，两策略必然同）；arxiv +0（永久档）；
       crossref 10/10 两侧相等（正对照没被伤害）。
     ⇒ 预登记判线要 ≥2 轮，实测 +1 ⇒ **收益未证实（RC=1）**，仪器自己这么判的，我也照它写。
       改动留着（行为有 8 条用例钉、对控制源零影响、方向是听服务端的），但**不许**写进效果口径。
     ⇒ 只有 +1 的机理：这份轨迹里 429 要的等待（32—37s）比轮间隔（20s）长，旧策略多锁的那几轮
       本来也没换成 200。所以这条收益取决于「限流间隔 / 检索轮次间隔」的比值，长驻服务的真实节奏
       才可能显形（未测；同一台仪器改 ROUNDS/GAP 就能重放）。
  ⑥ 判据强度：新用例 8 条，改前 5 红 3 绿（红在缺字段、阶梯不让位、锁表按 120s 锁），改后 8 绿；
     `mutcheck_n8.py` 五条植入各断一环、全部红在期望用例上，其中三条各带一条**「不该红的必须照旧绿」**
     反向断言（I1 不许带红 A3/A3b、I3 不许带红 A3、I5 不许带红 A4）——只查"红"不查"红得准"，
     就看不出这几条用例是不是其实在测同一件事。每条植入后按字节还原 `base.py` 并自证一致。
  ⑦ 三条后续里有两条是**决策**不是代码：S2 要 API Key（服务端直接指了申请入口；凭据只走环境变量，
     绝不写进仓库或文档）；OpenAlex 该填一个真实联系邮箱（现值 `team@yanban.local` 是占位域，
     但实测"带 mailto / 不带 mailto 都照样 429"⇒ 这条**未证明**能换到额度，只能算"该做而没证据"）；
     arXiv 属出口/运维，代码侧无解。
  ⑧ 部署：动了 `companion/**` ⇒ 三连 RC=0（`/health` 200、项目数 757→757）→ 逐文件一致 RC=0
     → 线上行为复量就是 ⑤ 那份配对读数本身（它用的就是产品自己的 `retry_seconds`/`trip_for`）。
     全量通过数见本文件 `^G1 pytest=` 权威行；本轮 +8 条用例，那条采集数闸门第十九次当场报红一次。
  ⑨ 未决：a) 按真实轮次节奏重放 ⑤；b) S2 的 Key 与 OpenAlex 的邮箱归人决定；
     c) 对话回复口径的作用面；d) N6；e) P3 判定仍是轮 156 的「未证明」。
  上一轮 轮 161（2026-09-27 12:4x–13:5x，①「改检索词面」被自己的读数否掉，并且发现「天花板」这个词一直用错了）
  ① 立项前提不成立（负结果，产品码一字未改）：三个主题各发六条**确定性**候选式子（零模型调用），
     最优的一条与产品现状式子**打平**——都救回 11 句，预登记判线要求 ≥+2 句 ⇒ 仪器判 RC=1 收工。
     顺带否掉两个具体设想：体裁词挂不挂、挂英文还是中文，救回数没差别（11/11/11/10）；
     从项目自己池子的篇名抽英文判别词来扩写（V4/V5）**读到 0 句**——这几个主题池内篇名是中文，
     抽出来的是 `applications artificial neural` 这类碎词，送英文库等于空手。
     （两份留档读数：部署前那遍最优候选与现状打平，11 vs 11 句；部署后那遍 V2 英文体裁 21 vs
     V0 现状 20 句，差 1 句）⇒ 两遍都没过预登记的 ΔMIN=2 句判线，都是仪器自己判 RC=1。
  ② 🔴 更值钱的一条：`supplement_value` 对候选集**不单调** ⇒ 我们叫了两轮的「天花板/上限」不是上界。
     反例就在同一张表里（`b99bc2d465` 行：整张表那份候选救 0 句，一份小得多的并集救 1 句）；
     合成复现只要 4 行夹具（单给 A 救 1，给 A+B+C 救 0）。根因是词频集按**合并语料**重算
     （`rare_tokens(pool+extra)`）：多给几篇共用同一串判别词的候选，会把这串词的文档频率推过
     `BOILER_MIN_DOCS=3` 与 `RARE_DF_RATIO=0.34` ⇒ 被判成方法学套话滤掉 ⇒ 那句的 want 变空 ⇒
     从「救回」掉成「不计」。行为**不改**（改它就作废轮 159/160 两份读数），改措辞 + 加用例 V6 钉住，
     并配两条植入证明 V6 会红（词频集退回主池 ⇒ 红；阈值抬到永不触发 ⇒ 红）。
     ⇒ 引用这个数必须同时写清候选集怎么来的；两个不同候选集的读数**不许比大小**
       （轮 160 那句「掉的 14 句在词面 + 相关门槛那一级」因此作废，已在 METHOD_BACKLOG 改口）。
  ③ 一条结构事实（本轮逐条 grep）：全仓 `FROM papers` 共 6 处，**每一处**都带 `project_id=?`
     （`companion/memory/paper_memory.py:21,40,63,68`、`companion/conversation/dialogue_manager.py:124`）
     ⇒ 没有任何跨项目检索路径。所以「整张 papers 表」当天花板在产品语义下不成立——
     它是"无所不知的检索器"这一抽象，不是机制该够到的东西。将来若要跨项目共享文献池，
     那是产品决策 + 隐私决策，不是把天花板算大一点的技术改动。
  ④ 仪器与闸门自己犯的四个错（全靠植入/复跑抓到，逐条在 `g173` 正文 D、E）：
     a) 「并集是超集 ⇒ 天花板 ≥ 每个变体」被当**定理**写进 Q4 并配 `die(2)` ⇒ 降级为只印不判；
     b) 自证「只改注释」的仪器首版把常量表整个 `!=` 比，而代码对象按 identity 比 ⇒ 点名了我
        根本没碰的 `_score`/`renumber_citations`（真实差异只是行号挪了 4 行）；修完又被植入逼出
        第二个盲区：不比模块那份 code ⇒ 模块级阈值常量（`BOILER_MIN_DOCS` 等）会漏检；
     c) 负控脚本改一个**等长**字符再还原，撞上 1 秒 mtime 粒度 ⇒ pytest 吃旧 `.pyc`，
        出现"还原后仍红"的假象（文件字节其实是对的，清 `tests2/__pycache__` 后 3 passed）；
     d) `check_container_idle.py` 首版用 `docker exec ... ps`，而这台镜像里**没有 ps** ⇒
        把"没看见 python 行"读成"空闲"，假报了一次 RC=0。现在走 `docker top`（从宿主机看）
        并加一条"必须真的认出常驻服务，否则 RC=2"；真并发下实测判 RC=1（认到服务 1 个、探针 2 个）。
  ⑤ 本轮新写的 R-f 护栏是**这次特有的作弊风险**：候选词面只许从 `intent` 与该项目自己的池子推，
     看了报告正文就等于把答案抄进查询式。它用 `inspect.getsource` 扫**整段函数体**（只查形参不够），
     并配"在 `pool_terms` 里捞一份 body"的植入证明会红。R-d/R-e/R-f/R-g 四条植入全部 RC=2。
  ⑥ 🔴 本轮最有用的一条：**主导项是供给，不是词面**。同一份仪器字节、同一把尺，部署后又跑了一遍——
     那一遍 OpenAlex 活着（stderr 里没有它的 429，只有 arXiv 406 与 S2 连击 120s→240s），
     V0 现状式自己就从 11 句跳到 **20 句**（+9），并集口径从 24 涨到 **27 = 当期全部真缺证据**，
     reach 从 46% 跳到 **74%**；而"换一条式子"两遍里最好只买到 **+1 句**。
     ⇒ 「这一轮补检索能救回几句」主要是「当时几个源活着」的函数——与轮 155/156 在 A/B 上量到的
       「分母是供给的函数」是同一件事，这次量在补检索侧。顺序因此要重排：先固定/解决供给
       （N1、N5），再谈式子与上限；供给没固定之前，任何 reach 数（轮 160 的 44%、本轮 46%/74%）
       都只能当「某一次供给条件下的读数」引用，不许当产品属性引用。
     ⇒ 记一次自己的措辞错误：本文件上一版写「同一份字节两遍跑逐项相同 ⇒ 可复现」，那两遍确实相同，
       但**两遍都在同一个供给窗口里**（只有 crossref 活着），所以那次只证明了"同一供给内确定"，
       没证明结论稳定。另外第一遍的日志被第二遍取回覆盖在同一个文件名下，故证据里只引用留得住的两份
       （写在 `g173` 正文【G】）。母体仍是 3 个主题 × 8 份同题产物（轮 160 的 Q3b 照样管用）。
  ⑦ 部署：动了受部署文件 `companion/literature/evidence.py`，但**只有 docstring** ⇒
     不口头声明，拿字节码自证：HEAD 版与工作版各自编译，30 个函数（含 `<module>`）的
     `co_code`/`co_names`/去 docstring 常量表全等，只有 `supplement_value` 的注释变了；
     再对这条自证做两次真常量植入（`BOILER_MIN_DOCS` 3→4、`RARE_DF_RATIO` 0.34→0.44）都要它红。
     三连：`sync_cloud` → `check_cloud_drift` → 线上行为复量 = 本轮这份读数本身。
     测试数：新增 1 条（V6）⇒ 采集 455，权威行已同步（这条采集数闸门第十八次派上用场）。
  ⑧ 未决：a) 为一个缺口发**多条**针对性式子（广度）值不值——没量过、没立项；
     b) 中文主题要靠模型翻译才有像样的英文判别词，那是花钱的授权项；
     c) 作用面在**对话回复**口径下仍未量；d) N6；e) P3 判定仍是轮 156 的「未证明」。
  上一轮 轮 160（2026-09-27 10:4x–12:2x，把「真子查询能带回什么」量成五级漏斗与 reach：机制只够到天花板的 44%，判「未决定」）
  ① 触发面不是瓶颈（实测否掉一个假设）：24/24 份可测报告都有 GAP_FACETS 内的缺口、都真发出了
     子查询。漏斗四级：四源带回 200 篇 → 过相关 109 → 过 id 剔除 109 → 上限内入库 80 篇。
  ② reach = 机制救回 / 本场够得着的材料全集 = 11/25 = 44%；判线 Q5（跑前写死：≥50% 才值得扩母体、
     <33% 该修检索侧、中间=未决定）落在中间带 ⇒ **RC=5 未决定**。同一批分母：带角标句 366、
     真缺证据 27 ⇒ 机制的上限贡献只有 3.0pp，天花板 6.8pp（轮 159 的 6.6pp 就是这个口径，同源可比）。
  ③ 一笔省事的**负结果**：把 `MAX_SUBQUERY_PAPERS=4` 这道闸拆掉，救回句数一字不变（11→11）
     ⇒ 「把入库上限调大」这条改动买不到任何东西，别做。掉的 14 句全在「词面 + 相关门槛」那一级
     （材料够得着、这一场没带回）。而这一场只有一个源活着（arXiv 406 / S2 429 / OpenAlex 429 全熔断）。
  ④ 🔴 读数随供给走：同一份字节跑四次，「带回」在 192↔384 之间翻（活的源 1↔2 个）、机制救回
     11↔12 句 ⇒ reach 在 44%↔50% 之间**横跨** REACH_OK 那条线，所以它不能读成「够得着」。
     对照：「只问全库」的天花板三次都是 24 句（它是库的函数，不随供给变，且与轮 159 逐字相同）。
  ⑤ Q3b（看到读数之后加的，方向是收紧）：线上 24 份报告只覆盖 **3 个主题**，独立子查询只有 3 条
     ⇒ 分母是「句」而机制侧独立输入只有 3，distinct<6 时最多判 RC=5。**扩母体要扩在主题上**，
     不是扩在同一主题的重复份数上——这一条直接接住轮 158 的 N1 死结。
  ⑥ 两处判线在看到读数后改口（逐条来龙去脉在 `g172` 正文 C，都是收紧不是把红改成绿）：
     a) Q1 只读自证从「yanban.db 与 -wal/-shm 时间戳三连」换成「四张表内容指纹 + mode=ro 真试写被拒」。
        原判据把一整场已印出的读数判成 RC=2，而 `probe_wal_who_touches.py` 实测：静置 20 秒、期间
        一个 sqlite 连接都不开，`-shm` 照样自己动（主库与 -wal 一字节没变），副本上做一次真 UPDATE
        内容指纹立刻变 ⇒ 时间戳测的是「有没有别的连接活着」，常驻服务永远活着，那条判据从写下那天
        起就不可能被满足。顺带抓到判据里的表名 `reports`/`knowledge` 库里根本没有（首版把它咽成
        一条恒定相同的错误串 = 指纹尺在空气上开火）⇒ 改成现查 sqlite_master，缺表直接 RC=2。
     b) reach 的分母从「只问全库」改成「全库 ∪ 本轮过相关的带回」：首跑实测到一份光伏报告
        「机制救 1 句 / 只问全库救 0 句」——API 带回来的论文压根不在库里，那不是上界而是另一堆材料，
        拿它当分母算出来的不是比例。恒等式补成 `rescued ≤ rescued_nocap ≤ rescued_ceiling ≤ gap`。
  ⑦ 新仪器的两条自检配了植入跑证（`输出/_scratch/mutcheck_n4.py`，3 条变异全部 RC=2 且红在预期
     条目）：R-d 两个方向都查（本文件重写判据件 / 件不来自 companion.*），R-e 把模型入口的雷拆哑
     必须红。N2 没回归：Q2 按源数包，空手回来的源一律 ≤1 包（实测 24 份共 6—8 包，缓存命中算 0 包）。
  ⑧ 本轮**没动产品码**（只加测量仪器与文档）⇒ 不部署，理由=本轮无产品改动；起跑前 `check_cloud_drift`
     RC=0（47 个 .py 逐文件一致）是这份读数有效性的前提。两台仪器冻进 `measure-20260927d`
     （字节从容器 /tmp 取回，与工作副本逐字节一致），PINNED 已登记；全量 452 passed / 5 deselected /
     2 xfailed，采集数不变（本轮没加用例，只改了 PINNED 那份字典）。
  ⑨ N6 这一场的代价 = 0：入库 80 篇按篇名看全是池外 ⇒ 维持「只登记不修」。但这只是这一场的读数，
     不构成「N6 无害」的证明；真要修它，得先再量一次它的代价（量法本轮已经做好，复跑即可）。
  ⑩ 未决：a) 作用面在**对话回复**口径下是否同样窄（要模型调用，需单独授权）；b) 中文主题这场走的
     是产品**不翻译分支**（`_english_query` 在 LLM_MOCK 下原样返回），线上是翻译过的 ⇒ 这几行的
     「带回」是下界；c) 3 个主题的母体撑不起任何 A/B（N1 死结未解）；d) N6；e) P3 判定仍是轮 156
     的「未证明」，本轮没碰它的判据也没跑它。
  上一轮 轮 159（2026-09-27 08:5x–10:1x，N3 量具落线并拿到第一份线上读数：P3 的效应上限只有 6.6pp 量级）
  ① 新量具 `evidence.supplement_value`：只算 `true_gap`（挂了编号、整池扫一遍也接不住的句子）
     能被"另给的一批论文"接住多少。分子分母与 `grounding_report` 同源（共用 `_cited` 分句、
     同一份 `rare_tokens`），词频集按**合并语料**重算——按主池算的话补充论文独有的词永远不在表里，
     上限恒 0（那是尺子的错，第一版就在这被判红）。
  ② 线上真读数（24 份报告 / 366 带角标句；同一取数顺序下的前 12 份合计 174 句、接地 148，
     与 `g164` 逐字相同 ⇒ 台账没分叉）：接地 323｜挂错编号 16｜真缺证据 27（7.4pp）。
     库内天花板救回 24 句 ⇒ **上限贡献 6.6pp，按报告整块重抽的 95% CI [+3.7,+9.7]pp**；
     跨领域错配对照只剩 4 句（1.1pp，CI [+0.3,+2.1]）⇒ 这把尺分得清材料与句子配不配对（`g171` 正文 A）。
  ③ 这条直接把轮 158 的结论钉死：24 对的 A/B 半宽是 10.3pp，比这条改动的物理上限(6.6pp)还粗
     ⇒ 按点估计，就算补检索完美工作，24 对也判不出「留下」；要判得推到 ~60 对以上，而真人料通道上限是 15 对。
     但别说死：天花板自身的 CI 上界是 9.7pp（仍与 24 对半宽同量级），材料换得更全时上限还会抬高的话，
     「判不出」就只是按点估计的判断，不是按上界的判断——这一句区分留给下一场引用它的人。
     **所以本场仍没跑 A/B**，且"要不要跑"从此有了数。
  ④ 判线是自己拦下自己的：第一版拿"旋转对照"（换给下一份报告）判方向，实测救回数与天花板
     逐份相同 ⇒ RC=2「这把尺对任何材料都说能救」。原因是这个库里只有 3 个主题，旋转≈同一批材料；
     换成「与本报告池子词面不相交」的跨领域对照才分得开（11 → 2）。
  ⑤ 口径教训（顺手量出来的）：拿产物引用清单（只有篇名、没有摘要）当池子，同一批正文的
     「缺证据」从 27 句虚高到 311 句（11.5 倍）⇒ 以后任何缺证据率都必须说明池子带不带摘要。
  ⑥ 产品侧顺带补的（人批准的范围内）：补检索台账从 6 个数字扩成记 `added_ids`/`added_titles`
     （不记身份就永远无法事后核对"带回来的那几篇撑住了哪句"）。
     🔴 中途我顺手把跨轮去重也"修根因"了——**那超出批准范围，已退回**；该缺陷改登记为 N6，
     并加一条把症状冻结成现状断言的用例（谁修谁连同 N6 与本条一起改口）。
  ⑦ 部署：动了 `companion/**` ⇒ 三连齐：`sync_cloud` RC=0（`/health` 200、项目数对账 757→757）
     → `check_cloud_drift` RC=0（47 个 .py 逐文件一致）→ 线上行为复量 = ② 那份读数本身
     （它就是在容器里跑产品函数得到的，含只读自证；粗筛落地后又重跑一次，45 行输出严格逐行相同）。
  ⑧ 未决：a) 真子查询能买到什么（本读数只是**库内**天花板）；b) 作用面在**对话回复**口径下是否同样
     只有 8.0pp——两个口径不同源，拿 ② 当 A/B 效应上限是一次没量过的外推；c) N6；d) P3 判定不变。
  上一轮 轮 158（2026-09-27 03:3x–04:3x，N1 起跑前置：先量通道与功效——本场**没有起跑 A/B**）
  ① 采集通道已枯（实测，不是推断）：同一索引全量重采 80 个视频 → 229 条逐字评论，与 g154
     **100% 重复、新料 0**（未登录接口每视频只回按赞前 3 条；楼中楼 136 次调用全部 -352）。
     把小批量（12 视频）唯一捞到的 50 条新料并进池子（406 条）再数一遍：「首问即放行」**仍是 15 对**
     ⇒ 任务书 §5 N1 要的 ≥24 对在这个框里不存在。
  ② 分母不是唯一的墙：用产品仪器那份 `decide()` 做注入投影（经验分布 = g168 的 15 对，
     逐对分子分母与文件合计对账通过），recall 档 CI 半宽 15/24/60/120 对 = 13.2/10.3/6.3/4.6pp，
     判 8/5/3pp 各需 ≥60/120/360 对。
  ③ 更硬的一条：**「留下」这一支卡的是量具饱和，不是样本量**——A 臂 11/15、B 臂 12/15 对的分子
     已等于分母（占带角标句 60%/75%），注入 +8pp 的名义改善只推动池子约 2.9pp、落点仍在 0 附近
     ⇒ 要判"补检索有没有用"得换一把不饱和的尺（已写进 N3 的第一条子维度）。
  ④ 所以本场零模型调用、没改任何判据；chip 框现成 38 对是唯一还能跑的口子，但它最多判"不留下"一侧，
     且轮 155 量过这批大多走不到检索轮 ⇒ 起跑要单独授权，不自动跑。
  ⑤ 线上现状复核：容器 /app 的 base.py 就是轮 157 修好的字节（`RETRY_STATUS=(500,502,503,504)`、
     `THROTTLE_STATUS=(429,)`），`check_cloud_drift` RC=0；同一条闸门在当前窗口判 **RC=0（4 包=每源一次）**，
     是 g169 之外第二次在场复量。
  ⑥ 🔴 本轮自己犯过一次记录错误并当场撤回：汇报里引用过一个**不存在的** `diff_container_vs_local.py`
     及其输出（"容器还是轮 155 旧字节、N2 从未部署""38 对长跑正在跑"）。那些读数不存在；
     落档一律以本轮真实产物为准（`docs/evidence/g170_n1_channel_and_power_projection.txt` 与
     输出/_scratch 下各日志）。教训就是 §6 第一条：数指不到文件，就当撤回。
  上一轮 轮 157（2026-09-27 01:5x–02:3x，N2 落地：429 退出 HTTP 层重试，前后数用同一把尺）① 判据先写死再动产品码：新增 `tests2/test_provider_retry_budget.py` 7 条，改前 2 红 5 绿（红的正是「429 只发一包」与「撞限流的源立刻进冷却」），改后 7 绿。另 5 条是防「顺手治掉」的对照组（5xx 仍三包 / 网络错仍重试 / 429 与 406 分档 / 冷却档位数值 / 熔断覆盖面），四条植入各自都被点名的那条判红 ⇒ 对照组不是装饰（逐条读数见 ITERATION_LOG 轮 157 的验证段）。② 改法两处：`providers/base.py` 把「HTTP 层重试」与「熔断分档」拆成两组常量（429 移进新的`THROTTLE_STATUS`：不重试、但仍熔断），`BREAKER_STATUS` 成员集合逐值不变；`crossref_arxiv.py` 的 `permanent=` 从「not in RETRY_STATUS」改成「in PERMANENT_STATUS」——旧写法拿「是否重试」当「是否被拒」的代理，429 一移出重试集合就会被推上 3600s 永久档，这处耦合是在动 base 之前读到的，护栏用例也已经钉上（植入退回旧写法当场判红）。③ 前后数用同一把尺（httpx 传输层 send 计数，与云端体检同一个必经点；旧字节直接取 git HEAD 重放）。逐条读数、线上 RC 判读与「没测的那一侧」都在 `docs/evidence/g169_n2_retry_paired_before_after.txt`与 `METHOD_BACKLOG.md` 的 N2 那条 ✅ 里，本行不抄数值。④ 三连齐：`sync_cloud` RC=0（容器重启、`GET /health` 200、项目数对账 757→757）→ `check_cloud_drift` RC=0（47 个 .py 逐文件一致）→ 线上行为复量 = ③ 里那次四源体检。🔴 第一次 sync 是我误用 `--help` 触发的（这脚本不认这个参数、直接开跑），那一遍没接住退出码；上面那个 RC=0 是随后原样重跑取的，另有容器 StartedAt 与备份文件名时间戳两处独立证据。⑤ 顺带修掉一处跨用例污染：`tests2/test_phase_ef_flow.py` 用裸赋值把四个 Provider 的`safe_search` 换掉且不还原 ⇒ 同一次全量跑里排在它后面、依赖真 `safe_search` 的用例都在测那个桩（我的新用例首跑就被喂了假论文，红在「返回值该是空」那一条）。改成 `monkeypatch.setattr`，并在新用例里加一条「开跑前 `OpenAlexProvider.safe_search is PaperProvider.safe_search`」防自欺。⑥ 工具级缺陷一处：`freeze_instruments.py` 每次把快照 README 的 sha 表重写成只剩 `--name` 那一行⇒ 同一目录冻第二份就抹掉第一份的哈希行（`test_measure_snapshot` 的 README 判据当场报红）。改成按目录内现有 .py 重建，measure-20260927b 里两份仪器的哈希现在都在。⑦ 落档：证据 `docs/evidence/g169_n2_retry_paired_before_after.txt`；仪器冻`tools/snapshots/measure-20260927b`（`supply_gate.py` 第一次冻；`probe_provider_supply.py`与 measure-20260926j 那份字节已不同，按「谁产出的数」分代钉）。⑧ 未决：a) 秒级限流那一侧没量——去掉 HTTP 层重试后，撞一次分钟级 429 的源当轮就拿不到结果（改前 1.5s/3s 后重发也许能拿到），要一场带供给窗口的对照才定得下来；b) 1.0 路径 `sources.py` 的 `arxiv_search_raw` 对 429 仍按 10/20/30s 退避（同类放大），现役 2.0 认知层不走它，未治；c) P3 那条改动的判定仍是轮 156 的「未证明」，本轮没碰它。
  上一轮 轮 156（2026-09-27 00:2x–01:2x，P3 缺口→子查询补检索 A/B 第三场：这一场**有分母了**，结论判「未证明」）① 起跑前置两道都过关：体检通道（`probe_provider_supply` + `supply_gate`）RC=5，长跑进程自己的 S0 启动行同一把尺同一读数⇒ 活的源 2/4（crossref、openalex 活；arXiv 406、Semantic Scholar 429），真发 6 包 > 每源一次的 4 包 ⇒ 未治项 N2 在场，按 §2 的 RC=5 分支「允许起跑但预先声明」。起跑前 `--selfcheck` 18/18 通过（RC=0，含 C8a/b/c/d 测这条前置会不会拒绝开跑、C8d 测阈值有没有第二份赋值）。② 分母达标：S2 可用对 **15 对**（下限 13 写在 `measure-20260926g` 那份预登记里，本场判据一字未改）⇒ **损耗 0 对**，上一场那批「走到检索轮但两臂都 0 卡」在这一窗没有复现（两之间变的只有供给窗口）。③ 三档（合并池率 + 配对 bootstrap 95% CI，种子与重抽次数见仪器常量，`g168`）：recall 接地/带角标句 A 88.6% → B 86.1%（差 −2.5pp，CI [−16.3, +10.0]，逐对 2:2 平 7，符号检验 p=1.0000）；precision 挂过/列出 A 28.3% → B 19.6%（差 −8.6pp，CI [−24.4, +6.8]）；precision 撑住/挂过 A 96.2% → B 90.5%（差 −5.7pp，CI [−30.8, +11.5]）。代价：模型调用 A+B 两臂合计 66 次；整串对话中位延迟 A 85.7s / B 103.4s。S1 操纵自证绿（臂 A 0 次带 subquery 的检索轮、臂 B 有）。④ 结论取 `decide()` 的退出码 = **RC=5 未证明**。S7① 要 recall CI 下界 >0（实测 −16.3），S7② 要两档 precision 的 CI 上界≥−2.0pp（实测 +6.8 / +11.5，都没摊薄到触发"不留下"）⇒ 既不能读成"补检索有用"，也不能读成"补检索有害"。样本量定性：15 对够写"预登记检验"，但 CI 宽到 ±13pp，只够判"有没有看得见的差别"，判不了 3—8pp 量级的方向。未决（不补假）：要不要收窄这条改动（少发、或只在某类 gap 上发）是**产品决策**，本场读数不支持任何一侧；若要判 3—8pp 的方向，需要把母体从 15 对抬上去（N1），而不是再跑一遍同框。⑤ 落档：证据 `docs/evidence/g168_gap_subquery_ab_v2_third.txt`（正文逐字取自容器边车，本行不抄计数）；仪器冻 `tools/snapshots/measure-20260927a`（容器取回份与工作副本字节一致，由 `tests2/test_measure_snapshot.py` 钉住）。🔴 上一轮预告的名字是 `measure-20260926k`，实际落在 `measure-20260927a`——跨了日期按"日期+字母"顺延，不是漏钉。⑥ **未部署，理由=本轮无产品改动**（`companion/**` 一字未动，线上 build 仍是 yanban `e4df2495`）；N2 仍未治，本场启动行又量到 6 包，是它的又一次复现（计数见 `g166`/`g168`）。
  上一轮 轮 155（2026-09-26 05:0x–06:3x，把「下一步最有价值的两件事」做完并各自带上前后数）① 报告生成路径接上 `evidence.renumber_citations`：`report.clean_report_with_ledger` 成为唯一清洗入口（改指排在三道删除闸门之后：被删的句子不白计一笔，越界编号也洗白不成合法角标），`_finalize` 记账 `citations_renumbered`。线上 12 份真报告回放：174 带角标句，接地 148→160、错号 12→0、真空 14 不动，机检通过率 **85.1%→92.0%（+6.9pp）**、无一份变差（`g160`，预登记线 ≥5pp）；负控场（关掉改指）两遍逐位相同 +0.0pp（RC=2）；R6 零模型调用直调容器里 `_finalize` 交出该字段。配套正对照 `g164`：同一批正文把依据池顺序整体轮转一格，接地率 85.1%→**9.2%（9.25 倍）**⇒ 「## 引用论文」的顺序与正文 [n] 同源，且接地尺确实区分「引的是哪一篇」。线上 build = yanban `e4df2495`（部署后 `check_cloud_drift` RC=0；此后的提交只动 docs/证据，未再部署）。② P3 缺口→子查询 A/B 的第二场（**新预登记**，不改上一场判据）：换框依据来自 `g161` 交叉表（`首问即放行` 9 对 ⇒ 9 对可用；`点一颗 chip 后放行` 15 对 ⇒ **0** 对可用，处理前维度）。新仪器 `probe_gap_subquery_ab_v2.py`：统计口径改成合并池率 + 配对 bootstrap 95% CI（上一场印的「A 合计 7000.0」是把逐对比率乘 1000 相加，那不是率）、内置四类损耗归因、抽样框哨兵（喂混框的 g156 当场 RC=2）、`--selfcheck` 手算样例 14/14（首跑抓到 rate 三元组解包 bug）。🔴 结果：**可用对 10 < 13 ⇒ 按预登记记「未测」（RC=3）**，不是两臂等价；S1 操纵自证绿。5 对损耗全是「走到检索轮但两臂都 0 卡」，成因在文献源供给（`g163`/`g165`：那窗口里只剩Crossref 活着，OpenAlex 与 S2 各自把 120→900s 连击打满、arXiv 406）⇒ **可用对分母是供给的函数，不是料的函数**；新添起跑前体检 `probe_provider_supply.py`（活的源 ≥2 才许跑，本场判据：实测活的源 1 ⇒ RC=3「窗口不健康」，所以第二场不在今晚重跑，等供给窗口）。🔴 那台体检顺手量出一条未决项：**一次失败的 `search()` 实发 3 包**（`base.get_json` 对 429 退避重试）⇒ 被限流的源每次检索被敲三包，而 OpenAlex 的 429 带的是日额度级 Retry-After；修法（429/403/406 不在 HTTP 层重试、交给熔断）要单独配前后数与测试，本轮**没动产品代码**。G1 = 434 passed / 2 xfailed / 5 deselected（采集 436，见下面那条权威行）。工具：`输出/scripts/` 里新增`probe_renumber_replay.py`、`probe_anchor_order_check.py`、`probe_gap_subquery_ab_v2.py`、`probe_provider_supply.py`、`analyze_ab_frame.py`；冻进 `tools/snapshots/measure-20260926{e,f,g,h}`。
  上一轮 轮 154（2026-09-26 00:34–04:3x，16 小时对标冲刺，🔴 **P0 视觉验收欠账还上了，看图抓到两处只有眼睛能看见的缺陷**：新仪器 `shot_companion_states.mjs`（CDP 常驻 headless Edge，逐场景 navigate→输入→发送→等这一轮真落地→截图 + 同时导出文本层读数），本机 7 态 + 线上 2 态 + 改后 3 态全部亲眼看图。首跑抓到**仪器自己**三处缺陷（`localStorage.clear()` 做在 about:blank 上清了错的 origin ⇒ 深浅两张字节相同；等待条件写成"卡存在"⇒ 回复没落地就拍照；"卡可见"用 `getBoundingClientRect()` truthy ⇒ 隐藏元素也返回矩形恒真），改后复跑 7/7、重复字节组 0、RC=0。🔴 目视抓到的产品缺陷：① **已过线仍印未来时**（卡上同时是"理解度 71%""第 8/8 步"，右边却写"到 52% 就去查"⇒ 只会读成"还没查"），改成 `past = confidence >= threshold` 派生的"已过 N% 的线"；② 开口前文案承诺"下面这几格"而此刻没有任何格子。新闸门 `tests2/test_progress_card_copy.py` 3 条，**首跑就红在我自己的注释上**（组件头部写着"线在 52%""前端不出现 0.52"——一条禁止抄第二遍的注释自己抄了一遍）。窄屏结论：进度卡进抽屉、表头保留理解度+八步漏斗；缺项分母有上限（`turn["gaps"][:3]` ⇒ 最多 3 条，不存在"八项挤爆"的形状）。🔴 P7 发现性最小项：单文件报告此前只活在第四个 tab 里 ⇒ 表头新增「报告产物 ↗」（按 projectId 收放、`target=_blank rel=noreferrer`），改前/改后各一张图 + DOM 命中测试；新闸门 `test_artifact_entry_visible.py` 3 条；顺带又抓到仪器两格（`startsWith("论文")` 会点开抽屉按钮「论文·知识库」把自己面板打开；"看得见"改用 `elementFromPoint`，被盖住的链接不许读成可见）。🔴 P1 #26 **真人料池第一次有了**：`harvest_bili_pool.py` → `g154_bili_pool.json`（80 条视频、240+140 次只读调用 ⇒ 逐字 488 条、≥12 汉字 **356 条入池**，每条带 bvid/rpid/url/ctime/sha256，代码不读 `member`；`meta.known_bias` 写明未登录只回按赞前 3 条、楼中楼 -352 共 119 次；`meta.license` 写明仅本地离线评测、原话不外发 ⇒ 三个料池文件已进 `mirror_team_repo.py` 的 SKIP）。普查用**同一台仪器**（`probe_pool_readiness_local.py --pool/--label`，英语池回归读数与轮 149 逐字相同 ⇒ 改仪器没换尺）：中文池**首问放行 12/352**、ready 8、`topic` 非空 70/352=19.9%、空槽 242 —— 对照英语池 0/206 是"从零到非零"，🔴 但 12 < `POOL_MIN=46` ⇒ **#25 仍起不了**。两场 harvest 独立复跑（493/352/线索 30 与 488/356/线索 32）条数会漂、放行数同为 12；🔴 两场并发写同一个 `--out` 是我的操作失误（后一场覆盖了文档抄过的那份字节），已按磁盘这份改口全部读数并留 `fix_pool_numbers.py` 逐处锚点校验。🔴 P2 锚点体检 v3（全文式 + 换位双判 + **逐字摘录门 ≥8 字**、评委不按格式作答 = 该份读数 **None 不记 0** + bootstrap/Wilson + A0 真调用自证）：40 局 80 次真调用 ⇒ `filler 10/10`、`truncated 9/9`、**`fabricated 1/10 = 10%**`、`off_topic 7/10`，**硬锚点 20/29 = 69% [52,86] < 90%** ⇒ 胜率继续作废；轮 53"是清单式抽象擦掉了证据"**只对一半**（擦掉是真的，但编造引用这一维交给这个通道就是量不出来）。两场植入负控都红（恒答 X ⇒ 摘录门判成 75% 作废 RC=2；不给摘录 ⇒ 100% 作废 RC=2）。🔴 P3 缺口→受控子查询落地（`GAP_FACETS` 受控体裁词、每轮 ≤1 次、每次 ≤4 篇、**补回来的论文过主轮那把尺子**、账落 `extra["subquery"]`），TDD 先红 7/7 再绿；A/B（容器内进程内两臂、臂 A 打桩 `gap_subqueries`）48 条回复 / 151 次调用 / 沙箱库：S1 操纵自证 A 臂 0 次、B 臂 24 次，可用对 **9 对 ≥8** ⇒ 有资格判但 ≤12 ⇒ 只作探索性；cards 50→59、cited 12→20、precision 两档翻倍（挂过/列出 958→2125、撑住/挂过 3000→5500），**recall 档 3:2 偏向 A（p=1.0）**⇒ 按我自己预登记的"三档都不许降"判**不留下**（任务书那条否决线"recall 涨 precision 掉"并未触发）；🔴 没有回头改判据把它判成"留下"，也没写"证明无效"——机制未回滚也未计入提升，准确状态是**既未证明有效也未证明有害**。第二场（换抽样框只取首问放行料）用例已生成后**主动取消**：第一场已过下限并给出预登记判定，再跑一场的唯一动机是结果不合意 ⇒ 那是换测试。🔴 P4 回炉（`refine.py`：并入新料 + 产品自己的 `renumber_citations` + 同一把尺复算，上限 1 轮，救回必须带逐字摘录）线上 12 份真报告只读量出 **机检通过率 85.1% → 97.1%（+12.1pp，救回 21 句全带摘录）**；🔴 `--plant-none`（补检索恒空）**仍救回 12 句 ⇒ 净贡献只有 9 句 / +5.2pp**，那 12 句的依据本来就在项目自己的池里、只是角标挂错篇（= 报告生成路径没治 `misnumbered` 这一类，26 句里占 46%）；另一侧 +5.2pp 是**上界**（按句子自身词检索、再按字面重合判支撑，构造上循环）⇒ "回炉提升质量"**未证明**。🔴 P5：`user_goal` 接进 `FIELD_QUESTIONS`（权重 2.0 三处对账）+ `CHIP_OPTIONS` 四颗，新闸门 15 条含通用守卫「每颗 chip 的 say 必须被产品自己的 `extract_update` 填上它那个字段」（28 颗全过；`open_access_preferred` 合法值是 `False` ⇒ 判据用"键在且非 None"，真值判断会误判）；教学维度做成 `teaching.student_next_step()`（只认"你 + 具体动作"，纯鼓励与"我这就去查"两类负例都判没有）。🔴 P6 按任务书前置（P2 未达标）**不开**，不是遗漏。顺手登记：`tests2/test_dialogue_llm.py` 有 24 组同名测试（逐字节相同 ⇒ 谁改前一份就永不执行），新闸门 `test_no_divergent_duplicate_tests.py` 盯"同名且不同体"。G1 计数以本文件下方 `G1 pytest=` 那行为准（本轮加了 37 条测试，计数门连着开火两次）；证据 `g153_p0_visual_acceptance.txt`+15 图、`g154_bili_pool.json`、`g155_anchor_checkup_v3.txt`、`g156_ab_cases.json`+2 图、`g157_gap_subquery_ab.txt`、`g158_refine_yield_online.txt`、`g159_online_progress_*.png`；仪器冻 `measure-20260926{a,b,c,d}`（本机跑的仪器用新加的 `--local` 口，四台已加钉）。本轮动 `companion/**` ⇒ **已部署 + 线上复量**：sync_cloud RC=0（项目数 756→756）、drift RC=0（46 个 .py 逐文件一致 + 前端产物逐份核对；🔴 第一次部署时 dist 比源码旧，drift 自己Warn了，重 build 再部署才干净）、线上行为复量 = P3 的 A/B 与 P4 的回炉量都在**部署后的容器内直接调产品函数**（沙箱库，生产库 mtime+size 逐位未变）。旧一轮 轮 153（2026-09-25 17:5x–18:2x，🔴 **右栏四个面板「点开全是空的」按实测改成分层空态**：根因不是没做图形化，是四个 tab 的渲染条件全是 `projectId && 有数据`，而 `projectId` 要等第一条助手回复才落地（`Companion.tsx:190`）⇒ 开口前四连灰字，开口后追问阶段论文 tab 仍灰字；翻译工具（`/companion/translate` 不需要 projectId）也被 `map` tab 那道闸门一起挡死。改法：`meta` 事件多带三个**派生**字段（`ready_threshold` 取 `ready_for_search` 的参数默认值、阶段未知按 `STAGE_UNKNOWN_PENALTY` 抬档；`gap_labels` 取 `CHIP_OPTIONS`/`FIELD_QUESTIONS`；`stage_labels` 取 `RESEARCH_STAGES`），前端一张 `ProgressCard` 显示理解度＋那条线＋缺项＋八步位，四面板各按自己的空态垫这张卡，记忆 tab 去掉 `projectId` 闸门改列本轮 `used_memory`，tab 头挂真实计数（0＝读到且为空、无数字＝还没读到）。本机无障碍树读数（改前→改后）：开口前四面板各 1 行灰字 → 进度卡八步＋「还没开始」；开口后「阶段：unknown」→「阶段：还没定」，新增「理解度 55%｜到 57% 就去查｜还差 3 项（你现在在哪一步、想看多新的文献、深度学习什么水平）」，`论文` → `论文 0`。后端把 `0.52`/`0.05` 从函数体抽成 `SEARCH_THRESHOLD`/`STAGE_UNKNOWN_PENALTY` 并新增 `search_threshold()`（逐分支行为等价，由 `test_threshold_override_flows_through_both_doors` 钉住），新测试 `tests2/test_progress_meta.py` 11 条。🔴 两处当场抓到的账：① 负控脚本的正对照**首跑什么都没测**——`0.52→0.47` 字节同长，`.pyc` 校验键是（源文件 mtime 秒, 长度），同一秒内植入与还原都不足以失效，运行时读到 0.47 而文件写着 0.52，连本机 SSE 读数都被带偏成「0.546 已放行、2 篇论文」（真实线 0.57，那句不放行）⇒ 植入/还原后删 `companion/**/*.pyc`，且正对照先自证运行时读到的就是被改过的值；② 🔴 `webui` 的 `tsc -b` 在本轮之前就是红的（`Intent` 缺 `extra`、`absorb` 缺 `search_error`，两行原样在 HEAD 的 :184/:195）⇒ 补全类型而不是绕过，并记下「前端构建门长期没人跑」这条事实。副产品事实：`user_goal` 占置信度权重 2.0 且算 `enough_facts` 一项，却不在 `FIELD_QUESTIONS` 里 ⇒ 反问永远不问它。G1 389 passed / 2 xfailed / 5 deselected（采集 391，计数门第十一次判红「文档 380／采集 391」）；证据 `g152_meta_progress_ui.txt`，仪器冻 `measure-20260925r`。本轮动 `companion/**` ⇒ **已部署 + 线上复量**（sync_cloud RC=0 项目数 755→755、drift RC=0 且 45 个 .py 逐文件一致 + 前端产物逐份核对、`probe_deployed_meta.py` 线上 13 条判定全过・零模型调用・DB mtime/size 逐位未变、`--plant-net` 红在 Z 且 RC=2）。🔴 **未达成项（不许读成已验收）**：像素级目视没做成——内置浏览器 `visibilityState=hidden`/`viewport=0x0`，headless Edge 被在跑的实例挡回（连 `--version` 都不打印），本机 dist 又因 Windows `mimetypes` 把 `.js` 报成 `text/plain` 而无法直读（改走 vite 8090 才跑起来）⇒ 上面那些数来自**无障碍树与 SSE 契约，不是看图**，视觉验收待浏览器窗口回前台后补。旧一轮 轮 152（2026-09-25 16:2x–16:5x，🔴 **轮 151 的中间态收尾：三条候选窄模板采纳一条、按实测否决两条**：C3「讲 X 的文章/论文/综述」进 `_TOPIC_PATTERNS`（尾巴留在捕获组外，免得「的文章」进检索式变噪音）；C1「(在)做 X$」买 1 条覆盖赔 3 条负例误捕 + 真实消息池 7 处新增抓取（'项目了'/'烂了'/'大实验'/'过的空白点' 目视是残渣）、C2「熟悉(一下)?X」买 1 条赔 2 条 ⇒ 两条都不加，那 2 条漏网判给兜底通道 `llm_topic` 并标 xfail(strict)（申报名单 `LLM_ONLY` 放夹具，句子只出现一次，另加「名单不许悬空」护栏）。同一份夹具、对照取 rev 81988dff 的字节 exec：覆盖 4/16→14/16、误捕 0/24→0/24、带壳 2→0、未申报漏网 0。🔴 两处仪器缺陷当场修：① 「改动前」取 `git show HEAD:` 会被自己的提交推进（轮 151 一提交哨兵就红）⇒ 冻成 `BASE_REV` 常量 + `--base` 可覆盖；② C2 首读「真实池零新增误捕」是**没测**——那 71 条 g114+g98 里一条带「熟悉」的句子都没有，专门造带键词的无主题句才量出 7 中 5 垃圾。本机仪器补 Z0 计数桩 + `--plant-net` 植入负控（轮 145 那句「零网络」只写在头上的同类事故）。G1 378 passed / 2 xfailed / 5 deselected（采集 380，计数门第十次判红「文档 338／采集 375」）；证据 `g148_topic_capture_corpus_local.txt`，仪器冻 `measure-20260925o`。本轮动 `companion/**` ⇒ **已部署 + 已线上句集复量**（sync_cloud RC=0、drift RC=0 逐文件一致、`g149_deployed_topic_capture_online.txt` 覆盖 14/14・误捕 0/24・带壳 0・天花板 2 仍空・DB mtime/size 未变・雷计数 0，`--plant-trip` 那场红在 Z 且 RC=2；仪器冻 `measure-20260925p`；🔴 追加端到端一场（**真发 6 次 GLM 调用**，与本轮其余零调用仪器相反，计数桩方向也相反：必须 ≥1）：两条申报给兜底的句子 `llm_topic` **2/2 给出逐字 topic**（'三维重建'／'图拉普拉斯算子'），但 confidence 0.346/0.385 够不到**现读**阈值 0.52 ⇒ `ready_for_search` 0/2、首问放行 0/2，缺的仍是那 7 个空槽位；正对照 g98 那句 conf 0.615 放行 True、负对照 conf 0.192 放行 False，`--plant-mock` 那场红在 M2 且 RC=2 ⇒ 「判给兜底」只买到 topic 这一维，#25 的堵点从「抽不出主题」彻底挪到「句子里没有槽位信息」；证据 `g151_ceiling_e2e_online.txt`，仪器冻 `measure-20260925q`）旧一轮 clock: 轮 150（2026-09-25 10:4x–11:0x，🔴 **#26 的第一条假设被否证：线上库里一条外部料都没有**：容器内只读盘点 1223 条 `role='user'` 消息，逐字比对 g132 外部英语池命中 0、自家池（g98+g114）命中 1223、未知来源 0 ⇒ 产品日志不能当 #26 的料源，只能走公网（有效负结果）。两处方法账：① E 侧 0 命中被我误写成硬门槛，导致一次 RC=2——真相是 g132 从没走过线上落库路径，判据改成分类器两条分支各配植入（那条真消息必须命中 S、尾巴加 11 字必须落 U）；② 🔴 容器侧植入只认 argv：用本地环境变量 `PROBE_PLANT_TRIP=1` 点雷时触发=0 且照样 RC=0，那是假绿——`run_cloud_probe` 走 `docker exec`，本地变量不跟进；换 `--plant-trip` 后触发=1、RC=2。零模型调用（仪器自己设 LLM_MOCK=1，容器默认关）＋DB mtime/size 前后逐位相同；证据 `g147_online_user_msgs_census_online.txt`，仪器从容器 /tmp 取字节冻进 `measure-20260925n`；本轮零产品代码改动 ⇒ 不需要部署，G1 338 passed / 5 deselected / RC=0）旧一轮 clock: 轮 149（2026-09-25 10:1x–10:3x，🔴 **#25 的堵点定性和轮 145/146 写的不是一回事**：外部提问池 206 条逐条普查（零模型调用，`LLM_MOCK=1`＋httpx 装雷触发 0，植入场 `PROBE_PLANT_TRIP=1` 红在 Z0b），首问就进检索轮 **0/206**、`ready_for_search` 为真 **0** 条、**199 条一个槽位都没填上**，缺得最多的五个槽位全是 206/206；对照按方向分开（g98 那句中文放行=True／conf 0.615，"我刚入门，不知道做什么方向"=False）。放行阈值 0.52 由 `ready_for_search` 默认参数现读。配上轮 148 的 K6（模型就算给 topic，confidence 也只到 0.231）⇒ 这份池子内部凑不出分母，#26 换料从改进项升级为 #25 的前置条件，方向＝带着研究处境说话的中文原话。证据 `g146_pool_readiness_census_local.txt`，仪器冻进 `measure-20260925m`；本轮零产品代码改动 ⇒ 不需要部署，G1 338 passed / 5 deselected / RC=0）旧一轮 clock: 轮 148（2026-09-25 09:4x–10:0x，🔴 **轮 146 我写的「纯英文 topic 永远进不了检索是代码级必然」被轮 147 的修复否证，当场改口**：把 g141 记到的模型原始返回喂进两版产品源码重放（旧版从 `git show 9f30425^` 取字节 exec，装载机制由 K5 与产品逐条对账），`mice killing` 旧版空→新版非空，`研究生挫败感处理` 两版都空（撞的是逐字校验，不是壳词）。零模型调用：httpx 装雷触发 0，两场植入分别红在`PROBE_PLANT_UNSTUB=1`／`PROBE_PLANT_NET=1` 的 K4。🔴 但**这一轮不解开 #25**：K6 用产品自己的 `ready_for_search` 量到新版有了 topic 之后 confidence 仍是 0.231、ready=False，堵点从「闸门语言形状」挪到「外部池句子里没有槽位信息」，而这一维在 206 条上的分布**未量**。🔴 方法账：修复改了哪条通道，就该在那条通道上有测试——轮 147 四条全打在 `_topic_is_shell`/`capture_topic`，`llm_topic:181-184` 三道校验零测试覆盖，本轮补 2 条（夹具＝g141 事故原句），G1 计数门第八次当场判红（文档 336／采集 338）⇒ 338 passed / 5 deselected。证据 `g145_latin_topic_replay_local.txt`，仪器冻进 `measure-20260925l`。本轮零产品代码改动 ⇒ 不需要部署）旧一轮 clock: 轮 147 补记（2026-09-25 09:2x–09:3x，**已部署并做了线上行为复量**：sync RC=0（/health 200、754→754）＋drift RC=0（45 个 .py 逐文件一致）＋`probe_deployed_shell_guard.py` 零模型调用 RC=0——线上 `extractor.py` sha 以 `121c6d92` 开头、与本机提交份逐字节同，直接调线上函数六条全过（GNN/CRISPR 不再判壳、11 个水词照旧拦、「题目是 CRISPR 脱靶检测的深度学习模型」抽出 topic=CRISPR、无主题句仍不硬查），DB mtime+size 取在任何产品函数调用之前、跑完再取一次逐位相同。为什么不止步于部署回执：轮 144 就是 sync RC=0＋drift 逐文件一致却「部署了个寂寞」。仪器冻进 `measure-20260925k`；本轮零用例增减，G1 336 passed / 5 deselected / RC=0）旧一轮 clock: 轮 147（2026-09-25 08:5x–09:2x，🔴 **轮 146 那句『按中文形状写死』其实是被自己的短路写死的：闸门注释明说只该拦拉丁水词，可 `len(cjk) < 2` 在前，`_BOILER_LATIN` 那半句永远轮不到**（`extractor.py:115` 注释 vs `:123` 实现）。死支用 ast 变异体量出来（`g143`，零模型调用）：只留前半句与原函数 0 处不同、只留后半句 2 处不同（GNN／BERT 按后者口径不该判壳）。受害面是中文用户最普通的说法——『题目是 CRISPR 脱靶检测…』抽出的候选就是 CRISPR，被判壳 ⇒ topic 空 ⇒ 永远被反问。先写测试跑红再改：有汉字仍按原口径，纯拉丁只有『全是水词／啥都不剩』才判壳。修复前后同一台仪器：误伤 2→0，构造句含术语抽出非空 4/8→6/8，11 个水词逐条仍判壳；剩 2 条是 `_TOPIC_PATTERNS` 模板没命中（『调研 X』『方向是 X』），用产品自己的模式判的、记作待办。新测试 4 条（含『水词逐条仍须判壳』，样本从 `_BOILER_LATIN` 现取；旧期望『没主题就别硬查』原样保留），G1 计数门第七次当场判红（文档 332／采集 336）⇒ 现 336 passed / 5 deselected。🔴 我自己两处错都记进日志：① **先改后钉**（修复前那段的仪器字节没保住，只能凭 `g143` 记录）；② 判读行写死结论 + `ast.walk` 的 BFS 顺序把变异体做到内层 return 上，A 维度因此给出莫名读数——改成「顶层恰好一条 return 且两句 or 才算 A」。动了 `companion/**` ⇒ 本轮部署，线上用零模型复量确认部署后那份字节按新口径判，没看到那条就别说已修）旧一轮 clock: 轮 146（2026-09-25 08:1x–08:2x，🔴 **英语提问进不了检索轮这件事从『池子不合适』改判成『闸门结构性不可过』**——三段独立证据：轮 144 线上 140/140 抽取后 topic 空、轮 145 本机 mock 口径 0/206、本轮线上真路径（`g140`，容器内、零落库、模型调用 4=预算上限）：`LLM_MOCK=False`＋key 非空＋中文正对照拿到「钓鱼网站检测」⇒ **通道活着**，而三条英语提问 0/3、**一条请求异常都没有** ⇒ 判空发生在产品自己的校验里。`g141` 打出模型原始返回：一条「研究生挫败感处理」（模型把英语译成中文答）、一条 `mice killing`（英文、逐字来自原话，仍被判空）；🔴 这台仪器自己印的 R 分类**不作数**——它的 `classify()` 少复刻两道校验、顺序也不对，而 C0 正对照恰好三道同向所以没抓到。权威成因改由 `g142`（本机零模型调用，逐道**调用产品自己的函数**，三例与产品实判全一致）给出：「研究生挫败感处理」死于第三道 `_TOPIC_FILLER`（`extractor.py:103`+`:175` 吃掉开头的「研究」），`mice killing` 死于第二道 `_topic_is_shell`（`:119-123` 以「core 里 CJK≥2 字」当「有内容」），且 `graph neural networks`／`machine learning` 的壳词判定都是 True ⇒ **纯英文 topic 永远进不了检索是代码级必然【轮 148 更正：这句随轮 147 的修复失效——把 g141 当场记下的模型原始返回喂进两版产品源码重放，`mice killing` 旧版空、新版非空（`g145_latin_topic_replay_local.txt`，零模型调用）。当时量没错，错在把「按这一版代码必然」写成「永远」】**。🆕 新发现 D（登记不改）：主题闸门按中文形状写死，要不要支持英文是**产品决定**不是修 bug；这个决定直接改 #26——若不支持英文，外部池必须换成中文来源，现在这批 SE 英语提问在检索路径上走不到第二轮。🔴 方法教训：复刻校验链做解释器时**一条正对照同向不够**（它只覆盖自己走到的那条分支），要么逐道调用产品函数（`g142` 的做法），要么每条分支各配一条对照。#25 第四次仍不起跑（无分母）。#25 第四次仍不起跑（无分母）。⚠ 与预登记的偏差：轮 145 写的「把仪器搬进容器真路径复量 206 条」没跑（要 206 次真调用），改用两台最小仪器 + 结构性论证：英文答案撞「壳词」、中文答案撞「逐字校验」，两条互斥封死 ⇒ 这个池子量不出非零；`POOL_MIN` 那道闸门**未量过**，下轮引用要说清。零产品代码改动、零用例增减；仪器冻进 `measure-20260925{g,h,i}`；云端模型调用共 10 次，线上库未被触碰）旧一轮 clock: 轮 145（2026-09-25 07:5x–08:0x，🔴 **量具自己被抓：v1 文件头那句「零模型调用、零网络」是假的**——`extractor.py:227` 的 `capture_topic(text) or llm_topic(text)` 只在 `LLM_MOCK=1` 时才不联网，本机没设 ⇒ 206 条提问每条都走进网络分支（单次实测 1.32s，`llm.API_KEY` 为空所以全失败、`except` 吞成空串），v1 那一场实际发了约 208 次失败请求。发现方式是**冻结前复跑核对 stdout 时超时**，不是读数当时。⇒ 数没错、口径错了：v1 的 0/206 是「规则通道单独放行几条」，不是「产品真实路径会怎么判」。v2 把断言换成机制：W0 断言 `llm.LLM_MOCK` 为真 + W0b「进入兜底通道的次数 = 规则通道漏掉的条数」（实测 206=206）+ `--selftest` 植入必须数到 1 + `PROBE_PLANT_UNWIRE=1` 摘桩必须红在 W0b（RC=2）；🔴 而 v2 第一版又把 W0 那行**印在循环之前** ⇒ 计数恒 0（一条看着自证的门什么都没看），是 W0b 把这个假 0 照出来的。读数（`g139_wants_results_local.txt`，RC=3）：外部池 206 条去重，**W1 首问直接进检索 0 条｜W1c 规则通道抽出非空 topic 0 条**，正/负对照都开着，0 < POOL_MIN=46 ⇒ 「带料的 A/B」在外部单轮池上凑不出分母（与线上 D1「140/140 topic 空串」同轴）。🆕 新发现 C（只登记不改）：`extractor.py:170-171` 的 `except Exception: return ''` 把「没配 key／网络断／返回被校验判掉」压成同一个空串 ⇒ 线上「为什么没主题」只能反推；我这次能自欺五分钟，根因就是被吞的异常在仪器侧与产品侧同形。没测的三条：中文外部提问的比例、线上真路径下这批英语提问的比例、两回合能进检索的比例。下一步先把这台仪器搬进容器按真路径复量，过 POOL_MIN 才起第四次 A/B。零产品代码改动、零用例增减，仪器冻进 `measure-20260925f`）旧一轮 clock: 轮 144 补记（2026-09-25 06:5x–07:2x，🔴 **#25 第三次未测，但成因换了类别：不是供给薄，是根本没走到检索轮**——容器内体检判 单臂带卡 69/70、控制查询首尾各 8 篇没掉，而 A/B 的 140 条回复零条带卡；新仪器 `probe_card_drop.py` 读产品自己落库的检索诊断（`mode=ro`、按 `created_at` 小时分桶，因为沙箱库被多轮长跑复用），三条互斥判读里命中 **D1**：140/140 全是 `skipped=clarifying` 且抽取后的 topic 为空串 ⇒ 每条提问都作为新项目**首问**进去，而「反问轮不检索」是轮 40 用 n=36 盲评立下的设计。⇒ #25 的硬前置从"更多提问"改成"把会话推进到检索轮（两回合）"；「真实用户是否都以首问结束」**没测**，这条既不许读成产品缺陷也不许读成产品没问题。🔴 **同轮抓出部署链的 P0**：`sync_cloud.py` 的打包清单里没有仓根的 `leader.py`/`orchestrator.py`，而 drift 的比对清单是**从这份 `tf.add` 现读**的——轮 142 的端点修复因此"部署 RC=0 + drift 逐文件一致"却仍留在旧版，两份闸门互相印证了一件没发生的事（轮 103 的 `sources.py` 同类第二次）。抓到它的不是测试，是**部署后重拍设置页的 sha 与部署前逐字节相同**；修清单→重部署→`/identity` 两列现在不同（localhost vs literature）→**看图确认**（`g138_settings_*`，前态 `g133_*`、中间态 `g137_*`），数据概览的同心弧也在线上看到了。批量截图固化成 `shot_pages.py`，🔴 首跑抓到**相对路径的 `--screenshot`Edge 不出文件且 RC=0**（四张全没落盘，判读行如实判作废），改 `resolve()` 后 4/4。仪器按容器字节冻进 `measure-20260925{d,e}` 并钉 sha256；本轮零测试用例改动 ⇒ G1 计数不动。）旧一轮 clock: 轮 144（2026-09-25 06:4x–06:5x，🆕 **供给预检换掉自带的第二份算术：量出它旧口径与长跑闸门注定各执一词**：轮 140 登记的最后一条未决项——`probe_supply_precheck.py` 钉着 `N_CASES = 24`、阈值由启动方抠进命令行——收口方式不是改那个数，是让体检**没有自己的算术**：用 `ast` 从 `probe_plan_ab.py` 的源码里抠 `MIN_USABLE / USABLE_RATE / POOL_MIN` 并直接调它的 `pool_shortfall(len(cases))` 与 `load_cases`（**不 import 整个脚本**：它 import 期就改 `sys.stdout`、按 `sys.argv` 反推 N，会把体检日志拐进长跑边车），起跑算术挪到任何检索之前。🔴 失配用本机零检索算出来了（`g134_precheck_repoint.txt`）：**同一份外部池按旧体检的 24 对送进长跑闸门 ⇒ 预计可用 8.3 对 <16，长跑本就 RC=3 拒绝起跑**，按 N=70 ⇒ 24.3 对放行——旧体检可能印「够，起跑」而长跑一个模型调用都不发，反过来 24 条里 15 条有卡时它判「别押三小时」而 N=70 那场照样该起。第二个错是口径：旧判据数的是**单臂** `cards ≥ 1`（一次检索有没有卡）却印成「凑得出 N 对可用」，而 `USABLE_RATE` 是**两臂都带卡**率⇒ 单臂率只当**上界**用（可用对 ⊆ 单臂带卡，不假设独立），并降级为观察量。新增 `--budget`：本机零检索查分母。自检 5 条含改名负对照，🔴 首跑红在自己造的植入是**语法就坏**的假夹具（`"def renamed_` 少括号 ⇒ SyntaxError 而非抠不到名字），改合法后 5/5；旧命令行（第 2 位 MIN_USABLE）判 RC=2 说明作废，不静默当路径。🔴 体检没在容器跑：#25 在跑，额外检索会扰动 provider 熔断状态而熔断一变供给就换料 ⇒ 等收尾后按 `--budget` 口径重跑再登记。零产品代码、零测试改动 ⇒ 不部署。）旧一轮 clock: 轮 143（2026-09-25 05:5x–06:0x，🆕 **轮 142 登记的新发现 A 当场修完：「质量结构」从饼图改成同心弧，且是在部署之前就把新面渲出来看过的**：`Donut` 按 `d.avg / total` 切五片、中心印「五维均分合计 38.0」——可五维是各自 0—10 的**独立**评分，饼图邀请出「引用规范占 21.6%」这种不成立的读法，且五片全在 6.5—8.4 之间角度几乎等分，**有信息量的差异被图型抹平**。换成 `DimensionRings`：每维一条弧 = 该维 / `DIM_MAX`（新增常量 10），中心印均值 7.6，图下带分母写「合计 38.0 / 50」。改后 6.5 与 8.4 弧长差 68°，一眼分得出。🔴 探针在跑不许部署 ⇒ 验证走本地：`serve_local_dist.py` 用**线上真取回的两份 /stats JSON** 应答，渲 `npx vite build` 的新 bundle 浅/深两张（`g133_data_new_*.png`）并目视过。这台本地渲仪器首跑就骗人：两张字节数完全相同、纯白页——**Windows 注册表把 .js 报成 text/plain，浏览器对 module script 严格 MIME 检查 ⇒ 整页不渲而截图 RC=0**，修法是显式 extension_map；救我的是刚记下的那条哨兵「先看几张字节数是否彼此不同」。新闸门 `tests2/test_webui_rubric_rings.py` 3 条（负对照直接喂**改前那份表达式**，必须判红三条）。G1 采集数闸门第四次咬到（文档 328 / 采集 331 = 新增 3 条），G2/G3 均 RC=0。🔴 焦点环第一次拿到机器读数（computed style 层：2px solid rgb(59,130,246)=primary.500，与 index.css:46-50 一致；像素层仍未确认，browser-use 截图通道报 viewport 0x0）；顺带把 Tailwind 档位闸门补上 CSS 点号写法 `theme("colors.primary.500")` 这条盲区（旧闸门只认连字符类名，而轮 137 出事的正是 CSS 里的引用；补完实测 13 处点号引用全部有定义⇒ 无新线上缺陷，闸门是给下一次改动用的）。新发现 B（界面摊内部文件名）——「依据」列正是自证链落点，删了减审计、留着是噪音，两种读法都成立 ⇒ 交人类判一次。本轮两张是本地产物，线上仍跑旧 build，部署后要在线上重拍才算后效。旧一轮 clock: 轮 142（2026-09-25 05:1x–05:3x，🆕 **第一次把「设置」页看进眼里，抓到两列端点永远相同——根因是容器网络模式下 endpoint 被就地覆盖**：#25 的 70 对 A/B 在容器里跑（红线：探针在跑时不部署），空档拿来做欠着的看图——线上五页（历史/协议/设置/数据概览/认知层）× 浅深 = 10 张真截图，另登记两条未修：环形图把五个各自 0—10 的均分画成份额、内部文件名摊在使用者界面上，主题占比浅色 98.5/99.0/99.6%、深色 98.4/98.9/99.5%，三页 × 两色全部未贴边（只排除 1280px 这一档，窄视口区间仪器有下限，仍看不见）。眼睛抓到、三样门（G1/tsc/vite）都抓不到的缺陷：合作方端点表六行的「宿主机端点」与「容器网络端点」一模一样，两列同源=信息量为 0 还看着像配错了。根因 `orchestrator.py:63-65` 在 `YANBAN_NET=compose` 时把 `endpoint` 就地覆盖成容器名，`leader.py:246` 又把覆盖后的值当宿主机端点报出去——全仓 grep 确认没有任何测试碰过 `load_partners`。改法：覆盖前留 `host_endpoint`，`/identity` 报 host 那份、路由仍走 compose_endpoint（零行为变更），webui 不动（标签本来就写对了，是后端把宿主机那份弄丢了）。新 `tests2/test_identity_endpoints.py` 5 条，其中「两列必须不相等」才是本轮所见的闸门，另配负对照：重跑改前表达式必须判出相等。🔴 修复只在本地，线上仍跑轮 130 那份 ⇒ 那两列现在照样相同，不许写「线上已修」，后效要等 A/B 收尾部署后重新截图才有前后对比。G1 采集数闸门第三次派上用场：全量 `1 failed, 327 passed`（文档 323 / 采集 328 = 本轮新增 5 条），改权威行后复跑全绿。🔴 时钟从 140 直接跳 142：轮 141（起跑前预登记）只落了 ITERATION_LOG 一节，没写时钟条目 ⇒ 这里记缺、不回头补一条假的。旧一轮 clock: 轮 140（2026-09-25 04:5x，🆕 **#26 自己做完了：206 条外部真人提问进池，三关判定「自家代码树 0 命中」而正对照 7/7 抓得到 ⇒ #25 的分母不再是瓶颈**：人给不出非自家语料，那就自己去拿——Stack Exchange 2.3 只读 GET，10 个（站点,标签）各取高票题，`user_text` **只放标题原文、零加工**（「不是我写的」这件事不能被我自己的手污染），每条带 question_id／永久链接／作者／发布时间／CC BY-SA 署名。四关里最要紧的是**正对照**：把 `scan_title_origin.TITLES`（已知全是自家写死的情景）喂同一把尺子必须 7/7 命中，否则「外部语料 0 命中」完全可能只是扫描器根本没在扫。🔴 提前堵掉一个坑：外部语料落地后也躺在 `docs/evidence/*.json`，逐字扫描**必须跳过被扫语料自身**，不然它把自己的句子读成「自家情景」，0 命中永远拿不到。闸门首跑当场咬到：① 出处 206/213 ⇒ RC=3 拒发池子（7 条是账号注销后 owner 整个消失）——修在**生产者**侧（缺出处不收＋计数），不是把闸门调松。门槛 46 由判定脚本用 `ast` 从 `probe_plan_ab.py` 现读 `MIN_USABLE/USABLE_RATE` 算出，不抄第二份。两向都验过：新池 206 对 ⇒ 起跑预算放行并印出「去重后取 206 对」；同一份池子按 N=12 传 ⇒ 照样 RC=3 拒跑（`g132_ab_gate_passes_on_external_pool.txt`／`g132_question_origin_gate.txt`）。🔴 三条如实的限制：(a) 这批是**英语科研社区**提问，解掉「提问不是我写的」，**不解**「线上=真实用户」——那句不许外推的限制照旧挂着；(b) 本地跑到第一条就 `没走到 repair`（此刻这台机器连不上模型），所以「放行」只证明预算这一关过了，真 A/B 必须在容器跑；(c) `probe_supply_precheck.py` 仍盯着 g98 的题号口径，换池重跑前别再拿它的 RC=0 当「分母达标」。外网这一小时抖了两次（`RemoteDisconnected`／`10060`，与轮 138 那次 SSH reset 同类），没改配置，重试＋离线补齐解决。两份仪器按日期冻结 `measure-20260925b` 并钉 sha256。本轮零产品代码改动 ⇒ 不部署。）旧一轮 轮 139（2026-09-25 04:1x，🆕 **#25 读数拿到了＝未测，而「为什么注定未测」这次变成了起跑前的闸门**：容器边车逐字节取回 `g130_plan_ab_final.txt`（63 行），探针自己那行判读=「可用对 9 <16 ⇒ 未测（RC=3）」；哨兵 S1=0、S2=18/18=100% 两条都过 ⇒ **未测 ≠ 两臂等价**，操纵真生效了。代价：A 38 次调用/中位 564/带卡 9，B 32 次/623/带卡 9。🔴 塌分母的原因与轮 131 同一个，且轮 131 的快照 README 当时就写了「要判必须按实测通过率放大 n」——**结论写下了、没落成机制**，于是这轮用同一份字节、同一个原因又烧 70 次调用换回一句未测：每对两侧卡数逐对相等（9 对 8/8 或 7/7、9 对 0/0），被剔的 9 对全是「两臂都零卡」，与规划层无关。老闸门 `PAIRS_MIN=10` 只防"池子是空的"，防不住"池子 × 通过率 < 可用对下限 16"，而它是轮 122 换决策量时没跟着改的那一个。修法：起跑前算 `池子 × min(轮 131 的 8/23, 本轮 9/18) ≥ 16`，不够就 RC=3 且一次模型调用都不发；自检成对钉（Q：18 对必红；R：池子=POOL_MIN=46 必放行，否则 Q 恒真），并拿轮 138 那条真实起跑命令验过它真会红（`g131_pool_gate_refuses_18.txt`：RC=3、无逐对行、生产库 mtime 未变＝沙箱照旧隔离）。⇒ **#25 的硬前置现在有数：≥46 对互不相同的提问**（31 条原始去重只剩 18），或先把两臂带卡率抬上去——它是**数据面**性质（沙箱空库 35% vs g100 非沙箱 75%），给沙箱预置论文池比堆提问更省，但那要另做一台仪器。另：轮 138 的供给预检 RC=0 判的是 `search_for_intent` 的**题级召回**、且没走去重（题号与 A/B 不对齐）⇒ 「预检通过」不等于「分母达标」。顺带收口两件批准过的事：看图仪器 5 份搬进 `tools/rendercheck/` 并由新测试钉 sha256（含"没钉的仪器不许躺在目录里"＋植入用例），快照 `measure-20260925a` 只钉本轮第一次上传的 `sandbox_data.py`（`probe_plan_ab.py` 与 `measure-20260924o` 逐字节同一份，不重复存同名代码）。未测：本轮无渲染产物改动，没有新的看图面。）旧一轮 09:0x（🔴 时刻写晚了：本机 `date` 实测 2026-09-25 04:17 +0800，那条内容可信、时刻不可信），🆕 **#25 起跑：先量供给再押三小时，结果在起跑后 20 秒发现分母不够**：轮 131 那次 3 小时回来是「可用对 8 <16 ⇒ 未测」，根因是 provider 熔断而非规划层 ⇒ 新写只读体检 `probe_supply_precheck.py`（控制查询首尾各一次、24 条逐条数卡、下限从 `probe_plan_ab.py` 的 MIN_USABLE 传入不抄第二份）：**24/24 条有卡、控制查询首尾各 8 篇没掉、arXiv 406 与 S2 429 仍在熔断但 openalex+crossref 撑住 ⇒ RC=0 可以起跑**。起跑用新加的 `run_cloud_probe.py --detach`（前台 `exec_command` 只有 9000s=2.5h < 3h，占着通道会把正在出数的长跑掐在半路）。🔴 边车第二行立刻暴露：**池子去重后只有 18 对，不是预登记的 24 对**（`g98_cite_pool.json` 31 条里 `user_text` 去重只剩 18 个不同用例）⇒ 门槛 18/24（75%，p=0.0227）在 n=18 上不可用，且 MIN_USABLE=16 相对 18 对要求 89% 的对两臂都带卡，而开头 5 对里已有 1 对两臂零卡。**天花板在结果出来之前就写死**：这一轮最多是「n=18 的探索性读数」，不许引用成预登记检验；要拿预登记级判定必须先补到 ≥24 个**不同**用例。⇒ 结构性发现：**#25 的分母被 #26 卡住**（自家造的重复提问去重后不够 24 个），两件事是串联不是并列。旧一轮 21:5x，🆕 **第一次看线上聊天 UI，抓到 Tailwind 色板缺档：五个横条／焦点环／「正在工作」那颗点全都不显示**：`tailwind.config.js` 的 `primary` 只写了 50/100/200/500/600/700，没有 300 与 400，而 src 里用了 `bg-primary-300`×1（数据概览非冠军行的条）、`focus:border-primary-400`×7、`bg-primary-400`×1（Companion 那颗 animate-pulse 的点）——Tailwind 对不存在的档位不报错也不生成 CSS，类名只是字符串 ⇒ tsc 与 vite build 全绿。同一台仪器同一组区域：第 2 行（9.2）改前 `#f3f4f6 49.6%、0 个填充像素`，改后 `#93c5fd 45.7%`（填充宽度 ≈92%，与 9.2/10 吻合）；第 1 行冠军 `#2563eb 97.6%` 一直是好的，同时充当这条判据的正对照（图 `g128_bars_before.png`／`g128_bars_after.png`，读数 `g128_tailwind_tokens.txt`）。🔴 **差点把它记成更大的 P1**：`?page=data` 用常规 headless 参数截出来整页纯白（浅色 100.0%），看着像页面挂了；但 `--dump-dom` 内容齐全、`/stats/*` 0.17s 与 1.2s、控制台无报错、无 lazy/Suspense ⇒ 是「没画」不是「没有」，加 `--run-all-compositor-stages-before-draw` 就出图 ⇒ 规则：**判空白截图之前先证 DOM 有内容**，否则会把渲染管线的问题记成产品缺陷。新增 4 条闸门（用了但没定义的档位一律判红），解析器自己带植入用例——第一版正则把外层 `colors` 当成色板名，会让整条闸门恒真，被解析断言当场抓到；负控：从配置删 300/400 ⇒ FAILED 并点名两个档位，还原 ⇒ 4 passed。G2 tsc RC=0、G3 vite build RC=0；动了 webui ⇒ 已部署（sync RC=0、/health 200、项目数 754→754、drift RC=0）。未测：那颗点与焦点环只证明「档位现在存在」，没逐一目视确认（要抓加载中瞬间／真实聚焦事件）；窄视口只量 500px 与 760px（本机 headless 下限 500px，以下未判）。旧一轮 20:3x，🆕 **打印面第一次被看见，一条 CSS 声明吃掉一整页**：产物里 `.note{page-break-inside:avoid}` 会把整份综述推到下一页 ⇒ 线上真产物打印出来 4 页、第 1 页版面只占 33%（其余 94/91/57%），只删这一条声明后 3 页、第 1 页 95%、越界文字块 0（`pdf_to_png.py` 逐页渲染＋版面占用率判据；图 `g124_P_01.png` 坏态／`g125_P_01..03.png` 改后，读数 `g125_print_readings.txt`）。同一轮补上**浅色面**：`--blink-settings=preferredColorScheme=0` 是**空操作**（Blink 枚举 0=跟随系统/1=深色/2=浅色），换 2 之后像素判据才翻成浅色（左上 (255,255,255)｜浅色占 97.6%）——此前每一张截图都是深色底，CSS 的浅色分支从未被看过，逐段目视后浅色面没抓到缺陷。🔴 **两条既有闸门当场咬了我自己写的东西**：我把这段说明写进 CSS 注释、随产物一起发进文档，`可核对性` 和 `33%/95%` 于是出现在一份「没有报告就不许出现这块、全文不许冒出 \d+%」的产物里 ⇒ 两条 absent 测试双双判红 ⇒ 说明挪回 Python 侧，判据一个字没改。图上数字回文本层复核：6 条标签 Σ挂=14、Σ撑=8、撑 0 两篇，与汇总「6/10＋2 挂错编号＋2 整池查无＋6 篇被挂过＋2 篇没撑住」四条恒等式全对；差点又误判一次——整份文档里 `[n]` 出现 28 次是正文 14 加台账复读 14，**「Σ挂次==正文角标数」这类对账必须先剥掉台账块**（我第一版用非贪婪 `.*?</details>` 抠台账，停在第一个内层行上，只抠到 1 行 1 个角标）。新增 1 条测试写成该有/该没有一对（`page-break-inside` 不许有、`h2{page-break-after:avoid}` 不许丢），把原规则植回 artifact.py 后该测试 FAILED、还原后 passed。动了 `companion/**` ⇒ 已部署。旧一轮 19:5x，🆕 **窄视口横向溢出勘察：新仪器先假报了一次，于是把它的可靠下限量出来**：`png_right_edge.py`（纯标准库解 PNG，找最右一列非背景像素）在 390px 下把**正对照**（2000px 色块）与被测物**都**判成「贴边 x=389」⇒ 同一个读数分不出真假；用一条 `float:right` 蓝带自证（390 截图里 x=300/360/380/388 全是白，蓝带整条落在截图之外）⇒ **headless Edge 有最小窗口宽度 ~500px，布局视口比截图宽**——那是仪器失真，不是产品溢出 ⇒ 加 `MIN_RELIABLE_W=500`，低于下限一律标「未判」不计入结论；正对照挪到 600px 才真的开火（x=599、RC=1 ✅）。**可靠区间内的读数**：最坏情况渲染（6 条编号文献 + 6 条全是红色「撑住 0 句」+ 长英文标题）500px 留白 21px、560px 留白 19px、1080px（@2x）留白 344px、线上真产物 @920 留白 92px ⇒ **没测到横向溢出**；<500px 那一段记**未测**，不写「任意宽度都不溢出」。顺带量清一格以前只有测试、没有渲染证据的：夹具给 12 篇、`MAX_PAPERS=12`，产物只编号 **6 条**＋「不参与编号」**6 条** ⇒ `_cite_cap()`（从 mentor 派生）在线上真生效。零产品代码改动 ⇒ 不部署；证据 `g121_narrow_overflow_probe.txt` + 三张图 `g122_*`。已知限制：这台仪器是本机工具（`输出/scripts/` 不在版本控制里），**没冻进 `tools/snapshots/`**——冻结脚本按「容器取字节」设计，本机跑的它取不到 ⇒ 要么给它加本机模式，要么批准把 `输出/scripts/` 纳入版本控制。旧一轮 18:2x，🆕 **参考文献自己报「挂了几次角标 / 撑住几句」——「可核对性」补上 precision 那一半**：此前产物只报 recall（带出处的句子有多少撑得住），从没报过「列进来源清单的论文有多少真被正文挂过、挂过的又撑住了几句」（ALCE 把这两半分开报，只报一半就等于允许「看起来引用很多」）。**先量对象再动手**（`probe_ref_precision.py`，零模型调用、全程只读，快照 `measure-20260924r`、证据 `g118_ref_precision_online.txt`）：线上 383 条列出的参考文献里 **120 条（31.3%）一次都没挂过角标、44 条（11.5%）挂了角标却整篇没撑住任何一句**，判线沿用 g92 预登记的 10% ⇒ 这一维真有对象才改产物。改动四条，全部零模型调用零 JS：`supports` 由同一批逐句 rows 算出（恒等式 `sum(supports)==grounded+misnumbered` 线上 527==527，两边各算一遍就会印出「六篇来源」而台账只有五篇有依据）｜角标计数复用产品自己的 `_CITE`（另写正则就是第二把尺子）｜每条 ref 尾标「挂 N 次 · 撑住 M 句」，挂了却零支撑的走红色｜纯《篇名》式提及 ⇒ 这一维明说**未测**，不许拿 0 篇冒充「全都撑住了」。🔴 **看图又抓到一条测试全绿看不见的**：三种标签两长一短，红的那条是 15 字整句而 `.sup` 带 `white-space:nowrap` ⇒ 12 条文献时红标签顶出边界、整栏读起来像错误日志；统一成同一句式（含义由上面的块解释一次），并加一条**句式正则**断言三种形态同形（不钉长度字面量），图 `g119_refs_labels_ragged.png`（坏态）／`g119_refs_labels_parallel.png`（改后）。🔴 **第二次看图看的是线上真产物，结果抓到的是我自己**（为此写了 `fetch_cloud_artifact.py`：容器里没有 curl ⇒ 改用容器自带的 python 抓自己 + base64 回传；取不到正文就 RC=2，绝不落一份空文件骗人看图）：我从截图里读到 ref-4 印着「挂 1 次 · 撑住 3 句」，就据此断定「产物前后矛盾」并动手改了产物；把 HTML 用正则抠出来核对才发现**真值是「挂 4 次 · 撑住 3 句」——我把 4 看成了 1**，线上 12 个样本里 `撑住 > 挂次` 一例都没有。那条解释性子句本身站得住（挂错编号会把依据记到别篇⇒ 这一情形可达），于是保留，但**改口成防御性说明，不冒充观察结果**（代码注释、测试文档串、日志一起改）。新规矩：**从图上读到的数字必须回到文本层复核**——图该负责的是版式与读感（这轮真靠它抓到标签两长一短），数值要由正则给。图 `g120_online_real.png`（真产物：6 条标签、2 条红色零支撑、不参与编号 2 篇）。本轮 +6 条用例 ⇒ 采集数闸门**第四次**开火（红在「文档与采集不一致」，成因按它自己给的分法判为「改了用例数没改文档」），计数以本文件下方 `G1 pytest=` 那一行为准。动了 `companion/**` ⇒ 已部署（sync RC=0、`/health` 200、项目数 754→754、drift RC=0）；线上验收探针新增 **C10**（precision 标签与它自己的 headline 逐项对账），接进生产路径前先用 `test_c10_offline.py` exec 探针自己那段代码验它会咬人（虚报篇数、抽掉标签两条负控制都判红），线上 12 个样本里 10 个真开火 ⇒ 不是恒真对齐（这一组是当时的读数，权威副本在 `g120_artifact_online_c10.txt`）。限制：词面重合是字面证据不等于语义支撑，「撑住 0 句」是**去核这一篇的指针**不是「这篇是幻觉」的判定；383 条出自 754 个自造探针项目，不外推到用户分布。旧一轮 17:2x，**轮 132 那条「6 条样本里 4 条像小标题」的怀疑被数据否掉，P1 的 A/B 判据当场写死**：`probe_gap_shape.py` 在同一份只读语料上把 true_gap 按形状拆开（与 g116 逐项对账相等才出数：754 项目／49 报告／596 句／69 缺口），版式行（列表开头 ∪ 含 `**`）在 true_gap 里 75.4%、**在 grounded 里也 59.2%** ⇒ 差 16.2pp < 预登记的 20pp ⇒ **判 S2：版式行不解释缺口，分母维持 69/596**（证据 `g117_gap_shape_online.txt`｜仪器 `measure-20260924q`）；骗人的是那 8 条 B 类样本，它们全是「1. **小标题**：某方法 [1] 提出了…」——带角标带断言的列表项（true_gap 句 98.6% 含 `[n]`）。🔴 **同时登记一条敏感性，不藏**：若硬把版式行剔掉，率 11.6% → **7.5%（17/228）< 10% 判线** ⇒ 立不立项对这一步敏感；按跑前写死的判据选「不剔」，看过数再改判据就是换测试，不做。A/B 的判据已进 `METHOD_BACKLOG`（臂 B 只对 true_gap 句发一次子查询并只重写这些句子；主判据＝按报告配对的 true_gap 率符号检验，12 对 ≥10 同向 p=0.0193 且率降 ≥1/3；两臂各 ≥8 句且 A 臂 ≥1 句缺口才进分母，可用对 <8 一律判「未测」；长度混淆控制沿用 #25）⇒ **等授权才起**。顺带把「仪器回冻」参数化成 `freeze_instruments.py`（同一件事抄第三遍之前）。两台新仪器首跑各红一处：容器里崩于 `TOT["grounded"]["B"]`（**印完全部读数之后才崩**、边车没写、退出码 1——正是"半份读数最容易被当整份引用"那个形状），以及 docstring 里 `^\s*` 触发 SyntaxWarning。G1 采集数不变 `308/313` ⇒ `G1 pytest=` 那行不必动；本轮未动 `companion/**` ⇒ 不部署。旧一轮 17:1x，🆕 **给「只为缺口句发二次检索」（队列 P1/FAIR-RAG）做立项体检，判 G1：有病人**（零模型调用、全程只读）。动机是 `_classify`（`evidence.py:203—209`）的一条形状：**论文池为空时两轮扫描都是空循环 ⇒ 必然落 `true_gap`**，所以旧的两个读数（g92 的 0%「没有可治对象」与轮 115 的 14/62=22.6%「过线」）都把「供给断了」和「有货没引到」混在一格里。新仪器 `probe_gap_attribution.py` 按产品常量分三桶（空池／1—`MAX_PAPERS-1`／满池）+ 对 `true_gap` 句做「放大到同项目全量卡」的可控变换再判一次，判线沿用 g92 预登记的 10%、并按轮 115 的规矩两侧写死最小分母。线上读数：49 份带角标报告／596 句，接地 497｜挂错编号 30｜true_gap 69 = **11.6%**；**空池桶 0 句** ⇒ 「当轮没卡」这个怀疑在本池上不成立；放大池后 69 句里 **0 句**能找到依据 ⇒ 也不是 `citable_papers` 截断的假缺口；角标越界 0、`。[n]` 脱落式 0。⇒ **立项条件成立**（真缺证 11.6% ≥ 10%），但**效果一个字都没测**：A/B 要模型调用，等授权。快照 `measure-20260924p`（容器字节回冻，与工作副本 sha 相同）、证据 `g116_gap_attribution_online.txt`。🔴 一条已知限制：`true_gap` 是字面重合尺子的**上界**（探针打出的 6 条样本里 4 条是小标题/列表行——目测定性，不是测得的比率），所以「11.6% 有病人」成立、「11.6% 都是真缺口」不成立；给 A/B 定分母前得先把结构行单独预登记，不在本轮改口径。G1 计数以本文件下方 `G1 pytest=` 那一行为准。旧一轮 15:5x，🆕 **产物把「执行轨迹」列进来了**（对标 WorkBuddy 差距①在交付物这一侧的缺口），**#25 起跑前的分母体检把预登记命令判红、换池起跑后判「未测」**：执行轨迹读的是 `events` 表（产品自己在动作发生时写的行，不是模型转述），默认折叠、封顶取产品常量 `_STEPS_MAX`、无事件⇒整块不出现，线上验收新增 **C9** 做「标题步数 == 事件表非空行数」的对账（✅ 事件表 8 条｜列出 8 行｜默认折叠）。看图又抓到一条测试全绿看不见的：整串 ISO 时间戳把轨迹行撑到换行、日期从中间折断 ⇒ 缩成「日期 时:分」并 nowrap。🔴 **#25 判「未测」的原因不是规划层无效，是沙箱空库把「两臂都带卡」的通过率从 g100 体检的 9/12=75% 压到实测 8/23=35%** ⇒ 24 对只剩 8 可用对 < 下限 16；探针自己的判读行原样引用，不事后重算。G1 计数以本文件下方 `G1 pytest=` 那一行为准。旧一轮 11:5x，🆕 **产物把「逐句依据」摊开了**（`METHOD_BACKLOG` 队列 R4 落进交付物）：
可核对性块下面多一条台账，每句带出处的话可点开看到**它对上该篇标题/TLDR/摘要里的哪一段原文**（逐字摘录、
零模型调用、`<details>` 原生折叠、零 JS）。三条设计约束：① 台账与汇总**同源**——`grounding_report` 现在先建
逐句 rows、四个计数全由 rows 算出，产物里的「依据：」行数与 headline 的接地句数由同一条表达式给出
（各自实现一遍迟早一个说 18 句一个只列 15 句还各自绿）；② **挂错编号那句不许圆回去**——照实写
「依据其实在《别篇》（ref-k）」，圆回去就是替报告撒谎；③ 整池查无依据那句**不给任何假依据行**，
只写「找不到能回连的原文片段」。台账封顶 12 句、超出明说「另有 N 句未列出」。
判据实测：G1 **300 passed / 5 deselected**（轮 129 那条采集数闸门第一次派上用场就是这一轮：加完 6 条测试后
它把文档 294 vs 采集 300 判红，报错分清「改了用例数没改文档」这一成因）。旧一轮 10:5x，🆕 **`G1 pytest=` 这一行改由测试盯**（`tests2/test_doc_g1_count.py`，3 条，零产品代码改动）：它拿 `pytest --collect-only` 的采集数当场比对这一行，不一致就红、且报错把两种成因摊开（改了用例数没改文档 / 有 skip/fail —— 采集数不减它们）。🔴 为什么现在补：这一行是文件自己指名的「以本行为准」的那一行，却连着两轮漂过（文档写 260 真实 285；上一轮刚写 290 真实 291，靠人重跑才发现）。**它首跑就红了自己**（文档 291、采集 294 = 新增这 3 条）⇒ "闸门咬到了"当场有证据，不是事后追认；负向用例只喂采集真值、不读文档（文档正漂着时它仍要能自证），并把 `compare` 的话本身当被测对象。限制：采集口径不减 skip/fail，所以真有 skip 的那一代它会红并要求人判一次（不做静默豁免，因为「本轮少跑了一条」正是最该被看见的事）。G1 **294 passed / 5 deselected** RC=0（65.72s）。`companion/**` 自轮 128 的 `6e43d85` 起未再动 ⇒ 不部署。旧一轮 10:1x，🆕 **产物不再把 Python 的 list repr 印给用户**：`engine.py:129` 把来源存成列表 `[source]`，产物用 `str()` 拼元信息 ⇒ 线上真实产物的 ref-1 印成 `2026｜Tsinghua Science and Technology｜['crossref']`（转义后是 `&#x27;`）。新增 `_text()`：列表→`·` 连接、其余→去空白字符串；参考文献的 年/期刊/来源 三格统一走它。🔴 这条又是**测试全绿、看图才见**的一类：夹具里的 source 一直写成干净字符串，真实数据是列表 ⇒ 判据要拿线上真产物核对（本轮 curl 后 `['` 与 `&#x27;` 计数都是 0）。G1 **290 passed / 5 deselected**（+2：列表渲染成词、纯字符串只出现一次）、部署 RC=0、drift RC=0，图 `g112_refs.png`。旧一轮 09:4x，🆕 **产物封面换成综述自己的标题**：h1 原先拿项目名，而项目名就是用户那句被截断的开场白（线上真图：「我已经读了二十来篇多智能体协作的论文，想整理成一」），当文档标题读不通 ⇒ 有 report 笔记时 h1 用它自己的标题（综述：…），项目名退到 meta 副行不丢信息；没有报告时仍用项目名，且同名时不重复印第二遍。G1 **288 passed / 5 deselected**（+3 条，含「恶意报告标题不得逃成标签」）、部署 RC=0、drift RC=0、线上 curl 核对 `<h1>综述：多智能体协作</h1>` + `项目：我已经读了…`，图 `g110_cover.png`（亲眼看：封面读得通了）。旧一轮 09:1x，🆕 **产物自己报「可核对性」，并把参考文献编号钉回报告那一份清单**：① `report.citable_papers`（先剔无标题、再截 MAX_PAPERS）成为唯一选单表达式，两条生成路径与产物端点共用 —— 产物原先直接 `papers[:6]`，库里只要有一条无标题记录，ref-N 与报告的 [n] 就错位；对账测试拿 `mentor.papers_block` 逐号比标题。🔴 **本地实测 111 条论文记录 0 条无标题 ⇒ 这条修复在本地池上没咬到**，只算防漂移，不许写成「线上缺陷已修」。② 产物顶部新增「可核对性」块：`grounding_report` 逐句回连论文原文（零模型调用），报「接地 x/y + 百分比」并把查无依据的句子原样列出；三态诚实：没有报告笔记 ⇒ 整块不出现，有报告但零句带出处 ⇒ 写「未测」、正则断言全文不出现 `\d+%`。③ 综述笔记按 tags 排到最前（不猜标题前缀），端点新增一条走 HTTP 入口的活性测试（漏传 tags 会静默丢整块）。🔴 **看图当场抓出两处测试全绿的缺陷**：判据名字写错（分母含《篇名》句却标「带角标的句子」，线上「角标 6 处 / 分母 21 句」露馅）、摘录把 `**粗体**` 露成字面量 ⇒ 改走同一套内联渲染并把死锚点规则管到块内。验收：G1 **285 passed / 5 deselected**、部署 RC=0、drift RC=0、`probe_artifact_online.py` 线上 12 个样本 **12/12 走到计数分支**（C6 正对照）+ C7 未测不印百分比，证据 `g109_artifact_checkability_online.txt`、图 `g108_check_block.png`。旧一轮 07:4x，🆕 **交付物形态补上了：自包含 HTML 产物**（对标 WorkBuddy 三条差距里唯一还没做的那条——此前所有出口都是数据包）。`companion/artifact.py` 纯函数出单文件 HTML + `GET /companion/artifact/{pid}` + 前端入口。三条安全属性是主要设计约束（产物是拿去双击打开的、每个字都来自外部库与模型）：**先 escape 再套标记**、**URL 只放过 http/https**、**零 JS 零外链**。再加一条诚实性属性：**越界角标降级成灰色文本，不生成死链**。验收：`tests2/test_artifact.py` 14 条（含走入口的端点测试与 `>None<` 占位符负测）、G1 **274 passed / 5 deselected**、G2 tsc、G3 vite build 全 RC=0，并**亲自看了截图**（`g106_artifact_demo.png`：`<script>` 以文本留存、javascript: 那条干脆没链接、`[9]` 灰而不可点）——看图当场逼出首节标题叠间距的缺陷并已修。🔴 限制：markdown 只做笔记里真会出现的子集（表格/代码块/图片按文本转义，不猜着加）；参考文献顺序=入库顺序，与聊天里的 [n] **已核到 file:line 并改掉一处真缺陷**：`mentor.py:280 papers_block` + `report.py:106` 证明报告只可能引用 `list_papers(pid)[:MAX_PAPER_CANDIDATES=6]` ⇒ ref-1..6 与报告编号**同源同序**（我原先写的"尚未对齐"过轻），但产物原先把第 7、8 篇也编成 ref-7/ref-8 = **宣称它们被引用过**；现按同一常量截断、其余进"不参与编号"一节，上限从 mentor 派生不钉字面量（测试同样按派生值断言，15 条全绿）；**端点已上线并线上验收**（部署 RC=0、`check_cloud_drift` 转 0；`probe_artifact_online.py` 在真实云端库上取 12 个「正文带角标」的项目 ⇒ **12/12 各 6 处角标、死链 0、无 `<script`、上限截断成立**，证据 `docs/evidence/g107_artifact_online_accept.txt`）。🔴 第一次验收跑**被自己的正对照救回**：按论文数挑候选挑到 12 个从没生成报告的项目 ⇒ 零角标 ⇒ 「无死链」恒真，探针因此退出 4 而不是报喜；改成先在 vault 里扫带 `[n]` 的项目（67 个目录里 48 个有）才拿到真证据。旧一轮 07:0x，🆕 **配对读数脚本的三种态修完，产品代码零改动**：`read_lcarm.py` 在真实文件 g58 上 ZeroDivisionError、`analyze_blind_pairs.py` 在 g36 上 KeyError，两处都是**印完前半截才死**（半份读数最容易被当整份引用）。新增 `guard_pairwise_readers.py`：空分母印「未测（0 局判定）」不印 0%、行数≠文件名 n 自己喊「部分样本」、字段不存在说「不印」而不是算出 0.00、没读到任何行 ⇒ RC=2；判据 7/7、变异 4/4 全被抓（变异后按字节还原源文件并断言 sha 一致），A4 拿 g59 日志引用过的六个数做回归对账（39/29/34%、56/65/60% 逐字未变）。🔴 顺手把「统一四台脚本分母口径」这件事**否掉了**：新仪器 `exp_tie_convention.py` 在 11 份真实转储 143 局上量到平局 0、未判 0 ⇒ 四种分母取法给出同一个数，最大口径差 0.0pp，已引用的胜率一个都不必重算；白捡的真问题是 g52 文件名写 n36 而转储只有 35 行且原先无感。G1 260 passed / 5 deselected（未动被测物）。限制：`lc_winrate`/`probe_citation_effect` 对部分样本仍无感；「文件名 n=预登记 n」只在带 n 的命名下成立。证据 `docs/evidence/g105_pairwise_reader_guard.txt`。**轮 124 补**：轮 123 留的那条限制已解——「部分样本」判断抽进公共模块 `pairwise_note.py` 由四台共用（各抄一份会漂），判据 7→**9 条全绿**，变异改成就地改公共模块 ⇒ M3 哑火让 B2/C1/C2 **三台同时红**（证明真接在同一条线上）。旧一轮 06:2x，🆕 **#25 的下一步先把口径钉死再起跑**：新决策量 P1' = 两臂**接地率**（`grounded/cited`，只取两臂 cited≥3 的对）、S3' 可用对数 ≥20、**长度混淆控制**（P1' 方向与「谁更长」一致的对数 ≥90% ⇒ 强制印「与长度同向、不得归因规划层」并降级未决）。🔴 由 `need()` 现算的功效表定下 n=24 对：12 对要 10/12（83%）同向才显著 ⇒ 沿用 g100 的样本量只会再花 1.5 小时换一个「未决」；24 对门槛 18/24（75%，p=0.0227）。三条前置已写进日志：探针默认沙箱 ⇒ 与 g100 不同数据面、不得直接对照；分布仍是自家情景（#26 未解）⇒ 不外推到用户；跑完从容器取字节新建快照。**本轮未起长跑**（3 小时级、需后台 + waiter，等用户点头）。🔴 起跑前的体检把预登记的 P1' 否了：接地率 `grounded/cited` 在 g100 现成数据上带卡回复 6/9 与 8/9 条恰好 1.0 ⇒ 12 对只剩 2 对不等，**任何一侧都不可能 p<0.05**；换成 **P1''＝每百字接地句数**（同批数据 0 平局，且不是长度代理），旧 P1 降为副读。代码已落地并验：自检 16/16、变异守卫 11/11（新增 M9 密度方向、M10 可用对下限、M11 长度控制；K/J 两条旧夹具在换决策量后失去鉴别力，被守卫当场抓回）。旧一轮 06:1x，🆕 **探针污染源已关（零部署）**：`sandbox_data.isolate()` 一次改四个落点（`db.DB_PATH`/`knowledge.KB_ROOT`/`matrix.MATRIX_DIR`/`downloader.PDF_DIR`）+ 重置 `_CONN`，靠的是产品自己的隔离钩子（`db.py:94` 每次读模块级 `DB_PATH`，`db.py:97` 注释里就是这条路）⇒ 不改 `companion/**`、不部署。验收 g102（容器内真跑一条回复，RC=0）：V1 沙箱真出现 1 项目/2 消息/3 事件（正对照，挡「空跑所以两边都没变」的假绿）、V2 生产库五表逐项一字未动、V3 四落点当场打印。已接进 `probe_plan_ab.py`（默认 `SANDBOX_DB=1`），改完自检 14/14、守卫 8/8。🔴 限制已由 g103 收窄到一条：**加 V4 直接调产品 `knowledge.upsert_note`** ⇒ 沙箱真落 1 个 md、生产 KB **53→53**、生产库五表二次逐项相等；矩阵/PDF 两条虽没真写，但它们生产默认值指向 `/app/companion/data/…`（不是真数据目录）⇒ 本来就不是污染源。**仍在的一条**：沙箱是空库 ⇒ 与 g100 不同数据面，#25 重跑必须写明开没开沙箱、不得与 g100 直接对照。旧一轮 05:5x，🆕 **只读盘点把「线上=真实用户」这个前提量没了**：g101（`probe_project_inventory.py`，`mode=ro` 连不上就 RC=2，零写入）读线上库 ⇒ **754 个项目 / 2349 条消息 / users=0 / shares=0**，时间跨度只有 4 天，62 种标题里前 4 种占 53%；`scan_title_origin.py` 判据 **7/7 条标题在自家探针脚本里逐字命中**⇒ 全部是自造流量。🔴 连带改写：轮 114 #19 那句「线上 412 条 deliver 是**真实池**」不成立，g98 的「7.8% 有卡却零引用」真实身份是**我自己情景的产出率**；机制类读数（闸门开火率、1.72 次/回复、口径差 0/258、g100 A/B）在该分布内照旧有效，但**不许外推到用户分布**。⇒ 下一轮的真缺口不是再调闸门，而是**弄一批不是我写的提问**。另登记：G10「项目数 83→83」这个部署安全信号已失真（项目数只随探针动）。清理**没做**（不可逆，等人类点头）。旧一轮 05:4x，🆕 **#14 的 A/B 回来了，按预登记判「未决」（RC=3 是判据不是故障）**：g100 = 同一 build、同一批料、进程内两臂（B 臂把 `make_plan` 与 `plan_prefix` 一起打桩），12 对 24 条回复。S1 leak=0 ✅、S2 产出率 12/12 ✅、S3 成对 12≥10 ✅ ⇒ **有资格判显著而仍然判不出**：P1 闸门前违规 3 比 3、平局 6（其中 5 对两臂都 0 违规 ⇒ 撞地板），双侧精确 p=1.0000 ⇒ 探针原话「不许读成『规划层没用』，也不许读成『有用』」。P2 只记录：A 22 次调用/中位 968 字/接地 25/29，B 19 次/789 字/31/31。🔴 三处仪器级：快照 k 的探针字节只能从容器取（工作副本跑完后又改了 M/N 自检，同型事故第三次）；守卫写死 ROOT 与探针路径 ⇒ 冻进快照就「解释器不存在」，加了 `_root()` 上溯 + `--probe`；🔴 用 `--probe` 打快照份才发现它的合并版 M **看不见「漏掐流式那条」**（M7 不红，7/8；工作副本 8/8）——读数仍有效是因为那一维由**运行时 S1** 守（leak=0/12），不是由夹具守，冻结脚本于是把「恰好只漏 M7」写成断言。另记自己一处：落盘判据用「行内含 ❌」 ⇒ 8 条全判成漏，因为守卫每行都原样引用了一条带 ❌ 的自检行 ⇒ **判据不能用同时出现在通过与失败两行的子串**。旧一轮 04:3x，🆕 **#23 量完了：两把尺的口径差在线上一分未发作 ⇒ 不改**：新仪器 `probe_trace_vs_count.py`（快照 `measure-20260924j`，零模型调用）扫线上 vault ——**52 份历史报告 / 258 节 / 带角标句 596**（负控制过线），`痕有 && 计数 0 ⇒ 0/258 = 0%`、报告级 `0/52` ⇒ `_cite_missing_sections` 那条「一节只用【1】就被判没挂、白烧一次重写」的路径**没有对象**（机制成立、真实数据未发作，按轮 113 的规矩不能记成缺陷，也就不能顺手去『修』）。🔴 这台仪器第一次跑**扫错了库**：按轮 116 的经验猜 `messages.deliver`，线上 459 条里 **447 条一个 `## ` 都没有** ⇒ 是自家 T3 负控制把整判拒成 RC=2（没印任何率），才没写出假结论；报告正文其实在 `data/knowledge/{pid}/*.md`（`knowledge.py:29-38`）。第二次跑之前自检又抓我一处：归因两类（只有【n】／痕迹在 <8 字短句）在 `细节见【1】。` 上**同时成立** ⇒ 换成机械判据（把【n】写成 [n] 再数一遍，数得到=形态差、数不到=分句门槛），现在 **19/19** 项夹具 + `mutate_trace_selfcheck.py` **7 条变异全被抓**。边界：这否证的是「过去白烧过」，不是「永远不会出现」 ⇒ 正确用法是当**只读巡检**（部署后跑一次，gap>0 再谈改判据）。旧一轮 04:1x：**g98 的读数回来了，机器判读原话：「Q2/Q3 至少一档停在『未测』或『只作个案』⇒ 本轮判不了留下还是收窄（这不是通过，也不是『没有代价』）」**：实质档（前置 ≥200 字）36 条、`no_citation` 开火 **5/36 = 14%**（5 < 8 ⇒ 只作个案、不判显著）；过场句档 **0 条** ⇒ 「闸门在过场句误伤」这一风险本轮**无从发作**（是计数上界，不等于不会误伤）；`口径核对：卡>0、计数尺读到 0 句、闸门却没开火 ⇒ 1/76 条` ⇒ Q3 **不许据「带角标句 0 条」判收窄**；131 次调用 / 76 条 = **1.72 次每回复**、长度中位 600 字、闸门后仍带违规 6/76，七道闸门**无一条变差**（最显眼 `no_quantity 20/76=26% → 2/76=3%`）。🔴 **首判被自家 Q5 拒判（RC=2）**：它把「过场档一条都没有」读成「这一档没比对过」——空档必须与探针自印的「这一档一条都没有」配对才算「两边都空」。修完判分器 + 两份离线测试（`test_judge_g98_offline.py` 14/14、`test_parse_tier_offline.py` 5/5）后**同轮第 2 次重冻 `measure-20260924i`**，理由记在 ITERATION_LOG 轮 117 补记七：首冻那份字节没产出过任何被采信的读数。旧一轮 01:5x：**轮 117 把 g97 欠的两列补上了，顺带撞见「自检自己也会假绿」**：`measure-20260923h` 的逐样本行现在带「（前置 N）」与「｜接地 g/c」，代价汇总拆成**实质回复（前置 ≥200 字）／过场句（<200 字）**两档（g98 靶子池 31 条里 11 条是过场句，混在一档会把两种相反的东西加总），`--cases` 能吃 #19 那份线上池子，**文件找不到就 RC=2、绝不静默退回内置 5 情景**。`main()` 在 `LLM_MOCK=1` 下直接退出 ⇒ 那段汇总打印平时一次都不执行，所以补了 `--selfcheck`（九项手算样例 A—F 档位与措辞、G 去重、H 路径、I `--cases` 光杆，9/9 过）。🔴 **第一版自检是假绿的**：把两档切分线 200 改成 0，前四项样例照样全绿——样例全在 ≥200 字那一侧。现在「改坏必须红」固化成 `mutate_tier_selfcheck.py`（M1—M7，逐条断言红在该抓的那一项，7/7 抓到）；还原器 `parse_gate_yield_lines.py` 换命名字段并与探针自印的「代价·」汇总**对账**（对不上 ⇒ 非 0 退出、整份作废；离线测试 `test_parse_tier_offline.py` 4/4，含旧格式只降级不崩）。g98 的判据 Q0—Q6 **已跑前写死**在 ITERATION_LOG 轮 117，两侧分母都给了最小值（<8 记「未测」）。旧一轮：00:4x，🆕 **g97 回来了：分母第一次读得出，代价仍欠一笔**——带论文卡的回复 **20/50**（≥8 ⇒ 代价可读），`no_citation` 在带卡池上**开火 2/20 = 10%**，两条闸门后都归零（**没有反例，但 n=2 不叫「有效」**）；平均 **2.00 次调用/回复**（线 ≤2.3）⇒ 按预登记**闸门留下**。🔴 但**我预登记的 N2（长度代价）与 N3（接地率）判据写空了**：这台仪器的逐样本行只有闸门后的长度、也不跑 `grounding_report`，那两条**算不出来** ⇒ 记「未测」，既不算安全也不算有害。新规矩再进一格：**判据必须绑定这台仪器真会打印的字段**，g98 之前补两列（开火样本的 前置长度 / 接地率）。顺带：`bad_axes` 1/50→1/50 是这批唯一没变好的，而旧结论行把它印成了「全部闸门都在减少违规」——结论行已改成区分「没变多」与「已修好」（只改工作副本，钉住的 g 代字节没动）。旧一轮：23:3x，🆕 **轮 116 只动量具、产品代码零改动**：轮 115 那条「护栏测了个空」是本轮唯一的活——`no_citation` 在 g96b 的 48 条里 0 次开火，而那台探针**印不出论文卡数**，所以 0 分不清「这批本来就没卡」与「闸门坏了」。新一代 `measure-20260923g/probe_gate_yield_v2.py` 逐样本多印 `｜卡 N｜`、情景加第 5 条（光伏那条 g96a 量到 10/10 带 8 张卡）、汇总自报带卡分母且 **带卡 <8 时只许印「读不出代价」**。🆕 同时**事后补钉** `measure-20260923f`：轮 115 真正跑过的那两台仪器从容器 `/tmp` 取回（工作副本跑完之后又各自改过，复制工作副本等于钉一份从没跑过的代码——同一个形状轮 114 已在 `measure-20260923d` 记过一次，这次是第二次发生，差别只这回来得及救）。🆕 新测试 `test_every_snapshot_on_disk_is_pinned` 挡住「冻结脚本建了目录、人忘了登记哈希」：原来两条测试都只遍历 PINNED，那种半完成状态**不会让任何测试变红**。g97 的判据（N0—N5）**已跑前写死**在 ITERATION_LOG 轮 116，含一条本轮新规矩：**每个率两侧都要写明分母**，n<8 的率只作定性、不写「达标」。线上 build 未动（`companion/**` 一字未改，`329ff71` 仍是现役）。🆕 同日追加：**代价的靶子池找到了**——线上库 412 条 deliver 里「有卡却零引用」**31 条 = 7.8%（19 种提问）**，池子存 `docs/evidence/g98_cite_pool.json`；⚠️ 其中 **11 条正文 <200 字**（「我这就去查」式过场句，本来无话可引）⇒ 这闸门还有**咬错地方**的一面，g98 的判据要按「≥200 字实质回复」与「过场句」两档分别报。旧一轮：17:0x，🆕 **轮 115 开了一条新闸门 `no_citation`**（手里有论文卡、整条回复却一处来源都不挂 → 重采样一次）。开闸的依据是机械基线：g92 夹具重放里「有卡却零引用」占有卡回复 2/6 = 33%，且抽出来看的两条都是「手里 8 篇却让学生自己去读文献」——`SYSTEM` 第 4 条本来就要求写 [n] 角标，三成不听，所以缺的是 enforcement 不是再多一句提示词。**判据跑前写死**（见 ITERATION_LOG 轮 115 的 M1 与 R1—R4），g96 两台读数回来了：**M1 有卡回复零引用 33%（2/6）→ 7%（2/30）**（线 ≤10%，分母 30≥6）；反弹护栏 R1 `too_long` 0/48、R2 有卡回复中位 +6.0%、R3 `fake_title` 15%→0% 与 `no_substance` 0%→0%、R4 平均 **2.00** 次调用（g90b 是 2.10）⇒ 按预登记**闸门留下**。
🔵 轮 275 指针（只追加，不改上面那行的当时读数）：`check_cloud_drift.py` 自轮 274 起前置已解除；本轮 S1 已把线上只读档真跑，两条线上分母见 `输出/_logs/r275_s1_run2.log`（`probe_r243_mark_prevalence.py`／`probe_r243_zero_mark_bucket.py` 各一条，第 3 台 `probe_r242_db_vs_response.py` 记「够不着（夹具 `tmp_r242_live/` 不在盘上）」）——「可达」只到逐文件一致＋只读 SQL 为止，不等于任何一条线上行为量过。
🔴 但**护栏测了个空**：`no_citation` 在 g96b 那 48 条里 **0 次开火**（那台探针的情景多数当轮没有卡，arXiv 406 / S2 429 全程熔断，供给只剩 OpenAlex）——所以 R1/R3/R4 是在闸门没出手的池子上量的，**它的线上代价仍未测过**；能证明它开火的只有 5 条单元测试。
🔴 而且**这个降幅判不出显著**：2/6 vs 2/30 Fisher 双侧 p=0.121。达标是按预登记的率判的；教训是「**拿 n=6 的基线定一条 ≤10% 的率判据，这种判据永远证伪不了**」→ 新规矩：率判据两侧都要预登记最小分母。
🆕 同批量到引用句接地率 12/12=100% → **48/62=77%**（p=0.107 同样判不出，且两轮各自重新检索）：**只是这一维第一次有大 n 地板读数，不能记成闸门的功或过**。
旧一轮：14:1x，🆕 **g90b 有数了：`too_long` 闸门前 1/48 = 2% → 闸门后 0/48**
（轮 113 欠的那句"没量过就不许说不会误伤"现在只能回答到"本轮 1 次触发、没有一条修不回来"，1 次撑不起"误伤率 0"）。
这份读数差点又丢：本地抓取停在 37 行、容器边车一路写到收尾，靠新增的 `fetch_probe_output.py` 取回并核对严格前缀；
**产出这份读数的探针是从容器里取回冻结的**（`measure-20260923d`）——工作副本在跑完之后又被改过，复制工作副本等于钉一份从没跑过的代码。
✅ **反证注入"只写一句"结构路落地 2/3**（`g88`，历史四跑 1/3·1/3·0/3·0/3），
且正文反证 2 节与闸门上报的 2 次落地**逐条对得上**；🔴 但 `g68` 的 11% 与今天 22% **不是同一把尺**
（旧口径没剔自动拼的「引用论文」节，按新口径重算 `g68` 正文反证是 0/8），**且 22% 本身是地板**：
`g88` 的 15 节里 6 节首句是过渡句、结构上永远数不出反证 → 已加 v2 内容句口径（与 v1 并列印，旧读数不失效）；
🆕 P2 换轨到**不经评委**的量具 `verify_title_claims.py`：具名标题断言 1.29 vs 0.14 条/回复（符号检验 p=0.0118 由脚本自印）、
`g91` 跨 6 批 / 5 个 build 合计 **FOUND 187/187**；评委两把尺（判断题 g85 0/3、配对裁决 g86 2/3）**仍未过锚点对**，
所以"哪条更有用"仍是未证问题。
🆕 轮 113 `g94`：**轮 112 那半处"稀有词门槛"改动在真实池上是空转的**（三池被砍 0 条），
g88 的退回不能记在它名下；真咬到的是 `_counterev_facts`（旧码 6 个可抄词名额里 2 个是套话）；
量到的天花板是**供给薄**：产品口径三池 1、2、0 条料，第三池闸门永不注入。
G1 **253 passed**（这是轮 114 当时的读数，现行 G1 以本文件下方 `G1 pytest=` 那一行为准） / 5 deselected / RC=0（67.60s，快照测试覆盖 `measure-20260923` 至 `g` 共**七**个日期目录（这句轮 114 写的是「三个」，轮 115 改「五个」，现在七个——每次改都少算，所以它改成了由`test_every_snapshot_on_disk_is_pinned` 扫磁盘而不是由人数目录）；负测：篡改 `measure-20260923d` 的字节当场红且点名文件）；
线上 build：**轮 154 已部署**（`companion/literature/engine.py` 缺口→子查询、`companion/intent/clarification.py`
`user_goal` 进反问表、`companion/conversation/interview_agent.py` 四颗 chip、新增 `teaching.py`/`refine.py`、
`webui` 进度卡改口 + 表头产物出口）：sync_cloud RC=0（项目数 756→756 两次）、drift **RC=0**（46 个 .py 逐文件一致
+ 前端产物逐份核对；🔴 第一次部署时 drift 自己 Warn「本地 webui 源码比 dist 新」⇒ 我 18:2x 改的表头产物入口
没进那次 dist，重新 `tsc -b` + `vite build` 再部署才干净——**这条 Warn 必须当失败处理**），
线上行为复量 = P3 的 A/B（48 条回复、S1 操纵自证 A 臂 0 次 / B 臂 24 次）与 P4 的回炉量具
（12 份真报告、生产库 mtime+size 与 KB 条目数跑前跑后逐位相同），证据 `g157_gap_subquery_ab.txt`、
`g158_refine_yield_online.txt`；仪器冻 `measure-20260926{a,b,c,d}`。
🔴 未达成项见 `docs/ITERATION_LOG.md` 轮 154 末节（P6 未开、P3 只 9 对探索性、P4 净贡献是上界且未进生成路径、
暗色圆点对比、<500px 未判、线上"追问中"只截到流式中）。旧一轮 **轮 153 已部署**（sync_cloud RC=0、项目数 755→755、drift **RC=0**（45 个 .py 逐文件一致 + 前端产物逐份核对），线上行为复量 `probe_deployed_meta.py` 13 条判定全过・零模型调用・DB 未变、`--plant-net` 那场红在 Z 且 RC=2；证据 `g152_meta_progress_ui.txt`、仪器冻 `measure-20260925r`；🔴 像素目视未做，见 clock 行「未达成项」）旧一轮 **轮 152 已部署**（`d69007f0`；sync_cloud RC=0、探活 200、项目数 754→754、drift **RC=0**（45 个 .py 逐文件一致），**并加了线上行为复量**（`g149_deployed_topic_capture_online.txt`：把**仓内那份句集**上传后先对 sha 再直接调线上那份 `capture_topic`——E 线上 extractor.py sha=fe6e48e2… 与本机提交份逐字节同、F 句集 sha=de06ee96… 与 tests2 那份同、覆盖 14/14（分母派生自夹具）、负例误捕 0/24、带壳 0、天花板 2 条仍空、轮 147 的三条旧期望原样在；DB mtime+size 逐位未变、零模型调用雷计数 0，`--plant-trip` 植入场红在 Z 且 RC=2）。再往前一次是**轮 147 已部署**（`9f30425`；sync_cloud RC=0、探活 200、项目数 754→754、drift **RC=0**（45 个 .py 逐文件一致），**并加了线上行为复量**（`g144_deploy_verify_online.txt`，零模型调用：线上 `extractor.py` 的 sha256 以 `121c6d92` 开头、与本机提交份逐字节同，直接调线上那份函数六条全过——拉丁术语不再判壳、11 个水词照旧拦、「题目是 CRISPR 脱靶检测的深度学习模型」抽出 topic=CRISPR、无主题句仍不硬查；DB 的 mtime+size 跑前跑后逐位相同）。再往前一次是轮 144 已部署（`b9b4b01`；sync_cloud RC=0、探活 200、项目数 754→754、drift **RC=0**（清单已含仓根的 `leader.py`/`orchestrator.py`——正是这两个文件此前不在清单内，轮 142 的修复才「部署了个寂寞」）、线上前后对比看图 `g138_settings_*`（两列已不同）与 `g137_data_*`（同心弧）。再往前一次是轮 131 的部署（`721d278`；sync_cloud RC=0、探活 200、项目数 754→754（该信号已失真，只随探针动）、
drift **RC=0**（43 个 .py 逐文件一致）、线上验收探针 **RC=0**（判据已加到 **C9**：执行轨迹与事件表对账 ✅）。
再往前一次是轮 130 的 `344a41d`；sync_cloud RC=0、探活 200、项目数 754→754、drift RC=0、
线上验收探针 `probe_artifact_online.py` RC=0（新增 C8：逐句台账与 headline 对账 ✅，12/12 样本走到计数分支）。
再往前一次是轮 128 的 `6e43d85`；sync_cloud RC=0、探活 200、项目数 754→754、drift RC=0。再往前一次是轮 127 的 `28b1f88`；sync_cloud RC=0、探活 200、项目数 754→754、drift RC=0。再往前一次是轮 126 的 `f2ca781`；sync_cloud RC=0、探活 200、项目数 754→754、drift RC=0、验收探针 RC=0。再往前一次是轮 115 的 `329ff71`；`sync_cloud.py` RC=0、探活 200、项目数 496→496；此后本地又落了两个提交：证据 `f5fe118`、测试 `54a87dc`——**测试与证据不需要同步上线**，但 `companion/**` 一旦再动就要重新走一遍部署＋drift），
`check_cloud_drift.py` 又一次从 `RC=3` 翻成 **`RC=0`**：部署前它只点名 1 个差异文件（`companion/conversation/mentor.py`，就是这条新闸门），部署后逐文件一致——**「线上跑的是哪一份」这件事现在是巡检回答的，不是我 remember 的**。
🆕 g92（线上引用支撑分层，10 条回复）：**带角标句 12/12 接地、挂错篇 0、真缺证据 0**，与产品逐份对账 10/10 一致 →
按预登记判据 `no_evidence<10%` → **"单句二次检索"不立项**；**但 100% 是地板**：平均 1.2 句/回复、
**4/10 条整条不带角标**（其中光伏两条是"有 8 篇论文却不挂引用"）→ 下一个缺口是**引用密度**，同样不用评委就能数。
`too_long` 触发率**已量到**（g90b n=48：闸门前 1/48 = 2% → 闸门后 0/48）。上一轮 g90 那次读数仍算丢失
（`g90_gate_yield_LOST_channel_died.txt` 当反面教材留着）。边车现在按脚本名各存一份，断线取回是一条命令。
`repair()` 对 too_long **只重采样、不截断**这件事：g90b 里那 1 次被修回来了 → 本轮不构成缺陷证据，
但 **1/48 撑不起"永远修得回来"**，截断分支仍无测试覆盖（这笔账继续欠着）。
🆕 g93（线上 3 情景 15 节，边车 `RC=0`）：**相反证据率 v1=1/10=10%、v2=1/13=8%**（预登记硬线"v2 分母≥8 才印率"过线，
两列同向贴地板 → 不触发"记为未决"）；带角标的节 12/15=80%、分节接地中位 0.80；闸门给了两次**如实拒**
（5 节「所引各篇全无局限句」→ 落地 0 并在 `counterev_note` 写原因；一处「改写没通过复算，整节退回」）。
🆕 g95（线上三池，旧/新 report.py 对照）：**断供池 0/3、被砍 0 条、新料 3 条全部抄得动** →
那半处门槛继续是**防御性**改动；⚠️ 但**不能记成跨 provider**——三池来源全是 `openalex`（arXiv 406、S2 429 熔断），
它只证明**跨机器可复现**，预登记里"线上是 Crossref 单源"的前提本身写错了，已按实测改口。
P2 现在缺的不是仪器（g92/g93 都是机械读数），是**同一台仪器在"有/没有认知层"两个 build 上的对照**。
接手者第一件事：读 docs/ITERATION_LOG.md 的轮 113（**"改了但没咬到"要怎么记**：门槛与尺子对齐是实测的，
它在真实池上是否触发也是实测的，两者都不能只写一半），再读轮 112（**g88/g89/g91 的读法与限制**；
"复刻产品调用的探针在产品换形后会印幻影读数，必须配认路哨兵并在新 build 上跑到 RC=2"；
"夹具要含判据生效所需的最小结构——两篇论文建池会让 `rare_tokens` 整条关掉，自检当场三张全红"），
再看轮 109（**为什么"净贡献"不能再用评委**：v2 1/3→v3 1/3→v4 0/3→v5 2/3→v6 3/3（等长后作废）→v6 等长 2/3→v7 0/3→配对裁决 2/3），
最后看 docs/YANBAN2_V2_UPGRADE_REPORT.md

## 门
G1 pytest=781 passed / 5 deselected ✅（2026-10-04 16:3x，轮 297（可追溯＋诚实性：把轮 291 起欠着的「②a/②b 枚级原文」跑完——线上全库、零模型，`G297_RC=0`：cap150 的 ②a 5＋②b 1 共 6 枚逐枚取到原文，全在 2026-09-22 的 3 行里，涉及当前项目 3 个、被命中的其它项目 2 个；🔴 ②a **不是一个形态**——逐项目对量归一化交集读成分裂（（当前 abd284d2 ↔ 命中 0326fe0f：8 篇 vs 8 篇，交集=1 并集=15，2 枚铺在行 912，公共字面=是）｜（当前 ec2acda6 ↔ 命中 5421d575：6 篇 vs 6 篇，交集=0 并集=12，3 枚铺在行 976，公共字面=否）），交集=0 那一支正是未决 57「依据不属本项目」的第一次逐枚字面，交集>0 那一支才是跨项目重复入库；两跑逐值相等（F1/F3/枚数，脚本断言），第一趟的 8/8 与 6/6 差点被我写成「同一批论文」，按轮 293 教训停下来补测；另抓到包含地板 MIN_SUBSTR=6 把真短名《UNet++》（归一化 4 字）永远挡在 ① 外 ⇒ 「②b＝凭空造篇名」这句旧措辞被推翻，新登未决 62（三条处置等拍板）；新仪器 `probe_r297_cross_title_fragments.py`，尺子＝轮 294 逐字复用；合成自检九行逐值等于手算期望（含 F5 两支与 F6 两支）；备份先行＋物理只读＋原件逐字自证＋RECON=OK；零产品代码、零模型调用、零新用例 ⇒ 未部署）；上一段：2026-10-04 16:0x，轮 296（可追溯＋诚实性：把「甲/①」这一档按**包含方向**拆三份——线上全库、零模型、`probe_r296_bing_bucket_and_jia_split.py`，`H296_RC=0`：全库 747 枚甲＝甲全等 721／甲子集 3／甲嵌段 23（三份之和==甲，断言过）；靶族 221 枚里甲嵌段只 1 枚 ⇒ 未决 61 那条方向告警**机制成立但分子很小**，长号绝大多数是号内逐字==长标题；敏感性一行：采纳整段硬键则有依据档 747 → 724（掉 23 枚、9 个项目），本轮没替它选；未决 60 的②已出丙档 9 枚逐枚原文（同日、窄尺全是《、短号 1 枚），是什么仍未下结论；🔴 本台首跑判读行 KeyError 崩掉，且 H6 把甲嵌段读成 0（真 23 枚），补 H6z「日之和==计数器」自证后**重跑才落档**，崩掉那份另存 `…_fail1.log`；与轮 295 逐值复现过（脚本内断言）；备份先行＋物理只读＋原件逐字自证＋合成行自检 `SELF＝OK`；零产品代码、零模型调用、零新用例 ⇒ 未部署）；上一段：2026-10-04 15:4x，轮 295（可追溯＋诚实性：把「长《…》＝复述用户原话」拿去跑**逐字包含**——线上全库 756 枚成对《…》分五档：甲 747／乙前 0／乙后 0／丙 9／丁 0 ⇒ **0 枚被同会话更早的 user 行包含**，未决 60 的①答完＝否（那种开头是模型的转述口吻，不是用户原话字面）；靶族 227 枚＝甲 221／丙 6，与轮 294 轴A cap300 的 ①/非① **逐值相等**（脚本内断言）；🔴 判读线自己判红（`G295_RC=1`）——预登记时把轮 294 的「新增候选逐枚落 ①」错当成「靶族内 ②③=0」，红保留但归因写清楚＝预期引用错了上一轮原话，尺子与库都没问题；顺手抓到甲这一档是**双向包含**（长号只要嵌着标题就算甲）⇒ 新登未决 61，未拆档前「①=221」不许读成「号内＝篇名」；新仪器 `输出/scripts/probe_r295_user_text_containment.py`；五颗牙本机先咬住一次（首版夹具错那次判红**未留档**，被同名日志覆盖；牙齿分辨力另由 `输出/_logs/r295_s14_teeth_proof.log` 的 `TEETH_PROOF_RC=0` 出示）；备份先行＋物理只读＋原件逐字自证＋`RECON=OK`；零产品代码、零模型调用、零新用例 ⇒ 未部署）；上一段：2026-10-04 15:2x，轮 294（可追溯＋诚实性：把未决 59 缺的**行级**那格量到——同一把产品尺的靶族 83 行随上限 60/100/150/200/300 逐档＝候选 73→179→226→227→227 枚、有候选行 47→83（150 档全覆盖、200/300 只多 1 枚 ⇒ 饱和在 150–200）；🔴 并**驳回轮 293 那句**「长《…》像复述用户原话⇒ 抬上限只纳入噪声」：靶族内随上限新增的 89 枚逐枚都落 ①（命中本项目篇名），最长一枚 132 字是真篇名字面 ⇒ 未决 60 已按靶族收窄适用范围；轴A/轴B 在靶族内逐档逐值相等（含换行那批都在靶族外）；跨轮复现与轮 292 的 cap60 读数逐字相等（脚本内断言）；新仪器 `输出/scripts/probe_r294_target_rows_by_cap.py`，`F294_RC=0`，起跑前合成行逻辑自检 `SELF＝OK`；备份先行＋物理只读＋原件逐字自证；零产品代码、零模型调用、零新用例 ⇒ 未部署）；上一段：2026-10-04 15:1x，轮 293（可追溯＋诚实性：给未决 59 量「号内长度分布」——线上全库成对《…》756 枚／293 行，逐 kind 只有 deliver 有肉（p50=82/p90=120/p95=127/p99=141/max=164，clarify 与 search_error 各 0 枚），五档敏感性 60→挡 562、100→189、150→6、200/300→0 ⇒ 建议档=150（只给拍板，本轮零判据改动）；🔴 枚级≠行级，「候选从 73 变多少」本轮没量 ⇒ 仍标未测；E6 最长 5 枚字面像复述用户原话而非篇名 ⇒ 新登未决 60 并卡住「上限调大」；新仪器 `输出/scripts/probe_r293_pair_len_dist.py`，`E293_RC=0`；备份先行＋物理只读＋原件 sha/mtime_ns/size 逐字相等；零产品代码、零模型调用、零新用例 ⇒ 未部署）；上一段：2026-10-04 15:0x，轮 292（可追溯＋诚实性：把轮 291 那句「36 行窄尺命中却取不到成对《…》、够不着」逐行归因——甲未闭合 0／乙号内含换行 0／**丙成对但号内 >60 字＝36**／丁编号摘不掉 0／戊 0 ⇒ **这个「够不着」是仪器自设的 60 字上限，不是产品没写篇名**；按未决 58 的出路①关掉它（⓪ 定义改成「取不到成对＋有成对却挂不上项目」并重算，两条同轮自洽断言过，轮 291 那份字节一字未动）；分档与轮 291 逐值一致（候选 73＝①70／②a2／②b1／③0）；四颗分类牙含一颗通道外牙（`依据[1]。` 必须进不了靶族）；新登未决 59（上限该定多少＝未测，两条出路等拍板）；新仪器在分档池外（未决 53）；§0.4 备份先行＋物理只读＋原件与 -wal/-shm 逐字自证；零产品代码、零模型调用、零新用例 ⇒ 未部署）；上一段：2026-10-04 14:5x，轮 291（可追溯＋诚实性：把未决 57 那句「《篇名》摘不掉」量成逐枚分档——deliver 行 558、靶族 83、候选 73 枚（去重 21）＝①70／②a 2／②b 1／③0／⓪0 ⇒ 要拍板的真实分子只有 ②+③=3 枚，而①那 70 枚缺的是可追溯（有篇名、没接成可点编号），③=0 ⇒「零依据却报篇名」线上没量到分子；四颗档位牙＋通道牙都咬住；🔴 首跑 R291_RC=2 是对账尺自己的错（产品那侧把整个 dict 喂给归一化函数，比的不是同一个对象），诊断台 R291B_RC=0 量到差集为空并自证原件与 -wal/-shm 逐字未动，修尺后判据一字未动；新登未决 58（⓪ 档口径与 A4b 散文不一致）；两台新仪器都在分档池外（未决 53）；零产品代码、零模型调用、零新用例 ⇒ 未部署）；上一段：2026-10-04 14:2x，轮 290（可追溯＋诚实性：先量三把尺各认什么再谈分母——覆盖面矩阵实测 `[1, 2]`/`【1, 2】` 窄列都是 False ⇒ **改口轮 289 写在未决 57 里的「窄尺认合并形态」那句**（跨文件更正，未决 57 行内已改并留指针）；产品口径的现行靶族量到＝deliver 83/558 行 → 率=0.149、clarify 0/736、search_error 分母 12 只报计数，靶族主体是 `《篇名》`（窄尺认、清洗 pattern 不认、闸门看不见）；仪器宽尺那格降级为上界（含 `[系统]` 这类中文标签，且 deliver 窄尺命中比宽尺多 64 行）⇒ 判据取产品口径；`probe_r290_citation_form_census.py`，`R290_RC=0`；备份先行＋物理只读＋原件 sha/mtime 逐字相等；零产品代码、零模型调用、零新用例 ⇒ 未部署）；上一段：2026-10-04 14:1x，轮 289（可追溯＋诚实性：把未决 56 那句「36 行为什么留着角标」逐行答到档——按标记形态各自的上线时刻回放，H=%s／X=0 ⇒ 不需要「绕过清洗的落库通道」这个假设；🔴 并公开撤回本轮 v1 的误判：v1 拿「`strip_dangling_citations` 的函数引入时刻」当判线，而全角 `【n】` 那一支是轮 203（`778803e 2026-10-01T18:38:14+08:00`）才补进 pattern 的，被摘字面又恰恰以 `【…】` 为主 ⇒ 一个函数的引入时刻不等于它每种形态各自的上线时刻，跨版本归因先问「这条形态哪天开始被认」；顺带量到新缺陷候选并登记未决 57（合并形态 `[1, 2]`/`【1, 2】` 窄尺认、清洗不认、闸门看不见，全库占比未量）；零产品代码、零模型调用、零新用例 ⇒ 未部署、权威行不动）；上一段：2026-10-04 13:5x，轮 288（形状轴＋诚实性：把轮 287 的机制读数钉成一条回归用例，三枚植入各自红在新用例名下（I1 删除 no-op／I2 让闸门不再失明／E1 同义改写不红，`PLANT_RC=0`，`输出/_logs/r288_s2c_plant.log`）；顺带量到新事实——`violations` 对**摘掉角标之后**的那句会开 `no_substance`，所以「删除不记账」只说得到『带角标原文』那一侧，未决 56 那族的严重性按这条收窄；新增 1 条用例 ⇒ 权威行同轮换成本轮现读采集数；产品代码零改动 ⇒ 未部署）；上一段：2026-10-04 12:2x，轮 285（可追溯＋诚实性：新建一台零模型调用的线上物理只读探针，把「反问轮带角标」从轮 243 的一句附注升成常驻读数（`输出/scripts/probe_r285_clarify_marker.py`，`R285_RC=0`）——全库分母 clarify=736、带角标=36（率=0.049）、现读点不出=25／落到别轮的卡=11；并用「角标降级成裸数字、数字多重集不变」的差分实测出硬闸门对这一族**逐键不变**（35/36，反向牙在交付形状上会翻转）；本机干跑＋线上首跑咬出仪器三处盲区（sys.path、`messages` 没有 `project_id`、删除式 strip 把数字一起删）并都补进文件头＋两份被驳回的日志留档；新增 1 台仪器未进分档池（未决 53）、新登未决 56；零产品代码、零模型调用））；上一段：2026-10-04 11:4x，轮 284（可追溯＋诚实性：线上全库只读量出检索上限的夹住面——分母 deliver=558 行、撞上限=457（上限现读=8）、饱和率=0.819；并驳回未决 54 的处置②字面版本（`meta_json` 里没有上限之外的命中字节〔实测〕）；物理只读三件齐＋跑前后原件 sha/mtime 逐字相等；新增 1 台仪器未进分档池（未决 53）；零产品代码、零模型调用））；上一段：2026-10-04 10:53，轮 283（可追溯＋诚实性：真配额 n=8 带检索批把未决 48(b) 量成线上实测——DBRESP_RC=0 的 8/8 行「响应逐字==库内交付正文」、容器内 `RO_SELFTEST=OK` 当场拒写；SEARCHLIVE_RC=0，两类漏量 0/0 各 0 例；新增未决 54＝检索上限把命中分布夹住；零产品代码、零新用例（采集数现读仍是 780/5）））；上一段：2026-10-04 10:20，轮 282（仪器轴：把豁免名单的「修剪申报」升成守恒式机器闸门——名单 303 ＋ 已申报 5 ＝＝ 源集冻结 308 必须逐值成立、每条申报路径必须回盘、来源日志指纹必须对得上；1 条用例＋六枚植入各红自己名下、等价改写不红（`输出/_logs/r282_s3_plant.log`）；🔴 本轮内抓到一处存在性谓词接错（把 `resolve` 返回的 Path 当 bool 用 ⇒ 「申报没回盘」那一支永不报，正向断言照样绿），被用例里的反向自证当场咬住，已补 `on_disk()` 加一枚分辨力牙；零产品代码、零模型调用）；上一段：2026-10-04 06:5x–07:0x，轮 277（呈现轴：把条 36 那枚量了三轮的窄屏表格红真修掉了——先只读量候选修法（390 档基线 2 枚一字一行、六条候选里 C1/C2/C4 两档四格全绿），再按量到的那条改产品 CSS（定宽布局＋首列 6em），5 条用例＋四枚植入各自红名下、等价改写不红；改后复验 390／1280 两档逐格 0 枚，两档图都亲眼看；碰了产品代码 ⇒ 已 sync_cloud＋drift 逐文件一致）；上一段：2026-10-04 00:2x，轮 266（呈现＋诚实性轴：未决 45「清单还没加载的那一帧」上屏量到〔实测〕、未修（两档宽度各一趟、延迟全在仪器侧）；另公开两处仪器自错（权威取错层、首帧照片其实拍在放行之后））；上一段：2026-10-03 23:5x，轮 265（呈现轴：缺失那一支上屏＋S3 本地可构造率 0/16；零产品代码、零配额）；上一段：2026-10-02 03:4x，轮 223（新增 6 条用例：webui Markdown 的双重编号闸门）；上一段： 删除链开火可见化：`repair()` 收尾那段清洗抽成 `mentor.strip_chain`（`companion/conversation/mentor.py:388`），逐闸门记下各自删掉的字数写进 `intent.extra["clean_deletions"]`，键取 `step.func.__name__`（闸门改名不会与用例脱钩），走既有 meta 事件透到前端、不新增管道；3 条用例 + 3 枚植入（I1 删了不记账／I2 空字典不写／I3 键名写死别名）各自红名下、等价改写（`update` 代下标）静默（PLANT_RC=0，`输出/_logs/r216_plant_clean_trace.log`）。🔴 只到闸门层：线上那一格（未决 19 后半截、未决 20）仍未见过一次开火，不写成已修。仪器事故一处：植入脚本首版用 `.split()` 拆 `-k` 表达式，双引号变字面量 ⇒ pytest 报 `file or directory not found: or`、RC=4 会被读成「基线就红」，已改成整段一个 argv 并钉住选中 3 条（`输出/_scratch/diag_r216_plant_karg.py`）。上一段：2026-10-02 02:1x，轮 215 形态让位：学生这轮自己说了形状 ⇒ `no_substance`/`no_quantity`/`plan_dropped` 这三条「多给东西」的生成类闸门让位（判据 `mentor.shape_requested` 只认原话里的显式说法），诚实性闸门一条不让；6 条用例 + 5 枚植入各自红名下、等价改写静默。🔴 全量跑当场抓到两处仪器事故：模块级重名 `_PLAN` 把轮 52 那批用例吃的夹具整个盖掉（已改名 `_R215_PLAN`），植入脚本首跑被 `mentor.cpython-314.pyc` 的 (mtime,size) 校验蒙过一次（I4/I5 都缩短同样字节数 ⇒ 每枚植入后清掉该模块缓存）。上一段：2026-10-02 01:1x 轮 211 零检索轮正文里的伪造【本轮检索统计】块：`mentor.strip_fabricated_search_stats` 新闸门 + 块头改由常量单点生成 + 4 条用例 + 4 枚植入各自红名下）
6 条产物台账测试后全量跑 `1 failed / 299 passed`，红的正是采集数比对（文档 294 vs 采集 300）⇒ 按它自己给的
两种成因判为 (a) 改了用例数没改文档，改完文档复跑绿。旧读数 294 / 10:5x。🆕 **这一行从 轮 129 起由测试盯着**：
`tests2/test_doc_g1_count.py` 拿 `pytest --collect-only` 的采集数当场比对这一行（不一致就红，报错分
「改了用例数没改文档」与「有 skip/fail」两种成因）。**它首跑就红了自己**（文档 291、采集 294，
因为新增的这 3 条），这就是"咬到了"的证据；上一份人工读数 291 / 63.80s（10:4x）。轮 128 补 +1 条 =
`test_real_field_shapes_never_leak_python_repr`；🔴 上一份同口径读数**漏跟了一格**——它写 290 而 `ea73d49`
已是 291，正是轮 127 记进记忆的那类「被文件自己指为『以本行为准』的那一行最容易漂」，本轮由重跑纠正。
再往前一份 61.75s / 05:4x。轮 117 只动 `输出/scripts` 的测量仪器，仓内测试数**不变**——但 `test_every_snapshot_on_disk_is_pinned` 这轮真的挡了一次事：h 目录已落盘、PINNED 还没登记的那几分钟里全量跑当场 1 failed，登记后才 3 passed，所以「冻结了但没钉」这条老路现在有机器看着了。上一份同口径读数 61.53s，04:1x；轮 118 只加量具与快照（`measure-20260924j` 两件 .py 已 pin），仓内测试数**不变**；轮 116 +1 条 = `test_every_snapshot_on_disk_is_pinned`（防「建了快照目录却忘登记哈希」）；它的两条负测当场跑过：造未登记目录 ⇒ 红在 `missing_dirs`、塞未钉 `.py` ⇒ 红在 `untracked`，清理后 3 passed 复原；第 15 号欠账已收：新增一条钉住「`too_long` 两轮用完仍超长 ⇒ 照发、不截断」；轮 115 +5 条：空卡不开火（负测）、[n]/【n】/《》三种形态都算挂上、与 `no_substance` 不互吞、两条**方向相反**的 repair 接线（该重采样的真重采样、不该重采样的一次调用都不烧）；跑法 `PYTHONUTF8=1 .venv/Scripts/python.exe -m pytest -q`——**必须用仓内 `.venv`**：换 anaconda 那份 python 会在 `import leader` 处缺 `acps_sdk`，实测 5 failed + 32 errors，那是"跑的人缺依赖"不是被测物坏（轮 114 踩过，别再来一次）；LLM_MOCK 现由根 conftest.py 定值，命令行不再需要，缺了它曾经是 16 failed，见轮 32 §3）
G2 typecheck=0 ✅   G3 build=0 ✅（21.45s，2026-09-23 05:2x 复跑）
G4/G4′ 对话质量=PASS 本地 sim 0.319 / 线上 sim 0.398（探针修正后） — UNIQUE 5/5、模板腔 0/5、承接 4/4
G5/G5′ 流式=**已复测（轮 84 → 轮 93）**：0.55–1.08s 是 150—350 字预算下测的；轮 44 把预算抬到 450—700 后
  实测 TTFB 4.21/4.60/11.17s、整段 27.4—34.4s（探针 `probe_stream_latency.py`），但该测量期间同一容器正跑 n=36 盲评，
  存在争用 → 数值只算下界。已做的处置：`REPLY_TIMEOUT=90s`（旧的 30/45s 已被整段耗时贴脸）。
  轮 84 用专门的时延探针单独量（`probe_stream_latency.py`；报告类探针的 wall-clock 不能当延迟读数，里面混着检索熔断重试）：
  正文首字中位 **40.9s**、整段 74.7s（规划整段挡在首字前）→
  轮 90-93 把计划改成流式读（`plan_prefix`，`actions` 一闭合就写正文），**产品路径实测正文首字 19.1s→11.9s、
  最差 28.3s→14.9s、整段 42.8s→37.0s**。这扇门现在判 PASS-with-caveat：11.9s 仍远高于一流产品，
  下一步是"检索(2—13s) 与规划(19.1s) 并发"，不是继续压字数。
  🔴 轮 108 查到延迟的一个**结构性**原因（不是"写太多字"这么简单）：`mentor.py:126` 自陈预算 450—700 字
  （内联论文 850），而 `g83` 实测正文 1151/930/751 字、基线臂 530—638 字在规格内；
  `dialogue_manager.py:386-392` 确认 reply 只含正文（规划不进 reply），
  全仓只有 `too_short`（<300 字）一道长度闸门、**没有上限闸门**。→ 待办 #8：加 `too_long` 压缩重写闸门，
  必须先过 `probe_gate_yield_v2.py` 的"别让它把事情改差"体检，再看 G5 首字与 P2 分层读数。
G6 检索=PASS — 根因修复后中文主题 2.0/2；云端逐源=crossref OK/openalex OK/arxiv 406/S2 429，可用源 2/4
G7 知识库 UI=PASS ✅（线上 DOM 断言 + 双链/backlinks）   G8 首屏=实拍确认 ✅   G9 渲染=线上 mdNodes=40 ✅
G10 云端=已同步 20+ 次，每次项目数对账一致（83 → 83）✅
G11 冻结面基线=docs/evidence/frozen_baseline.txt（sslip https 与 8031 本机不可达 err=35，按同口径比对）
G12 凭据卫生=每次提交前查 git status；口令只走 DEPLOY_PW 或就地读取，从不打印
G13 北极星盲测=**未通过，且已换成更严的口径**：
  - 旧口径（模型评委整体偏好，n=9）56%，已判定不可靠；
  - 新口径（轮 31 起配对盲评：2.0 vs 同模型裸问，随机换位 + 长度盲条目清单判优，n=18）：
    n=18 三次 17% → 33% → 22% 互相重叠 → 噪声 ±15pp，不足以归因；已把样本抬到 **n=36：39%，
    Wilson [25%,55%]、按人设 bootstrap [22%,58%]**（证据 g46_blind_lengthblind_r38_n36.txt）。
    同口径 n=36 序列：轮 38 **39%** [25,55] → 轮 39 33% → 轮 40 19%（已回退）→ 轮 42 25% →
    轮 44 两次重复：**n=23 得 39%、n=34 得 26%，同 build 合并 18/57 = 32% [21,44]**。
    同一份代码两次跑出 39% 与 26% —— 这就是 ±15pp 噪声的直接演示，
    **单轮胜率只用于"是否过半"的粗判，轮与轮之间的名次一律不做归因**。
    **最好一档仍是 39%，区间下界低于 50% → 还没超过同模型裸问，连"打平"都没被排除。**
    轮 43/44 之后机制指标终于同步上来了：数字处数 4.3 → **6.5**、字数 387 → **447**、
    具名术语 4.8 → 13（两轮口径里 2.0=7.1 vs 裸问 7.3，已追平）。
    按人设：推荐系统 5/6（库里有经典文献可引时我们赢）、医学图像分割 1/6、找空白点 1/6
    （评测不给 2.0 建库，检索/记忆资产用不上——这是口径局限，写清楚不粉饰）。
    本轮唯一站得住的质量收益：**离题论文推荐 2/18 → 0/18**（轮 35 主题抽取根因修复）
UI 回归门=一条命令 9 项（输出/scripts/probe_ui_smoke.mjs），线上全绿 ✅
防幻觉硬闸门=五道（每道都要过「闸门自身是否反而变差」的体检，见 probe_gate_yield.py）：假标题整句剔除、一次一问重采样、越界角标删除、实质内容缺失重采样、建议缺数量/时限重采样（+ 首轮假记忆改写）；重采样上限两轮，第二轮按「还缺什么」重算纠正语
检索侧闸门=离题滤除（主题词命中＋标题锚，中文按小句窗口切词）；实测到阈值放宽一次就漏进 UAV/生态学综述

## 12 条问题清单状态
P0-1 回复固定模板 [DONE-PENDING-COMMIT] llm.chat 接入对话路径，证据 docs/evidence/g4_local_real_nonstream.txt
P0-2 无上下文记忆感 [DONE] history(近6轮)+retriever.summarize_context 注入
P0-3 反问像查户口 [DOING] 阈值 0.62→0.52 + 提示词"最多一个问号"，待复测
P1-4 无流式 [DONE-PENDING-COMMIT] POST /companion/chat/stream + 前端待接
P1-5 中文检索相关性差 [BLOCKED→DOING] 根因已定位（406/429）
P1-6 论文卡信息单薄 [TODO]  P1-7 PDF iframe [TODO]  P1-8 知识库无 UI [TODO]  P1-9 导图不可交互 [TODO]  P1-10 无 onboarding [TODO]
P2-11 暗色/移动/骨架屏 [TODO]  P2-12 消息无 markdown 渲染 [TODO]
新发现（审计）：qa.py 未 await [DONE]、检索异常写空气泡 [DONE 改带说明的 [系统] 消息]、状态机 SCREEN/READ/REFINE 不可达 [OPEN]、OA 写死 false [TODO]、反馈不参与排序 [TODO]、extractor docstring 谎报 LLM 通道 [OPEN]

## 决策日志
H0.05 | 本地免 Docker 直跑 Leader 做开发环 | 迭代 1 分钟级 vs 重建镜像十分钟级 | 放弃：compose up --build
H0.20 | 回复温度 0.7、上限 600 token | 基线 sim=1.000 需要多样性；长度约束控 TTFB | 放弃：temperature 1.0（更易跑题）
H0.30 | 论文标题做程序化硬校验而不是只靠提示词 | 竞赛诚信红线不可依赖模型自觉 | 放弃：只在报告里提示用户
H0.31 | ready_for_search 0.62→0.52 | 五轮真实输入实测 conf 0.538，用户出不来内容 | 放弃：改置信度算法（影响面大）

## 阻塞
- OpenAlex/S2 429：本机 IP 限流。绕行=以 Crossref 为主 + 429 退避重试；不影响其他门。
- 云端 sslip https 本机不可达（err=35）：冻结面，不动它，只按基线复验。
- #25 规划层 A/B（轮 154 换料后**复量**，同一台普查仪器 `probe_pool_readiness_local.py --pool`）：
  中文真人池 g154（352 条去重）首问就进检索轮 **12/352**、`ready_for_search` 为真 **8**、
  `topic` 非空 **70/352 = 19.9%**（规则通道口径 ⇒ 下界）、直方图
  「一个槽位都没填上 242｜<0.25 有 75｜0.25–0.52 差临门一脚 27｜≥0.52 有 8」。
  对照轮 149 的英语池 g132 复跑读数逐字未变（0/206、199 条空槽、正/负对照反向）⇒ 换料把"零"
  变成了"非零"，**但 12 < POOL_MIN=46（现读）⇒ #25 的规划层 A/B 仍然起不了**。
  要继续推 #25 只有两条：把料池扩到 ≥46 条放行（同一渠道还能扩），或先把两臂带卡率抬上去。
  口径注意：普查走的是规则通道（`LLM_MOCK=1`），所以 topic 那一维是**下界**不是产品实判。
- #26 换掉自家提问（轮 154 **已做出第一条真人中文料池**，`g154_bili_pool.json`）：公网十条路里
  唯一同时满足「逐字 / 中文 / 带研究处境」的是 B 站公开评论区。正式产池：候选视频 80 条（reply≥20）、
  主评论 240 次 + 楼中楼 140 次调用 ⇒ **逐字取回 488 条、≥12 汉字 356 条入池**，每条带
  `bvid/aid/rpid/url/comment_ts/like/video_title/collected_at/text_sha256`；不读 `member`（用户名不进文件）。
  线索：轮 153 原口径 30 条、扩集词另 3 条、原口径里带疑问/求助 7 条。
  🔴 已知偏差写在 `meta.known_bias`：未登录每页只回按赞前 3 条、`reply/main` 被 -352、
  楼中楼 140 次里 -352 共 **119 次**（失败按码统计，不计为"没有这种话"）
  ⇒ 这一池偏向「高赞 + 考研/读研经验视频下」，不是全体中文研究者的均匀抽样。
  🔴 许可写在 `meta.license`：评论版权归评论者，本池只用于本地离线评测，不外发、不转载原话、
  不展示用户名；对外发布前必须整池删除。
  旧一轮（轮 150 定性，`g147`）：**线上库里没有一条外部中文料**——容器内只读数（mode=ro、
  零模型调用）1223 条 `role='user'` 消息，逐字比对三份自家池命中 **1223/1223**，未知来源 **0** 条
  （分类器两条分支各配植入：库里那条必须命中 S、给它尾巴加 11 字必须落 U，实测都过）。
  ⇒ 产品自己的日志不能当 #26 的来源，外部中文料只能走公网；这是**有效负结果**，不是"没测"。
  轮 152 把「公网」这一条也量到底（`g150_pool_source_recon.txt`）：10 个候选里 V2EX 与 HuggingFace
  datasets-server **直连超时**（本机无代理、5 个常见本地代理端口全关），贴吧/知乎 403；小木虫/水木/CSDN
  问答虽 200＋若干 KB，**结构面**分别是登录跳转壳、`title=水木社区-错误信息`、SPA 空壳（323KB 里只有
  14 个 href），都拿不到用户完整原话。GitHub Search API 可达（唯一"能取正文＋有稳定 URL"的一条）但产量不行：
  处境词全库搜的 30 条里只 5 条有 ≥20 汉字正文，其中 3 条命中有 2 条是 **AI agent 写的 PR 正文**
  （`CURSOR_AGENT_PR_BODY_BEGIN`）——正是 #26 要换掉的污染；dify 仓 30 条研究处境 0 命中。
  正对照：同一套判据跑 g114 中文池 70 条命中 46 条 ⇒ 判据是活的，各站 0 命中是"那里真的没有这种文本"。
  ⇒ **公网自动抓取这条路当前没有同时满足「逐字／中文／带研究处境」的来源**；往下两条都要人点头
  （一手采集授权、或接受人工整理的二手料并标出处）。未测项已补跑（同证据文件 E 段）：科学网博客文章页可达、去标签正文 18 611 字符，但它是**博主一个人的文章**、
不是多位用户的提问 ⇒ 不满足「提问」那一维；🔴 我那条 `[一-鿿]{8,}` 分段中文串正则产出的"0 命中"是**仪器缺陷**
（连续 8 个汉字不带标点本来就罕见），该数不落结论、只留结构性判定。ModelScope 数据集检索可用（DuReader 7 个、许可可见），
但取文件列表 HTTPError（鉴权/形状）⇒ 正文抽样**未证**，不是"已排除"。
  第三面（F 段）再关两条：GitHub 的 **raw 文件通道本机可达**（Range 206）这条新事实补上了——但仓库搜索回来的全是
  0~2 星应用仓，issue 搜索 120 条里我的处境词"命中"69 条，**目视几乎全是 RSS 机器人转发的安全新闻**
  （picker/RSS-Push 这类仓的 `- [ ] [标题](链接)`），第一人称学生提问 **0 条**；科学网修好 GBK 解码与两段式 URL
  正则之后量到每篇 11–21 个汉字句、第一人称研究处境 0 条，且页面里的「评论」只是导航菜单项 ⇒ 评论正文不在静态 HTML。
  🔴 本场我自己造出 **4 个假 0**（连续汉字分段、中文串切分、三段式 URL、GBK 按 utf-8 解），每个都被"读原始输出"抓住、
  没进任何权威结论；两条防空转下限（取到 0 即 RC=2）已写进脚本。⇒ **公网自动路到此穷尽**：真人中文"带研究处境"的料
  只剩两条——给 HF/ModelScope 令牌由我抓公开语料做命中率普查，或一手采集（我可先把问卷+知情同意+出处登记表+入库校验做成草稿包）。

## GLM 真实调用计数
n=340/2000   最近一次=20:30Z UTC（轮 154 累计：锚点 v3 三场 80+16+16=112、P3 的 A/B 48 条回复 151、
P4 的回炉效果量 47 —— 这三个数都由仪器自己印（`A0 调用：实际 N 次` / `合计…模型调用 A x + B y` / `R0 真模型调用增量 N 次`）；
另有两次线上真对话（P0 线上那一态、P7 线上截图那一态）按 1.72 次/回复折算 ≈4 次，**是估值不是逐次计数**。
旧值 n=26、最近一次=09:2xZ UTC（轮 152 端到端 `probe_deployed_ceiling_e2e.py` 两场各 3 次，见 g151））

## 环境注意
- data/yanban.db 被 git 跟踪，跑对话会弄脏 → 只 add 明确文件；收尾再还原（已备份 docs/evidence/yanban.db.bak_20260920_2300）
- Grep 工具在中文路径静默返回空 → 用 Bash grep/Python 搜
- 落盘时进度：轮 50 复测已产出 9 条判定行（最后写入 2026-09-22 00:11:43，进程在云端继续）
- 证据文件落在 `C:/Users/Public/g58_blind_round50.txt`（中文路径的 bash 重定向会失败，所以先写 ASCII 路径，跑完再搬进 `docs/evidence/g58_blind_round50_*.txt`）。

## 交接：轮 51 已提交未部署（2026-09-22 04:11 落盘）

- 状态：yanban `6b47947`（G1 **185 passed** / RC=0）、team-repo 已推送；**云端仍是轮 50 build**。
- 为什么不立刻部署：轮 50 的 n=18×2 复测正在同一容器里跑，`sync_cloud.py` 会 docker cp 覆盖
  运行中的代码，那样得到的两份读数是混合 build，按本轮定下的规矩（任何胜率结论必须来自
  ≥2 次同 build 重复）这两份都作废。
- 下一次接手的顺序（照做即可，不用重新判断）：
  1. 等 `g58_blind_round50.txt` 里出现两行 `配对盲评 n=`，把文件搬进 `docs/evidence/`，
     用 `输出/scripts/pair_length_corr.py` 与 `analyze_blind_pairs.py` 读数；
  2. 轮 50 结论按"空操作"记录，不写提升；
  3. `uv run --no-project --with paramiko python 输出/scripts/sync_cloud.py` 部署轮 51，
     再跑 `run_blind_eval.py 3 2` ×2（n=18×2），并跑 `probe_gate_yield.py` 记 `too_short` 触发率；
  4. 判据：`too_short` 触发率应落在 10%–25%（n=71 实测 <300 字占 18%）；超出这个区间说明
     闸门在误伤或没接上，先查触发率再看胜率。
- 仍欠的取证（不要当作已完成）：G5 空闲实例 TTFB 复测；两轮 UI 验证
  （澄清轮不出论文卡 / 交付轮 `[n]` 角标能跳卡）；G13 真人盲测需要用户提供受试者。

## 轮 52 现场（2026-09-22 01:45 落盘）

- yanban HEAD：`48d0603`（先规划再写）+ 文档纠正；G1 **189 passed** / RC=0；team-repo 已推送 `33b725a`。
- 轮 51 已回退（`43385e0`）。**云端仍是轮 50 build**（轮 50 的对比表块在评测路径上是空操作，等效于轮 49）。
- 正在跑：`blind_eval` 三臂基线（2.0 / 裸问 / **等长强基线**），n=18×2，证据文件
  `C:/Users/Public/g59_blind_lcarm_baseline.txt`。**跑完之前不许 sync_cloud**（会覆盖容器代码，读数作废）。
- 跑完后的顺序：① 搬证据进 `docs/evidence/g59_*`，同时读两个数：对裸问（旧参照）与对等长强基线（净贡献）；
  ② 部署轮 52（`uv run --no-project --with paramiko python 输出/scripts/sync_cloud.py`）；
  ③ 同仪器同 n 复测轮 52，两个数一起报，≥2 次同 build 重复才允许写"提升/退步"；
  ④ 顺带复测 G5 首字延迟——轮 52 每次回复多一次规划调用，这是已知代价，必须量化而不是忽略。
- 调研队列（下一轮候选，都带一手出处，见轮 52 日志）：多查询变体+去重回炉（检索层）、
  内容型评审回炉替换"问号计数"式重采样（LiRA/TICK）、二值检查单自检、跨家族评委（需要第二个模型 API，交用户决定）。

## 仪器体检（轮 53，2026-09-22 02:05）

- 新增三件工具（都在 `输出/scripts/`）：
  `build_anchor_pairs.py`（从既有转储造锚点：好回复 × {空话, 半截, 编造, 跑题} ＋ 24 对真实对局）、
  `probe_judge_anchors.py`（在容器里跑，复用 blind_eval 的同一条 items_of+judge 链路，
  输出锚点判对率与**换位一致率**，硬锚点 <90% 就 `exit 1`）、
  `probe_reason_diversity.py`（评委 reason 的多样性与"同一词根在胜局/负局出现率差"，已用它撤回了
  "评委败因词频"这条论据，见轮 53 日志）。
- **已在本地用替身评委自检通过**（`selfcheck_probe_judge_anchors.py`）：链路跑通，
  并且换位检查如实抓到"同分时恒判 X 赢"的确定性位置偏置（一致率 67%）。
  自检本身还抓出两个真 bug（路径替换没命中、SyntaxError 因不带 "Traceback" 头而被误判为通过），
  都已修——先在本地跑通再上云这个习惯，省掉了一次一小时的云端测量窗口。
- 待容器空闲后执行：`uv run --no-project --with paramiko python 输出/scripts/run_cloud_probe.py
  输出/scripts/probe_judge_anchors.py 输出/scripts/anchor_pairs.json 输出/scripts/blind_eval.py`
  判对率不过线 → 本仓库所有胜率读数（含 30%/39%/17%）一律标为"仪器未验"，不得用于归因。

## 新仪器：判断题打分制（轮 57，2026-09-22 02:32 备好，待容器空闲）

`输出/scripts/probe_scored_rubric.py`：为每个学生处境出 8—10 道**只依据原话**的复核判断题，
再用同一份题分别给「2.0 的回复」与「等长强基线的回复」打分，报每份回复一个通过率的配对差值 95% CI。
- 为什么换这个口径：配对盲评 n=18 噪声 ±15pp，看不见 10pp 级改动；判断题是**每样本一个数**，
  同样本量下 CI 窄得多，而且能跨 build 直接比大小（判断题按处境缓存到 `/tmp/rubric_cache.json`，
  跨 build 用同一份题，避免题目抖动混进差值）。
- 出处：HealthBench（2025，arxiv.org/abs/2505.08775）——5,000 段对话 × 48,562 条医生写的会话专属 rubric。
- 已做本地自检：编译通过、`LLM_MOCK=1` 下如实退出（rc=3）而不是假装出数。
- 跑法：`uv run --no-project --with paramiko python 输出/scripts/run_cloud_probe.py
  输出/scripts/probe_scored_rubric.py 输出/scripts/blind_eval.py 3`（第二个参数是重复轮数）。

## 测量工具补齐（轮 58c）

- `probe_gate_yield_v2.py`：按 `violations()` 的**完整七道闸门**统计"闸门前违规率 → 闸门后违规率"，
  并单独报每次回复平均花几次模型调用、规划阶段产出计划的比例、长度中位；
  任何一道闸门让违规**变多**就 `exit 1`（旧版只看两道，且不传 plan/user_text，
  新加的 plan_dropped/no_echo 永远不触发，读数会假绿）。本地 `LLM_MOCK` 自检如实退出 rc=3。
- 六维梯度表已进 `ITERATION_LOG.md` 轮 58b：**constraint 的均值梯度是 0，但最糟那一小撮（24 条）
  胜率 12.5% vs 对照 29.7%** → 高检出率的维度必须切少数组看，这条方法学记下来了。
- 同时纠正上一提交里的算术错误（12.5% 写成 9%；9% 是"3/33"，33 是"给过量且胜出的总数"，
  我把分母用错了）。已推送的提交信息不能改，按既定做法：**新开一次提交公开说明前一条为何不成立**。

## UI 取证：本轮未通过，原因已定位（不是产品缺陷证据）

`输出/scripts/verify_ui_flow.mjs`（CDP 驱动 headless Edge 打公网演示 :8041/?page=companion）：
输入框与发送都成功（67 字回填 OK），但等待 3 分钟内**没等到助手气泡**——
页面只有我自己那条消息。同时间窗内云端正在跑三臂盲评，该实例的请求是**排队而非并发**
（本项目早先的并发探针已证明"不串台但会排队"），所以这是测量占线，不是渲染缺陷。
两个必须修的点也已记下：①助手气泡选择器不能只认 `whitespace-pre-wrap`（实测选不中）；
②"浮层"用的 `[class*=fixed][class*=z-]` 太松，会永远为真 → 换成论文卡的真实容器类名。
→ 空闲时重跑：`node 输出/scripts/verify_ui_flow.mjs 9345 http://47.114.38.125:8041`（rc=0/1 才有意义）。

## 🔴 读数有效性声明（2026-09-22 03:43，最高优先）

**配对盲评的全部历史胜率读数作废**（34% / 39% / 56% / 60% / 30% 一律不得再被引用为质量证据），
原因：锚点体检显示"编造引用"类对立面判对率仅 30%，真实对局换位一致率 46%，硬锚点合计 70% < 90%。
正在跑的三臂复测已主动停掉（省配额）。
新主指标 = 判断题打分制（`probe_scored_rubric.py`，每份回复一个通过率、无顺序噪声）；
盲评只有在 `probe_judge_anchors_v2.py` 的**全文式**口径达标后才恢复使用。

🔴 **轮 154 用 v3 复测过，这条声明继续有效，而且成因已换档**（`g155_anchor_checkup_v3.txt`）：
全文式 + 去版式 + 换位双判 + **逐字摘录门**（评委不按格式作答 = 该份读数 None，不记 0）+
bootstrap/Wilson 区间，线上 10 锚点 × 4 对立面 = 40 局、80 次真调用：
`filler 10/10`、`truncated 9/9`、**`fabricated 1/10 = 10%`**、`off_topic 7/10`，
有效 39 / 作废 1，**硬锚点合计 20/29 = 69%，bootstrap 95% [52,86]、Wilson [51,83] < 90% ⇒ 仍不达标**。
⇒ 轮 53 的假设（"是 v1 的清单式抽象把证据擦掉了"）**只对了一半**：擦掉证据是真的
（filler/truncated 从判不对变成全对），但"编造引用"这一档在全文 + 逐字摘录下**仍然 1/10**
⇒ 这个评委通道对编造引用本身没有判别力，不是仪器口径问题。
两场植入负控都红（恒答 X ⇒ 被摘录门判成 75% 作废、RC=2；不给摘录 ⇒ 100% 作废、RC=2），
所以"69%"这个读数不是装饰性对齐。恢复盲评的前置条件不变；**编造引用这一维继续只认机械量具**
（`verify_title_claims.py`、假标题整句剔除闸门、产物端 `grounding_report` 逐句回连）。

## 轮 169 追加：独立评审抓到一条 P0（已修）与一批待办（未修，如实列）

- 🔴 **P0 已修**：`commitments.apply_student_report` 的全局"都做完了"分支没有否定/限量守卫，
  评审实测「上次交代那三条，我只跑通了一条，另外两条没时间弄」被记成 **done 3 / open 0**，
  下一轮 `followup_block` 会对学生说"已回报完成 3 项"——这正是本函数注释里承诺要挡的假记忆。
  修法：新增 `AMBIGUOUS_RE`（只|没|未|但|还|不算|部分|来不及|卡），**只挡"完成"这一侧**
  （把整张表记成"受阻"不会凭空邀功，「都没来得及做」是真话，不该被守卫挡掉——这条是写完第一版
  被自己的反向用例逼出来的：守卫管到 blocked 侧时，明确的全盘受阻回报反而不结，测试当场红）。
  4 条评审原句进用例 + 1 条反向（明确"都做完"必须照旧整表结掉，防守卫把功能废掉）。
- 已修：`_mentor_kwargs` 一轮里被调两次（正文 + repair）⇒ 同一句话能结掉两条台账；现按 turn 缓存只应用一次。
- 已修：`MAX_ITEMS` 原是先抄一个 4 再注释"与 mentor.PLAN_COUNTS 一致"（自认的抄本），改为现派生。
- **未修，如实记**（评审提出，按性价比排序）：
  1. `plan_prefix` 一到 actions 闭合就收手 ⇒ 流式 plan 的 axes/milestones/artifact/pitfall/evidence 恒空 ⇒
     `bad_axes` 与台账 `artifact` 在线上结构性不可能生效。**轮 166 的标题"plan_dropped/bad_axes 此前对线上
     从不生效"只兑现了一半**——这句改口在这里。要么等必要字段闭合再收手（代价是首字延迟，轮 89 量过），
     要么把 artifact 从台账里去掉，别再显示一个永远为空的字段。
  2. `/users/{user_id}/profile/forget` 是本轮唯一"以可猜标识为键的未鉴权硬删"；`/project/{pid}` 又把
     user_id 暴露在前端。要么删除带一次确认令牌，要么画像按项目侧派生 id。
  3. `CommitmentCard` 里 `MARK` 与三个按钮的状态名仍是后端 `STATUSES` 的第二份；应由 `stats()` 带 `statuses`。
  4. `intent.extra["search_error"]` 只在出错时写、从不清 ⇒ 上一轮的检索故障会在下一轮成功轮里再报一次。
  5. `MemoryPanel` 写"这些来自你的其它项目"，但列的是全部键（含本项目刚学的）；`PROFILE_KEYS` 含 `stage`
     这一项目内事实，跨项目承接会把 A 的阶段带进 B。
  6. `MAX_INJECT(3) < MAX_ITEMS(4)` ⇒ 第 4 条动作静默不跟进。
  7. 台账与画像是 latest→UPDATE 的非原子读改写（单连接、无 BEGIN IMMEDIATE），与界面点击并发会丢更新。
- 评审还确认「没找到问题」的四类：重复外呼、`LEDGER_FIELDS`/`STATUS_LABELS`/`PROFILE_LABELS` 的唯一出处、
  `facts_from_intent` 的空值处理、新端点未泄露内部路径。

## 轮 170（2026-09-30 05:3x–05:5x）：g176 大样本把这条改动的**伤害**量出来了，于是按自家规矩加了硬闸门

- g176 读数（40 对 = 32 resume + 8 offtopic，两臂各两轮真调用，沙箱 DB，同一 build 现读）：
  跟进率 B 16/32=50.0% vs A 12/32=37.5%，合并差 **+12.5pp，CI [-12.5,+37.5]，符号检验 p=0.227** ⇒ 收益仍未证明；
  🔴 但伤害是实测到的：**S5 替学生宣布完成 B 4 条 / A 0 条**（仪器判 RC=6「先修再谈效果」）；
  S4 offtopic 对照 B 50% vs A 25%（+25pp，超 20pp 容差）⇒ 转向别的事时也更爱扯清单；
  S6 闸门开火总数 A 16 / B 25。描述量：平均耗时 A 49.9s / B 50.2s（这条改动不改变时延），平均字数 A 402 / B 335。
- 结论与处置：提示词块里那句"不要替学生宣布某项已经完成"**没有约束力**（4/32 冒领），
  而本仓库已经两次量过"措辞与重试都封不掉"（轮 75—78）。所以按自家 doctrine 办：
  能机检的做成**要素级硬闸门**。新增 `commitments.premature_claims` + `violations.false_completion`
  + `CORRECTIVE_K`（重采样时点名"一件都别替他宣布"），台账未结项经 `_mentor_kwargs` 一路传到
  `ask`/`ask_stream`/`repair`——与轮 166 同一个形状，防止又成一条"只在测试里生效"的判据。
- 🔴 判据自己的一处必须说清的收窄：**问句不算冒领**。「上次那条基线跑通了吗？」正是我们希望它问的，
  首版检测器会把这句判成违规（CLAIM_RE 的"跑通了"嵌在"跑通了吗"里）——那是闸门专挑自己想要的行为开火。
  现在按句切，含 吗/呢/？/没/是否 的句子跳过；配一条用例把这句话钉成"必须不开火"。
- 新用例 4 条；`violations` 的 `false_completion` 键**恒在**（不传 open_items 时为 False）——
  首版只在传了清单时才加键，调用方 KeyError，被自己的用例当场抓到。
- 未修（沿用轮 169 追加节的清单）：artifact/axes 在流式路径恒空、forget 端点未鉴权硬删、
  `MARK` 与按钮仍是状态名的第二份、`search_error` 不清、MemoryPanel"来自其它项目"措辞、
  非原子读改写。g176 的 S4（转向时也爱扯清单）也没解，只记着。

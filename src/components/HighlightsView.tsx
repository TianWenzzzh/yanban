/** 公开汇报页 (#/highlights)：把项目优点按评分方向全景呈现。只读、零请求、无模型调用。 */
export default function HighlightsView() {
  return (
    <main className="transparency" aria-label="亮点全景汇报页">
      <button type="button" className="transparency__back" onClick={() => { window.location.hash = '' }}>返回工作台</button>
      <h1>亮点全景 · 按评分方向呈现</h1>
      <p className="transparency__intro">
        研伴＝免安装 Web 的课题跟踪工作台：不只找到论文，更让课题接着走。本页把右栏特色工具、效率创新、诚实品牌与工程过程按评分方向全景列出；只读，不发起请求。
      </p>
      <p className="transparency__meta">
        配套：<a href="#/evidence">透明页·闸门与实测全表</a> · 只读，不发起请求
      </p>

      <section aria-label="右栏特色工具">
        <h2>右栏 11 特色工具（slim 图标条＋单面板）</h2>
        <p>筛选流程（PRISMA 纳入/排除计数）· 比较矩阵（逐格证据/未知）· 追新（仅手动·只报未见）· 写作导航（六步证据到写作·零模型）· 科研助手（证据 grounded 综述/前瞻方向）· 执行轨迹（决策/延迟/配额余量）· 课题看板（一屏汇总）· 故事线（论文角色关系）· 文献导图（确定性·可导出 SVG）· 对照演示（裸模型 vs 证据闸·构造示例）· 课题概览（多课题汇总）。</p>
        <p>键盘方向键/Home/End 循环聚焦 · role=tablist 无障碍 · 默认收起不堆叠。</p>
      </section>

      <section aria-label="效率创新">
        <h2>效率创新：把时间还给研究</h2>
        <p>专用阅读窗（点标题进全屏精读/翻译/批注）· 三栏拖拽调宽（上限屏幕 1/3）· 独立导出中心（MD/CSV/RIS/项目包，未知格不洗白）· 浏览器本地长期记忆（单条目＋UTF-8 字节预算）· 快捷键体系 · 44px 触达／axe 0 serious。</p>
      </section>

      <section aria-label="诚实品牌">
        <h2>诚实品牌：敢于说「未知」</h2>
        <p>无连续原文依据的事实句一律「未知/推测」· 引句命中≠语义蕴含（数字/量词/否定/专名保守守卫）· 失败调用保留配额槽、服务端 fail-closed · 透明页公开填格全表与未知率，不挑好看的两头。</p>
      </section>

      <section aria-label="赛道契合">
        <h2>赛道四鼓励方向 · 全覆盖</h2>
        <p>文献整理与综述（比较矩阵＋grounded 综述草稿）· 科研 Copilot（多轮导师对话＋前瞻方向＋学习路径＋递进图）· 多模态应用（本机图片预览/视觉解读·点击前披露＋阅读窗翻译/批注）· Agent 工作流（检索→排除理由→比较→导出→复访追新闭环）。</p>
      </section>

      <section aria-label="工程过程">
        <h2>工程过程：Qoder 软件 3.0</h2>
        <p>TDD 先红后绿＋负控会红 · 子代理一实施一评审 · 单测/e2e/Deno 契约全绿 · 发布三方对账＋未登录 headed 验收 · 沉淀 /studyhack-qa、/studyhack-release 闸。具体读数以透明页与验收回执为准。</p>
      </section>

      <section aria-label="评分方向对照">
        <h2>评分方向对照</h2>
        <p>合规硬门（Qoder 开发＋Sites 公开／按时发帖／五部分／多截图／原创／公开链接／三人认证）：全部满足。完整度：三条主流程＋右栏 11 工具闭环。创新性：专用阅读窗、追新已见集合差分、证据锚点 span、保守语义守卫。效率：独立导出中心、本地长期记忆、快捷键、拖拽调宽。可信：未知强制＋fail-closed＋透明页全表。过程：TDD 红绿＋负控＋子代理一实施一评审＋未登录验收。</p>
      </section>

      <section aria-label="真实界面配图">
        <h2>真实界面配图（当前轮验收截图）</h2>
        <p>示例课题冻结矩阵：</p>
        <img src="/highlights/sample.png" alt="示例课题冻结比较矩阵" style={{ width: '100%', height: 'auto', border: '1px solid #d8d8d8', borderRadius: 8 }} />
        <p>真实比较矩阵（逐格证据/未知）：</p>
        <img src="/highlights/matrix.png" alt="真实比较矩阵与证据" style={{ width: '100%', height: 'auto', border: '1px solid #d8d8d8', borderRadius: 8 }} />
        <p>专用阅读窗（精读/翻译/批注）：</p>
        <img src="/highlights/reading.png" alt="专用阅读窗" style={{ width: '100%', height: 'auto', border: '1px solid #d8d8d8', borderRadius: 8 }} />
      </section>

      <section aria-label="已知限制">
        <h2>已知限制（如实）</h2>
        <p>单源降级（arXiv 超时）· 429/数据库故障未复验 · BYO/vision 需用户配置 · 58 帧/彩排/录像/离线包未重出 · Phase0 PARTIAL、T14 BLOCKED、无运行时 RSI。未实测项一律说「本轮未执行/尚未验证＋原因」。</p>
      </section>
    </main>
  )
}
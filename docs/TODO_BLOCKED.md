# TODO_BLOCKED（受阻项与绕行记录）

1. 【受阻】叮当端到端调用（mTLS connection failed）——需要安全组 80/443 放行以部署 LE 证书。绕行：已切回可工作的 stunnel+平台证书 https 端点（服务不中断）；等控制台重新登录后 30 分钟内可完成 LE 升级。
2. 【受阻】PDF.js 自定义渲染——暂以浏览器原生 PDF 查看器（iframe）达成验收 8 全部行为。绕行已达成验收，PDF.js 列 P1。
3. 【受阻】glm-3embedding 真实调用验证——TF-IDF 降级方案已实现且测试全绿，embedding 升级待配额窗口。
4. 【受阻】OpenAlex/SemanticScholar 线上首次联调——离线注入语料测试全绿；首次线上调用如有限流将走 safe_search 静默降级。
5. 【受阻】旧版 v1.0.0/v1.1.0 平台记录清理——涉及删除操作，等队长确认后处理。

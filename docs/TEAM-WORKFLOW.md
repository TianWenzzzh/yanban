# 团队协作协议（两名队员 + 两名 AI 助手）

> 本仓库是团队的唯一事实源（Single Source of Truth）。人类队员与 AI 助手都必须遵守本协议。

## 角色

| 角色 | 职责 |
|---|---|
| 队长（TianWen） | 选题决策、梧桐平台账号操作、材料终审、对外提交（Issue/网盘/比赛系统） |
| 队员（队长协作方） | Partner 能力开发、测试、素材制作、Issue 提交 |
| AI-Z（队员侧 AI） | 代码实现、调试、验证、文档生成——每轮工作后更新 HANDOFF.md |
| AI-S（队长侧 AI） | 同上，与 AI-Z 对等；以 HANDOFF.md 最新记录为上下文接续 |

## AI 协作铁律

1. **会话开始必读**（按序）：`docs/HANDOFF.md` → `docs/DECISIONS.md` → `README.md`。HANDOFF 最新一节就是当前进度与下一步。
2. **会话结束必写**：在 `docs/HANDOFF.md` 顶部追加一节（格式见模板），写清：做了什么/改了哪些文件/如何验证/遗留问题/下一步建议。然后 commit + push。
3. **决策不擅断**：涉及选题方向、架构变更、对外发布、比赛材料的决定，写入 `docs/DECISIONS.md` 提案区，等人类确认，不许 AI 直接改。
4. **红线**（违反即回滚）：
   - 所有材料不得出现真实姓名/校名/LOGO（比赛公平性要求）；文档中人名一律用"队长/队员"
   - 不提交 `.env`、`*.key`、`*.pem`、GLM_API_KEY 等任何凭据
   - 不向 AIP-PUB/ACPs-community 以外的仓库发内容；上游 Issue 提交前需队长确认
5. **验证优先**：任何代码改动必须附带验证方式（pytest / curl 命令），"看起来能跑"不算完成。
6. **分支流**：`main` 保持可运行；日常开发开 `feature/<名称>` 分支，验证通过后合并；AI 在 main 直接提交仅限文档（HANDOFF/DECISIONS）。

## 常用操作

```bash
git pull origin main          # 开始前同步
git add -A && git commit -m "..." && git push   # 结束时提交
```

## 服务启动（全容器栈）

```bash
cd yanban && docker compose up -d
# 工作台 http://127.0.0.1:8041/ui ｜ 网关 8021 ｜ Leader 8041
```

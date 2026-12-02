# 核心真相与赛道壳边界（CORE_BOUNDARY）

## 核心真相

- 唯一核心仓：`code/yanban`，分支 `feature/companion-2.0`。
- 核心范围：`companion/`、`orchestrator.py`、`leader.py`、`partner_base.py`、`partner_*.py`、`literature_partner.py`、`sources.py`、`llm.py`、`quality_gate.py`、`webui/`、`tests/`、`tests2/`、`agentarts/`。
- 核心改动**只允许**在核心仓提交；赛道壳不允许独立修改核心文件。

## 赛道壳

| 壳 | 路径 | 用途 | 同步方式 |
|---|---|---|---|
| AIC 提交壳 | `code/team-repo/yanban` | 全球校园提交 monorepo | `ops/sync_core.py --shell team-repo --files ...` |
| AIC 决赛壳 | `code/yanban-aic-finals/yanban` | 决赛 release worktree | `ops/sync_core.py --shell aic-finals --files ...` |
| 基线归档 | `code/yanban-aic-baseline-r2/yanban` | 只读归档 | 不同步 |
| 公开源码 | `code/yanban-public-20261025` | 开源展示 | 人工挑选，单独提交 |
| Qoder 站点 | `code/yanban-studyhack` | Qoder 大赛（独立实现） | **不合并代码**，只共享合同与证据包 |
| 华为 AgentArts | 核心仓 `agentarts/` + AgentArts 控制台 | 华为 ICT 赛题2 | 适配层随核心仓走；平台配置在控制台 |

## 硬规则

1. 一个功能先登记 `BACKLOG.md`，再写代码；登记时写清影响赛道。
2. 壳与核心之间只走 `ops/sync_core.py` 按文件同步；默认 dry-run，`--apply` 才写盘，壳里有未提交改动必须 `--force`。
3. 每次发布冻结用 tag + worktree，不再手改多棵树。Phase 0 冻结 tag：`freeze-phase0-20261201*`。
4. 适配层（`agentarts/`）只准调用核心公共 API；`tests2/test_agentarts_contract.py` 钉死这条。核心主流程不准 import `agentarts`。
5. 验收门：`uv run python ops/verify_all.py`（快速）/ `--full`（全量）。功能不算完成，除非受影响赛道的门全绿。
6. 漂移可见：`uv run python ops/drift_report.py` 只读报告核心与各壳的差异；`--strict` 可当门禁。
7. 生产 8041（全球校园展示版）与 Qoder 已发布站点在各自冻结期内不接受非修复性改动。
8. 密钥只走环境变量/受保护机制；`agentarts/.env` 不入库（已有 `.gitignore`）。

## 私有备份远端

远端：`https://github.com/TianWenzzzh/yanban.git`（PRIVATE，已确认）

| 本地来源 | 远端 ref | 冻结 SHA |
|---|---|---|
| `code/team-repo` main | `refs/heads/main` | `925a825` |
| `code/yanban-aic-finals` | `refs/heads/feat/aic-finals-20261125` | `4379e86` |
| `code/yanban-aic-baseline-r2` | `refs/heads/archive/baseline-r2-20261201` | `b6e8b10` |
| `code/yanban` | `refs/heads/backup/core-feature-companion-2.0` | `3c56e3f` |
| `code/yanban-studyhack` | `refs/heads/backup/studyhack-fix-progress-continuity` | `920aef7` |

tag 映射：

- `freeze-phase0-20261201-teamrepo` → `925a825`
- `freeze-phase0-20261201-finals` → `4379e86`
- `freeze-phase0-20261201-baseline-r2` → `b6e8b10`
- `backup/core-freeze-phase0-20261201` → `80f3085`
- `backup/studyhack-freeze-phase0-20261201` → `920aef7`

上表 SHA 是 **Phase 0 冻结时刻**的值，不是远端当前 tip。增量推送记录：

- 2026-12-02：`backup/core-feature-companion-2.0` 快进 `3c56e3f → f254537 → 1d0e562`
  （新增 ops 机制、B-003 竣工件、运行时 SQLite 移出跟踪）。`git ls-remote` 现读远端 tip = `1d0e562`，与本地 HEAD 一致。

规则：

- 这是私有备份，不改变各壳/核心仓的本地历史。
- `code/yanban` 与 `code/yanban-studyhack` 没有本地 remote；备份推送使用上面的 URL 显式推送，不自动合并进 `main`。
- 后续每次冻结提交后，核心主对话框负责把对应分支/tag 推到私有远端，并在 `BACKLOG.md` 登记。

## 跨对话框协议

- **核心主对话框**：拥有 BACKLOG 与 CORE_BOUNDARY 的解释权，做核心改动与同步决策。
- **赛道执行对话框**：开场先读 `BACKLOG.md` + 本文件，只认领本赛道行；完成后回写状态与证据。
- 任何对话框发现「这个功能别的赛道也要」→ 不自己复制实现，回 BACKLOG 登记并标影响赛道，由核心主对话框排期。

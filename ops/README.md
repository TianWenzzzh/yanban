# ops/ —— 工务脚本的版本化位置

这里是**怎么部署、怎么测量、怎么镜像**的现役工具（`E:\AIC智能体迁移包\输出\scripts\` 的工作副本）。
`yanban/tools/snapshots/` 冻的是"产出某个读数的仪器字节"，本目录收的是"人怎么用这台机器"：
`sync_cloud.py`（上线）、`check_cloud_drift.py`（对账线上=本地）、`run_cloud_probe.py`（把探针送进容器跑）、
`wait_probe_done.py` / `fetch_probe_output.py`（等长跑收尾、取回权威边车）、`probe_*.py`（各次测量的仪器本体）、
`mirror_team_repo.py` / `mirror_ops.py`（两份镜像纪律）、`verify_ops_clean.py`（本目录的独立复核）。

## 同步命令（唯一入口，别手拷）

```
cd E:/AIC智能体迁移包
PYTHONUTF8=1 /d/anaconda/python.exe 输出/scripts/mirror_ops.py --selfcheck   # 先证明判据会咬人
PYTHONUTF8=1 /d/anaconda/python.exe 输出/scripts/mirror_ops.py               # 再同步（RC=0 才算成）
```

## 这里进的是什么、不进的是什么（判据 G1–G6，写死在 `mirror_ops.py` 文件头）

- **只收工具**：`.py .mjs .ps1 .md`。`*.json` / `*.txt` / `*.log` / `*.db` **一律不收** ——
  真人原话与线上读数现场都长在那类文件里。
- **G1 明文口令**：与 `sync_cloud.password()` 同源取到的部署口令原文（环境变量 `DEPLOY_PW` 优先，
  否则就地从任务书读）若出现在任何待拷文件里 ⇒ 拒收；比对与报错**都不回显值**，只印偏移与 sha 前缀。
- **G2 凭据形状**：`password|passwd|pwd|secret|token|api[_-]?key` 后跟字面量、`sk-…`、`ghp_…`、
  `Bearer …`（四种写法：头部冒号式 / JSON / Python 字典 / `headers["…"] =` 下标赋值）、
  `-----BEGIN … PRIVATE KEY-----` ⇒ 拒收。判据本体不许被自己的源码误伤（`--selfcheck` 里有一条专门测它）。
- **G3 体量** > 200 KB ⇒ 拒收（工务脚本不该有这个量级，多半是把数据塞进来了）。
- **G5 目标树复扫**：拷完再独立扫一遍本目录（不复用上一步判定），有命中 ⇒ RC=2。
- **G6 声明式排除**：被拒收的文件只有写进 `DECLARED_EXCLUDE` **并带原因**才允许放行；
  未声明的拒收、或"声明过期"（判据已不再拦它）都判 RC=2。当前的声明：

  | 文件 | 为什么不进 |
  | --- | --- |
  | `group_loop_test.py` | 源码里有一处硬编码口令字面量（未脱敏）。要收它，先把那行改成读 `DEPLOY_PW`，然后删掉这条声明 |

## 复核（不看我说什么，看它扫出什么）

```
PYTHONUTF8=1 /d/anaconda/python.exe 输出/scripts/verify_ops_clean.py
```
它做的是另一条独立路：① 逐文件比对口令原文（且先确认口令**取得到**，取不到就不下"干净"结论）；
② 本目录不许有数据扩展名；③ 源码里不许嵌真实 BV 号；④ 不许有任务书类文档。
2026-09-26 那次跑：四条全零命中，口令可取到 ⇒ ①是真验过的。

## 🔴 与真人原话的关系（为什么这里也碰不得）

`harvest_bili_pool.py`、`select_ab_cases.py` 这类**工具**在本目录，是合规的——它们只是程序。
它们产出的 `docs/evidence/g1xx_*pool/cases*.json` 才是别人的原话（`meta.license`：仅本地离线评测、不外发），
那些文件既不在 ops/（G4 挡扩展名），也不许进 `yanban/` 镜像：判据是**内容**
（json 里带 `"rpid"` ⇒ `mirror_team_repo.py` 直接 RC=2），不是文件名清单 ——
轮 155 就因为名单是硬编码文件名、派生文件换了名字，把 15 条原话推上去过一次。

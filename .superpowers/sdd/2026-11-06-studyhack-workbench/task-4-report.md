# Task 4 实施报告：版本化本地课题与回访差分

## 实施摘要

- 新增 `Project` 共享模型、`DEFAULT_COLUMNS` 与 `createProject()`，默认创建 `schemaVersion: 1` 的 live 课题。
- 新增纯函数 `applyCheck()`：复用 `mergePapers()` 和 `paperKey()`；保留同键旧记录的 `status` 与 `exclusionReason`；将全部有效扫描键并入 `seenKeys`；`fresh` 仅包含本轮扫描、此前未见且未排除的论文；原样保存 `lastCheckFailedSources`。
- 新增唯一课题存储实例接口 `createProjectStore(storage)`，实现 `loadProjects()`、`saveProjects()` 与 `clearProjects()`。损坏 JSON、非 Project 结构及 `schemaVersion !== 1` 均抛出 `corrupt_storage`，读取过程不写回；保存异常返回 `{ ok: false, code: 'storage_unavailable' }`。
- 严格按 TDD 顺序先创建两份指定测试并捕获缺失模块 RED，再创建三份实现文件并捕获 GREEN。
- 未初始化 Git，未提交或推送，未访问云服务、真实模型或旧仓，未修改前序源码文件，未添加 UI。

## RED 证据

命令：

```sh
npm test -- tests/project.test.ts tests/diff.test.ts
```

退出码：`1`。预期失败：实现模块尚不存在。实际输出（关键部分）：

```text
❯ tests/project.test.ts (0 test)
❯ tests/diff.test.ts (0 test)

Failed Suites 2

FAIL tests/diff.test.ts
Error: Cannot find module '../functions/core/diff' imported from D:/AIC智能体互联/code/yanban-studyhack/tests/diff.test.ts

FAIL tests/project.test.ts
Error: Cannot find module '../functions/core/project' imported from D:/AIC智能体互联/code/yanban-studyhack/tests/project.test.ts

Test Files  2 failed (2)
Tests       no tests
```

该 RED 与预期一致，不是测试语法或既有行为回归。

## GREEN 证据

实现后运行同一命令：

```sh
npm test -- tests/project.test.ts tests/diff.test.ts
```

退出码：`0`。输出：

```text
✓ tests/diff.test.ts (2 tests) 5ms
✓ tests/project.test.ts (2 tests) 6ms

Test Files  2 passed (2)
Tests       4 passed (4)
Duration    239ms
```

## 最终全量验证

### 全量测试

命令：`npm test`  
退出码：`0`

```text
✓ tests/project.test.ts (2 tests) 6ms
✓ tests/diff.test.ts (2 tests) 6ms
✓ tests/matrix.test.ts (13 tests) 4ms
✓ tests/paper.test.ts (4 tests) 3ms
✓ tests/smoke.test.ts (1 test) 2ms

Test Files  5 passed (5)
Tests       22 passed (22)
Duration    310ms
```

### 类型检查

命令：`npm run typecheck`  
退出码：`0`  
输出：仅 npm 脚本头，`tsc --noEmit` 无错误输出。

### 构建

命令：`npm run build`  
退出码：`0`

```text
vite v8.0.16 building client environment for production...
✓ 16 modules transformed.
dist/index.html                   0.45 kB │ gzip:  0.33 kB
dist/assets/index-xGKTGKJm.css    1.23 kB │ gzip:  0.49 kB
dist/assets/index-B5SmAuEO.js   191.21 kB │ gzip: 60.45 kB
✓ built in 99ms
```

`productName`：`研伴`；`APP_VERSION`：`0.1.0`。本次真实 `dist` 产物指纹如下（字节与 SHA-256 由 Node 直接读取构建产物计算，gzip 为 Node `zlib.gzipSync` 实测）：

| 文件 | 字节 | gzip 字节 | SHA-256 |
|---|---:|---:|---|
| `dist/index.html` | 457 | 332 | `d7291df2e0adda05e29270cd26c8ddb60a10a958661b5511657d981e3027fde3` |
| `dist/assets/index-xGKTGKJm.css` | 1,231 | 497 | `6075548193c67ff34d81508d18cfb0a7f0a651c98a428e96268db8d3d9ad8724` |
| `dist/assets/index-B5SmAuEO.js` | 191,212 | 59,790 | `0f34dfdb41d159da15c8aa645ce99f7f26ce79557c2873058cf3b606161033b4` |

## 文件变更

新增实现：

- `D:/AIC智能体互联/code/yanban-studyhack/functions/core/project.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/functions/core/diff.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/src/lib/store.ts`

新增测试：

- `D:/AIC智能体互联/code/yanban-studyhack/tests/project.test.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/tests/diff.test.ts`

报告：

- `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-report.md`

构建命令另生成了上表所列 `dist` 产物；未改动 `task-3-head` 快照或前序任务源文件。

## 自审

逐行复核实际落盘的五个实现/测试文件，并对照简报检查：

1. `applyCheck` 返回形状严格为 `{ project, fresh, newTotal }`；`seenKeys` 保留历史并加入所有非空有效扫描键，没有显示数量截断。
2. 相同论文再次检查时由历史 `seenKeys` 排除出 `fresh`；新合并记录会以旧记录状态和排除理由覆盖，因此排除论文不会重新报告。
3. `lastCheckFailedSources` 直接使用传入的 `failedSources`，不按空数组以外的条件清空或推断成功。
4. `loadProjects()` 只有读取、解析和验证，没有自动保存空数组；损坏 JSON 与版本 0 原值保持不变的断言均通过。
5. `saveProjects()` 将序列化与写入都置于异常捕获范围，失败不会返回成功；`clearProjects()` 仅删除指定键。
6. 实现仅复用 Task 2/3 既有接口，没有额外存储入口、UI、网络访问或投机功能。
7. 测试变更能捕获的错误包括：漏记扫描键、重复报新、丢失排除理由、接受损坏/旧版本存储、写入失败却报告成功。

## 已知限制与关注点

- 本任务范围内无阻塞问题或功能关注点。
- 未执行浏览器验收：本任务不含 UI；云端兼容性、真实模型与网络行为按边界未验证。
- 上述通过结论均来自本轮实际命令输出；未使用旧构建或旧测试证据替代。

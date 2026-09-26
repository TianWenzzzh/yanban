"""轮 116 补记二：漂移巡检的三个洞（纯 append，与 g97 读数无关）。"""
from __future__ import annotations

import pathlib
import sys

PATH = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")

SECTION = """

### 补记二：`check_cloud_drift` 三个洞，其中一个是**已经在假绿**

读 `sync_cloud.py` 的打包清单时发现的，不是先想到要加功能：

1. 🔴 **`sources.py` 上线却不在比对范围内**（已修）。`sync_cloud.py` 打包 `llm.py + sources.py + companion + webui/dist`，
   而巡检的本地集合是手写的 `["llm.py"] + companion/**` —— 少一个 `sources.py`。
   容器侧 `find /app -name "*.py"` 是**全扫**的，所以 `sources.py` 落进 `only_remote` 那一栏，
   被那句"通常是镜像自带的脚手架，不算漂移"顺手放过了。实测读数就是证据：
   修之前「本地待上线 41 个」，修之后 **42 个**，而"只在容器"从 31 降到 30 —— 少的那一个正是 `sources.py`。
   线上这一份当场核过：容器与本地 `sha256sum` 全等（`566140eb…`），**所以还没造成误判**，
   但这是"下一次 `sources.py` 改了没部署时，巡检会印 RC=0"的那种洞，而 `sources.py` 恰恰是轮 103
   摘要阶梯事故的同一个文件。
   **正解不是把清单补全，是让清单只有一个来源**：巡检现在去 `sync_cloud.py` 里读 `tf.add(...)`，
   打包了却没比的 `.py` 直接 RC=2「这一份永远不会被检查」。
   负测跑过：往一份 sync 的副本里多塞一行 `tf.add(... "sneaky_extra.py")` → RC=2 并点名它（RC=2 而不是 3：
   这是仪器自己缺覆盖，不是线上有漂移，下一步动作完全不同）。
2. **前端产物之前完全没核**。现在逐份核：本地 `webui/dist` 的每一份都要在线上存在且 sha 相同。
   第一版我按"文件数相等"判，**当场被自己的读数证伪**：本地 68、线上 **1704**，而 `index.html` 逐字节相同。
   原因是 `docker cp .../dist/. .../dist/` 是**合并**——历次构建的哈希产物留在镜像里不会被删。
   于是"文件数相等"会把一次完全健康的部署读成漂移（假红比假绿更贵，因为它会让人去"修"没坏的东西）。
   判据改成"本地 ⊆ 线上且同内容"，线上多出的只作说明不作错。改完实测 **RC=0**。
   顺带留下一个真实现象待办：线上 dist 会随部署单调增长（1704 份里只有 68 份是当前构建），
   不影响正确性（`index.html` 只引当前哈希），但值得在某次维护时清一次。
3. 本地源码比 `webui/dist` 新时会印「先 `npm run build`」——不这样改，核的是一份旧构建，
   而"线上 == 本地"这个结论会被当成"我的改动已生效"。

巡检现在一次跑完的完整判据：Python 42 个文件逐文件 + 前端 68 份产物逐份 + 两份清单（打包 vs 比对）自对账。
"""


def main() -> int:
    old_bytes = PATH.read_bytes()
    old = old_bytes.decode("utf-8")
    assert "\r\r\n" not in old and old.count("\r") == old.count("\n"), "换行不齐，先修"
    body = old.rstrip("\r\n") + "\r\n" + SECTION.replace("\n", "\r\n")
    assert body.startswith(old.rstrip("\r\n")), "不是纯 append，停"
    assert body.count("\r") == body.count("\n") and "\r\r\n" not in body, "换行归一失败"
    PATH.write_bytes(body.encode("utf-8"))
    print(f"纯 append：{len(old_bytes)} → {len(body.encode('utf-8'))} 字节，"
          f"行数 {old.count(chr(10))} → {body.count(chr(10))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

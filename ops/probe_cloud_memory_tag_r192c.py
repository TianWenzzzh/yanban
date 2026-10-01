"""轮 192c 线上读数：记忆标签那一列，线上那份代码真的返回了吗。

本机 CDP 那次验的是**本地夹具**（桩掉了检索与 LLM），不是线上那一份。
这条探针只做只读测量：真 HTTP 打线上进程 + 只读 URI 打开库，零模型调用。

判据（跑前写死，一条都不许事后加）：
  E  认路：容器里 episodic_memory.py / router.py / dialogue_manager.py 的 sha256 各等于本机提交份
     （不等就是给旧版做读数，整场作废 RC=2）。
  P  路由：容器里那份 FastAPI 应用的路由表含 /companion/memory/{project_id}/all（不靠我猜前缀）。
  S  样本：线上库里存在 kind 属于已知表的事件 ⇒ 才有 H 组读数可取；没有 ⇒ RC=3（读数缺失，不记产品红）。
  H1 真 HTTP：GET 该地址 ⇒ 200 且 memories 非空。
  H2 同源：每一行 tag == source_tag(该行 kind)，两边都用容器里那份表算，探针不写死中文。
  H3 不泄露：已知 kind 的行，tag 必须含汉字且不等于 kind 本身（英文技术名不许漏到界面）。
  N  尺子会红：喂一个不存在的 kind ⇒ 必须原样退回（证明 tag 是查表，不是恒绿）。
  U  召回侧：_used_memory 对事件行给 tag+整数 event_id，对聊天行给 role 翻的 tag 且 event_id is None。
  Z  零模型调用：本进程给 llm 的三个入口装雷（探针自己一旦调它就炸）。**这颗雷管不到 uvicorn 那个进程**，
     所以"那次 GET 没花模型"的证据是 R（库字节没动）+ 该端点只做 SELECT（tests2 里已钉），不是这里。
  R  只读自证：/app/data/yanban.db 的 mtime_ns+size 在取数前后逐位相同。
  防空转：实际执行判定 < 8 ⇒ RC=2。

起跑（口令由 run_cloud_probe 负责，本机绝对路径由它上传）：
  <python> 输出/scripts/run_cloud_probe.py <本文件绝对路径> --expect-sha-ep … --expect-sha-rt … --expect-sha-dm …
退出码：0 全绿｜1 有判据红（产品面）｜2 身份或防空转不成立（读数作废）｜3 线上没有可用样本。
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sqlite3
import sys
import urllib.error
import urllib.parse
import urllib.request

DB = pathlib.Path("/app/data/yanban.db")
FILES = {"ep": "/app/companion/memory/episodic_memory.py",
         "rt": "/app/companion/api/router.py",
         "dm": "/app/companion/conversation/dialogue_manager.py"}
BASE = "http://127.0.0.1:8041"
PORT_MIN_RAN = 8

bad: list[str] = []
ran = 0


def check(name: str, ok: bool, detail: str = "") -> bool:
    global ran
    ran += 1
    print(f"    {'OK' if ok else 'XX'} {name}" + (f"｜{detail}" if detail else ""))
    if not ok:
        bad.append(name)
    return ok


def arg(name: str) -> str:
    return sys.argv[sys.argv.index(name) + 1].strip() if name in sys.argv else ""


def has_han(text: str) -> bool:
    return any("一" <= ch <= "鿿" for ch in text)


def main() -> int:
    st0 = (DB.stat().st_mtime_ns, DB.stat().st_size) if DB.exists() else None
    print(f"DB 起始自证：{'存在 mtime_ns=%d size=%d' % st0 if st0 else '不存在'}")

    print("\nE 认路（先比字节，再谈读数）：")
    for key, path in FILES.items():
        p = pathlib.Path(path)
        got = hashlib.sha256(p.read_bytes()).hexdigest()
        want = arg(f"--expect-sha-{key}")
        check(f"E {p.name} 与本机提交份一致", bool(want) and got == want, f"sha={got[:16]}…")
    if any(n.startswith("E ") for n in bad):
        print("\n判读：线上字节与本机份不符 ⇒ 后面全是给旧版做的读数，不落任何结论（RC=2）")
        return 2

    sys.path.insert(0, "/app")
    from companion.memory import episodic_memory as ep
    import llm  # 顶层模块（/app/llm.py），不在 companion 包里

    # 这颗雷只护得住**本进程**（探针自己 import 与 _used_memory 那几步）。
    # 服务端那次 GET 是否零模型，不靠它：靠 R（库字节没动）+ 该端点只含 SELECT（用例已钉）。
    def boom(*a, **k):
        raise AssertionError("只读探针不许调模型")

    for fname in ("chat_json", "chat", "chat_text"):
        if getattr(llm, fname, None) is not None:
            setattr(llm, fname, boom)

    print("\nP 路由（容器里那份应用自己报的路由表）：")
    from companion.api.router import router
    paths = {r.path for r in router.routes}
    target = "/companion/memory/{project_id}/all"
    check("P 路由表含记忆清单端点", target in paths, target)

    print("\nS 样本（只读 URI，绝不写）：")
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    known = sorted(ep.SOURCE_TAG)
    q = ("SELECT project_id, COUNT(*) c FROM events WHERE kind IN (%s) "
         "GROUP BY project_id ORDER BY c DESC LIMIT 1" % ",".join("?" * len(known)))
    row = conn.execute(q, known).fetchone()
    if row is None:
        print(f"\n判读：线上库里没有 kind∈{known} 的事件 ⇒ 没有可取读数（RC=3，不记产品红）")
        return 3
    pid, nrows = row["project_id"], row["c"]
    check("S 找到含已知 kind 的项目", nrows > 0, f"pid={pid} 事件数={nrows}")

    print("\nH 真 HTTP 打线上进程：")
    url = f"{BASE}/companion/memory/" + urllib.parse.quote(pid, safe="") + "/all"
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            code = resp.status
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        check("H1 HTTP 200", False, f"HTTPError {e.code}")
        code, body = e.code, {}
    except Exception as e:  # noqa: BLE001 - 读数要如实带出异常类型
        check("H1 HTTP 200", False, f"{type(e).__name__}: {e}")
        code, body = 0, {}
    mems = body.get("memories") or []
    check("H1 HTTP 200 且清单非空", code == 200 and len(mems) > 0, f"code={code} 行数={len(mems)}")

    mism = [(m.get("kind"), m.get("tag")) for m in mems if m.get("tag") != ep.source_tag(m.get("kind") or "")]
    check("H2 每行 tag 都等于容器那张表算出来的", not mism, f"不一致 {len(mism)} 行")
    known_rows = [m for m in mems if (m.get("kind") or "") in ep.SOURCE_TAG]
    leak = [(m.get("kind"), m.get("tag")) for m in known_rows
            if not has_han(m.get("tag") or "") or m.get("tag") == m.get("kind")]
    check("H3 已知 kind 的 tag 含汉字且不是英文技术名", not leak and len(known_rows) > 0,
          f"已知 kind 行数={len(known_rows)} 泄露={len(leak)}")
    dist: dict[str, int] = {}
    for m in mems:
        dist[f"{m.get('kind')}→{m.get('tag')}"] = dist.get(f"{m.get('kind')}→{m.get('tag')}", 0) + 1
    print(f"    读数（kind→tag 去重计数）：{dist}")

    print("\nN 尺子会红（未知 kind 必须原样退回）：")
    ghost = "zz_not_a_kind_r192c"
    check("N 未登记的 kind 退回自己", ep.source_tag(ghost) == ghost, f"source_tag({ghost})={ep.source_tag(ghost)!r}")

    print("\nU 召回侧（容器里那份 _used_memory）：")
    from companion.conversation.dialogue_manager import _used_memory
    out = _used_memory({"memory_items": [
        {"id": 4242, "kind": "user_note", "summary": "我必须坚持用 BraTS 数据集", "score": 0.7},
        {"role": "assistant", "content": "上一轮研伴自己说过的话", "score": 0.3},
    ]})
    check("U 长度=2（两条都进来）", len(out) == 2, f"len={len(out)}")
    a, b = out[0], out[1]
    check("U 事件行给 tag 与整数 event_id",
          a["tag"] == ep.source_tag("user_note") and a["event_id"] == 4242, f"{a}")
    check("U 聊天行 tag 走角色、event_id 为空（不许编一个）",
          b["tag"] == ep.source_tag("", "assistant") and b["event_id"] is None, f"{b}")
    check("U 事件行与聊天行的 tag 不混（角色表与 kind 表是两张）", a["tag"] != b["tag"], f"{a['tag']} / {b['tag']}")

    print("\nR 只读自证：")
    st1 = (DB.stat().st_mtime_ns, DB.stat().st_size) if DB.exists() else None
    check("R yanban.db mtime_ns+size 未变", st0 == st1, f"{st0} vs {st1}")

    print(f"\n判定执行 {ran} 条，红 {len(bad)} 条：{bad}")
    if ran < PORT_MIN_RAN:
        print("判读：判定数不足下限 ⇒ 早退或被异常吞掉，不落结论（RC=2）")
        return 2
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())

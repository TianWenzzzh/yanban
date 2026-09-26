"""部署后指纹核对：容器里跑的那份代码，sha256 必须与本地工作树一致。

轮 103 的教训——`sources.py` 整轮漏打包，「改了没上线」比没改更难发现。
grep -c 式的自检会被旧字节码或漏打包骗过去，所以这里直接比内容指纹。
容器内跑：python /tmp/probe_live_fingerprint.py
"""
import hashlib
import sys

sys.path.insert(0, "/app")

for rel in ("companion/conversation/report.py", "companion/literature/evidence.py",
            "companion/conversation/dialogue_manager.py", "companion/memory/paper_memory.py",
            "companion/intent/extractor.py", "sources.py"):
    try:
        b = open("/app/" + rel, "rb").read()
        print(f"{rel:46s} sha={hashlib.sha256(b).hexdigest()[:16]} {len(b)} 字节")
    except OSError as exc:
        print(f"{rel:46s} 读不到：{exc}")

from companion.conversation import report                      # noqa: E402
from companion.literature import evidence                       # noqa: E402

print("report._limitation_hits 在:", hasattr(report, "_limitation_hits"),
      "｜report._counter_evidence 在:", hasattr(report, "_counter_evidence"),
      "｜_pool_has_text 在:", hasattr(report, "_pool_has_text"))
print("run_search._diagnose 在:", hasattr(__import__("companion.conversation.dialogue_manager",
                                                    fromlist=["x"]), "_diagnose"))

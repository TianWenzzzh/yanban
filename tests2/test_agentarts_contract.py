"""AgentArts 适配层与核心仓的合同测试：适配层只准走公共 API，主流程不准反向依赖适配层。"""

from __future__ import annotations

import re
from pathlib import Path

CORE = Path(__file__).resolve().parents[1]
ADAPTER_FILES = [
    CORE / "agentarts" / "tools.py",
    CORE / "agentarts" / "mcp_server.py",
    CORE / "agentarts" / "proxy.py",
]
PRIVATE_USE = re.compile(r"\b(engine|evidence)\._[A-Za-z]")


def test_adapter_does_not_use_private_core_functions():
    offenders = []
    for path in ADAPTER_FILES:
        source = path.read_text(encoding="utf-8")
        for lineno, line in enumerate(source.splitlines(), 1):
            if PRIVATE_USE.search(line):
                offenders.append(f"{path.name}:{lineno}: {line.strip()}")
    assert not offenders, "适配层使用了核心私有函数：\n" + "\n".join(offenders)


def test_core_exposes_public_normalizers():
    from companion.literature import engine

    assert callable(engine.normalize_hit)
    assert callable(engine.dedup_papers)


def test_main_flow_does_not_import_adapter():
    for name in ("leader.py", "orchestrator.py", "partner_base.py"):
        source = (CORE / name).read_text(encoding="utf-8")
        assert "agentarts" not in source, f"{name} 反向依赖了 agentarts 适配层"

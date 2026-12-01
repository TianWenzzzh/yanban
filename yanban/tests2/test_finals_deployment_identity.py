"""决赛部署必须把包 SHA 注入容器，并在上线后从真实接口读回核对。"""
from __future__ import annotations

import importlib.util
import json
import sys
import types
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parents[2]
DEPLOY = WORKSPACE / "输出" / "决赛冲刺_20261125" / "deploy_aic_v2.py"
SPEC = importlib.util.spec_from_file_location("deploy_aic_v2", DEPLOY)
deploy = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
with patch.dict(sys.modules, {"paramiko": types.ModuleType("paramiko")}):
    SPEC.loader.exec_module(deploy)


def test_compose_passes_explicit_deployment_sha_to_leader():
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    leader = compose.split("\n  leader:\n", 1)[1]
    assert "AIC_DEPLOYMENT_SHA: ${AIC_DEPLOYMENT_SHA:-}" in leader


def test_bootstrap_receives_the_pinned_package_sha(monkeypatch):
    commands = []
    monkeypatch.setattr(deploy, "require_backup", lambda ssh: None)
    monkeypatch.setattr(deploy, "entry_of", lambda ssh: deploy.OLD_ENTRY)
    for name in ("require_remote_env", "require_compose_project", "require_volume_set",
                 "normalize_literature_binding", "require_topology", "upload_and_verify"):
        monkeypatch.setattr(deploy, name, lambda ssh: None)
    monkeypatch.setattr(deploy, "stop_stack", lambda ssh, what: None)
    monkeypatch.setattr(deploy, "wait_for_health", lambda ssh, expected_entry: True)
    monkeypatch.setattr(deploy, "require_service_image_ids", lambda ssh, ids: None)
    monkeypatch.setattr(deploy, "require_deployment_fingerprint", lambda ssh, sha: commands.append(("verify", sha)))
    monkeypatch.setattr(deploy, "IMAGE_MANIFEST_LOCAL", Path(DEPLOY).with_name("yanban-aic-images-v4.json"))

    def checked(ssh, command, what, **kwargs):
        commands.append((what, command))
        return ""

    monkeypatch.setattr(deploy, "checked", checked)
    assert deploy.deploy(object()) is True
    bootstrap = next(command for what, command in commands if what == "candidate bootstrap")
    assert f"AIC_DEPLOYMENT_SHA={deploy.PKG_SHA256}" in bootstrap
    assert ("verify", deploy.PKG_SHA256) in commands


def test_deployment_fingerprint_rejects_missing_mismatched_or_unstable_evidence(monkeypatch):
    expected = "a" * 64
    valid = {
        "schema_version": 1,
        "entry": {"status": "captured"},
        "bundle": {"status": "captured"},
        "deployment": {"status": "captured", "sha256": expected},
    }
    monkeypatch.setattr(deploy, "checked", lambda *args, **kwargs: json.dumps(valid))
    deploy.require_deployment_fingerprint(object(), expected)

    invalid = [
        {**valid, "deployment": {"status": "unknown", "sha256": None}},
        {**valid, "deployment": {"status": "captured", "sha256": "b" * 64}},
        {**valid, "entry": {"status": "unknown"}},
        {**valid, "bundle": {"status": "unknown"}},
    ]
    for payload in invalid:
        monkeypatch.setattr(deploy, "checked", lambda *args, _payload=payload, **kwargs: json.dumps(_payload))
        try:
            deploy.require_deployment_fingerprint(object(), expected)
        except RuntimeError:
            pass
        else:
            raise AssertionError(f"invalid deployment evidence accepted: {payload}")

"""答辩材料指纹：真实文件哈希、缺失未知与不伪造部署标识。"""
from __future__ import annotations

import hashlib

from fastapi import FastAPI
from fastapi.testclient import TestClient

from companion import defense_manifest
from companion.api import router as companion_router
from companion.api import tools as tool_table


def _dist(tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_bytes(b"<html>fixture</html>")
    (dist / "assets" / "b.js").write_bytes(b"const b = 2;")
    (dist / "assets" / "a.css").write_bytes(b"body{}")
    return dist


def test_manifest_hashes_real_entry_assets_and_open_package(tmp_path, monkeypatch):
    dist = _dist(tmp_path)
    monkeypatch.setattr(defense_manifest, "DIST", dist)
    monkeypatch.setenv("AIC_DEPLOYMENT_SHA", "a" * 40)
    monkeypatch.setattr(defense_manifest.library, "export_library", lambda project_id: b"fixture-zip")

    manifest = defense_manifest.build_manifest("project-1")

    assert manifest["schema_version"] == 1
    assert manifest["captured_at"].endswith("Z")
    assert manifest["entry"] == {
        "path": "/", "status": "captured", "sha256": hashlib.sha256(b"<html>fixture</html>").hexdigest(),
        "bytes": len(b"<html>fixture</html>"),
    }
    assert [row["path"] for row in manifest["assets"]] == ["/assets/a.css", "/assets/b.js"]
    assert manifest["assets"][0]["sha256"] == hashlib.sha256(b"body{}").hexdigest()
    assert manifest["bundle"]["status"] == "captured"
    assert manifest["bundle"]["asset_count"] == 2
    assert manifest["bundle"]["total_bytes"] == len(b"body{}") + len(b"const b = 2;")
    expected_bundle = hashlib.sha256(
        b"/assets/a.css\x00" + hashlib.sha256(b"body{}").hexdigest().encode() + b"\x006\n"
        b"/assets/b.js\x00" + hashlib.sha256(b"const b = 2;").hexdigest().encode() + b"\x0012\n"
    ).hexdigest()
    assert manifest["bundle"]["sha256"] == expected_bundle
    assert manifest["deployment"] == {"status": "captured", "sha256": "a" * 40, "reason": ""}
    assert manifest["library_package"]["status"] == "captured"
    assert manifest["library_package"]["project_id"] == "project-1"
    assert manifest["library_package"]["sha256"] == hashlib.sha256(b"fixture-zip").hexdigest()
    assert manifest["library_package"]["bytes"] == len(b"fixture-zip")


def test_manifest_is_stable_except_observation_times_and_does_not_follow_symlinks(tmp_path, monkeypatch):
    dist = _dist(tmp_path)
    outside = tmp_path / "outside.txt"
    outside.write_bytes(b"outside-secret")
    try:
        (dist / "assets" / "linked.js").symlink_to(outside)
    except OSError:
        pass
    monkeypatch.setattr(defense_manifest, "DIST", dist)
    monkeypatch.delenv("AIC_DEPLOYMENT_SHA", raising=False)

    first = defense_manifest.build_manifest()
    second = defense_manifest.build_manifest()

    for manifest in (first, second):
        assert manifest["deployment"]["status"] == "unknown"
        assert manifest["deployment"]["sha256"] is None
        assert manifest["library_package"]["status"] == "unknown"
        assert manifest["library_package"]["sha256"] is None
        assert all(row["path"] != "/assets/linked.js" for row in manifest["assets"])
    for field in ("entry", "bundle", "assets", "deployment"):
        assert first[field] == second[field]


def test_missing_dist_and_invalid_deployment_sha_stay_unknown(tmp_path, monkeypatch):
    monkeypatch.setattr(defense_manifest, "DIST", tmp_path / "missing")
    monkeypatch.setenv("AIC_DEPLOYMENT_SHA", "release-tag-not-a-sha")

    manifest = defense_manifest.build_manifest()

    assert manifest["entry"]["status"] == "unknown"
    assert manifest["entry"]["sha256"] is None
    assert manifest["bundle"]["status"] == "unknown"
    assert manifest["bundle"]["sha256"] is None
    assert manifest["assets"] == []
    assert manifest["deployment"]["status"] == "unknown"
    assert manifest["deployment"]["sha256"] is None


def test_frontend_change_during_sampling_invalidates_the_whole_fingerprint(tmp_path, monkeypatch):
    dist = _dist(tmp_path)
    monkeypatch.setattr(defense_manifest, "DIST", dist)
    original = type(dist).read_bytes
    changed = False

    def mutate_asset(path):
        nonlocal changed
        body = original(path)
        if path.name == "b.js" and not changed:
            changed = True
            path.write_bytes(b"const b = 3;")
        return body

    monkeypatch.setattr(type(dist), "read_bytes", mutate_asset)
    manifest = defense_manifest.build_manifest()

    assert manifest["entry"]["status"] == "unknown"
    assert manifest["entry"]["sha256"] is None
    assert manifest["bundle"]["status"] == "unknown"
    assert manifest["bundle"]["sha256"] is None
    assert manifest["assets"] == []
    assert "变化" in manifest["entry"]["reason"]


def test_package_export_failure_does_not_hide_real_frontend_hashes(tmp_path, monkeypatch):
    monkeypatch.setattr(defense_manifest, "DIST", _dist(tmp_path))
    monkeypatch.delenv("AIC_DEPLOYMENT_SHA", raising=False)

    def fail(_project_id):
        raise ValueError("项目不存在")

    monkeypatch.setattr(defense_manifest.library, "export_library", fail)
    manifest = defense_manifest.build_manifest("missing")
    assert manifest["entry"]["status"] == "captured"
    assert manifest["bundle"]["status"] == "captured"
    assert manifest["library_package"]["status"] == "unknown"
    assert manifest["library_package"]["sha256"] is None


def test_defense_manifest_api_is_read_only_and_not_advertised_as_mcp_tool(tmp_path, monkeypatch):
    monkeypatch.setattr(defense_manifest, "DIST", _dist(tmp_path))
    monkeypatch.delenv("AIC_DEPLOYMENT_SHA", raising=False)
    app = FastAPI()
    app.include_router(companion_router.router)

    with TestClient(app) as client:
        response = client.get("/companion/defense/manifest", params={"project_id": "missing"})
        rejected = client.post("/companion/defense/manifest")

    assert response.status_code == 200, response.text
    assert response.json()["entry"]["status"] == "captured"
    assert response.json()["library_package"]["status"] == "unknown"
    assert rejected.status_code == 405
    registered = tool_table.build(companion_router.router.routes)
    tool = next(item for item in registered if item["name"] == "read_defense_manifest")
    assert tool["internal"] is True
    assert all(item["name"] != "read_defense_manifest" for item in tool_table.external(companion_router.router.routes))

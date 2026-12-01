"""答辩材料指纹：只报告当前真实文件与显式部署 SHA，缺失时保持未知。"""
from __future__ import annotations

import hashlib
import os
import re
import stat
from datetime import datetime, timezone
from pathlib import Path

from companion import library

DIST = Path(__file__).resolve().parents[1] / "webui" / "dist"
SCHEMA_VERSION = 1


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _unknown(reason: str) -> dict:
    return {"status": "unknown", "sha256": None, "reason": reason}


def _deployment() -> dict:
    raw = os.getenv("AIC_DEPLOYMENT_SHA", "").strip()
    if not raw:
        return _unknown("未注入 AIC_DEPLOYMENT_SHA")
    if re.fullmatch(r"(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})", raw) is None:
        return _unknown("AIC_DEPLOYMENT_SHA 不是 40/64 位十六进制 SHA")
    return {"status": "captured", "sha256": raw.lower(), "reason": ""}


def _frontend_paths() -> list[Path]:
    return sorted(DIST.rglob("*"), key=lambda path: path.relative_to(DIST).as_posix())


def _identity(path: Path) -> tuple[int, int, int, int, int]:
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise RuntimeError("静态文件缺失或不是普通文件")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _read_stable(path: Path) -> bytes:
    before = _identity(path)
    body = path.read_bytes()
    if before != _identity(path) or body != path.read_bytes():
        raise RuntimeError("静态文件在采样期间变化")
    return body


def _sample_frontend() -> tuple[dict, dict, list[dict]]:
    algorithm = "sha256(sorted path/NUL/sha256/NUL/bytes/LF)"
    if not DIST.is_dir():
        return ({**_unknown("未找到 webui/dist/index.html"), "path": "/", "bytes": None},
                {**_unknown("未找到可核对的静态资源"), "asset_count": 0, "total_bytes": 0,
                 "algorithm": algorithm}, [])
    try:
        paths = _frontend_paths()
        entry_path = DIST / "index.html"
        entry_bytes = _read_stable(entry_path)
        entry_digest = hashlib.sha256(entry_bytes).hexdigest()
        sampled = {entry_path: entry_digest}
        entry = {"path": "/", "status": "captured", "sha256": entry_digest,
                 "bytes": len(entry_bytes)}
        assets = []
        bundle_hash = hashlib.sha256()
        total_bytes = 0
        for path in paths:
            if path == entry_path or path.is_symlink() or not path.is_file():
                continue
            body = _read_stable(path)
            digest = hashlib.sha256(body).hexdigest()
            sampled[path] = digest
            public_path = "/" + path.relative_to(DIST).as_posix()
            assets.append({"path": public_path, "sha256": digest, "bytes": len(body)})
            bundle_hash.update(f"{public_path}\x00{digest}\x00{len(body)}\n".encode("utf-8"))
            total_bytes += len(body)
        if paths != _frontend_paths():
            raise RuntimeError("静态文件集合在采样期间变化")
        for path, digest in sampled.items():
            if hashlib.sha256(_read_stable(path)).hexdigest() != digest:
                raise RuntimeError("静态文件在采样期间变化")
    except (OSError, RuntimeError) as exc:
        reason = f"前端文件在采样期间变化或不可读：{exc}"
        return ({**_unknown(reason), "path": "/", "bytes": None},
                {**_unknown(reason), "asset_count": 0, "total_bytes": 0, "algorithm": algorithm}, [])
    if assets:
        bundle = {"status": "captured", "sha256": bundle_hash.hexdigest(), "asset_count": len(assets),
                  "total_bytes": total_bytes, "algorithm": algorithm, "reason": ""}
    else:
        bundle = {**_unknown("未找到可核对的静态资源"), "asset_count": 0, "total_bytes": 0,
                  "algorithm": algorithm}
    return entry, bundle, assets


def build_manifest(project_id: str | None = None) -> dict:
    captured_at = _now()
    entry, bundle, assets = _sample_frontend()

    if project_id:
        try:
            package = library.export_library(project_id)
        except ValueError as exc:
            library_package = {**_unknown(str(exc)), "project_id": project_id, "bytes": None,
                               "exported_at": None}
        else:
            library_package = {"status": "captured", "project_id": project_id,
                               "sha256": hashlib.sha256(package).hexdigest(), "bytes": len(package),
                               "exported_at": _now(), "reason": ""}
    else:
        library_package = {**_unknown("未选择项目，未生成开放文献包"), "project_id": None,
                           "bytes": None, "exported_at": None}

    return {"schema_version": SCHEMA_VERSION, "captured_at": captured_at, "entry": entry,
            "bundle": bundle, "assets": assets, "deployment": _deployment(),
            "library_package": library_package}

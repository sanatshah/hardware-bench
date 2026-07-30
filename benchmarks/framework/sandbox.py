"""Shared sandbox filesystem helpers."""

from __future__ import annotations

import gzip
import shutil
from pathlib import Path


def copy_tree(src: Path, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest)


def overlay_tree(
    overlay_root: Path,
    dest_root: Path,
    *,
    require_existing: bool = False,
) -> None:
    """Copy all files from overlay_root into dest_root, preserving relative paths."""
    if not overlay_root.is_dir():
        raise RuntimeError(f"Missing overlay directory: {overlay_root}")
    for src in overlay_root.rglob("*"):
        if not src.is_file():
            continue
        rel = src.relative_to(overlay_root)
        dest = dest_root / rel
        if require_existing and not dest.is_file():
            raise RuntimeError(
                f"Overlay file {rel} has no matching destination under {dest_root}"
            )
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)


def materialize_artifacts(
    src_dir: Path,
    dest_dir: Path,
    *,
    gzip_names: tuple[str, ...] = ("exec.log.gz",),
    gunzip_as: dict[str, str] | None = None,
) -> None:
    """Copy artifact files into dest_dir, optionally gunzipping named files."""
    gunzip_as = gunzip_as or {"exec.log.gz": "exec.log"}
    dest_dir.mkdir(parents=True, exist_ok=True)
    for src in src_dir.iterdir():
        if not src.is_file():
            continue
        if src.name in gzip_names and src.name in gunzip_as:
            with gzip.open(src, "rb") as handle:
                (dest_dir / gunzip_as[src.name]).write_bytes(handle.read())
            continue
        shutil.copy2(src, dest_dir / src.name)

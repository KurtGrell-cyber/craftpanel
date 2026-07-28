"""Simple plugin (jar) management for the server's ``plugins/`` folder."""
from __future__ import annotations

import pathlib
import shutil
from dataclasses import dataclass


@dataclass
class PluginInfo:
    name: str
    size_kb: float


class PluginManager:
    def __init__(self, server_dir: pathlib.Path) -> None:
        self.plugins_dir = pathlib.Path(server_dir) / "plugins"

    def list(self) -> list[PluginInfo]:
        if not self.plugins_dir.is_dir():
            return []
        return [
            PluginInfo(name=p.name, size_kb=round(p.stat().st_size / 1024, 1))
            for p in sorted(self.plugins_dir.glob("*.jar"))
        ]

    def add(self, jar_path: str | pathlib.Path) -> pathlib.Path:
        src = pathlib.Path(jar_path)
        if not src.is_file() or src.suffix != ".jar":
            raise ValueError(f"Not a .jar file: {src}")
        self.plugins_dir.mkdir(parents=True, exist_ok=True)
        dst = self.plugins_dir / src.name
        shutil.copy2(src, dst)
        return dst

    def remove(self, name: str) -> None:
        target = self.plugins_dir / name
        if not target.is_file():
            raise FileNotFoundError(f"Plugin not found: {name}")
        target.unlink()

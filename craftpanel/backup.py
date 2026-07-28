"""World backups as timestamped zip archives."""
from __future__ import annotations

import datetime as dt
import pathlib
import zipfile
from dataclasses import dataclass

PREFIX = "backup-"
SUFFIX = ".zip"
_STAMP = "%Y%m%d-%H%M%S"


@dataclass
class BackupInfo:
    path: pathlib.Path
    created: dt.datetime
    size_bytes: int

    @property
    def size_mb(self) -> float:
        return round(self.size_bytes / 1024 / 1024, 2)


class BackupManager:
    def __init__(self, server_dir: pathlib.Path, backup_dir: pathlib.Path, worlds: list[str]) -> None:
        self.server_dir = pathlib.Path(server_dir)
        self.backup_dir = pathlib.Path(backup_dir)
        self.worlds = worlds

    def create(self, now: dt.datetime | None = None) -> pathlib.Path:
        """Zip every configured world into a single timestamped archive."""
        now = now or dt.datetime.now()
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        target = self.backup_dir / f"{PREFIX}{now.strftime(_STAMP)}{SUFFIX}"

        present = [w for w in self.worlds if (self.server_dir / w).is_dir()]
        if not present:
            raise FileNotFoundError("No configured world folders found to back up.")

        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
            for world in present:
                root = self.server_dir / world
                for file in root.rglob("*"):
                    if file.is_file():
                        zf.write(file, file.relative_to(self.server_dir))
        return target

    def list(self) -> list[BackupInfo]:
        if not self.backup_dir.is_dir():
            return []
        out: list[BackupInfo] = []
        for p in sorted(self.backup_dir.glob(f"{PREFIX}*{SUFFIX}"), reverse=True):
            stamp = p.name[len(PREFIX) : -len(SUFFIX)]
            try:
                created = dt.datetime.strptime(stamp, _STAMP)
            except ValueError:
                continue
            out.append(BackupInfo(path=p, created=created, size_bytes=p.stat().st_size))
        return out

    def restore(self, name: str) -> None:
        """Extract a backup over the server directory (overwrites world files)."""
        archive = self.backup_dir / name if not name.endswith(SUFFIX) else self.backup_dir / name
        if not archive.is_file():
            raise FileNotFoundError(f"Backup not found: {archive}")
        with zipfile.ZipFile(archive) as zf:
            # Guard against path traversal in crafted archives.
            base = self.server_dir.resolve()
            for member in zf.namelist():
                dest = (self.server_dir / member).resolve()
                if not str(dest).startswith(str(base)):
                    raise ValueError(f"Unsafe path in archive: {member}")
            zf.extractall(self.server_dir)

    def prune(self, keep: int) -> list[pathlib.Path]:
        """Delete all but the newest ``keep`` backups. Returns removed paths."""
        backups = self.list()  # newest first
        removed: list[pathlib.Path] = []
        for info in backups[keep:]:
            info.path.unlink()
            removed.append(info.path)
        return removed

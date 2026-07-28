"""Tests for the backup and plugin managers (no real server required)."""
import datetime as dt

import pytest

from craftpanel.backup import BackupManager
from craftpanel.plugins import PluginManager


@pytest.fixture()
def server(tmp_path):
    world = tmp_path / "world"
    world.mkdir()
    (world / "level.dat").write_bytes(b"fake level data")
    (world / "region").mkdir()
    (world / "region" / "r.0.0.mca").write_bytes(b"chunk" * 100)
    return tmp_path


def _bm(server):
    return BackupManager(server, server / "backups", ["world"])


def test_create_and_list(server):
    bm = _bm(server)
    path = bm.create(now=dt.datetime(2026, 1, 1, 12, 0, 0))
    assert path.exists() and path.suffix == ".zip"
    backups = bm.list()
    assert len(backups) == 1
    assert backups[0].size_bytes > 0


def test_create_without_worlds_raises(tmp_path):
    bm = BackupManager(tmp_path, tmp_path / "backups", ["world"])
    with pytest.raises(FileNotFoundError):
        bm.create()


def test_restore_round_trip(server):
    bm = _bm(server)
    name = bm.create().name
    # Wipe the world, then restore it.
    (server / "world" / "level.dat").unlink()
    assert not (server / "world" / "level.dat").exists()
    bm.restore(name)
    assert (server / "world" / "level.dat").read_bytes() == b"fake level data"


def test_prune_keeps_newest(server):
    bm = _bm(server)
    for i in range(5):
        bm.create(now=dt.datetime(2026, 1, 1, 12, i, 0))
    removed = bm.prune(keep=2)
    assert len(removed) == 3
    assert len(bm.list()) == 2


def test_restore_missing_raises(server):
    with pytest.raises(FileNotFoundError):
        _bm(server).restore("backup-nope.zip")


def test_plugins_add_list_remove(server, tmp_path):
    jar = tmp_path / "CoolPlugin.jar"
    jar.write_bytes(b"jar bytes")
    pm = PluginManager(server)
    assert pm.list() == []
    pm.add(jar)
    names = [p.name for p in pm.list()]
    assert names == ["CoolPlugin.jar"]
    pm.remove("CoolPlugin.jar")
    assert pm.list() == []


def test_plugins_add_rejects_non_jar(server, tmp_path):
    txt = tmp_path / "notes.txt"
    txt.write_text("hi")
    with pytest.raises(ValueError):
        PluginManager(server).add(txt)

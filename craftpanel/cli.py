"""Command-line interface for craftpanel."""
from __future__ import annotations

import argparse
import pathlib
import sys

from . import __version__, config as cfg
from .backup import BackupManager
from .config import EXAMPLE, Config, ConfigError
from .plugins import PluginManager
from .server import ServerError, ServerManager


def _load() -> Config:
    try:
        return cfg.load()
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1)


def _fmt_size(total: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if total < 1024 or unit == "GB":
            return f"{total:.1f} {unit}"
        total /= 1024
    return f"{total:.1f} GB"


def cmd_init(args: argparse.Namespace) -> int:
    target = pathlib.Path(cfg.CONFIG_NAME)
    if target.exists() and not args.force:
        print(f"error: {target} already exists (use --force to overwrite)", file=sys.stderr)
        return 1
    target.write_text(EXAMPLE, encoding="utf-8")
    print(f"Created {target}. Edit it to point at your server jar, then run `craftpanel start`.")
    return 0


def cmd_start(args: argparse.Namespace) -> int:
    conf = _load()
    manager = ServerManager(conf.server)
    if args.accept_eula:
        manager.accept_eula()
    try:
        print(f"Starting {conf.server.jar} ({conf.server.min_ram}–{conf.server.max_ram} RAM)…")
        return manager.run()
    except ServerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def cmd_status(args: argparse.Namespace) -> int:
    conf = _load()
    bm = BackupManager(conf.server.directory, conf.backup_dir, conf.server.worlds)
    pm = PluginManager(conf.server.directory)

    world_bytes = 0
    for w in conf.server.worlds:
        root = conf.server.directory / w
        if root.is_dir():
            world_bytes += sum(f.stat().st_size for f in root.rglob("*") if f.is_file())

    print(f"Server dir : {conf.server.directory}")
    print(f"Jar        : {conf.server.jar} ({'found' if conf.server.jar_path.is_file() else 'MISSING'})")
    print(f"Worlds     : {', '.join(conf.server.worlds)}  ({_fmt_size(world_bytes)})")
    print(f"Backups    : {len(bm.list())} in {conf.backup_dir}")
    print(f"Plugins    : {len(pm.list())}")
    return 0


def cmd_backup(args: argparse.Namespace) -> int:
    conf = _load()
    bm = BackupManager(conf.server.directory, conf.backup_dir, conf.server.worlds)

    if args.action == "create":
        try:
            path = bm.create()
        except FileNotFoundError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        print(f"Backup created: {path.name} ({_fmt_size(path.stat().st_size)})")
        if args.prune:
            removed = bm.prune(conf.backup.keep)
            if removed:
                print(f"Pruned {len(removed)} old backup(s).")
    elif args.action == "list":
        backups = bm.list()
        if not backups:
            print("No backups yet.")
            return 0
        for b in backups:
            print(f"  {b.path.name}  {b.created:%Y-%m-%d %H:%M}  {b.size_mb} MB")
    elif args.action == "restore":
        try:
            bm.restore(args.name)
        except (FileNotFoundError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        print(f"Restored {args.name}.")
    elif args.action == "prune":
        removed = bm.prune(conf.backup.keep)
        print(f"Pruned {len(removed)} backup(s); kept {conf.backup.keep}.")
    return 0


def cmd_plugins(args: argparse.Namespace) -> int:
    conf = _load()
    pm = PluginManager(conf.server.directory)

    if args.action == "list":
        plugins = pm.list()
        if not plugins:
            print("No plugins installed.")
            return 0
        for p in plugins:
            print(f"  {p.name}  ({p.size_kb} KB)")
    elif args.action == "add":
        try:
            dst = pm.add(args.path)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        print(f"Installed {dst.name}.")
    elif args.action == "remove":
        try:
            pm.remove(args.name)
        except FileNotFoundError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        print(f"Removed {args.name}.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="craftpanel", description="Manage a Minecraft server from the command line.")
    parser.add_argument("--version", action="version", version=f"craftpanel {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create a craftpanel.toml config")
    p_init.add_argument("-f", "--force", action="store_true", help="Overwrite an existing config")
    p_init.set_defaults(func=cmd_init)

    p_start = sub.add_parser("start", help="Start the server (console wrapper)")
    p_start.add_argument("--accept-eula", action="store_true", help="Write eula=true before starting")
    p_start.set_defaults(func=cmd_start)

    sub.add_parser("status", help="Show server, world, backup and plugin status").set_defaults(func=cmd_status)

    p_backup = sub.add_parser("backup", help="Manage world backups")
    b_sub = p_backup.add_subparsers(dest="action", required=True)
    b_create = b_sub.add_parser("create", help="Create a new backup")
    b_create.add_argument("--prune", action="store_true", help="Prune old backups afterwards")
    b_sub.add_parser("list", help="List backups")
    b_restore = b_sub.add_parser("restore", help="Restore a backup by filename")
    b_restore.add_argument("name")
    b_sub.add_parser("prune", help="Delete old backups (keeps the configured number)")
    p_backup.set_defaults(func=cmd_backup)

    p_plugins = sub.add_parser("plugins", help="Manage plugins")
    pl_sub = p_plugins.add_subparsers(dest="action", required=True)
    pl_sub.add_parser("list", help="List installed plugins")
    pl_add = pl_sub.add_parser("add", help="Install a plugin jar")
    pl_add.add_argument("path")
    pl_remove = pl_sub.add_parser("remove", help="Remove a plugin by filename")
    pl_remove.add_argument("name")
    p_plugins.set_defaults(func=cmd_plugins)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

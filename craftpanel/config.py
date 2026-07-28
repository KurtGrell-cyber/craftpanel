"""Configuration loading for craftpanel.

Config lives in a ``craftpanel.toml`` file next to your server. It's read-only
here — the user edits the TOML; we parse it with the stdlib ``tomllib``.
"""
from __future__ import annotations

import pathlib
import tomllib
from dataclasses import dataclass, field

CONFIG_NAME = "craftpanel.toml"

EXAMPLE = """\
# craftpanel configuration
[server]
directory = "."            # folder containing the server jar
jar = "server.jar"         # the server jar filename
java = "java"              # path to the java executable
min_ram = "1G"             # -Xms
max_ram = "2G"             # -Xmx
# Extra flags passed to the JVM (Aikar's flags are a good starting point)
jvm_args = []
# Worlds to include in backups (relative to the server directory)
worlds = ["world", "world_nether", "world_the_end"]

[backup]
directory = "backups"      # where .zip backups are written
keep = 10                  # how many backups to keep when pruning
"""


class ConfigError(Exception):
    """Raised when the config is missing or invalid."""


@dataclass
class ServerConfig:
    directory: pathlib.Path
    jar: str
    java: str = "java"
    min_ram: str = "1G"
    max_ram: str = "2G"
    jvm_args: list[str] = field(default_factory=list)
    worlds: list[str] = field(default_factory=lambda: ["world"])

    @property
    def jar_path(self) -> pathlib.Path:
        return self.directory / self.jar

    def launch_command(self) -> list[str]:
        return [
            self.java,
            f"-Xms{self.min_ram}",
            f"-Xmx{self.max_ram}",
            *self.jvm_args,
            "-jar",
            self.jar,
            "nogui",
        ]


@dataclass
class BackupConfig:
    directory: str = "backups"
    keep: int = 10


@dataclass
class Config:
    server: ServerConfig
    backup: BackupConfig

    @property
    def backup_dir(self) -> pathlib.Path:
        return self.server.directory / self.backup.directory


def load(path: str | pathlib.Path = CONFIG_NAME) -> Config:
    p = pathlib.Path(path)
    if not p.is_file():
        raise ConfigError(f"{p} not found. Run `craftpanel init` to create one.")
    with p.open("rb") as fh:
        raw = tomllib.load(fh)

    try:
        srv = raw["server"]
        server = ServerConfig(
            directory=pathlib.Path(srv.get("directory", ".")).expanduser().resolve(),
            jar=srv["jar"],
            java=srv.get("java", "java"),
            min_ram=srv.get("min_ram", "1G"),
            max_ram=srv.get("max_ram", "2G"),
            jvm_args=list(srv.get("jvm_args", [])),
            worlds=list(srv.get("worlds", ["world"])),
        )
        bkp = raw.get("backup", {})
        backup = BackupConfig(
            directory=bkp.get("directory", "backups"),
            keep=int(bkp.get("keep", 10)),
        )
    except KeyError as exc:
        raise ConfigError(f"Missing required config key: {exc}") from exc

    return Config(server=server, backup=backup)

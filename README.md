<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:43B581,100:6366F1&height=170&section=header&text=craftpanel&fontSize=54&fontColor=ffffff&animation=fadeIn&desc=A%20command-line%20manager%20for%20Minecraft%20servers&descAlignY=60&descSize=16" width="100%" alt="craftpanel" />

<p>
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Minecraft-62B47A?style=for-the-badge&logo=minecraft&logoColor=white" alt="Minecraft" />
  <img src="https://img.shields.io/badge/zero%20deps-stdlib-6366F1?style=for-the-badge" alt="stdlib" />
  <img src="https://img.shields.io/badge/License-MIT-22D3EE?style=for-the-badge" alt="MIT" />
</p>

</div>

---

## 📖 Overview

**craftpanel** wraps the tedious parts of running a Minecraft server behind a clean CLI. It launches the server as a **console wrapper** (you keep a live console and type commands as usual), takes **timestamped world backups**, restores them, prunes old ones, manages **plugins**, and reports **status** at a glance. It has **no runtime dependencies** — just Python 3.11+.

## ✨ Features

- 🚀 **Start** — run the server with your RAM/JVM settings; live console passthrough
- 💾 **Backups** — zip your worlds with one command, restore or prune just as easily
- 🔌 **Plugins** — list, add, and remove plugin jars
- 📈 **Status** — jar presence, world size, backup count, plugin count
- 🧾 **TOML config** — one readable file describes your whole setup
- 🧪 **Tested** — backup/restore/prune and plugin logic covered by unit tests
- 🪶 **Zero dependencies** — Python standard library only

## 🧰 Tech Stack

<img src="https://skillicons.dev/icons?i=python&theme=dark" alt="Python" />

## 📦 Installation

```bash
git clone https://github.com/KurtGrell-cyber/craftpanel.git
cd craftpanel

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -e .
```

## ⚙️ Configuration

Generate a config next to your server and edit it:

```bash
craftpanel init
```

```toml
[server]
directory = "."
jar = "server.jar"
java = "java"
min_ram = "1G"
max_ram = "2G"
jvm_args = []
worlds = ["world", "world_nether", "world_the_end"]

[backup]
directory = "backups"
keep = 10
```

## ▶️ Usage

```bash
craftpanel init                        # create craftpanel.toml
craftpanel start --accept-eula         # start the server (live console)
craftpanel status                      # overview of your server

craftpanel backup create --prune       # back up worlds, prune old ones
craftpanel backup list                 # list backups
craftpanel backup restore backup-20260101-120000.zip

craftpanel plugins list                # list installed plugins
craftpanel plugins add ./EssentialsX.jar
craftpanel plugins remove EssentialsX.jar
```

Inside `start`, type any server command (`say hello`, `op Steve`, `stop`) — it's forwarded to the server console.

## 🧪 Running Tests

```bash
pip install -e ".[dev]"
pytest -q
```

## 📋 Requirements

- Python 3.11+ (uses the stdlib `tomllib`)
- A Java runtime to actually launch the server

## 🗺️ Roadmap

- [ ] Scheduled automatic backups
- [ ] RCON console for an already-running server
- [ ] Plugin install from a URL / repository
- [ ] Optional web dashboard (FastAPI)

## 📄 License

Distributed under the MIT License. See [`LICENSE`](LICENSE).

---

<div align="center">
  <sub>Built with ❤️ by <a href="https://github.com/KurtGrell-cyber">Kurt Grell</a></sub>
</div>

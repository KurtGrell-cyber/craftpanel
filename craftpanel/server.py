"""Run the Minecraft server as a wrapped subprocess.

``ServerManager.run()`` launches the JVM, streams the server console to your
terminal, and forwards anything you type as a server command — the classic
"server wrapper" pattern. Typing ``stop`` (or Ctrl-C) shuts the server down
cleanly.
"""
from __future__ import annotations

import subprocess
import sys
import threading

from .config import ServerConfig


class ServerError(Exception):
    """Raised when the server cannot be started."""


class ServerManager:
    def __init__(self, config: ServerConfig) -> None:
        self.config = config

    def accept_eula(self) -> None:
        """Write ``eula=true`` so the server will start (Mojang EULA)."""
        (self.config.directory / "eula.txt").write_text("eula=true\n", encoding="utf-8")

    def _pump_output(self, proc: subprocess.Popen) -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()

    def run(self) -> int:
        """Start the server and block until it exits. Returns the exit code."""
        if not self.config.jar_path.is_file():
            raise ServerError(f"Server jar not found: {self.config.jar_path}")

        proc = subprocess.Popen(
            self.config.launch_command(),
            cwd=self.config.directory,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        reader = threading.Thread(target=self._pump_output, args=(proc,), daemon=True)
        reader.start()

        try:
            assert proc.stdin is not None
            for command in sys.stdin:
                proc.stdin.write(command)
                proc.stdin.flush()
                if command.strip() == "stop":
                    break
        except KeyboardInterrupt:
            self.stop(proc)
        finally:
            if proc.poll() is None:
                self.stop(proc)

        return proc.wait()

    def stop(self, proc: subprocess.Popen, timeout: float = 30.0) -> None:
        """Ask the server to stop gracefully, then force-kill on timeout."""
        try:
            if proc.stdin and not proc.stdin.closed:
                proc.stdin.write("stop\n")
                proc.stdin.flush()
        except (BrokenPipeError, ValueError):
            pass
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()

"""Run the dashboard and the API together. Used by start.sh (--built) and dev.sh.

--built  the dashboard as people get it, built again if its code changed. Otherwise Next.js's
         development server, which shows changes as they are made.
--check  watch a test video on throwaway data, say whether that worked, and stop.
"""

import hashlib
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).parent
API, UI = 8000, 3000  # ports
SOURCES = ("src", "public", "next.config.ts", "package.json", "pnpm-lock.yaml", "tsconfig.json")
# A part that stops by itself is started again, but not for ever.
RESTARTS, WITHIN = 3, 600  # seconds


@contextmanager
def server(directory, command, output=None, **env):
    process = subprocess.Popen(
        command,
        cwd=ROOT / directory,
        env={**os.environ, **env},
        start_new_session=True,
        stdout=output,
        stderr=output,
    )
    try:
        yield process
    finally:
        try:
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(timeout=15)
        except ProcessLookupError:
            pass
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()


def api_server(output, env):
    command = [".venv/bin/uvicorn", "demo_api.app:create_app", "--factory", "--host", "127.0.0.1",
               "--port", str(API)]  # fmt: skip
    # Quiet when people use it: a line for every request hides what matters.
    return server(
        "backend", command + (["--log-level", "warning"] if built() else []), output, **env
    )


def ui_server(output, env):
    command = ["node_modules/.bin/next", "start" if built() else "dev"]
    address = ["--hostname", "127.0.0.1", "--port", str(UI)]
    return server("frontend", [*command, *address], output, **env)


def last_words(output):
    """What a part said before it stopped. The models' libraries say much that means nothing."""
    if output is None:
        return  # it was on screen all along
    output.seek(0)
    noise = ("WARNING: [", "INFO: ", "I0000", "W0000", "[ WARN")
    lines = [x for x in output.read().decode(errors="replace").splitlines() if x.strip()]
    print("\n".join([x for x in lines if not x.startswith(noise)][-25:]), file=sys.stderr)


def built():
    return "--built" in sys.argv


def answers(port, path=""):
    try:
        with urlopen(f"http://127.0.0.1:{port}{path}", timeout=2) as reply:
            return reply.status == 200
    except (URLError, TimeoutError, ConnectionError):
        return False


def wait_for(process, output, port, path, name):
    deadline = time.monotonic() + 90
    while not answers(port, path):
        if process.poll() is not None:
            last_words(output)
            sys.exit(f"\nThe {name} stopped while starting. The reason is just above.")
        if time.monotonic() >= deadline:
            sys.exit(f"\nThe {name} did not start within 90 seconds. Run this again.")
        time.sleep(0.3)


def check_ports():
    for port in (API, UI):
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) != 0:
                continue
        if answers(API, "/monitor") and answers(UI):
            sys.exit(
                f"MindSpeakAI is already running: open http://localhost:{UI}\n"
                "To stop it, press Ctrl+C in the window it was started in."
            )
        sys.exit(
            f"Another program is using port {port}, which MindSpeakAI needs. Stop it first.\n"
            f"To see which it is: ss -ltnp 'sport = :{port}'"
        )


def build():
    """Build the dashboard unless this very code was the last thing built (a phone's differs)."""
    frontend = ROOT / "frontend"
    digest = hashlib.sha256()
    for source in SOURCES:
        path = frontend / source
        for file in sorted(path.rglob("*")) if path.is_dir() else [path]:
            if file.is_file():
                digest.update(str(file.relative_to(frontend)).encode() + file.read_bytes())
    digest.update(os.getenv("NEXT_PUBLIC_API_URL", "").encode())
    made, stamp = frontend / ".next" / "BUILD_ID", frontend / ".next" / "built-from"
    if made.exists() and stamp.exists():
        if stamp.read_text() == f"{made.read_text()} {digest.hexdigest()}":
            return
    print("Building the dashboard, which takes about a minute…", flush=True)
    result = subprocess.run(
        ["node_modules/.bin/next", "build"], cwd=frontend, capture_output=True, text=True
    )
    if result.returncode:
        sys.exit(
            f"{result.stdout}{result.stderr}\nThe dashboard could not be built. If the message"
            " above is about fonts, connect to the internet: they are fetched once."
        )
    stamp.write_text(f"{made.read_text()} {digest.hexdigest()}")


class Part:
    """The backend or the dashboard, running, and started again if it stops by itself."""

    def __init__(self, stack, name, start, port, path, env):
        self.stack, self.name, self.start = stack, name, start
        self.port, self.path, self.env = port, path, env
        self.stopped = []  # when
        self.run()

    def run(self):
        # A file with no name, gone when this stops: it could quote what people typed.
        self.output = self.stack.enter_context(tempfile.TemporaryFile()) if built() else None
        self.process = self.stack.enter_context(self.start(self.output, self.env))
        wait_for(self.process, self.output, self.port, self.path, self.name)

    def has_stopped(self):
        return self.process.poll() is not None

    def restart(self):
        last_words(self.output)
        now = time.monotonic()
        self.stopped = [t for t in self.stopped if now - t < WITHIN] + [now]
        if len(self.stopped) > RESTARTS:
            sys.exit(f"The {self.name} keeps stopping. The reason is above. Nothing was deleted.")
        code = self.process.returncode
        print(f"The {self.name} stopped (status {code}). Restarting it…", flush=True)
        self.run()
        print(f"The {self.name} is running again.", flush=True)


def main():
    check = "--check" in sys.argv
    check_ports()
    if built():
        build()
    with ExitStack() as stack:
        env = {}
        if check:
            env["DEMO_DATA_DIR"] = stack.enter_context(tempfile.TemporaryDirectory())
        parts = [
            Part(stack, "backend", api_server, API, "/monitor", env),
            Part(stack, "dashboard", ui_server, UI, "", env),
        ]
        if check:
            test = stack.enter_context(server("frontend", ["node", "../check-monitor.cjs"]))
            while test.poll() is None:
                for part in filter(Part.has_stopped, parts):
                    last_words(part.output)
                    sys.exit(f"The {part.name} stopped during the check. The reason is above.")
                time.sleep(0.25)
            sys.exit(test.returncode)
        print(
            f"\nMindSpeakAI is running. Open http://localhost:{UI} in Chrome or Edge.\n"
            f"The first time, start with http://localhost:{UI}/check\n"
            "Press Ctrl+C here to stop. What was recorded is kept.\n",
            flush=True,
        )
        while True:
            time.sleep(0.5)
            for part in filter(Part.has_stopped, parts):
                part.restart()


if __name__ == "__main__":
    # Closing the window must stop the servers as well.
    for stop in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(stop, lambda number, _: sys.exit(128 + number))
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")

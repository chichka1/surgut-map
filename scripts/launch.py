"""First install and interactive Windows startup from start.bat."""
import hashlib
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
PY = ROOT / ".venv/Scripts/python.exe"
CTL = LOCAL / "pgsql/bin/pg_ctl.exe"
DB = LOCAL / "cluster"
URL = "http://127.0.0.1:3000/"


def run(*args):
    subprocess.run(args, check=True)


def powershell(script, *args):
    # Only unblock the two known project scripts, never the whole ZIP.
    run("powershell.exe", "-NoProfile", "-Command",
        "Unblock-File -LiteralPath '" + script + "' -ErrorAction Stop")
    run("powershell.exe", "-NoProfile", "-ExecutionPolicy", "RemoteSigned",
        "-File", script, *args)


def listening(port):
    with socket.socket() as sock:
        sock.settimeout(1)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def running():
    return CTL.exists() and (DB / "PG_VERSION").exists() and subprocess.run(
        [CTL, "status", "-D", DB], stdout=subprocess.DEVNULL).returncode == 0


def open_map():
    for _ in range(60):
        try:
            with urllib.request.urlopen(URL, timeout=2) as response:
                if response.status == 200:
                    webbrowser.open(URL)
                    return
        except OSError:
            pass
        time.sleep(0.5)


def main():
    os.chdir(ROOT)
    if sys.version_info[:2] != (3, 12):
        sys.exit("Install Python 3.12 with the Python Launcher.")
    if not str(ROOT).isascii():
        sys.exit(r"Extract the ZIP to an ASCII path such as C:\practice\surgut-map-main")
    if os.getenv("SURGUT_DATABASE_URL"):
        sys.exit("For an external database use start.ps1. See README.md.")
    if listening(3000):
        sys.exit("Port 3000 is busy. Stop the previous server first.")
    already_running = running()
    if not already_running and listening(55432):
        sys.exit("Port 55432 is busy. Stop the previous database first.")

    fresh = not (DB / "PG_VERSION").exists()
    build = not (LOCAL / "web/index.html").exists()
    needed = ["powershell.exe"]
    if fresh:
        needed += ["git.exe", "tar.exe", "curl.exe"]
    if build:
        needed += ["node.exe", "npm.cmd"]
    missing = [name for name in needed if not shutil.which(name)]
    if missing:
        sys.exit("Missing from PATH: " + ", ".join(missing))
    if build:
        run("node.exe", "-e", "const [m,n]=process.versions.node.split('.').map(Number);"
            "if(m<22||(m===22&&n<12)){console.error('Install Node.js 22.12+');process.exit(1)}")

    print("[1/4] Python", flush=True)
    LOCAL.mkdir(exist_ok=True)
    lock = Path("backend/requirements.lock")
    marker = PY.parents[1] / "requirements.sha256"
    digest = hashlib.sha256(lock.read_bytes()).hexdigest()
    if not PY.exists():
        run(sys.executable, "-m", "venv", ".venv")
    if not marker.exists() or marker.read_text() != digest:
        run(PY, "-m", "pip", "install", "-r", lock)
        marker.write_text(digest)

    print("[2/4] PostgreSQL and PostGIS", flush=True)
    if fresh:
        powershell("scripts/setup.ps1")
    if not already_running and not fresh:
        # pg_ctl handles stale PID files after an unexpected Windows shutdown.
        run(CTL, "start", "-D", DB, "-l", LOCAL / "server.log", "-w")
    try:
        if fresh or not (LOCAL / "api-password").exists():
            run(PY, "scripts/db.py", "load")
        run(PY, "scripts/db.py", "check")
        run(PY, "scripts/api_role.py")
        print("[3/4] Frontend", flush=True)
        powershell("start.ps1", "-PrepareOnly")
        print("[4/4] " + URL + "  Press Ctrl+C to stop.", flush=True)
        if not os.getenv("SURGUT_NO_BROWSER"):
            threading.Thread(target=open_map, daemon=True).start()
        run(PY, "-m", "uvicorn", "backend.web:app", "--host", "127.0.0.1", "--port", "3000")
    finally:
        if not already_running and running():
            run(PY, "scripts/db.py", "stop")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))

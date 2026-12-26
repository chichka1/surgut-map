"""First install and interactive Windows startup from start.bat."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
PY = Path(sys.executable)
CTL = LOCAL / "runtime/pgsql/bin/pg_ctl.exe"
DB = LOCAL / "cluster"
URL = "http://127.0.0.1:3000/"


def run(*args):
    subprocess.run(args, check=True)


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
    print("Starting local PostgreSQL and PostGIS ...", flush=True)
    if not already_running and not fresh:
        # pg_ctl handles stale PID files after an unexpected Windows shutdown.
        run(CTL, "start", "-D", DB, "-l", LOCAL / "server.log", "-w")
    try:
        if fresh or not (LOCAL / "api-password").exists():
            run(PY, "scripts/db.py", "load")
        run(PY, "scripts/db.py", "check")
        run(PY, "scripts/api_role.py")
        print("Surgut Map: " + URL + "  Press Ctrl+C to stop.", flush=True)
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

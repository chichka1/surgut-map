"""Manage the isolated Windows database, or import with standard libpq settings."""
import csv
import io
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
BIN = LOCAL / ("runtime/pgsql/bin" if (LOCAL / "runtime/pgsql/bin/pg_ctl.exe").exists() else "pgsql/bin")
DB = LOCAL / "cluster"
PW = LOCAL / "password"
DATA = ROOT / "data"
env = dict(os.environ, PGCLIENTENCODING="UTF8")
external = "--external" in sys.argv
if not external:
    env.update(PGHOST="127.0.0.1", PGPORT="55432", PGUSER="surgut_owner",
               PGDATABASE="surgut_map", PGHOSTADDR="127.0.0.1")


def run(tool, *args, **kwargs):
    exe = tool if external else str(BIN / (tool + ".exe"))
    return subprocess.run([exe, *args], env=env, check=True, **kwargs)


def sql(query, db=None):
    args = ["-X", "-w", "-v", "ON_ERROR_STOP=1", "-q"]
    if db:
        args.extend(["-d", db])
    return run("psql", *args, input=query.encode("utf8"))


def start():
    if not (DB / "PG_VERSION").exists():
        if not PW.exists():
            PW.write_text(secrets.token_urlsafe(36), encoding="ascii")
        run("initdb", "-D", DB, "-U", env["PGUSER"], "--pwfile", PW,
            "--auth=scram-sha-256", "--encoding=UTF8", "--locale=C",
            "--locale-provider=icu", "--icu-locale=ru-RU")
        with (DB / "postgresql.conf").open("a", encoding="ascii") as f:
            f.write("\nlisten_addresses = '127.0.0.1'\nport = 55432\n")
    if not (DB / "postmaster.pid").exists():
        run("pg_ctl", "-D", DB, "-l", LOCAL / "server.log", "-w", "start")
    env["PGPASSWORD"] = PW.read_text("ascii").strip()
    sql("""SELECT 'CREATE DATABASE surgut_map'
           WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname='surgut_map') \\gexec
    """, "postgres")


def file(name):
    return (ROOT / name).read_text(encoding="utf-8-sig")


def load():
    chunks = ["BEGIN;", file("db/001_schema.sql"),
              "SELECT pg_advisory_xact_lock(520013);"]
    for table, filename in [("areas", "territories"), ("points", "objects")]:
        features = json.loads(file("data/" + filename + ".geojson"))["features"]
        stream = io.StringIO()
        writer = csv.writer(stream, lineterminator="\n")
        for feature in features:
            writer.writerow([json.dumps(feature, ensure_ascii=False)])
        chunks.extend([f"CREATE TEMP TABLE {table}(line_no serial, f jsonb) ON COMMIT DROP;",
                       f"COPY {table}(f) FROM STDIN CSV;", stream.getvalue().rstrip("\n"), r"\."])
    chunks.extend([file("db/002_load.sql"), file("tests/check.sql"), "COMMIT;"])
    sql("\n".join(chunks))


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "help"
    if action not in ("start", "stop", "load", "check", "shell") or external and action in ("start", "stop"):
        sys.exit("db.py start|stop|load|check|shell [--external]")
    if action == "stop":
        run("pg_ctl", "-D", DB, "-m", "fast", "-w", "stop")
    else:
        if not external:
            start()
        if action == "load":
            load()
        elif action == "check":
            sql(file("tests/check.sql"))
        elif action == "shell":
            run("psql", "-X", "-w")

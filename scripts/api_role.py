"""Provision a read-only login for this project's local PostgreSQL cluster."""
import secrets

import db


def main():
    if db.external:
        raise SystemExit("Local cluster only")
    db.start()
    path = db.LOCAL / "api-password"
    if not path.exists():
        path.write_text(secrets.token_hex(32), encoding="ascii")
    password = path.read_text("ascii").strip()
    if len(password) != 64 or not all(c in "0123456789abcdef" for c in password):
        raise SystemExit("Invalid .local/api-password")
    db.sql(f"""
    BEGIN;
    DO $$
    BEGIN
      IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'surgut_reader') THEN
        CREATE ROLE surgut_reader LOGIN PASSWORD '{password}';
      END IF;
    END $$;
    ALTER ROLE surgut_reader SET default_transaction_read_only = on;
    GRANT CONNECT ON DATABASE surgut_map TO surgut_reader;
    GRANT USAGE ON SCHEMA surgut TO surgut_reader;
    GRANT SELECT ON surgut.categories, surgut.subcategories, surgut.territories,
                    surgut.object_details TO surgut_reader;
    COMMIT;
    """)


if __name__ == "__main__":
    main()

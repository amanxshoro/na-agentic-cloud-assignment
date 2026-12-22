#!/usr/bin/env python3
"""
database/init_db_local.py — cross-platform twin of init_db.sh.

Creates the database, applies schema.sql and provisions the least-privilege
application role.  Used for local/Windows testing; on the cloud Linux server
use init_db.sh instead (identical logic).

Usage:
    set PG_SUPERUSER_PASSWORD=local_test_pw_2026
    set PG_APP_PASSWORD=<random>
    python init_db_local.py --port 5433
"""

import argparse
import os
import re
import sys

import psycopg

SCHEMA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default=os.environ.get("PG_HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("PG_PORT", "5432")))
    ap.add_argument("--db", default=os.environ.get("PG_DB", "agentic_ai_db"))
    ap.add_argument("--app-user", default=os.environ.get("PG_USER", "agentic_app"))
    ap.add_argument("--app-password", default=os.environ.get("PG_APP_PASSWORD", ""))
    args = ap.parse_args()

    super_pw = os.environ.get("PG_SUPERUSER_PASSWORD", "")
    if not args.app_password:
        print("[init] ERROR: PG_APP_PASSWORD not set", file=sys.stderr)
        return 1

    # 1) connect to maintenance DB as superuser
    dsn = f"host={args.host} port={args.port} dbname=postgres user=postgres password={super_pw}"
    with psycopg.connect(dsn, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (args.db,))
            if cur.fetchone() is None:
                cur.execute(f'CREATE DATABASE "{args.db}"')
                print(f"[init] created database {args.db}")
            else:
                print(f"[init] database {args.db} already exists")

    # 2) apply schema
    with open(SCHEMA, encoding="utf-8") as fh:
        sql = fh.read()
    sql = re.sub(r"^\\c\s+\S+\s*$", "", sql, flags=re.M)  # strip psql meta-command
    with psycopg.connect(dsn.replace("dbname=postgres", f"dbname={args.db}"),
                         autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
        print(f"[init] schema applied to {args.db}")

        with conn.cursor() as cur:
            # 3) least-privilege application role (mirrors init_db.sh)
            # identifier must be a plain SQL name – validated before interpolation
            if not re.fullmatch(r"[a-z_][a-z0-9_]*", args.app_user):
                print(f"[init] ERROR: invalid role name {args.app_user!r}", file=sys.stderr)
                return 1
            cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (args.app_user,))
            # DDL cannot use bind params – escape the password as a SQL literal
            pw_lit = args.app_password.replace("'", "''")
            if cur.fetchone() is None:
                cur.execute(f"CREATE ROLE \"{args.app_user}\" LOGIN PASSWORD '{pw_lit}'")
                print(f"[init] created role {args.app_user}")
            else:
                cur.execute(f"ALTER ROLE \"{args.app_user}\" WITH LOGIN PASSWORD '{pw_lit}'")
                print(f"[init] updated password for role {args.app_user}")

            cur.execute(f'GRANT CONNECT ON DATABASE "{args.db}" TO "{args.app_user}"')
            cur.execute(
                f"""
                GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO "{args.app_user}";
                GRANT SELECT, INSERT, UPDATE ON
                    agent_requests, agent_executions, task_results, notes
                    TO "{args.app_user}";
                """
            )
        print(f"[init] grants applied: SELECT/INSERT/UPDATE only (no DDL)")

    # 4) verify with the app role itself
    app_dsn = (f"host={args.host} port={args.port} dbname={args.db} "
               f"user={args.app_user} password={args.app_password}")
    with psycopg.connect(app_dsn) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM agent_requests")
            n = cur.fetchone()[0]
            try:
                cur.execute("CREATE TABLE hack_test (x int)")
                ddl = "UNEXPECTED: DDL allowed!"
            except psycopg.errors.InsufficientPrivilege:
                ddl = "DDL correctly denied (least privilege OK)"
            except Exception as exc:  # pragma: no cover
                ddl = f"DDL denied: {type(exc).__name__}"
    print(f"[init] app-role verification: SELECT ok (requests={n}); {ddl}")
    print("[init] DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())

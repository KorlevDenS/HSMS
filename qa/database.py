"""PostgreSQL integrity, rollback and relational consistency probes on the disposable database."""

import hashlib
import json
import time

import psycopg
import report


def digest(rows):
    return hashlib.sha256(json.dumps(rows, default=str, separators=(",", ":")).encode()).hexdigest()


def checks():
    for table, field in [
        ("mission", "zone_id"),
        ("mission", "crew_id"),
        ("mission", "harvester_id"),
        ("mission_route_point", "mission_id"),
        ("mission_plan", "mission_id"),
        ("risk_snapshot", "mission_id"),
        ("risk_factor", "risk_snapshot_id"),
        ("telemetry_event", "mission_id"),
        ("incident", "mission_id"),
        ("alarm_signal", "incident_id"),
        ("evacuation_command", "incident_id"),
        ("mission_report", "mission_id"),
        ("insurance_case", "trigger_risk_snapshot_id"),
        ("insurance_recalculation", "insurance_case_id"),
        ("insurance_delivery", "mission_id"),
    ]:
        yield table, field, "23503", f"UPDATE {table} SET {field}=-1 WHERE ctid=(SELECT min(ctid) FROM {table})"
    for table, field, value in [
        ("mission_route_point", "seq_no", 0),
        ("risk_snapshot", "p_attack", 2),
        ("risk_snapshot", "risk_score", 101),
        ("mission_report", "spice_amount", -1),
        ("mission", "route_version", 0),
    ]:
        yield table, field, "23514", f"UPDATE {table} SET {field}={value}"
    for table in ["alarm_signal", "telemetry_event", "mission_plan", "mission_report"]:
        yield (
            table,
            "duplicate",
            "23505",
            f"""INSERT INTO {table}
            SELECT (jsonb_populate_record(null::{table},to_jsonb(t)||'{{"id":-1}}')).* FROM {table} t LIMIT 1""",
        )
    for table in ["audit_event", "audit_detail"]:
        yield table, "immutable.update", "P0001", f"UPDATE {table} SET id=-1"
        yield table, "immutable.delete", "P0001", f"DELETE FROM {table}"
    for op in ["commit", "rollback"]:
        yield (
            "mission",
            op,
            "00000",
            "UPDATE mission SET title=title" if op == "commit" else "UPDATE mission SET title='ROLLBACK'",
        )


def plan(add):
    for table, rule, code, sql in checks():
        module = next(
            (name for name in ["risk", "mission", "insurance"] if table.startswith(name)),
            "common"
            if table.startswith("audit")
            else "harvester"
            if table.startswith("telemetry")
            else "security",
        )
        add(
            "db." + table + "." + rule,
            1,
            module,
            "§5.2.1 / FR27–29",
            dict(
                db_version="18.3",
                table=table,
                rule=rule,
                operation=sql.split()[0],
                isolation="READ COMMITTED",
                migration="V12",
            ),
            # Ordered set of differing records after the transaction must be empty.
            dict(sqlstate=code, state_hash=digest([])),
            ["err_audit_n"] if table.startswith("audit") else [],
        )
    for table in VOLUME:
        add(
            "volume." + table,
            8,
            "common",
            "§5.2.8",
            dict(
                dataset_id="archive-v1",
                baseline_id="before-seed",
                query_id=table,
                profile="PostgreSQL 18.3",
                rows_n=VOLUME[table],
                db_mib=0,
            ),
            dict(result_n=10, result_hash=digest([(n,) for n in range(-10, 0)])),
            ["api_ms"] if table == "mission" else [],
        )


def integrity(db, record):
    for table, rule, code, sql in checks():
        start = time.monotonic()
        query = f"SELECT row_to_json(t)::text FROM {table} t ORDER BY 1"
        before = db.execute(query).fetchall()
        observed = "00000"
        try:
            with db.transaction(force_rollback=rule == "rollback"):
                db.execute(sql)
        except psycopg.Error as error:
            observed = error.sqlstate
        after = db.execute(query).fetchall()
        diff = sorted(set(before) ^ set(after))
        metrics = dict(rows_n=len(before), err_integrity_n=len(diff) + int(not before))
        if table.startswith("audit"):
            metrics["err_audit_n"] = len(diff)
        record(
            "db." + table + "." + rule,
            dict(sqlstate=observed, state_hash=digest(diff)),
            metrics,
            (time.monotonic() - start) * 1000,
        )


VOLUME = {"mission": 5000, "telemetry_event": 100000, "audit_event": 50000, "event_publication_archive": 20000}


def volume(suite, stand):
    db = stand.db

    def measure(table):
        elapsed = []
        for _ in range(25):
            t = time.perf_counter_ns()
            rows = db.execute(
                f"SELECT {'-ord' if table == 'event_publication_archive' else 'id'} FROM "
                + (
                    "(select (serialized_event::jsonb->>'ord')::int as ord from event_publication_archive "
                    "where listener_id='qa') x WHERE ord between 1 and 10 ORDER BY 1"
                    if table == "event_publication_archive"
                    else f"{table} WHERE id BETWEEN -10 AND -1 ORDER BY 1"
                )
            ).fetchall()
            elapsed.append((time.perf_counter_ns() - t) / 1e6)
        return rows, elapsed

    # Keep the same ten reference records for both observations.
    def seed(low, limit):
        sql = (stand.root / "qa/volume.sql").read_text()
        with db.transaction():
            for table, count in VOLUME.items():
                db.execute(sql.split("-- " + table + "\n")[1].split(";")[0], (low, limit or count))

    seed(1, 10)
    base = {t: report.distribution(measure(t)[1])["p95"] for t in VOLUME}
    seed(11, None)
    db.execute("ANALYZE")
    size = float(db.execute("SELECT pg_database_size(current_database())/1048576.0").fetchone()[0])

    def io():
        return db.execute(
            """SELECT coalesce(sum(read_bytes),0),coalesce(sum(write_bytes),0) FROM pg_stat_io"""
        ).fetchone()

    for table in VOLUME:
        key = "volume." + table
        suite.params(key)["db_mib"] = size
        suite.flush()
        start = time.monotonic()
        before = io()
        rows, samples = measure(table)
        after = io()
        seconds = time.monotonic() - start
        n = db.execute(
            f"SELECT count(*) FROM {table} WHERE "
            + ("listener_id='qa'" if table == "event_publication_archive" else "id<0")
        ).fetchone()[0]
        bad = db.execute("""SELECT count(*) FROM telemetry_event t LEFT JOIN mission m ON t.mission_id=m.id
                          WHERE t.id<0 AND (m.id IS NULL OR t.crew_id<>m.crew_id)""").fetchone()[0]
        extra = {}
        if table == "mission":
            samples_api = []
            for path in ["/dashboard/operations", "/missions", "/reports/missions.csv"]:
                started = time.monotonic()
                response = stand.request("management", "GET", path)
                samples_api.append(1000 * (time.monotonic() - started))
                if path == "/dashboard/operations":
                    bad += int(response.json()["closedMissions"] < VOLUME[table])
                else:
                    bad += int("Archive 5000" not in response.text)
            extra["api_ms"] = samples_api
        suite.record(
            key,
            dict(result_n=len(rows), result_hash=digest(rows)),
            dict(
                **extra,
                sql_ms=samples,
                base_p95_ms=base[table],
                ram_peak_mib=stand.rss(),
                read_mib_s=float(after[0] - before[0]) / 1048576 / seconds,
                write_mib_s=float(after[1] - before[1]) / 1048576 / seconds,
                err_links_n=bad + abs(n - VOLUME[table]),
            ),
            (time.monotonic() - start) * 1000,
        )

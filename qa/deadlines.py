"""Observe committed database transitions after retries and synthetic deadline crossings."""

import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from database import digest


def plan(add):
    for name, table, expected in [
        ("concurrent", "alarm_signal", [(1, 1, 1)]),
        ("timeout", "evacuation_command", [("EXPIRED", True, True, True, True)]),
        ("retry", "evacuation_command", [("CANCELLED",), ("EXPIRED",)]),
    ]:
        add(
            "db." + name,
            1,
            "security",
            "UC-03 A1–A4",
            dict(
                db_version="18.3",
                table=table,
                rule=name,
                operation="POST + SELECT",
                isolation="READ COMMITTED",
                migration="V12",
            ),
            dict(sqlstate="00000", state_hash=digest(expected)),
            ["err_audit_n"],
        )


def check(suite, stand, mid):
    db = stand.db

    def record(name, expected_count, rows, actions, errors, start):
        counts = dict(db.execute("select action,count(*) from audit_event where mission_id=%s group by 1", (mid,)))
        missing = sum(abs(value - counts.get(action, 0)) for action, value in actions.items())
        suite.record(
            "db." + name,
            dict(sqlstate="00000", state_hash=digest(rows)),
            dict(rows_n=len(rows), err_integrity_n=errors + abs(expected_count - len(rows)), err_audit_n=missing),
            1000 * (time.monotonic() - start),
        )

    start = time.monotonic()
    alarm = dict(
        externalEventId="retry-same", eventTime=datetime.now(timezone.utc).isoformat(), reason="Повторная передача"
    )

    def send(_):
        return stand.request("crew1", "POST", f"/missions/{mid}/alarms", alarm).json()

    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(pool.map(send, range(4)))
    iid = responses[0]["incidentId"]
    rows = db.execute(
        """select count(*),count(distinct incident_id),count(distinct external_event_id)
                         from alarm_signal where mission_id=%s""",
        (mid,),
    ).fetchall()
    record(
        "concurrent",
        1,
        rows,
        dict(ALARM_RECEIVED=1, INCIDENT_CREATED=1),
        len({(r["alarmId"], r["incidentId"]) for r in responses}) - 1,
        start,
    )

    start = time.monotonic()
    path = f"/incidents/{iid}"
    db.execute(
        """update incident set sla_started_at=now()-interval '302 seconds',
        sla_deadline_at=now()-interval '2 seconds' where id=%s""",
        (iid,),
    )
    stand.request("security", "PATCH", path + "/classification", dict(severity="HIGH", reason="QA"))
    first = stand.request("security", "POST", path + "/evacuation", dict(reason="QA")).json()["id"]
    db.execute(
        """update evacuation_command set sent_at=now()-interval '302 seconds',
        expires_at=now()-interval '2 seconds' where id=%s""",
        (first,),
    )
    while time.monotonic() - start < 6:
        if db.execute("select status from evacuation_command where id=%s", (first,)).fetchone()[0] == "EXPIRED":
            break
        time.sleep(0.1)
    rows = db.execute(
        """select c.status,i.sla_breached,i.first_decision_at>i.sla_deadline_at,
                         c.acknowledged_at is null,i.sla_breached_notified_at is not null
                         from evacuation_command c join incident i on i.id=c.incident_id where c.id=%s""",
        (first,),
    ).fetchall()
    errors = sum(
        stand.request(user, "POST", path + action, {}, check=False).status_code != 400
        for user, action in [("crew1", "/evacuation/ack"), ("security", "/close")]
    )
    record("timeout", 1, rows, dict(INCIDENT_SLA_BREACHED=1, EVACUATION_ACK_EXPIRED=1), errors, start)

    start = time.monotonic()
    second = stand.request("security", "POST", path + "/evacuation", dict(reason="QA retry")).json()["id"]
    stand.request("security", "POST", path + "/evacuation/cancel", dict(reason="QA stop"))
    rows = db.execute(
        "select status from evacuation_command where incident_id=%s order by status", (iid,)
    ).fetchall()
    record(
        "retry",
        2,
        rows,
        dict(EVACUATION_COMMAND_SENT=2, EVACUATION_COMMAND_CANCELLED=1),
        int(first == second),
        start,
    )

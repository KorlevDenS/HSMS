"""Run JMeter locally. Reconcile identifiers for the whole JTL, count requests only in the steady window."""

import csv
import os
import platform
import subprocess as sp
import time
from collections import Counter

import requests

from stand import ROOT

WARM = 4
WINDOW = 10
# type, key, profile, concurrency, required RPS, offered RPS
STAGES = [
    (6, "mix30", "mixed", 30, 200, 235),
    (6, "mix50", "mixed", 50, 200, 235),
    (5, "telemetry", "telemetry", 8, 20, 20),
    (5, "alarm", "alarm", 6, 10, 10),
    (7, "base", "mixed", 50, 200, 235),
    (7, "stress1", "mixed", 65, 400, 460),
    (7, "stress2", "mixed", 85, 600, 690),
    (7, "stress3", "mixed", 100, 1200, 1350),
    (7, "recovery", "mixed", 50, 200, 235),
    (6, "archive", "mixed", 50, 200, 235),
]
MIX = "68% me, 20% plan, 5% telemetry, 3% risk, 2% alarm, 1% login, 1% draft"
OPERATIONS = ["me", "plan", "telemetry", "risk", "alarm", "login", "draft", "launch"]


def memory():
    if platform.system() == "Darwin":
        return int(sp.check_output(["sysctl", "-n", "hw.memsize"])) // 1048576
    return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") // 1048576


def plan(add):
    step = 0
    for kind, key, profile, users, target, rate in STAGES:
        params = dict(window_s=WINDOW, profile=profile, warmup_s=WARM, offered_rps=rate)
        if kind == 6:
            add(
                key,
                6,
                "common",
                "NFR24–26",
                dict(
                    **params,
                    mix=MIX + (" + 1 launch" if key != "archive" else ""),
                    target_rps=target,
                    target_users_n=users,
                    ramp_s=1,
                ),
                dict(outcome="OK"),
            )
        if kind == 7:
            step += 1
            add(
                key,
                7,
                "common",
                "§5.2.7",
                dict(
                    **params,
                    series="peak",
                    phase="stress" if key.startswith("stress") else key,
                    step_n=step,
                    target_rps=target,
                    target_users_n=users,
                ),
                dict(consistent=True),
            )
        if key == "mix30" or kind == 5:
            for op in OPERATIONS if key == "mix30" else [profile]:
                add(
                    "perf." + key + "." + op,
                    5,
                    dict(risk="risk", alarm="security", telemetry="harvester", draft="mission").get(op, "common"),
                    "SAD §9.1",
                    dict(**params, operation=op, cores_n=os.cpu_count(), ram_mib=memory(), jmeter="5.6.3"),
                    dict(outcome="OK"),
                    {"risk": ["risk_ms"], "alarm": ["ack_ms"]}.get(op, []),
                )


def monitor(stand):
    totals = Counter()
    for line in requests.get(stand.base + "/actuator/prometheus", timeout=4).text.splitlines():
        if line.startswith(
            (
                "process_cpu_usage{",
                "hikaricp_connections_active{",
                "jvm_gc_pause_seconds_count{",
                "jvm_gc_pause_seconds_sum{",
            )
        ):
            totals[line.split("{")[0]] += float(line.split()[-1])
    return (
        time.time() * 1000,
        totals["process_cpu_usage"] * 100,
        stand.rss(),
        totals["hikaricp_connections_active"],
        totals["jvm_gc_pause_seconds_count"],
        totals["jvm_gc_pause_seconds_sum"] * 1000,
    )


def sample(stand, mid, stage):
    _, key, profile, users, _, rate = stage
    folder = stand.tmp / key
    folder.mkdir()
    props = folder / "private.properties"
    params = dict(
        run=key,
        users=users,
        profile=profile,
        mid=mid,
        rate=rate,
        port=stand.apiport,
        duration=WARM + WINDOW + 2,
        script=ROOT / "qa/workload.groovy",
    )
    if key in ("mix30", "mix50"):
        params["launch"] = stand.mission(resource=2 if key == "mix30" else 3, launch=False)
    for user in ["admin", "dispatcher", "management", "insurance", "crew1", "security"]:
        params["token." + user] = stand.token(user)
    props.write_text("".join(f"{k}={v}\n" for k, v in params.items()))
    props.chmod(0o600)
    readings = []
    try:
        with (folder / "stdout").open("w") as log:
            p = sp.Popen(
                [
                    "jmeter",
                    "-n",
                    "-t",
                    str(ROOT / "qa/workload.jmx"),
                    "-q",
                    str(props),
                    "-l",
                    "samples.jtl",
                    "-j",
                    "jmeter.log",
                ],
                cwd=folder,
                stdout=log,
                stderr=sp.STDOUT,
            )
            end = time.monotonic() + 60
            while p.poll() is None:
                if time.monotonic() > end:
                    raise TimeoutError("JMeter " + key)
                readings.append(monitor(stand))
                time.sleep(0.27)
            if p.returncode:
                raise RuntimeError(f"JMeter {key}, code {p.returncode}")
    finally:
        props.unlink(missing_ok=True)
        if "p" in locals() and p.poll() is None:
            p.kill()
            p.wait()
    with (folder / "samples.jtl").open() as f:
        rows = list(csv.DictReader(f))
    start = min(int(r["timeStamp"]) for r in rows) + 1000 * WARM

    def in_window(t):
        return start <= t < start + 1000 * WINDOW

    readings = [r for r in readings if in_window(r[0])]
    peaks = list(map(max, zip(*readings)))
    stats = dict(
        cpu_pct=peaks[1],
        ram_peak_mib=peaks[2],
        pool_peak_n=int(peaks[3]),
        gc_n=int(peaks[4] - readings[0][4]),
        gc_ms=peaks[5] - readings[0][5],
    )
    return rows, [r for r in rows if in_window(int(r["timeStamp"]))], stats


def metrics(rows):
    return dict(
        api_ms=[int(r["elapsed"]) for r in rows],
        users_n=min((int(r["grpThreads"]) for r in rows), default=0),
        requests_n=len(rows),
        errors_n=sum(r["success"] != "true" for r in rows),
    )


def verify_events(stand, mid, key, rows):
    errors = []
    dupes = 0
    for op, table in [("telemetry", "telemetry_event"), ("alarm", "alarm_signal")]:
        submitted = {r["label"].split(":")[1] for r in rows if r["label"].startswith(op + ":")}
        saved = [
            r[0]
            for r in stand.db.execute(
                f"SELECT external_event_id FROM {table} WHERE mission_id=%s AND external_event_id LIKE %s",
                (mid, key + "-%"),
            )
        ]
        errors.append(len(submitted ^ set(saved)))
        dupes += len(saved) - len(set(saved))
    return dict(err_telemetry_n=errors[0], err_alarm_n=errors[1], err_duplicate_n=dupes)


def execute(suite, stand, mid, stage):
    kind, key, profile, _, _, _ = stage
    print("JMeter", key, flush=True)
    count = len(stand.started)
    rows, window, stats = sample(stand, mid, stage)

    def by(op):
        return [r for r in window if r["label"].startswith(op + ":")]

    errors = verify_events(stand, mid, key, rows)
    m = metrics(window)
    print(key, m["requests_n"] / WINDOW, m["errors_n"], m["users_n"], errors, flush=True)
    if kind == 6:
        if key in ("mix30", "mix50"):
            m["err_launch_n"] = abs(1 - len(by("launch")))
        m.update(errors, risk_ms=metrics(by("risk"))["api_ms"], ack_ms=metrics(by("alarm"))["api_ms"])
        suite.record(key, dict(outcome="OK" if not m["errors_n"] else "HTTP_ERROR"), m, WINDOW * 1000)
    if kind == 7:
        bad = stand.db.execute(
            """SELECT count(*) FROM alarm_signal a LEFT JOIN incident i ON i.id=a.incident_id
                                WHERE a.mission_id=%s AND (i.id IS NULL OR i.mission_id<>a.mission_id)""",
            (mid,),
        ).fetchone()[0]
        m.update(
            stats,
            err_lost_n=sum(errors.values()),
            err_tx_n=bad,
            err_restart_n=len(stand.started) - count,
            http_5xx_n=sum(r["responseCode"].startswith("5") for r in window),
        )
        suite.record(key, dict(consistent=not bad and not any(errors.values())), m, WINDOW * 1000)
    if key == "mix30" or kind == 5:
        for op in OPERATIONS if key == "mix30" else [profile]:
            samples = metrics(by(op))
            samples.update(stats)
            if kind == 5:
                samples.update(errors)
            if op in ["alarm", "risk"]:
                samples["ack_ms" if op == "alarm" else "risk_ms"] = samples["api_ms"]
            suite.record(
                "perf." + key + "." + op,
                dict(outcome="OK" if not samples["errors_n"] else "HTTP_ERROR"),
                samples,
                WINDOW * 1000,
            )

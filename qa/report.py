"""TestPlan §7.1. Rebuild report.json and report.md from an immutable run.json."""

import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

TYPES = [
    "Целостность БД",
    "Функциональные проверки",
    "Бизнес-цикл",
    "Интерфейс",
    "Профилирование",
    "Нагрузка",
    "Стресс",
    "Объём данных",
    "Доступ и безопасность",
    "Восстановление",
    "Конфигурация",
]
# Required fields by type. Branch-specific samples are listed in plan[].required.
FIELDS = [
    ("db_version table rule operation isolation migration", "sqlstate state_hash", "rows_n err_integrity_n"),
    ("class method variant dataset_id", "outcome state writes_n", ""),
    (
        "flow browser dataset_id",
        "steps mission_state incident_state insurance_state",
        "err_links_n err_audit_n err_values_n",
    ),
    (
        "role screen action element browser width_px height_px",
        "visible enabled message state",
        "err_layout_n err_js_n err_sync_n",
    ),
    (
        "profile operation warmup_s window_s cores_n ram_mib",
        "outcome",
        "api_ms requests_n errors_n users_n cpu_pct ram_peak_mib gc_n gc_ms pool_peak_n",
    ),
    (
        "profile mix target_rps target_users_n ramp_s window_s",
        "outcome",
        "requests_n errors_n users_n api_ms risk_ms ack_ms err_telemetry_n err_alarm_n err_duplicate_n",
    ),
    (
        "series phase step_n target_rps window_s",
        "consistent",
        "requests_n errors_n users_n api_ms http_5xx_n cpu_pct ram_peak_mib pool_peak_n err_lost_n err_tx_n err_restart_n",
    ),
    (
        "dataset_id baseline_id query_id profile rows_n db_mib",
        "result_n result_hash",
        "sql_ms base_p95_ms ram_peak_mib read_mib_s write_mib_s err_links_n",
    ),
    ("mode role operation ownership session", "http_code fields_ok unchanged", "err_access_n err_data_n"),
    (
        "component failure snapshot_id probe",
        "auto_restart ready",
        "failure_ms started_ms ready_ms err_commits_n err_rollback_n err_mission_n err_incident_n err_insurance_n",
    ),
    (
        "profile artifact runtime key source variant",
        "outcome java_version db_version",
        "err_version_n err_config_n err_migration_n err_route_n",
    ),
]
SCAN = ("mode scanner", "completed", "err_critical_n high_n medium_n low_n")
BOOL = (
    "visible enabled consistent fields_ok unchanged completed auto_restart ready decision_late crew_late".split()
)
SAMPLES = ("sql_ms", "api_ms", "risk_ms", "ack_ms")
LIMITS = {"api_ms": (500, 2000), "risk_ms": (1000, 3000), "ack_ms": (None, 2000)}
STATUSES = ("PASS", "FAIL", "BLOCKED", "SKIP")


def write(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def ratio(num, denom):
    return 100 * num / denom if denom else None


def distribution(values):
    seq = sorted(values)
    n = len(seq)
    return dict(
        n=n,
        mean=statistics.mean(seq),
        p95=seq[math.ceil(0.95 * n) - 1],
        p99=seq[math.ceil(0.99 * n) - 1],
        max=seq[-1],
    )


def valid(k, v):
    if k in BOOL:
        return type(v) is bool
    if k in SAMPLES or k == "steps":
        return (
            isinstance(v, list)
            and bool(v)
            and all(isinstance(t, str) if k == "steps" else valid("sample_ms", t) for t in v)
        )
    if k.endswith(("_n", "_px")) or k == "http_code":
        return type(v) is int and v >= 0
    if k.endswith(("_ms", "_s", "_pct", "_mib", "_rps")):
        return type(v) in (float, int) and math.isfinite(v) and v >= 0 and (k != "window_s" or v > 0)
    return isinstance(v, str)


def assess(c, row):
    t, p, e = int(c["type_id"].split(".")[-1]), c["params"], c["expected"]
    a, m = row.get("actual", {}), row.get("metrics", {})
    d, limits, reasons = {}, [], []

    def result(status, *why):
        return dict(row, derived=d, limits=limits, status=status, reasons=list(why))

    if "error_code" in row:
        return result("BLOCKED", row["error_code"])
    if "skip_code" in row:
        return result("SKIP", row["skip_code"])
    ps, es, ms = SCAN if t == 9 and p.get("mode") == "scan" else FIELDS[t - 1]
    required = c.get("required", [])
    observed = dict(a)
    for k in ("decision", "crew"):
        if k + "_ms" in required and valid(k + "_ms", m.get(k + "_ms")):
            observed[k + "_late"] = d[k + "_late"] = m[k + "_ms"] > 300000
            es += " " + k + "_late"
    invalid = []
    for label, obj, keys in [
        ("params", p, ps.split()),
        ("expected", e, es.split()),
        ("actual", observed, set(es.split()) | set(e)),
        ("metrics", m, ms.split() + required),
        ("attempt", row, ["elapsed_ms"]),
    ]:
        for name in keys:
            if not valid(name, obj.get(name)):
                invalid.append(f"{label}.{name}")
    invalid += [name for name, value in m.items() if not valid(name, value)]
    if invalid:
        return result("BLOCKED", "Нет корректного значения " + ", ".join(sorted(set(invalid))))
    for k, expected in e.items():
        if type(observed[k]) != type(expected) or observed[k] != expected:
            reasons.append(f"{k} — ожидалось {expected}, получено {observed[k]}")
    for key, value in m.items():
        if key.startswith("err_") and value:
            reasons.append(f"{key} — ожидалось 0, получено {value}")

    def limit(name, value, target, bound, minimum=False, mandatory=True):
        compare = lambda x: value >= x if minimum else value <= x
        limits.append(
            dict(
                metric=name,
                value=value,
                target=target,
                limit=bound,
                operator="≥" if minimum else "≤",
                mandatory=mandatory,
                target_met=None if target is None else compare(target),
                met=compare(bound),
            )
        )
        if mandatory and not compare(bound):
            reasons.append(f"{name} — требуется {limits[-1]['operator']} {bound}, получено {value}")

    for key in SAMPLES:
        if key not in m:
            continue
        d[key] = distribution(m[key])
        if key in LIMITS:
            limit(key, d[key]["max"], *LIMITS[key], mandatory=t != 7)
    if "lines_n" in m:
        if (
            not all(valid(name, m.get(name)) for name in ("lines_n", "covered_n", "branches_n", "branches_hit_n"))
            or not m["lines_n"]
        ):
            return result("BLOCKED", "Неполные данные JaCoCo")
        d["line_pct"] = ratio(m["covered_n"], m["lines_n"])
        limit("line_pct", d["line_pct"], None, 70, True)
        d["branch_pct"] = ratio(m["branches_hit_n"], m["branches_n"])
    if t in (5, 6, 7):
        d["ok_rps"] = (m["requests_n"] - m["errors_n"]) / p["window_s"]
        d["error_pct"] = ratio(m["errors_n"], m["requests_n"])
        if t != 7 and m["errors_n"]:
            reasons.append(f"Ошибок запросов — {m['errors_n']}")
        if t == 6 and p["profile"] == "mixed":
            limit("ok_rps", d["ok_rps"], None, 200, True)
            limit("users_n", m["users_n"], 50, 30, True)
            if m["users_n"] < p["target_users_n"]:
                reasons.append("Не достигнута заданная параллельность")
        if t == 7:
            d["stable"] = d["ok_rps"] >= p["target_rps"] and d["api_ms"]["max"] <= 2000 and not m["errors_n"]
    if t == 8:
        d["p95_delta_pct"] = ratio(d["sql_ms"]["p95"] - m["base_p95_ms"], m["base_p95_ms"])
    if t == 10:
        if not m["failure_ms"] <= m["started_ms"] <= m["ready_ms"] or not a["auto_restart"]:
            reasons.append("Нарушен порядок автоматического перезапуска")
        else:
            d["startup_s"] = (m["ready_ms"] - m["started_ms"]) / 1000
            d["outage_s"] = (m["ready_ms"] - m["failure_ms"]) / 1000
            limit("startup_s", d["startup_s"], 30, 60)
    return result("FAIL" if reasons else "PASS", *reasons)


def summary(rows):
    counts = Counter(r["status"] for r in rows)
    executed = counts["PASS"] + counts["FAIL"]
    status = (
        "N/A"
        if not rows
        else "FAIL"
        if counts["FAIL"]
        else "PASS"
        if counts["PASS"] == len(rows)
        else "SKIP"
        if counts["SKIP"] == len(rows)
        else "BLOCKED"
    )
    return dict(
        planned=len(rows),
        executed=executed,
        counts={k: counts[k] for k in STATUSES},
        pass_rate=round(ratio(counts["PASS"], executed), 2) if executed else None,
        status=status,
    )


def compile_report(run):
    ids = {c["check_id"] for c in run["plan"]}
    if run["schema_version"] != 1 or not ids or len(ids) != len(run["plan"]):
        raise ValueError("Некорректная версия, пустой план или повтор check_id")
    attempts = defaultdict(dict)
    for r in run["results"]:
        i, n = r["check_id"], r["attempt"]
        if i not in ids or type(n) is not int or n < 1 or n in attempts[i]:
            raise ValueError(f"Некорректная попытка {i}/{n}")
        attempts[i][n] = r
    checks, groups = [], defaultdict(list)
    for c in run["plan"]:
        if c["type_id"] not in {f"5.2.{n}" for n in range(1, 12)}:
            raise ValueError(c["type_id"])
        history = [assess(c, r) for _, r in sorted(attempts[c["check_id"]].items())]
        last = history[-1] if history else dict(status="BLOCKED", reasons=["Нет попыток"])
        item = dict(c, attempts=history, status=last["status"], reasons=last["reasons"])
        checks.append(item)
        if c["type_id"] == "5.2.7":
            groups[c["params"]["series"]].append(item)
    series = {}
    for name, items in groups.items():
        items.sort(key=lambda i: i["params"]["step_n"])
        phases = [i["params"]["phase"] for i in items]
        complete = set(phases) == {"base", "stress", "recovery"} and phases == sorted(
            phases, key=["base", "stress", "recovery"].index
        )
        peak = first = restored = None
        elapsed = 0
        for i in items:
            p = i["params"]
            if i["status"] != "PASS":
                complete = False
                continue
            row = i["attempts"][-1]
            d = row["derived"]
            if p["phase"] == "recovery":
                elapsed += p["window_s"]
                if d["stable"] and restored is None:
                    restored = elapsed
            elif d["stable"]:
                peak = max(peak or 0, d["ok_rps"])
            elif p["phase"] == "stress" and first is None:
                first = p["step_n"]
            if (p["phase"] == "base" or (p["phase"] == "recovery" and i is items[-1])) and not d["stable"]:
                i["status"] = row["status"] = "FAIL"
                i["reasons"].append("Не достигнута устойчивость при штатной нагрузке")
        if not complete:
            restored = None
            if all(i["status"] == "PASS" for i in items):
                items[-1].update(status="BLOCKED", reasons=["Неполная серия"])
        series[name] = dict(max_stable_rps=peak, first_degradation_step=first, recovery_s=restored)
    header = {k: run[k] for k in ("run_id", "environment", "build", "start_utc", "end_utc")}
    header["duration_s"] = (
        datetime.fromisoformat(run["end_utc"]) - datetime.fromisoformat(run["start_utc"])
    ).total_seconds()

    def grouped(key, names):
        return {k: summary([i for i in checks if i[key] == k]) for k in names}

    return dict(
        schema_version=1,
        run=header,
        total=summary(checks),
        series=series,
        by_type=grouped("type_id", [f"5.2.{i}" for i in range(1, 12)]),
        by_module=grouped("module", sorted({i["module"] for i in checks})),
        checks=checks,
    )


def fmt(value):
    if value is None:
        return "нет данных"
    if isinstance(value, float):
        return f"{value:.2f}".replace(".", ",")
    return str(value)


def render(doc):
    total, run = doc["total"], doc["run"]
    lines = [
        "# СУСХ. Итоговый отчёт о тестировании",
        "",
        f"**{total['status']}** · {total['executed']} из {total['planned']} проверок выполнено · успешность {fmt(total['pass_rate'])} %",
        "",
        f"Прогон `{run['run_id']}` • сборка `{run['build']}`",
        "",
        run["environment"],
        "",
        f"{run['start_utc']} — {run['end_utc']} · {fmt(run['duration_s'])} с",
        "",
        "Итог относится к проверенному стенду. Условия выпуска, ограничения и журнал дефектов приведены в [заключении](../quality.md).",
    ]
    for k, title in [("by_type", "Виды испытаний"), ("by_module", "Модули")]:
        lines += [
            "",
            "## " + title,
            "",
            "| Группа | Выполнено | PASS | FAIL | BLOCKED | SKIP | Успех, % | Итог |",
            "|---|---:|---:|---:|---:|---:|---:|---|",
        ]
        for key, s in doc[k].items():
            name = key + (" " + TYPES[int(key.split(".")[-1]) - 1] if k == "by_type" else "")
            lines.append(
                f"| {name} | {s['executed']} / {s['planned']} | "
                + " | ".join(str(v) for v in s["counts"].values())
                + f" | {fmt(s['pass_rate'])} | {s['status']} |"
            )
    lines += [
        "",
        "## Замеры",
        "",
        "| Проверка | Метрика | N | Среднее | p95 | p99 | Макс. | Цель | Предел | Итог |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for c in doc["checks"]:
        if not c["attempts"]:
            continue
        row = c["attempts"][-1]
        d = row["derived"]
        for k in list(SAMPLES) + [
            "users_n",
            "ok_rps",
            "error_pct",
            "startup_s",
            "outage_s",
            "p95_delta_pct",
            "line_pct",
            "branch_pct",
            "decision_ms",
            "crew_ms",
            "ram_peak_mib",
            "cpu_pct",
            "pool_peak_n",
            "gc_n",
            "gc_ms",
            "read_mib_s",
            "write_mib_s",
        ]:
            value = d.get(k, row.get("metrics", {}).get(k))
            if k not in d and k not in row.get("metrics", {}):
                continue
            lim = next((l for l in row["limits"] if l["metric"] == k), None)
            data = (
                [value[x] for x in ("n", "mean", "p95", "p99", "max")]
                if isinstance(value, dict)
                else ["—"] * 4 + [value]
            )
            data += [
                lim["operator"] + " " + fmt(lim[x]) if lim and lim[x] is not None else "—"
                for x in ("target", "limit")
            ]
            result = ("PASS" if lim["met"] else "FAIL") if lim and lim["mandatory"] else "справочно"
            if lim and lim["target_met"] is not None:
                result += " · цель достигнута" if lim["target_met"] else " · цель не достигнута"
            data.append(result)
            lines.append(f"| {c['check_id']} | {k} | " + " | ".join(map(fmt, data)) + " |")
    for name, s in doc["series"].items():
        lines += [
            "",
            f"Серия {name}. Максимум устойчивого потока {fmt(s['max_stable_rps'])} запр./с. Первая деградация на ступени {fmt(s['first_degradation_step'])}. Восстановление за {fmt(s['recovery_s'])} с.",
        ]
    lines += ["", "## Ход бизнес-циклов", ""]
    for check in doc["checks"]:
        if check["type_id"] == "5.2.3" and check["attempts"]:
            lines += ["### " + check["check_id"], ""]
            lines += [
                f"{i}. {step}"
                for i, step in enumerate(check["attempts"][-1].get("actual", {}).get("steps", []), 1)
            ]
            lines += [""]
    lines += [
        "## Журнал проверок",
        "",
        "Полные выборки и история попыток сохранены в [report.json](report.json). Числа сравниваются до округления. Для одиночного замера факт указан в столбце «Макс.».",
        "",
        "| Код | Требование | Факт или причина | Время, мс | Итог |",
        "|---|---|---|---:|---|",
    ]
    for c in doc["checks"]:
        row = c["attempts"][-1] if c["attempts"] else {}
        detail = " ".join(c["reasons"]) or ", ".join(
            f"{k}={v}" for k, v in row.get("actual", {}).items() if k not in ("steps", "state_hash", "result_hash")
        )
        lines.append(
            f"| {c['check_id']} | {c['requirement_id']} | {detail.replace('|', '/')} | {fmt(row.get('elapsed_ms'))} | {c['status']} |"
        )
    return "\n".join(lines) + "\n"


def save(path):
    doc = compile_report(json.loads(path.read_text(encoding="utf-8")))
    write(path.with_name("report.json"), doc)
    path.with_name("report.md").write_text(render(doc), encoding="utf-8")
    return doc["total"]


if __name__ == "__main__":
    print(save(Path(sys.argv[1])))

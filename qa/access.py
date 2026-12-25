"""Role matrix. Compare API projections and check that denials do not change business data."""

from xml.etree import ElementTree
import json
import subprocess as sp
import time

from browser import ROLES
from stand import ROOT, TARGET

ACCESS = [
    ("anonymous", "GET", "/auth/me", 401, "none"),
    ("anonymous", "GET", "/incidents/stream", 401, "none"),
    ("crew2", "GET", "/missions/{id}/plan", 403, "foreign"),
    ("crew2", "POST", "/missions/{id}/plan/ack", 403, "foreign"),
    ("crew2", "GET", "/missions/{id}", 403, "foreign"),
    ("crew1", "GET", "/missions/{id}/plan", 200, "own"),
    ("crew1", "GET", "/insurance-cases", 403, "other"),
    ("management", "PATCH", "/risk-policy", 403, "other"),
    ("security", "POST", "/missions", 403, "other"),
    ("insurance", "POST", "/missions/{id}/launch", 403, "other"),
    ("management", "GET", "/dashboard/operations?from=2000-01-01T00:00:00Z&to=2000-01-02T00:00:00Z", 200, "empty"),
]
for role in ROLES:
    ACCESS.extend(
        [
            (role, "GET", "/auth/me", 200, "self"),
            (role, "GET", "/audit", 200 if role == "admin" else 403, "global"),
        ]
    )


ACCESS.append(("crew3", "GET", "/auth/me", 401, "revoked"))


def plan(add):
    for i, (user, method, path, code, scope) in enumerate(ACCESS, 1):
        add(
            f"rbac.{i:02}",
            9,
            "common",
            "FR34–35 / UC-10",
            dict(
                mode="access",
                role=user,
                operation=method + " " + path,
                ownership=scope,
                session="none" if user == "anonymous" else "revoked" if scope == "revoked" else "valid",
            ),
            dict(http_code=code, fields_ok=True, unchanged=True),
        )
    for scanner in ("npm audit", "SpotBugs"):
        add(scanner, 9, "common", "§5.2.9", dict(mode="scan", scanner=scanner), dict(completed=True))


def scans(suite):
    started = time.monotonic()
    proc = sp.run(["npm", "audit", "--json"], cwd=ROOT / "react", stdout=sp.PIPE, timeout=90)
    audit = json.loads(proc.stdout)["metadata"]["vulnerabilities"]
    suite.record(
        "npm audit",
        dict(completed=proc.returncode in (0, 1)),
        dict(
            err_critical_n=audit["critical"], high_n=audit["high"], medium_n=audit["moderate"], low_n=audit["low"]
        ),
        1000 * (time.monotonic() - started),
    )
    start = time.monotonic()
    xml = ElementTree.parse(TARGET / "spotbugsXml.xml")
    issues = [int(b.get("priority")) for b in xml.iter("BugInstance")]
    suite.record(
        "SpotBugs",
        dict(completed=xml.find("Errors").get("errors") == "0"),
        dict(
            err_critical_n=issues.count(1),
            high_n=issues.count(2),
            medium_n=issues.count(3),
            low_n=sum(i >= 4 for i in issues),
        ),
        1000 * (time.monotonic() - start),
    )


def check(suite, stand, mid):
    def snapshot():
        return [
            stand.db.execute(f"select row_to_json(t)::text from {table} t order by 1").fetchall()
            for table in ("mission", "mission_plan", "insurance_case", "risk_policy", "audit_event")
        ]

    for i, (user, method, path, code, scope) in enumerate(ACCESS, 1):
        start = time.monotonic()
        if scope == "revoked":
            uid = stand.request(user, "GET", "/auth/me").json()["id"]
            stand.request("admin", "PATCH", f"/users/{uid}/roles", dict(roles=["ROLE_OPERATIONS_MANAGEMENT"]))
        before = snapshot()
        # Spring parses the JSON body before @PreAuthorize runs. Send a valid command.
        body = {} if method != "GET" else None
        if path.endswith("/launch"):
            body = dict(confirmWarning=True, reason="QA")
        if path == "/risk-policy":
            body = dict(
                version="denied",
                warningThreshold=50,
                blockThreshold=75,
                formulaDescription="QA",
                changeReason="QA",
                validatedScenarios="normal",
                choamImpact="none",
            )
        r = stand.request(
            None if user == "anonymous" else user,
            method,
            path.format(id=mid),
            body,
            check=False,
        )
        same = before == snapshot()
        if scope == "revoked":
            stand.request("admin", "PATCH", f"/users/{uid}/roles", dict(roles=["ROLE_HARVESTER_CREW"]))
        data = r.json()
        if code != 200:
            valid = (
                isinstance(data, dict)
                and set(data) <= {"message", "status", "action", "timestamp"}
                and data.get("status") == code
            )
        elif scope == "self":
            valid = (
                data["login"] == user and bool(data["roles"]) and "password" not in data and "token" not in data
            )
        elif scope == "global":
            valid = isinstance(data, list) and bool(data) and all("action" in event for event in data)
        elif scope == "empty":
            valid = not any(data[x] for x in ("openInsuranceCases", "openIncidents", "totalMissions")) and all(
                data[x] is None for x in ("slaCompliancePercent", "averageReactionSeconds")
            )
        else:
            valid = data.get("missionId") == mid and data.get("acknowledgedBy") == "crew1"
        suite.record(
            f"rbac.{i:02}",
            dict(http_code=r.status_code, fields_ok=valid, unchanged=same),
            dict(err_access_n=int(r.status_code != code), err_data_n=int(not valid) + int(not same)),
            1000 * (time.monotonic() - start),
        )

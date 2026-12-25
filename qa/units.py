"""Independent expectations for parameterized JUnit service tests."""

import csv
import re
from xml.etree import ElementTree

# The state column is the ordered sequence of business events written via AuditService.
EVENTS = {
    "Auth": dict(bootstrap=[""] * 6, create="USER_CREATED", denied="", login=""),
    "Telemetry": dict(
        receive=["TELEMETRY_RECEIVED", "MISSION_MONITORING_PRIORITY_RAISED,TELEMETRY_RECEIVED"] * 2
        + ["TELEMETRY_RECEIVED"],
        duplicate="",
        invalid=[""] * 4,
    ),
    "Insurance": dict(
        reject="INSURANCE_RECALCULATION_REJECTED",
        premium=["INSURANCE_RECALCULATED"] * 2,
        open="INSURANCE_CASE_OPENED",
        close="INSURANCE_CASE_CLOSED",
        terms="INSURANCE_TERMS_UPDATED",
        missing="INSURANCE_CASE_WAITING_FOR_DATA",
        forbidden=[""] * 2,
    ),
    "Mission": dict(
        editDraft="MISSION_UPDATED",
        missingReport="",
        cancel="MISSION_RISK_CANCELLED",
        launch=["MISSION_LAUNCHED"] * 2 + [""] * 4,
        report="MISSION_REPORT_SUBMITTED",
        close=["MISSION_CLOSED"] * 3,
        draft=["MISSION_CREATED"] * 2,
        recordRisk="",
        acknowledge="MISSION_PLAN_ACKNOWLEDGED",
        incompleteReport="",
    ),
    "Risk": dict(
        boundary=[""] * 6,
        assess="RISK_ASSESSED",
        updatePolicy="RISK_POLICY_UPDATED",
        incomplete="",
        stale="RISK_MARKED_STALE",
    ),
    "Security": dict(
        noAcknowledgement="",
        failure="EVACUATION_DELIVERY_FAILED",
        delivered="EVACUATION_DELIVERED",
        ack=["", "EVACUATION_ACKNOWLEDGED", "", "", ""],
        alarm="ALARM_RECEIVED,INCIDENT_CREATED",
        close="INCIDENT_CLOSED",
        evacuate="EVACUATION_COMMAND_CREATED,EVACUATION_COMMAND_SENT",
        classify=["INCIDENT_CLASSIFIED", "INCIDENT_SLA_BREACHED,INCIDENT_CLASSIFIED", "INCIDENT_CLASSIFIED"],
    ),
    "Simulation": dict(scenario=[""] * 3),
}
COVER = "covered_n lines_n branches_hit_n branches_n".split()


def plan(add):
    for service, methods in EVENTS.items():
        for name, actions in methods.items():
            for n, events in enumerate(actions if isinstance(actions, list) else [actions], 1):
                key = f"{service}.{name}.{n}"
                add(
                    key,
                    2,
                    {"Auth": "common", "Telemetry": "harvester"}.get(service, service.lower()),
                    "NFR52 / §5.2.2",
                    {"class": service + "UnitTests", "method": name, "variant": str(n), "dataset_id": key},
                    dict(
                        outcome="PASS",
                        state=events or "NO_AUDIT",
                        writes_n=len(events.split(",")) if events else 0,
                    ),
                    COVER if key == "Risk.assess.1" else [],
                )


def collect(target, record):
    with (target / "site/jacoco/jacoco.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if r["PACKAGE"].endswith(".service")]

    def total(column):
        return sum(int(r[column]) for r in rows)

    hit, branches = total("LINE_COVERED"), total("BRANCH_COVERED")
    coverage = dict(
        covered_n=hit,
        lines_n=hit + total("LINE_MISSED"),
        branches_hit_n=branches,
        branches_n=branches + total("BRANCH_MISSED"),
    )
    for file in sorted((target / "surefire-reports").glob("TEST-*UnitTests.xml")):
        for case in ElementTree.parse(file).iter("testcase"):
            service = case.get("classname").split(".")[-1].removesuffix("UnitTests")
            name = case.get("name")
            number = re.search(r"\[(\d+)\]$", name)
            key = f"{service}.{name.split('(')[0]}.{number[1] if number else 1}"
            match = re.search(r"HSMS-AUDIT (\d+) ([^\n]*)", case.findtext("system-out", ""))
            state = {"state": match[2].strip() or "NO_AUDIT", "writes_n": int(match[1])} if match else {}
            failed = any(case.find(t) is not None for t in ("error", "failure", "skipped"))
            record(
                key,
                dict(outcome="FAIL" if failed else "PASS", **state),
                coverage if key == "Risk.assess.1" else {},
                float(case.get("time")) * 1000,
            )

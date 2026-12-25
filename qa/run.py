"""Execute a predeclared plan in a fresh Docker database. No external HSMS endpoint accepted."""

import argparse
import gzip
import hashlib
import os
import platform
import shutil
import subprocess as sp
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree

import requests

import access
import browser
import database
import deadlines
import load
import report
import units
from stand import ROOT, TARGET, Stand


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def fingerprint():
    digest = hashlib.sha256()
    for path in sorted(
        f
        for base in ("react/src", "hsms/src", "qa")
        for f in (ROOT / base).rglob("*")
        if f.is_file() and "__pycache__" not in f.parts and not f.name.startswith(".")
    ):
        digest.update(str(path.relative_to(ROOT)).encode() + b"\0" + path.read_bytes())
    for name in (
        "hsms/pom.xml",
        "react/package-lock.json",
        "react/package.json",
        "react/index.html",
        "react/vite.config.js",
    ):
        digest.update((ROOT / name).read_bytes())
    return digest.hexdigest()


class Suite:
    def __init__(self, out):
        self.out = out
        self.out.mkdir(parents=True, exist_ok=True)
        self.file = out / "run.json"
        if self.file.exists():
            raise FileExistsError("Задайте новый каталог результатов через --out")
        self.key = utc().replace(":", "").replace("-", "").split(".")[0] + "Z"
        self.tmp = ROOT / "output/qa" / self.key
        self.tmp.mkdir(mode=0o700, parents=True)
        self.run = dict(
            schema_version=1,
            run_id=self.key,
            build="sha256:" + fingerprint(),
            environment=(
                f"{platform.system()} {platform.machine()}, {os.cpu_count()} логических CPU, {load.memory()} МиБ. "
                "Локальные JAR и Tomcat 11, Java 17, Docker PostgreSQL 18.3, Chrome, JMeter 5.6.3."
            ),
            start_utc=utc(),
            end_utc=utc(),
            plan=[],
            results=[],
        )
        self.index = {}
        for module in (units, database, deadlines, browser, load, access):
            module.plan(self.add)
        self.add(
            "restart",
            10,
            "common",
            "NFR18–19, NFR27–28",
            dict(component="JAR", failure="SIGKILL", snapshot_id="pre-kill", probe="actuator/health/readiness"),
            dict(auto_restart=True, ready=True),
        )
        for mode, artifact, runtime in [("local", "JAR", "embedded"), ("helios-local", "WAR", "Tomcat 11")]:
            self.add(
                "config." + mode,
                11,
                "common",
                "SAD §8 / §5.2.11",
                dict(
                    profile=mode,
                    artifact=artifact,
                    runtime=runtime,
                    key="HSMS_TOKEN_SECRET",
                    source="env",
                    variant="loopback",
                ),
                dict(outcome="UP", java_version="17", db_version="18.3"),
            )
        self.flush()
        print("Plan", len(self.index), self.file, flush=True)

    def add(self, key, kind, module, req, params, expected, required=None):
        if key in self.index:
            raise ValueError(key)
        c = dict(
            check_id=key,
            type_id="5.2." + str(kind),
            module=module,
            requirement_id=req,
            params=params,
            expected=expected,
            required=required or [],
        )
        self.index[key] = c
        self.run["plan"].append(c)

    def params(self, key):
        return self.index[key]["params"]

    def flush(self):
        self.run["end_utc"] = utc()
        report.write(self.file, self.run)

    def record(self, key, actual, metrics, ms, evidence=None):
        row = dict(check_id=key, attempt=1, actual=actual, metrics=metrics, elapsed_ms=ms)
        if evidence:
            row["evidence"] = evidence
        self.run["results"].append(row)
        self.flush()
        assessed = report.assess(self.index[key], row)
        if assessed["status"] != "PASS":
            print(key, assessed["status"], assessed["reasons"], flush=True)

    def perform(self, key, func, *args):
        t = time.monotonic()
        try:
            a, m = func(*args)
        except Exception as error:
            traceback.print_exc()
            self.run["results"].append(dict(check_id=key, attempt=1, error_code=type(error).__name__))
            self.flush()
            return False
        self.record(key, a, m, (time.monotonic() - t) * 1000)
        return True

    def build(self):
        def command(where, *args):
            print(*args, flush=True)
            with (self.tmp / "build.log").open("a") as log:
                sp.run(args, cwd=ROOT / where, stdout=log, stderr=sp.STDOUT, check=True)

        command(".", os.sys.executable, "-m", "unittest", "discover", "-s", "qa")
        command("hsms", "./mvnw", "-B", "clean", "verify", "-Dtest=*UnitTests")
        units.collect(TARGET, self.record)
        shutil.copyfile(TARGET / "site/jacoco/jacoco.csv", self.out / "coverage.csv")
        command("hsms", "./mvnw", "-B", "verify", "pmd:check", "spotbugs:check")
        tests = []
        for file in sorted((TARGET / "surefire-reports").glob("TEST-*.xml")):
            for case in ElementTree.parse(file).iter("testcase"):
                tests.append(
                    dict(
                        suite=case.get("classname"),
                        method=case.get("name"),
                        elapsed_s=float(case.get("time")),
                        status="FAIL"
                        if any(case.find(t) is not None for t in ("error", "failure", "skipped"))
                        else "PASS",
                    )
                )
        report.write(self.out / "junit.json", tests)
        command("hsms", "./mvnw", "-B", "-Phelios", "package", "-DskipTests")
        command("react", "npm", "run", "lint")
        command("react", "npm", "run", "build")
        with (self.tmp / "build.log").open("a") as log:
            sp.run(
                ["npm", "run", "build", "--", "--outDir", self.tmp / "helios"],
                cwd=ROOT / "react",
                stdout=log,
                stderr=sp.STDOUT,
                env=dict(os.environ, HSMS_WEB_BASE="/~s338960/hsms/", VITE_API_BASE_URL="/hsms/api/v1"),
                check=True,
            )
        access.scans(self)

    def functional(self, stand):
        chrome = browser.Browser(stand.ui, self.tmp, stand.db)
        try:
            self.run["environment"] += " Chrome " + chrome.d.capabilities["browserVersion"] + "."
            if not self.perform("cycle.main", chrome.cycle):
                raise RuntimeError("Не завершён основной цикл")
            for role in browser.ROLES:
                for w, h in browser.SIZES:
                    self.perform(f"ui.{role}.{w}", chrome.check_screen, role, w, h)
            if not self.perform("cycle.cancel", chrome.cancellation, stand):
                raise RuntimeError("Не завершена риск-отмена")
        finally:
            chrome.d.save_screenshot(str(self.tmp / "last.png"))
            chrome.close()

    def execute(self):
        stand = Stand(self.tmp)
        try:
            self.build()
            stand.start_db()
            stand.start()
            self.perform("config.local", stand.configuration)
            self.perform("config.helios-local", stand.configuration, True)
            spec = requests.get(stand.base + "/v3/api-docs", timeout=15).json()
            spec["servers"] = [dict(url="http://localhost:8177", description="Default local backend")]
            report.write(self.out / "hsms-openapi.json", spec)
            self.functional(stand)
            database.integrity(stand.db, self.record)
            mid = stand.db.execute("select id from mission where status='CLOSED'").fetchone()[0]
            access.check(self, stand, mid)
            mid = stand.mission()
            deadlines.check(self, stand, mid)
            for stage in load.STAGES:
                if stage[1] == "archive":
                    self.perform("restart", stand.recovery)
                    database.volume(self, stand)
                load.execute(self, stand, mid, stage)
                jtl = self.tmp / stage[1] / "samples.jtl"
                with gzip.open(self.out / (stage[1] + ".jtl.gz"), "wb") as f:
                    f.write(jtl.read_bytes())
            if self.run["build"] != "sha256:" + fingerprint():
                raise RuntimeError("Исходные файлы изменились во время прогона")
        finally:
            self.flush()
            print(report.save(self.file), flush=True)
            stand.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    suite = Suite(parser.parse_args().out.resolve())
    suite.execute()
    if report.save(suite.file)["status"] != "PASS":
        raise SystemExit(1)

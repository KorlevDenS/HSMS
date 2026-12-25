"""Supervised loopback-only QA environment, always with a new disposable PostgreSQL."""

import os
import secrets
import shutil
import socket
import subprocess as sp
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg
import requests

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "hsms/target"


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_ready(url, seconds=65):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if requests.get(url, timeout=2).status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(0.15)
    raise RuntimeError(f"Нет готовности {url}")


def stop(p):
    if p and p.poll() is None:
        p.terminate()
        try:
            p.wait(timeout=10)
        except sp.TimeoutExpired:
            p.kill()
            p.wait()


def millis():
    return time.monotonic_ns() // 1000000


class Stand:
    root = ROOT

    def __init__(self, tmp):
        self.tmp = tmp
        self.apiport = port()
        self.base = f"http://127.0.0.1:{self.apiport}"
        self.uiport = port()
        self.ui = f"http://127.0.0.1:{self.uiport}"
        self.env = dict(
            os.environ,
            HSMS_ALLOWED_ORIGINS=self.ui,
            SERVER_PORT=str(self.apiport),
            SERVER_ADDRESS="127.0.0.1",
            POSTGRES_USER="hsms",
            POSTGRES_PASSWORD=secrets.token_hex(16),
            HSMS_TOKEN_SECRET=secrets.token_hex(32),
            HSMS_REQUIRE_HTTPS="false",
            HSMS_SSL_ENABLED="false",
        )
        self.db = self.proc = self.vite = self.container = self.thread = None
        self.exiting = threading.Event()
        self.started = []
        self.tokens = {}

    def start_db(self):
        self.container = sp.check_output(
            [
                "docker",
                "run",
                "--rm",
                "-d",
                "-p",
                "127.0.0.1::5432",
                "-e",
                "POSTGRES_DB=hsms",
                "-e",
                "POSTGRES_USER",
                "-e",
                "POSTGRES_PASSWORD",
                "postgres:18.3",
            ],
            env=self.env,
            text=True,
        ).strip()
        dbport = sp.check_output(["docker", "port", self.container, "5432/tcp"], text=True).strip().split(":")[-1]
        self.env["JDBC_DATABASE_URL"] = f"jdbc:postgresql://localhost:{dbport}/hsms"
        self.conn = dict(
            host="127.0.0.1", port=dbport, user="hsms", password=self.env["POSTGRES_PASSWORD"], dbname="hsms"
        )
        for _ in range(75):
            try:
                self.db = psycopg.connect(**self.conn, autocommit=True)
                return
            except psycopg.OperationalError:
                time.sleep(0.25)
        raise RuntimeError("PostgreSQL не запущен")

    def supervise(self):
        jar = next(TARGET.glob("backend-*.jar"))
        with (self.tmp / "server.log").open("w") as log:
            while not self.exiting.is_set() and len(self.started) < 3:
                start = millis()
                self.proc = sp.Popen(
                    [self.env["JAVA_HOME"] + "/bin/java", "-jar", str(jar)],
                    env=self.env,
                    cwd=self.tmp,
                    stdout=log,
                    stderr=sp.STDOUT,
                )
                self.started.append(start)
                self.proc.wait()

    def start(self):
        self.thread = threading.Thread(target=self.supervise, daemon=True)
        self.thread.start()
        self.probe = self.base + "/actuator/health/readiness"
        wait_ready(self.probe)
        with (self.tmp / "vite.log").open("w") as log:
            self.vite = sp.Popen(
                [
                    "node_modules/.bin/vite",
                    "preview",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(self.uiport),
                    "--strictPort",
                ],
                cwd=ROOT / "react",
                env=dict(os.environ, HSMS_PROXY=self.base),
                stdout=log,
                stderr=sp.STDOUT,
            )
        wait_ready(self.ui)

    def close(self):
        self.exiting.set()
        stop(self.vite)
        stop(self.proc)
        if self.thread:
            self.thread.join(10)
        if self.db:
            self.db.close()
        if self.container:
            sp.run(["docker", "stop", "-t", "3", self.container], stdout=sp.DEVNULL, check=True)

    def rss(self):
        return int(sp.check_output(["ps", "-p", str(self.proc.pid), "-o", "rss="])) / 1024

    def token(self, user):
        if user not in self.tokens:
            self.tokens[user] = self.request(
                None, "POST", "/auth/login", dict(login=user, password="hsms123")
            ).json()["token"]
        return self.tokens[user]

    def request(self, user, method, path, body=None, check=True):
        headers = {"Authorization": "Bearer " + self.token(user)} if user else {}
        r = requests.request(method, self.base + "/api/v1" + path, json=body, headers=headers, timeout=15)
        if check:
            r.raise_for_status()
        return r

    def policy(self, version, warning, block):
        self.request(
            "admin",
            "PATCH",
            "/risk-policy",
            dict(
                version=version,
                warningThreshold=warning,
                blockThreshold=block,
                formulaDescription="QA thresholds",
                changeReason="Проверка смены порогов",
                validatedScenarios="normal, blocking",
                choamImpact="Check that the original risk snapshot survives a retry",
            ),
        )

    def mission(self, resource=1, launch=True):
        now = datetime.now(timezone.utc)
        data = dict(
            title="Нагрузочный рейс",
            zoneId=1,
            harvesterId=resource,
            crewId=resource,
            plannedStart=(now + timedelta(hours=1)).isoformat(),
            plannedEnd=(now + timedelta(hours=5)).isoformat(),
            route=[dict(seqNo=1, lat=24.4, lon=54.1), dict(seqNo=2, lat=24.5, lon=54.3)],
        )
        if resource == 3:
            # The third seeded harvester is under maintenance. Keep it unavailable.
            spare = dict(name="QA HV-50", type="LIGHT", status="READY", noiseLevel=0.2, capacity=90)
            data["harvesterId"] = self.request("dispatcher", "POST", "/harvesters", spare).json()["id"]
        mid = self.request("dispatcher", "POST", "/missions", data).json()["id"]
        path = f"/missions/{mid}"
        self.request("dispatcher", "POST", path + "/risk-assessments", {})
        if launch:
            self.request("dispatcher", "POST", path + "/launch", dict(confirmWarning=True, reason="QA"))
        return mid

    def recovery(self):
        def snapshot():
            return [
                self.db.execute("select row_to_json(t)::text from " + t + " t order by 1").fetchall()
                for t in (
                    "mission",
                    "incident",
                    "insurance_case",
                    "telemetry_event",
                    "alarm_signal",
                    "audit_event",
                )
            ]

        before = snapshot()
        uncommitted = psycopg.connect(**self.conn)
        uncommitted.execute("UPDATE mission SET title='QA uncommitted' WHERE status='ACTIVE'")
        failure = millis()
        previous = len(self.started)
        self.proc.kill()
        uncommitted.close()
        while len(self.started) == previous and millis() - failure < 5000:
            time.sleep(0.02)
        wait_ready(self.probe)
        ready = millis()
        after = snapshot()
        diff = [len(set(a) ^ set(b)) for a, b in zip(before, after)]

        def present(table, condition):
            return self.db.execute(f"select count(*) from {table} where {condition}").fetchone()[0]

        return dict(auto_restart=len(self.started) == previous + 1, ready=True), dict(
            failure_ms=failure,
            started_ms=self.started[-1],
            ready_ms=ready,
            err_commits_n=sum(diff[3:]),
            err_rollback_n=present("mission", "title='QA uncommitted'"),
            err_mission_n=diff[0] + int(not present("mission", "status='ACTIVE'")),
            err_incident_n=diff[1] + int(not present("incident", "status<>'CLOSED'")),
            err_insurance_n=diff[2] + int(not present("insurance_case", "status<>'CLOSED'")),
        )

    def configuration(self, war=False):
        runtime = sp.check_output(
            [self.env["JAVA_HOME"] + "/bin/java", "-version"], stderr=sp.STDOUT, text=True
        ).split('"')[1]
        version = self.db.execute("show server_version").fetchone()[0].split()[0]
        p = None
        try:
            if war:
                base = self.tmp / "tomcat"
                home = Path(self.env["CATALINA_HOME"])
                shutil.copytree(home / "conf", base / "conf")
                for d in ["logs", "work", "temp", "webapps"]:
                    (base / d).mkdir()
                http = port()
                xml = base / "conf/server.xml"
                xml.write_text(
                    xml.read_text()
                    .replace('port="8005"', 'port="-1"')
                    .replace('port="8080"', f'port="{http}" address="127.0.0.1"')
                )
                shutil.copyfile(TARGET / "hsms.war", base / "webapps/hsms.war")
                with (base / "console.log").open("w") as log:
                    p = sp.Popen(
                        [str(home / "bin/catalina.sh"), "run"],
                        cwd=base,
                        env=dict(self.env, CATALINA_BASE=str(base)),
                        stdout=log,
                        stderr=sp.STDOUT,
                    )
                url = f"http://127.0.0.1:{http}/hsms"
            else:
                url = self.base
            wait_ready(url + "/actuator/health")
            api = url + "/api/v1"
            r = requests.post(api + "/auth/login", json=dict(login="dispatcher", password="hsms123"), timeout=10)
            r.raise_for_status()
            headers = {"Authorization": "Bearer " + r.json()["token"]}
            errors = int(
                requests.get(api + "/auth/me", headers=headers, timeout=5).json()["login"] != "dispatcher"
            )
            with requests.get(api + "/incidents/stream", headers=headers, timeout=5, stream=True) as response:
                errors += int(
                    "text/event-stream" not in response.headers.get("Content-Type", "")
                    or b"CONNECTED" not in next(response.iter_lines(chunk_size=1))
                )
            if war:
                errors += int("/~s338960/hsms/assets/" not in (self.tmp / "helios/index.html").read_text())
                errors += int(
                    not any("/hsms/api/v1" in f.read_text() for f in (self.tmp / "helios/assets").glob("*.js"))
                )
            else:
                errors += int(
                    requests.get(self.ui + "/api/v1/auth/me", headers=headers, timeout=5).status_code != 200
                )
            versions = self.db.execute(
                "select version from flyway_schema_history where success order by installed_rank"
            ).fetchall()
            return dict(outcome="UP", java_version=runtime.split(".")[0], db_version=version), dict(
                err_version_n=int(not runtime.startswith("17.") or version != "18.3"),
                err_config_n=int(not self.env["HSMS_TOKEN_SECRET"]),
                err_route_n=errors,
                err_migration_n=int(versions != [(str(i),) for i in range(1, 13)]),
            )
        finally:
            stop(p)

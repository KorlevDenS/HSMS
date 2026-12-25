"""Exercise the packaged compose stack in an isolated project, never a user's running deployment."""

import argparse
import json
import os
import secrets
import shutil
import socket
import subprocess as sp
import tempfile
import time
from pathlib import Path

import requests


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def verify(origin):
    with tempfile.TemporaryDirectory(prefix="hsms-accept-") as directory:
        root = Path(directory)
        for name in ["Caddyfile", "compose.yaml", "demo.sh", "hsms.jar"]:
            shutil.copyfile(origin / name, root / name)
        for name in ["dist", "grafana", "prometheus"]:
            shutil.copytree(origin / name, root / name)
        ports = [free_port() for _ in range(3)]
        env = dict(
            os.environ,
            COMPOSE_PROJECT_NAME="hsms_smoke_" + secrets.token_hex(8),
            HSMS_DEMO_PORT=str(ports[0]),
            DEMO_PROMETHEUS_PORT=str(ports[1]),
            DEMO_GRAFANA_PORT=str(ports[2]),
        )
        for key in (
            "COMPOSE_FILE",
            "COMPOSE_ENV_FILES",
            "DB_PASSWORD",
            "TOKEN_SECRET",
            "MONITOR_PASSWORD",
        ):
            env.pop(key, None)

        def compose(*args):
            return sp.check_output(
                ["docker", "compose", "--profile", "monitoring", *args],
                cwd=root,
                env=env,
                text=True,
            ).strip()

        try:
            sp.run(["sh", "demo.sh", "monitoring"], cwd=root, env=env, check=True)
            compose("cp", "web:/data/caddy/pki/authorities/local/root.crt", "root.crt")
            s = requests.Session()
            s.verify = str(root / "root.crt")
            url = f"https://localhost:{ports[0]}"

            def get(path):
                response = s.get(url + path, timeout=4)
                response.raise_for_status()
                return response

            def post(path, body):
                response = s.post(url + "/api/v1" + path, json=body, timeout=8)
                response.raise_for_status()
                return response.json()

            def prom():
                for _ in range(20):
                    result = requests.get(
                        f"http://127.0.0.1:{ports[1]}/api/v1/query",
                        params={"query": 'up{job="spring"}'},
                        timeout=4,
                    ).json()["data"]["result"]
                    if result and result[0]["value"][1] == "1":
                        return True
                    time.sleep(1)
                return False

            def grafana(path):
                key = next(
                    line.split("=", 1)[1]
                    for line in (root / ".env").read_text().splitlines()
                    if line.startswith("MONITOR_PASSWORD=")
                )
                r = requests.get(
                    f"http://127.0.0.1:{ports[2]}/api/" + path,
                    auth=("admin", key),
                    timeout=6,
                )
                r.raise_for_status()
                return r.json()

            d = dict(
                signal="SIGTERM",
                ui_tls=get("/").status_code,
                readiness=get("/actuator/health/readiness").json()["status"],
                grafana=grafana("health")["version"],
                dashboards=[i["title"] for i in grafana("search?type=dash-db")],
                prometheus_up=prom(),
            )
            s.headers["Authorization"] = (
                "Bearer "
                + post("/auth/login", dict(login="admin", password="hsms123"))["token"]
            )
            d["authenticated"] = get("/api/v1/auth/me").json()["login"] == "admin"
            d["bootstrap"] = get("/api/v1/bootstrap").status_code
            with s.get(url + "/api/v1/incidents/stream", stream=True, timeout=5) as r:
                d["sse"] = next(r.iter_lines(chunk_size=1)).decode()
            mid = post("/missions", dict(title="QA docker"))["id"]
            d["initial_state"] = get("/api/v1/missions/" + str(mid)).json()["status"]
            container = compose("ps", "-q", "spring")

            def count():
                return int(
                    sp.check_output(
                        ["docker", "inspect", "-f", "{{.RestartCount}}", container]
                    )
                )

            before = count()
            t = time.monotonic()
            compose("exec", "-T", "spring", "sh", "-c", "kill -TERM 1")
            while time.monotonic() - t < 65:
                try:
                    time.sleep(0.25)
                    if (
                        get("/actuator/health/readiness").json()["status"] == "UP"
                        and count() > before
                    ):
                        break
                except requests.RequestException:
                    pass
            d["recovery_s"] = round(time.monotonic() - t, 3)
            d["automatic_restarts"] = count() - before
            d["restored_state"] = get("/api/v1/missions/" + str(mid)).json()["status"]
            d["prometheus_after_restart"] = prom()
            if not (
                d["prometheus_up"]
                and d["prometheus_after_restart"]
                and d["automatic_restarts"] == 1
                and d["recovery_s"] <= 60
                and d["authenticated"]
                and d["readiness"] == "UP"
                and d["sse"] == "event:CONNECTED"
                and d["initial_state"] == d["restored_state"] == "DRAFT"
                and "HSMS Domain Operations" in d["dashboards"]
            ):
                raise RuntimeError(d)
            return d
        finally:
            compose("down", "-v")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("demo", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with args.out.open("x") as out:
        json.dump(verify(args.demo), out, indent=2, ensure_ascii=False)
        out.write("\n")

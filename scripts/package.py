"""Package the verified sources, evidence and binaries without credentials or runtime data."""

import argparse
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "qa"))
from run import fingerprint  # noqa: E402


def copy(source, dest):
    if source.is_dir():
        shutil.copytree(
            source,
            dest,
            ignore=shutil.ignore_patterns(
                ".DS_Store",
                ".env",
                "*.env",
                ".idea",
                "__pycache__",
                "node_modules",
                "target",
                "*.log",
            ),
        )
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)


def package(out):
    evidence = ROOT / "docs/results"
    doc = json.loads((evidence / "report.json").read_text())
    if (
        doc["run"]["build"] != "sha256:" + fingerprint()
        or doc["total"]["status"] != "PASS"
    ):
        raise ValueError("Для сборки нужны согласованные исходники и успешный отчёт")
    tmp = ROOT / "output/qa" / doc["run"]["run_id"]
    out.mkdir(exist_ok=True, parents=True)
    release = out / "HSMS"
    release.mkdir()
    for item in (
        "README.md",
        "docs",
        "openapi",
        "qa",
        "scripts",
        "deployment/freebsd",
        "deployment/demo",
        "caddy",
        "grafana",
        "prometheus",
        "docker-compose.yml",
        ".gitignore",
        "hsms/src",
        "hsms/.gitignore",
        "hsms/.gitattributes",
        "hsms/.mvn",
        "hsms/mvnw",
        "hsms/mvnw.cmd",
        "hsms/pom.xml",
        "hsms/Dockerfile",
        "hsms/spotbugs-exclude.xml",
        "react/src",
        "react/package-lock.json",
        "react/package.json",
        "react/vite.config.js",
        "react/index.html",
        "react/Dockerfile",
        "react/.dockerignore",
        "react/eslint.config.js",
    ):
        source = ROOT / item
        copy(source, release / item)
    demo = release / "deployment/demo"
    copy(next((ROOT / "hsms/target").glob("backend-*.jar")), demo / "hsms.jar")
    copy(ROOT / "react/dist", demo / "dist")
    for folder in ("grafana", "prometheus"):
        copy(ROOT / folder, demo / folder)
    copy(ROOT / "hsms/target/hsms.war", release / "helios/hsms.war")
    copy(tmp / "helios", release / "helios/dist")
    files = sorted(p for p in release.rglob("*") if p.is_file())
    manifest = release / "SHA256SUMS"
    manifest.write_text(
        "".join(
            f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(release)}\n"
            for p in files
        )
    )
    archive = out / "HSMS.zip"
    with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED) as z:
        for path in [*files, manifest]:
            z.write(path, path.relative_to(out))
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:
            raise OSError("Повреждён ZIP")
    print(archive)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    package(parser.parse_args().out.resolve())

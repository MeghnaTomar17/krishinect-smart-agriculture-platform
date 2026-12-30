"""Check scanned source-only release image isolation, without DB or network access.

This is evidence preparation, not a vulnerability exception or deployment gate pass.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "infrastructure/production/residual-security-review.json"
PAYLOADS = {"provenance.txt", "summary.tsv", "krishinect-backend.json", "krishinect-web.json"}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tuple_key(kind: str, item: dict) -> tuple:
    return (kind, item["VulnerabilityID"], item["PkgName"], item["InstalledVersion"],
            item["Severity"], item["Status"], item.get("FixedVersion") or "")


def audit_reports(directory: Path) -> dict:
    hashes = {}
    for line in (directory / "SHA256SUMS").read_text().splitlines():
        expected, name = line.split()
        if name not in PAYLOADS | {"runtime-preflight.json"} or name in hashes or not re.fullmatch(r"[0-9a-f]{64}", expected):
            raise ValueError("Unexpected scan checksum entry")
        if digest(directory / name) != expected:
            raise ValueError("Scan checksum mismatch")
        hashes[name] = expected
    if not PAYLOADS <= hashes.keys():
        raise ValueError("Incomplete scan evidence")
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    if review["state"] != "DRAFT_NOT_APPROVED":
        raise ValueError("Expected unapproved review register")
    reviewed = {("debian", x["cve"], x["package"], x["installed"],
                 x["severity"], x["status"], x["fixed_version"]) for x in review["findings"]}
    if len(reviewed) != 69:
        raise ValueError("Residual inventory changed")
    reports = {}
    actual = set()
    packages = {}
    provenance = (directory / "provenance.txt").read_text()
    source = re.search(r"(?m)^source_sha=([0-9a-f]{40})$", provenance)
    if not source:
        raise ValueError("Missing source revision")
    for name in ("backend", "web"):
        tag = f"krishinect-{name}:scan"
        data = json.loads((directory / f"krishinect-{name}.json").read_text())
        image_id = data["Metadata"]["ImageID"]
        if (data["ArtifactName"] != tag or not data["Results"] or
                not re.fullmatch(r"sha256:[0-9a-f]{64}", image_id) or
                not re.search(rf"(?m)^{re.escape(tag)} {image_id} [0-9]+$", provenance)):
            raise ValueError("Image identity mismatch")
        reports[name] = {"id": image_id, "high": 0, "critical": 0}
        for result in data["Results"]:
            for item in result.get("Vulnerabilities") or []:
                severity = item["Severity"].lower()
                if severity not in ("high", "critical"):
                    raise ValueError("Unexpected scan severity")
                reports[name][severity] += 1
                key = tuple_key(result["Type"], item)
                if name != "backend":
                    key = ("web:" + key[0], *key[1:])
                actual.add(key)
                if name == "backend" and result["Type"] == "debian":
                    package, version = item["PkgName"], item["InstalledVersion"]
                    if package in packages and packages[package] != version:
                        raise ValueError("Conflicting installed package versions")
                    packages[package] = version
    summary = (directory / "summary.tsv").read_text().splitlines()
    expected_summary = ["image\tHIGH\tCRITICAL"] + [
        f"krishinect-{n}\t{reports[n]['high']}\t{reports[n]['critical']}" for n in ("backend", "web")]
    if summary != expected_summary or len(actual) != sum(r["high"] + r["critical"] for r in reports.values()):
        raise ValueError("Scan inventory mismatch or repeated finding identity")
    return {"source_sha": source.group(1), "images": reports,
            "scan_hashes": {name: hashes[name] for name in sorted(PAYLOADS)},
            "review_sha256": digest(REVIEW), "expected_packages": packages,
            "new_or_changed_findings": [list(x) for x in sorted(actual - reviewed)],
            "absent_previous_findings": [list(x) for x in sorted(reviewed - actual)]}


# Run within the immutable image, never start the application or contact a provider.
PROBE = r'''
import importlib.metadata
import json
import locale
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import io

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

status = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
require(os.getuid() == os.getgid() == 10001, "Unexpected runtime UID/GID")
caps = {name: int(status[name].strip(), 16) for name in ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb")}
require(not any(caps.values()) and status["NoNewPrivs"].strip() == "1", "Privilege contract failed")
require(os.statvfs("/").f_flag & os.ST_RDONLY, "Root filesystem is not read-only")
flags = os.statvfs("/tmp").f_flag
require(all(flags & flag for flag in (os.ST_NOSUID, os.ST_NODEV, os.ST_NOEXEC)), "Temporary mount flags missing")
with tempfile.TemporaryFile() as f:
    f.write(b"isolated")
    f.seek(0)
    require(f.read() == b"isolated", "Temporary storage not writable")
locales = subprocess.check_output(["locale", "-a"], text=True, timeout=10).splitlines()
require(locale.getpreferredencoding(False).lower() == "utf-8" and
        locale.setlocale(locale.LC_CTYPE) in ("C.UTF-8", "C.utf8") and
        set(locales) <= {"C", "C.utf8", "C.UTF-8", "POSIX"}, "Unexpected locale inventory")
daemon_paths = {name: bool(shutil.which(name) or any(
    Path(base, name).exists() for base in ("/usr/sbin", "/usr/bin", "/usr/lib/systemd", "/lib/systemd")))
    for name in ("krb5kdc", "kadmind", "systemd-homed")}
require(not any(daemon_paths.values()), "Unexpected daemon binary")
packages = {name: subprocess.check_output(["dpkg-query", "-W", "-f=${Version}", name],
            text=True, timeout=10).strip() for name in EXPECTED_PACKAGES}
require(packages == EXPECTED_PACKAGES, "Installed package versions differ from scan")
versions = {name: importlib.metadata.version(name) for name in ("PyJWT", "Pillow", "asyncpg")}
from PIL import Image
import jwt
import asyncpg
buf = io.BytesIO()
with Image.new("RGB", (2, 2)) as im:
    im.save(buf, format="PNG")
with Image.open(io.BytesIO(buf.getvalue()), formats=["PNG"]) as im:
    im.load()
    require(im.size == (2, 2), "Image decoder smoke check failed")
print(json.dumps({"uid": os.getuid(), "gid": os.getgid(), "capabilities": caps,
    "no_new_privileges": True, "root_read_only": True, "tmp_restricted_and_writable": True,
    "locale": locale.setlocale(locale.LC_CTYPE), "locale_inventory": locales,
    "daemon_binaries_present": daemon_paths, "package_versions": packages,
    "python_versions": versions, "image_decode_smoke": "PASS"}))
'''


def verify_runtime(report: dict) -> dict:
    image = report["images"]["backend"]["id"]
    inspected = subprocess.check_output(
        ["docker", "image", "inspect", "--format", "{{.Id}}|{{.Config.User}}|{{index .Config.Labels \"org.opencontainers.image.revision\"}}",
         image], text=True, timeout=20).strip()
    if inspected != f"{image}|10001:10001|{report['source_sha']}":
        raise ValueError("Local image identity, configured user or revision mismatch")
    cmd = ["docker", "run", "--rm", "-i", "--pull=never", "--network=none",
           "--user=10001:10001", "--cap-drop=ALL", "--security-opt=no-new-privileges:true",
           "--read-only", "--tmpfs=/tmp:rw,nosuid,nodev,noexec,size=256m,mode=1777",
           "--env=LANG=C.UTF-8", "--env=LC_ALL=C.UTF-8", "--env=PYTHONUTF8=1",
           "--entrypoint=python", image, "-B", "-"]
    payload = "EXPECTED_PACKAGES = " + repr(report["expected_packages"]) + "\n" + PROBE
    run = subprocess.run(cmd, input=payload, text=True, capture_output=True, timeout=90)
    if run.returncode:
        raise RuntimeError("Isolated runtime probe failed: " + run.stderr[-2000:])
    return json.loads(run.stdout)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scan-dir", required=True, type=Path)
    parser.add_argument("--evidence-only", action="store_true", help="Verify reports without Docker; not a runtime pass")
    args = parser.parse_args()
    report = audit_reports(args.scan_dir)
    report["risk_approval"] = "NOT_APPROVED"
    report["runtime"] = "NOT_RUN"
    if not args.evidence_only:
        report["runtime"] = verify_runtime(report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

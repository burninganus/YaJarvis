#!/usr/bin/env python3
"""Check a trusted local Midi build and rehearse rollback without a speaker."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time
import zipfile


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def rehearse(supervisor, scenario):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        runtime = root / "run"
        current = root / "jarvisd"
        candidate = root / "jarvisd.next-rust"
        marker = root / "update-rust.json"
        previous = root / "jarvisd.prev-rust"
        failed = root / "update-rust.error"
        original = b"#!/bin/sh\ntouch restored\nexec sleep 30\n"
        ready = b'#!/bin/sh\nprintf "%s 1.2.3.4" "$$" > "$JARVIS_READY_PATH"\nexec sleep 30\n'
        current.write_bytes(original)
        candidate.write_bytes(b"#!/bin/sh\nexit 1\n" if scenario == "crash" else ready)
        current.chmod(0o700)
        candidate.chmod(0o700)
        sha = "0"*64 if scenario == "bad-hash" else digest(candidate.read_bytes())
        marker.write_text(json.dumps({"version": "1.2.3.4", "sha256": sha}))
        process = subprocess.Popen(["qemu-aarch64", supervisor, root, runtime], cwd=root)
        try:
            for _ in range(100):
                require(process.poll() is None, "Supervisor exited during " + scenario)
                if not marker.exists() and (scenario == "healthy" or (root / "restored").exists()):
                    break
                time.sleep(0.1)
            else:
                raise SystemExit("Timeout during " + scenario)
            if scenario == "healthy":
                require(not failed.exists() and current.read_bytes() == ready
                        and previous.read_bytes() == original, "Commit failed")
            else:
                require(failed.exists() and current.read_bytes() == original,
                        "Recovery failed during " + scenario)
            print("Supervisor OK:", scenario)
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version")
    parser.add_argument("--dir", type=Path, default=Path("build/release"))
    args = parser.parse_args()
    root = args.dir.resolve()
    checksums = {}
    for line in (root / "SHA256SUMS").read_text().splitlines():
        sha, name = line.split()
        require(name not in checksums, "Duplicate entry " + name)
        checksums[name] = sha

    def checked(name):
        data = (root / name).read_bytes()
        require(checksums.get(name) == digest(data), "Checksum failed for " + name)
        return data

    manifest = json.loads(checked("rust-builds.json"))
    require(manifest["version"] == args.version, "Wrong release version")
    core = checked("jarvisd-arm64")
    require(len(core) <= 32 << 20, "Core exceeds OTA limit")
    builds = [b for b in manifest["builds"] if b["arch"] == "arm64"]
    require(builds == [dict(arch="arm64", asset="jarvisd-arm64", modules=[], bytes=len(core))],
            "Unexpected ARM64 manifest")
    checked("station-arm64.zip")
    with zipfile.ZipFile(root / "station-arm64.zip") as archive, tempfile.TemporaryDirectory() as tmp:
        require(archive.testzip() is None and len(set(archive.namelist())) == len(archive.namelist()),
                "Invalid station archive")
        require(archive.read("jarvisd") == core, "OTA and ZIP cores differ")
        for companion in ["vqe_tap-armhf.so", "jarvis-vqe-armhf", "jarvis-bio-armhf", "jarvisd.sh"]:
            require(archive.read(companion) == checked(companion), "Companion mismatch " + companion)
        binary = Path(tmp) / "core"
        binary.write_bytes(core)
        binary.chmod(0o700)
        info = json.loads(subprocess.check_output(["qemu-aarch64", binary, "core-info"], timeout=15))
        require(info == dict(format="yajavis-rust-1", version=args.version, arch="arm64", modules=[]),
                "Core identity mismatch")
        print("Midi core OK:", info, digest(core))
        supervisor = Path(tmp) / "supervisor"
        supervisor.write_bytes(archive.read("jarvis-supervisor"))
        supervisor.chmod(0o700)
        for scenario in ("healthy", "crash", "bad-hash"):
            rehearse(supervisor, scenario)


if __name__ == "__main__":
    main()

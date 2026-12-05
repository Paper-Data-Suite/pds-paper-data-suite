"""Issue #65: provision and inspect a separate native ARM64 environment.

This is the baseline of migration qualification, not cutover approval.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.metadata as metadata
import json
import os
import secrets
import shutil
import struct
import subprocess
import sys
import sysconfig
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

CONTRACT = Path(__file__).with_name("issue65_arm64_composition.json")
REPO = Path(__file__).resolve().parents[1]
MACHINE_ARM64 = 0xAA64


def read_contract() -> dict[str, Any]:
    payload = json.loads(CONTRACT.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or payload.get("schema") != 1:
        raise ValueError("migration contract invalid")
    return payload


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def pe_machine(path: Path) -> int:
    """Read the COFF machine field without loading the image."""
    with path.open("rb") as stream:
        if stream.read(2) != b"MZ":
            raise ValueError("not a Windows PE image")
        stream.seek(0x3C)
        offset = struct.unpack("<I", stream.read(4))[0]
        stream.seek(offset)
        if stream.read(4) != b"PE\x00\x00":
            raise ValueError("invalid Windows PE signature")
        return int(struct.unpack("<H", stream.read(2))[0])


def isolated_env(home: Path, *, network: bool = False) -> dict[str, str]:
    """A synthetic application profile, not an OS security sandbox."""
    keep = {"SYSTEMROOT", "WINDIR", "PATH", "PATHEXT", "COMSPEC", "LANG"}
    env = {k: v for k, v in os.environ.items() if k.upper() in keep}
    for key in (
        "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "TMPDIR"
    ):
        env[key] = str(home)
    env.update({
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PIP_DISABLE_PIP_VERSION_CHECK": "1",
        "PIP_CONFIG_FILE": os.devnull,
        "PIP_ONLY_BINARY": ":all:",
        "NO_COLOR": "1",
    })
    if not network:
        env["PIP_NO_INDEX"] = "1"
    return env


def download_verified(url: str, target: Path, digest: str) -> None:
    """Accept only the exact pinned release bytes."""
    for attempt in range(2):
        try:
            fresh = url + "?pds65=" + secrets.token_hex(12)
            with urllib.request.urlopen(fresh, timeout=60) as response:
                data = response.read(64 * 1024 * 1024 + 1)
            break
        except OSError:
            if attempt == 1:
                raise
    if not 0 < len(data) <= 64 * 1024 * 1024:
        raise ValueError("artifact size refused")
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("artifact digest mismatch")
    target.write_bytes(data)


def wheel_url(pin: dict[str, str]) -> str:
    return (
        f"https://github.com/{pin['repository']}/releases/download/"
        f"v{pin['version']}/{pin['wheel']}"
    )


def run(
    command: list[str], *, cwd: Path, env: dict[str, str], timeout: int = 300,
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, check=False,
    )
    if result.returncode != 0:
        # Only provisioning and synthetic processes are run.
        print(result.stdout[-3000:], file=sys.stderr)
        print(result.stderr[-3000:], file=sys.stderr)
        raise RuntimeError(f"child exit {result.returncode}")
    return result


def production_receipt(
    production: Path, *, cwd: Path, env: dict[str, str],
) -> dict[str, Any]:
    # Metadata only. Never import a production PDS application.
    code = (
        "import json,sys,sysconfig,importlib.metadata as m;"
        "print(json.dumps(dict(architecture=sysconfig.get_platform(),"
        "python=sys.version.split()[0],"
        "distributions=sorted((d.metadata['Name'].lower(),d.version)"
        " for d in m.distributions()))))"
    )
    result = run(
        [str(production / "Scripts/python.exe"), "-I", "-B", "-c", code],
        cwd=cwd, env=env,
    )
    value = json.loads(result.stdout)
    if not isinstance(value, dict):
        raise ValueError("production metadata invalid")
    return value


def validate_production(receipt: dict[str, Any], contract: dict[str, Any]) -> None:
    expected = contract["production"]
    if (
        receipt["architecture"] != expected["architecture"]
        or receipt["python"] != expected["python"]
        or any(
            dict(receipt["distributions"]).get(name) != version
            for name, version in expected["distributions"].items()
        )
    ):
        raise ValueError("production composition changed; review migration pins")


def verify_candidate(contract: dict[str, Any]) -> dict[str, Any]:
    """Run inside the new installed ARM64 interpreter, not the checkout."""
    prefix = Path(sys.prefix).resolve(strict=True)
    if (
        sys.platform != "win32"
        or sysconfig.get_platform() != "win-arm64"
        or sys.version.split()[0] != contract["candidate"]["python"]
        or prefix == Path(sys.base_prefix).resolve()
        or pe_machine(Path(sys.executable)) != MACHINE_ARM64
        or not (prefix / ".pds-suite-environment.json").is_file()
    ):
        raise ValueError("native managed base identity mismatch")
    rows: dict[str, str] = {}
    for pin in contract["candidate"]["distributions"]:
        name = pin["distribution"]
        distribution = metadata.distribution(name)
        if distribution.version != pin["version"]:
            raise ValueError("candidate package version mismatch")
        module = importlib.import_module(pin["package"])
        origin = Path(str(module.__file__)).resolve(strict=True)
        if not origin.is_relative_to(prefix):
            raise ValueError("external package import")
        launcher = prefix / "Scripts" / (pin["launcher"] + ".exe")
        if not launcher.is_file():
            raise ValueError("installed launcher missing")
        rows[name] = distribution.version

    native: dict[str, str] = {}
    for name in (
        "opencv-python", "numpy", "pillow", "pypdfium2", "zxing-cpp",
        "cryptography",
    ):
        dist = metadata.distribution(name)
        binaries = [
            Path(str(dist.locate_file(member)))
            for member in dist.files or ()
            if str(member).lower().endswith((".pyd", ".dll"))
        ]
        if not binaries or any(
            not path.resolve(strict=True).is_relative_to(prefix)
            or pe_machine(path) != MACHINE_ARM64
            for path in binaries
        ):
            raise ValueError(f"non-native or missing binary payload: {name}")
        native[name] = dist.version

    # Import actual native modules after verifying binary architecture.
    for name in (
        "cv2", "numpy", "PIL.Image", "pypdfium2", "zxingcpp", "cryptography",
    ):
        imported = importlib.import_module(name)
        if not Path(str(imported.__file__)).resolve().is_relative_to(prefix):
            raise ValueError("external native module import")
    return {
        "architecture": sysconfig.get_platform(),
        "python": sys.version.split()[0],
        "distributions": rows,
        "native_dependencies": native,
        "composition": "managed_base_plus_local_extensions_candidate",
    }


def provision(
    *, production: Path, candidate: Path, launcher: Path, receipt: Path,
) -> dict[str, Any]:
    contract = read_contract()
    production = production.resolve(strict=True)
    launcher = launcher.resolve(strict=True)
    if (
        sys.platform != "win32"
        or sysconfig.get_platform() != "win-arm64"
        or sys.version.split()[0] != contract["candidate"]["python"]
        or pe_machine(Path(sys.executable)) != MACHINE_ARM64
        or not candidate.is_absolute()
        or candidate.exists()
        or candidate.parent.resolve(strict=True) != production.parent
        or candidate.name != "latest-modules-arm64"
        or not (production / "pyvenv.cfg").is_file()
    ):
        raise ValueError("candidate target or seed refused")
    if (
        not receipt.is_absolute()
        or receipt.exists()
        or receipt.resolve().is_relative_to(production)
        or receipt.resolve().is_relative_to(candidate)
        or receipt.resolve().is_relative_to(REPO)
    ):
        raise ValueError("receipt path refused")
    receipt.parent.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {
        "schema": 1, "status": "FAIL", "stage": "inventory",
        "production_changed": None, "functional_qualification": "NOT_RUN",
        "cutover": "NOT_AUTHORIZED",
    }
    with tempfile.TemporaryDirectory(prefix="pds65_") as temporary:
        scratch = Path(temporary).resolve(strict=True)
        home, wheels, cwd = (scratch / name for name in ("home", "wheels", "case"))
        for directory in (home, wheels, cwd):
            directory.mkdir()
        env = isolated_env(home)
        env["PDS_WORKSPACE_ROOT"] = str(cwd / "synthetic_workspace")
        before = production_receipt(production, cwd=cwd, env=env)
        launcher_hash = sha256(launcher)
        try:
            validate_production(before, contract)
            report["stage"] = "authenticated_wheels"
            pins = contract["candidate"]["distributions"]
            for pin in pins:
                download_verified(wheel_url(pin), wheels / pin["wheel"], pin["sha256"])
            tool = contract["tooling"]
            download_verified(tool["url"], wheels / tool["wheel"], tool["sha256"])
            report["stage"] = "managed_base"
            shell = shutil.which("pwsh.exe") or shutil.which("powershell.exe")
            if shell is None:
                raise RuntimeError("PowerShell missing")
            run(
                [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                 str(REPO / "scripts/issue65_bootstrap_base.ps1"),
                 "-SuiteWheel", str(wheels / pins[0]["wheel"]),
                 "-SuiteWheelSha256", pins[0]["sha256"],
                 "-PythonExe", sys.executable, "-EnvironmentPath", str(candidate),
                 "-ArtifactDirectory", str(wheels)],
                cwd=cwd, env=isolated_env(home, network=True), timeout=1800,
            )
            python = candidate / "Scripts/python.exe"
            report["stage"] = "local_extensions"
            extensions = [p for p in pins if p["role"] == "extension"]
            for pin in extensions:
                if sha256(wheels / pin["wheel"]) != pin["sha256"]:
                    raise ValueError("extension artifact changed")
            run(
                [str(python), "-I", "-m", "pip", "install",
                 "--isolated", "--no-index", "--no-deps",
                 *(str(wheels / p["wheel"]) for p in extensions)],
                cwd=cwd, env=env,
            )
            run([str(python), "-I", "-m", "pip", "check"], cwd=cwd, env=env)
            report["stage"] = "native_imports"
            observed = run(
                [str(python), "-I", "-B", str(Path(__file__).resolve()), "--probe"],
                cwd=cwd, env=env,
            )
            report["candidate"] = json.loads(observed.stdout)
            report["production"] = before
            report["status"] = "BASELINE_PASS"
            report["stage"] = "complete"
        finally:
            after = production_receipt(production, cwd=cwd, env=env)
            report["production_changed"] = (
                before != after or launcher_hash != sha256(launcher)
            )
            if report["production_changed"]:
                report["status"] = "FAIL"
            receipt.write_text(
                json.dumps(report, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", action="store_true")
    parser.add_argument("--production", type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--launcher", type=Path)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    if args.probe:
        print(json.dumps(verify_candidate(read_contract()), sort_keys=True))
        return 0
    if any(getattr(args, key) is None for key in (
        "production", "candidate", "launcher", "receipt"
    )):
        parser.error("production, candidate, launcher and receipt paths required")
    result = provision(
        production=args.production, candidate=args.candidate,
        launcher=args.launcher, receipt=args.receipt,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "BASELINE_PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

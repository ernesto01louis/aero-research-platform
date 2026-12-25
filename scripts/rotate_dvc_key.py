#!/usr/bin/env python3
"""Rotate the DVC storage key on aero-mlflow's MinIO (LXC 212). Run on the Proxmox host, as root.

    python3 -I scripts/rotate_dvc_key.py             a test run: changes nothing, opens no key file
    python3 -I scripts/rotate_dvc_key.py --execute   rotate (the operator approves this run)

The old service account inherits the MinIO root user's rights. The new one may only use the bucket
``aero-dvc``. Order: create the new account; put it into both ``.dvc/config.local`` files; prove it
with one targeted, read-only ``dvc status -c``; set the two GitHub secrets; disable the old account;
prove the new key again. A failure up to that point puts the files back, enables the old account and
removes the new one. The old account is disabled, not deleted, so it can be enabled again.

No key is ever printed or passed on a local command line. Not covered: the Vault copy
(``aero/minio/dvc-sa``, while Vault is sealed) and the NAS's own MinIO.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

GH_REPO = "ernesto01louis/aero-research-platform"
HOST = "root@aero-mlflow"
ALIAS = "localminio"  # the root alias in the LXC's /root/.mc
BUCKET = "aero-dvc"
REMOTE = "aero-minio"
PROBE = "data/meshes/su2/onera_m6.su2.dvc"
CHECKOUT = Path("/root/projects/aero-research-platform")
MAIN_CONFIG = CHECKOUT / ".dvc/config.local"
CONFIGS = (MAIN_CONFIG, Path("/mnt/aero-nfs/aero-dev-repo/.dvc/config.local"))
OTHER_HOLDERS = (
    Path("/root/.config/aero/operator-secrets.env"),
    Path("/root/.config/aero/prov.env"),
)
GH_SECRETS = ("AERO_DVC_ACCESS_KEY_ID", "AERO_DVC_SECRET_ACCESS_KEY")
POLICY = {
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": ["s3:ListBucket", "s3:GetBucketLocation", "s3:ListBucketMultipartUploads"],
            "Resource": [f"arn:aws:s3:::{BUCKET}"],
        },
        {
            "Effect": "Allow",
            "Action": [
                "s3:GetObject",
                "s3:PutObject",
                "s3:DeleteObject",
                "s3:AbortMultipartUpload",
                "s3:ListMultipartUploadParts",
            ],
            "Resource": [f"arn:aws:s3:::{BUCKET}/*"],
        },
    ],
}
PRELUDE = "set -eu; umask 077; export HOME=/root PATH=$PATH:/usr/local/bin; . /etc/aero/minio.env; "

SECTION = re.compile(r"""^\[\s*'?remote\s+"(?P<name>[^"]+)"'?\s*\]$""")
OPTION = re.compile(
    r"^(?P<head>\s*(?P<key>access_key_id|secret_access_key)\s*=\s*)(?P<value>.*?)\s*$"
)


class RotationError(RuntimeError):
    """A step failed. The message never contains command output, which could hold a key."""


def call(step: str, argv: list[str], stdin: str = "", env: dict[str, str] | None = None) -> str:
    """Run ``argv`` and return its stdout. On failure, name the step and nothing else."""
    try:
        done = subprocess.run(
            argv, input=stdin, capture_output=True, text=True, timeout=60, check=False, env=env
        )
    except subprocess.TimeoutExpired:
        raise RotationError(f"{step}: timed out") from None
    if done.returncode != 0:
        raise RotationError(f"{step}: exit {done.returncode}")
    return done.stdout


def on_minio(step: str, script: str, stdin: str = "") -> str:
    return call(step, ["ssh", "-o", "ConnectTimeout=10", HOST, PRELUDE + script], stdin)


def accounts() -> list[str]:
    step = "list the service accounts"
    out = on_minio(step, f'mc admin user svcacct ls {ALIAS} "$MINIO_ROOT_USER" --json')
    rows = [json.loads(line) for line in out.splitlines() if line.strip()]
    if not rows or any(row.get("status") != "success" for row in rows):
        raise RotationError(f"{step}: MinIO refused")
    return [row["accessKey"] for row in rows]


def create() -> tuple[str, str]:
    step = "create the new account"
    out = on_minio(
        step,
        'p=$(mktemp); trap \'rm -f "$p"\' EXIT; cat > "$p"; '
        f'mc admin user svcacct add {ALIAS} "$MINIO_ROOT_USER" --policy "$p" '
        "--name aero-dvc-rotated --json",
        json.dumps(POLICY),
    )
    row = json.loads(out)
    if row.get("status") != "success" or not row.get("accessKey") or not row.get("secretKey"):
        raise RotationError(f"{step}: MinIO refused")
    return row["accessKey"], row["secretKey"]


def set_account(verb: str, access_key: str) -> None:
    if verb not in ("disable", "enable", "rm"):
        raise ValueError(verb)
    on_minio(
        f"{verb} an account",
        f'read -r k; mc admin user svcacct {verb} {ALIAS} "$k" >/dev/null',
        access_key + "\n",
    )


def read_keys(text: str, remote: str = REMOTE) -> dict[str, str]:
    """The key options of ``remote``'s section in a DVC config."""
    found: dict[str, str] = {}
    section = ""
    for line in text.splitlines():
        if line.lstrip().startswith("["):
            m = SECTION.match(line.strip())
            section = m["name"] if m else ""
        elif section == remote and (o := OPTION.match(line)):
            found[o["key"]] = o["value"].strip("'\"")
    return found


def replace_keys(text: str, access_key: str, secret_key: str, remote: str = REMOTE) -> str:
    """``text`` with both keys of ``remote`` replaced, and every other byte kept."""
    new = {"access_key_id": access_key, "secret_access_key": secret_key}
    out: list[str] = []
    replaced: set[str] = set()
    section = ""
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        o = OPTION.match(body)
        if body.lstrip().startswith("["):
            m = SECTION.match(body.strip())
            section = m["name"] if m else ""
        elif section == remote and o:
            replaced.add(o["key"])
            out.append(o["head"] + new[o["key"]] + line[len(body) :])
            continue
        out.append(line)
    if replaced != set(new):
        raise RotationError(f"remote {remote!r} does not hold both keys")
    return "".join(out)


def write_private(path: Path, text: str) -> None:
    """Replace ``path`` atomically, with mode 0600."""
    tmp = path.with_name(path.name + ".rotating")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)
    tmp.replace(path)


def prove(step: str) -> None:
    """One read-only query of the remote with the key in ``MAIN_CONFIG``."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("AWS_")}
    dvc = str(CHECKOUT / ".venv/bin/dvc")
    call(step, [dvc, "--cd", str(CHECKOUT), "status", "-c", PROBE], env=env)


def preflight() -> None:
    missing = [str(p) for p in CONFIGS if not p.is_file()]
    if missing:
        raise RotationError(f"missing: {', '.join(missing)}")
    for path in CONFIGS:
        print(f"  key file  {path}  mode {path.stat().st_mode & 0o777:04o}")
    print(f"  MinIO     {len(accounts())} service accounts on {HOST}")
    listed = call(
        "list the GitHub secrets", ["gh", "secret", "list", "-R", GH_REPO, "--json", "name"]
    )
    if not set(GH_SECRETS) <= {s["name"] for s in json.loads(listed)}:
        raise RotationError("the two GitHub secrets do not both exist")
    print(f"  GitHub    {' and '.join(GH_SECRETS)} exist")


def rotate() -> None:
    before = {p: p.read_text(encoding="utf-8") for p in CONFIGS}
    old = read_keys(before[MAIN_CONFIG]).get("access_key_id")
    if not old or old not in accounts():
        raise RotationError("the current key is not one of MinIO's service accounts")
    holders = [p for p in CONFIGS if read_keys(before[p]).get("access_key_id") == old]
    prove("read the remote with the old key")

    access_key, secret_key = create()
    print(f"  new account created, limited to the bucket {BUCKET}")
    try:
        for path in holders:
            write_private(path, replace_keys(before[path], access_key, secret_key))
        prove("read the remote with the new key")
        print(f"  new key works; {len(holders)} key file(s) updated, mode 0600")
        for name, value in zip(GH_SECRETS, (access_key, secret_key), strict=True):
            call(f"set {name}", ["gh", "secret", "set", name, "-R", GH_REPO], value)
        print("  GitHub secrets set")
        set_account("disable", old)
        prove("read the remote after disabling the old key")
    except BaseException:
        for path in holders:
            write_private(path, before[path])
        set_account("enable", old)
        set_account("rm", access_key)
        print("  FAILED: key files restored, old account enabled, new account removed.")
        print("  If the GitHub secrets were already set, they hold the removed key: run again.")
        raise
    print("  old account disabled; the new key still works")

    still = [str(p) for p in (*CONFIGS, *OTHER_HOLDERS) if p.is_file() and old in p.read_text()]
    print(f"  files that still hold the old key: {', '.join(still) or 'none'}")
    if read_keys(before[MAIN_CONFIG], "aero-nas"):
        print("  note: the key file also holds aero-nas keys, which this script does not rotate")


def main() -> int:
    parser = argparse.ArgumentParser(description="Rotate the DVC key on aero-mlflow's MinIO.")
    parser.add_argument("--execute", action="store_true", help="rotate; without it nothing changes")
    args = parser.parse_args()
    try:
        print("Checks:")
        preflight()
        if not args.execute:
            print("Test run only: nothing was changed and no key file was opened.")
            print("With --execute: new account limited to aero-dvc, both key files, one read-only")
            print("check, the GitHub secrets, old account disabled, the check again.")
            return 0
        print("Rotating:")
        rotate()
    except RotationError as exc:
        print(f"STOPPED: {exc}", file=sys.stderr)
        return 1
    print("Done. Still open: the Vault copy (aero/minio/dvc-sa), once Vault is unsealed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Records Nexxberry's key directory fingerprints, checking each step.

Every run: fetch the latest version ("epoch") and its fingerprint ("root")
from the server, and check its public key is the published one; make sure the fingerprints already recorded here haven't
changed; fetch the fingerprints of every new version; have the checker
confirm, with an append-only proof, that the directory only gained entries
between the last recorded version and the newest; then add the new ones to
roots.txt. Any mismatch stops the run with an error (and opens an issue).
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

API = os.environ.get("KT_API", "https://api.nexxberry.com")  # KT_API: only for testing
RECORD = "roots.txt"
KEY = "vrf-public-key.txt"  # the directory's public key, also built into the app
CHECKER = "checker/target/release/nexxberry-kt-check"
ROOTS_STEP = 1000  # the server lists at most 1000 versions at a time
AUDIT_STEP = 100  # and proves at most 100 at a time


def get(path):
    req = urllib.request.Request(API + path, headers={"User-Agent": "nexxberry-key-directory-record"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def fail(message):
    print(f"PROBLEM: {message}")
    sys.exit(1)


def load():
    recorded = {}
    try:
        with open(RECORD) as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2 and parts[0].isdigit():
                    recorded[int(parts[0])] = parts[1]
    except FileNotFoundError:
        pass
    return recorded


def roots(a, b):
    out = {}
    while a <= b:
        c = min(a + ROOTS_STEP, b)
        for r in get(f"/v1/kt/roots?from={a}&to={c}")["roots"]:
            out[int(r["epoch"])] = r["root"]
        a = c + 1
    return out


def main():
    recorded = load()
    last = max(recorded) if recorded else 0
    latest = get("/v1/kt/root")
    newest = int(latest["epoch"])
    with open(KEY) as f:
        key = next(line.split()[0] for line in f if line.strip() and not line.startswith("#"))
    if latest.get("vrf_public_key") != key:
        fail(f"the directory's public key is now {latest.get('vrf_public_key')}, not {key}")
    if newest < last:
        fail(f"the server now reports version {newest}, but version {last} is already recorded")
    start = max(last, 1)
    seen = roots(1, newest)
    if sorted(seen) != list(range(1, newest + 1)):
        fail(f"the server's list of versions 1..{newest} has gaps")
    # Every fingerprint already recorded here must be unchanged.
    for e, root in recorded.items():
        if seen.get(e) != root:
            fail(f"version {e}'s fingerprint changed: recorded {root}, now {seen.get(e)}")
    a = start
    while a < newest:
        b = min(a + AUDIT_STEP, newest)
        proof = get(f"/v1/kt/audit?from={a}&to={b}")["proof"]
        check = subprocess.run(
            [CHECKER],
            input=json.dumps({"hashes": [seen[e] for e in range(a, b + 1)], "proof": proof}),
            capture_output=True,
            text=True,
        )
        if check.returncode != 0 or check.stdout.strip() != "ok":
            fail(f"versions {a}..{b} don't prove append-only: {check.stderr.strip()}")
        a = b
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    added = [e for e in range(last + 1, newest + 1)]
    if not added:
        print(f"no new versions (latest {newest}); recorded fingerprints still match")
        return
    with open(RECORD, "a") as f:
        if not recorded:
            f.write("# version fingerprint checked_at (UTC)\n")
        for e in added:
            f.write(f"{e} {seen[e]} {now}\n")
    print(f"recorded versions {added[0]}..{added[-1]}")


if __name__ == "__main__":
    main()

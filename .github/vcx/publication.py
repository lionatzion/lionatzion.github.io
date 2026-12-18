"""Request at most one fallback Pages build for a verified snapshot."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import time

REPO = "repos/lionatzion/lionatzion.github.io"
URL = "https://lionatzion.github.io/vcx/app.js"


def api(endpoint, *args):
    return json.loads(subprocess.check_output(["gh", "api", REPO + endpoint, *args]))


def live():
    query = f"?verify={os.environ['GITHUB_RUN_ID']}-{time.time_ns()}"
    return subprocess.check_output(["curl", "-fsS", "--max-time", "12", URL + query])


def ensure_publication(commit, expected):
    # A branch build can arrive after the contents API returns. Never race it.
    for delay in (0, 10, 20, 30):
        time.sleep(delay)
        try:
            content = live()
        except subprocess.CalledProcessError:
            # A network failure is not evidence that Pages needs rebuilding.
            if delay == 30:
                raise
            continue
        if content == expected:
            return "Public calculator already matches the validated snapshot."
        builds = api("/pages/builds?per_page=10")
        if any(b["status"] in ("queued", "building", "in_progress", "pending") for b in builds):
            return "A Pages build is active. Waiting for the public file."
    if api("/commits/main")["sha"] != commit:
        raise RuntimeError("main changed during verification. Skipping stale publication.")
    builds = api("/pages/builds?per_page=10")
    if any(b["status"] not in ("built", "errored", "failed", "cancelled") for b in builds):
        return "Pages has an unfinished build. Waiting for the public file."
    if builds and builds[0]["status"] == "built" and builds[0].get("commit") == commit:
        updated = datetime.fromisoformat(builds[0]["updated_at"].replace("Z", "+00:00"))
        if (datetime.now(timezone.utc) - updated).total_seconds() < 600:
            return "Pages just built this commit. Waiting for cache propagation."
    api("/pages/builds", "--method", "POST")
    return "Requested one recovery build after a persistent mismatch."


if __name__ == "__main__":
    result = ensure_publication(os.environ["VCX_COMMIT"], Path("vcx/app.js").read_bytes())
    print(result)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        print(result, file=summary)

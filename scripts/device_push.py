"""One-time secure GitHub device-flow push (gh-style, no token through chat).

Prints a one-time user code; polls GitHub; on approval saves the token to
.env (GITHUB_TOKEN_1) WITHOUT printing it, fixes GITHUB_USERNAME_1 to the
real account name, then pushes main through a one-shot credential helper.
"""
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

CLIENT_ID = "178c6fc778ccc68e1d6a"  # GitHub CLI's public OAuth client id
REPO = Path(__file__).resolve().parent.parent
ENV_PATH = REPO / ".env"
SCOPE = "repo"
REDACT = "s/ghp_[A-Za-z0-9]*/***REDACTED***/g; s/github_pat_[A-Za-z0-9_]*/***REDACTED***/g"


def post(url, data):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode(),
                                 headers={"Accept": "application/json",
                                          "Content-Type": "application/x-www-form-urlencoded",
                                          "User-Agent": "ultron-device-push"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def main() -> int:
    init = post("https://github.com/login/device/code",
                {"client_id": CLIENT_ID, "scope": SCOPE})
    device_code, user_code = init["device_code"], init["user_code"]
    interval, expires = init.get("interval", 5), init.get("expires_in", 900)
    print("===============================================")
    print("  ONE-TIME CODE:  " + user_code)
    print("  Open:  " + init.get("verification_uri", "https://github.com/login/device"))
    print("  (code expires in " + str(expires // 60) + " minutes)")
    print("===============================================", flush=True)

    deadline = time.time() + expires
    token = None
    while time.time() < deadline:
        time.sleep(interval + 1)
        result = post("https://github.com/login/oauth/access_token", {
            "client_id": CLIENT_ID, "device_code": device_code,
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code"})
        if "access_token" in result:
            token = result["access_token"]
            break
        error = result.get("error", "")
        if error == "authorization_pending":
            print("waiting for approval…", flush=True)
        elif error == "slow_down":
            interval += 5
        elif error in {"expired_token", "access_denied"}:
            print("device flow ended:", error, flush=True)
            return 2
        else:
            print("flow note:", error or "polling", flush=True)

    if not token:
        print("NO TOKEN — code expired or denied.", flush=True)
        return 2

    print("approval received — token secured to .env (value never printed)", flush=True)
    lines = ENV_PATH.read_text(encoding="utf-8").splitlines() if ENV_PATH.exists() else []
    def upsert(lines, key, value):
        out, seen = [], False
        for line in lines:
            if line.startswith(key + "="):
                out.append(f"{key}={value}"); seen = True
            else:
                out.append(line)
        if not seen:
            out.append(f"{key}={value}")
        return out
    lines = upsert(lines, "GITHUB_TOKEN_1", token)
    lines = upsert(lines, "GITHUB_USERNAME_1", "dubessix")
    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")

    env = dict(os.environ, ULTRON_PUSH_TOKEN=token)
    push = subprocess.run(
        ["git", "-c",
         "credential.helper=!f(){ echo \"username=dubessix\"; echo \"password=$ULTRON_PUSH_TOKEN\"; }; f",
         "push", "origin", "main"],
        cwd=REPO, env=env, capture_output=True, text=True, timeout=180)
    output = (push.stdout + push.stderr)
    for pattern in ("ghp_", "github_pat_"):
        idx = output.find(pattern)
        while idx != -1:
            end = idx + len(pattern)
            while end < len(output) and (output[end].isalnum() or output[end] == "_"):
                end += 1
            output = output[:idx] + "***REDACTED***" + output[end:]
            idx = output.find(pattern, idx + len("***REDACTED***"))
    print(output.strip()[-800:] or "(no push output)", flush=True)
    print("PUSH EXIT CODE:", push.returncode, flush=True)
    return 0 if push.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

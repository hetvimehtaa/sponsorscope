"""Pre-flight checks. Reports whether secrets are present, never their values."""

from __future__ import annotations

import shutil
import subprocess
import sys

import requests

from sponsorscope.config import RAW, ROOT, has_secret


def main() -> None:
    print(
        f"python: {sys.version.split()[0]} ({'ok' if sys.version_info[:2] == (3, 11) else 'WRONG'})"
    )
    git = shutil.which("git")
    ver = (
        subprocess.run([git, "--version"], capture_output=True, text=True).stdout.strip()
        if git
        else "missing"
    )
    print(f"git: {ver}")
    print(f".env present: {(ROOT / '.env').exists()}")
    for key in ("REED_API_KEY", "GEMINI_API_KEY"):
        print(f"{key}: {'set' if has_secret(key) else 'MISSING'}")
    print("data/raw:", sorted(p.name for p in RAW.glob("*")) or "empty")
    for url in ("https://www.gov.uk", "https://www.reed.co.uk/api/1.0/search"):
        try:
            code = requests.get(url, timeout=10).status_code
        except requests.RequestException as exc:
            code = type(exc).__name__
        note = " (401 = reachable, needs key)" if code == 401 else ""
        print(f"internet {url}: {code}{note}")
    free = shutil.disk_usage(ROOT).free / 1e9
    print(f"free disk: {free:.0f} GB")


if __name__ == "__main__":
    main()

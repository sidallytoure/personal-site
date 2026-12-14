import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATTERN = re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}|sk-or-v1-[A-Za-z0-9]{20,}")


def test_no_tracked_file_contains_an_api_key():
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    leaks = [f for f in files if (ROOT / f).is_file() and PATTERN.search((ROOT / f).read_text(errors="ignore"))]
    assert leaks == []


def test_env_files_are_ignored():
    assert ".env" in (ROOT / ".gitignore").read_text()

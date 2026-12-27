import shutil
import subprocess

import pytest

from scripts.check_hygiene import ROOT, TEMPLATE, check


@pytest.fixture
def repo(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    for path in (".gitignore", TEMPLATE):
        (tmp_path / path).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ROOT / path, tmp_path / path)
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    assert check(tmp_path) == []
    return tmp_path


@pytest.mark.parametrize(
    "path", [".env", "task_06/.env", "sub/.env.local", "chat_history.json", "foo.pyc"]
)
def test_ignored_but_still_rejected_if_forced(repo, path):
    file = repo / path
    file.parent.mkdir(exist_ok=True)
    file.write_text("dummy", encoding="utf-8")
    subprocess.run(["git", "check-ignore", "-q", path], cwd=repo, check=True)
    subprocess.run(["git", "add", "-f", path], cwd=repo, check=True)
    assert any(path in finding for finding in check(repo))


@pytest.mark.parametrize("path", [TEMPLATE, "notes.txt"])
def test_inspects_index_and_never_prints_the_value(repo, path):
    value = "AIza" + "x" * 35
    file = repo / path
    file.write_text("GEMINI_API_KEY=" + value, encoding="utf-8")
    subprocess.run(["git", "add", path], cwd=repo, check=True)
    file.write_text("GEMINI_API_KEY=", encoding="utf-8")
    findings = check(repo)
    assert findings
    assert value not in str(findings)

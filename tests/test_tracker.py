import shlex
from pathlib import Path

import pytest
from click.testing import CliRunner

from tracker.cli import cli
from tracker.models import Project, Task, Tracker, User
from tracker.storage import load, save


@pytest.fixture
def run(tmp_path):
    path = tmp_path / "team.json"
    runner = CliRunner()

    def invoke(command, error=False):
        before = path.read_bytes() if path.exists() else None
        result = runner.invoke(cli, ["--data", str(path), *shlex.split(command)])
        if error:
            assert result.exit_code != 0 and "Error:" in result.output
            assert (path.read_bytes() if path.exists() else None) == before
        else:
            assert result.exit_code == 0, (result.output, result.exception)
        return result.output
    return invoke


def test_workflow(run):
    assert "No matches" in run("list-users")
    run("add-user --name Alex")
    run("add-user --name Sam")
    assert "Sam" in run("list-users")
    run('add-project --user Alex --title "CLI Tool"')
    run("add-project --user Alex --title Web")
    run("add-project --user Sam --title Docs")
    result = run("list-projects --user alex --search TOOL")
    assert "CLI Tool" in result and "Web" not in result and "Docs" not in result
    run('add-task --project "CLI Tool" --project Docs --title Test --contributor Sam')
    run("edit-user --name Sam --new-name Pat")
    run('edit-project --project "CLI Tool" --title App --user Pat')
    assert "App" in run("list-projects --user Pat")
    run("complete-task --task Test")
    for project in ["Docs", "App"]:
        result = run(f"list-tasks --project {project}")
        assert all(word in result for word in ["Done", "Pat", "App", "Docs"])
    run("edit-task --task Test --title Review --project Web --contributor Alex")
    assert "No matches" in run("list-tasks --project Docs")
    assert "Alex" in run("list-tasks --project Web")
    run("complete-task --task Review --reopen")
    run("edit-task --task Review --clear-contributors")
    result = run("list-tasks")
    assert "Open" in result and "Alex" not in result
    run("delete task Review --yes")
    run("delete project Web --yes")
    run("delete user Alex --yes")
    assert "Alex" not in run("list-users")


@pytest.mark.parametrize("command", [
    'add-user --name "   "', "add-user --name ALEX",
    "add-project --user Missing --title Test",
    "add-task --project App --title Test --contributor Missing",
    "edit-task --task Fix --project App --project app",
    "edit-project --project App", "delete user Alex --yes", "delete project App --yes",
])
def test_errors_preserve_file(run, command):
    run("add-user --name Alex")
    run("add-project --user Alex --title App")
    run("add-task --project App --title Fix")
    run(command, error=True)


@pytest.mark.parametrize("raw", ["{", "[]", '{}',
    '{"users":[],"projects":[{"title":"X","user":"Missing"}],"tasks":[]}'])
def test_invalid_file(tmp_path, run, raw):
    (tmp_path / "team.json").write_text(raw)
    assert "Invalid data" in run("add-user --name Alex", error=True)


def test_identity_after_reload(tmp_path):
    db = load(Path(__file__).resolve().parents[1] / "data/example.json")
    path = tmp_path / "nested/team.json"
    save(path, db)
    db = load(path)
    task = db.get(Task, "Review help text")
    assert task.projects[0] is db.get(Project, "CLI Tool")
    assert task.contributors[0] is db.get(User, "Alex")
    assert db.tasks("Docs")[0] is task


def test_failed_replace(tmp_path, monkeypatch):
    path = tmp_path / "team.json"
    save(path, Tracker())
    before = path.read_bytes()

    def fail(*args):
        raise PermissionError("read-only")

    monkeypatch.setattr(Path, "replace", fail)
    with pytest.raises(PermissionError):
        save(path, Tracker())
    assert path.read_bytes() == before
    assert list(tmp_path.iterdir()) == [path]

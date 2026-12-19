"""Serialize relationships by name and rebuild them in dependency order."""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from .models import Project, Task, Tracker, User


def load(path: Path) -> Tracker:
    tracker = Tracker()
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return tracker
    try:
        data = json.loads(raw)
        if (not isinstance(data, dict) or set(data) != {"users", "projects", "tasks"}
                or not all(isinstance(v, list) for v in data.values())):
            raise ValueError("Expected users, projects and tasks arrays.")
        for name in data["users"]:
            tracker.add_user(name)
        for project in data["projects"]:
            tracker.add_project(**project)
        for task in data["tasks"]:
            tracker.add_task(**task)
    except (TypeError, ValueError) as error:
        raise ValueError(f"Invalid data in {path}: {error}") from error
    return tracker


def save(path: Path, tracker: Tracker):
    data = {
        "users": [u.name for u in tracker.all(User)],
        "projects": [{"title": p.name, "user": p.owner.name} for p in tracker.all(Project)],
        "tasks": [
            {"title": t.name, "projects": [p.name for p in t.projects],
             "contributors": [u.name for u in t.contributors], "complete": t.complete}
            for t in tracker.all(Task)
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    try:
        with temp:
            json.dump(data, temp, indent=2, ensure_ascii=False)
            temp.write("\n")
        Path(temp.name).replace(path)
    finally:
        Path(temp.name).unlink(missing_ok=True)

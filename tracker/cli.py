from functools import wraps
from pathlib import Path

import click
from tabulate import tabulate

from .models import Project, Task, User
from .storage import load, save


@click.group()
@click.option("--data", type=click.Path(path_type=Path, dir_okay=False),
              default=Path(__file__).resolve().parents[1] / "data" / "tracker.json",
              show_default=True, help="JSON file for this team.")
@click.pass_context
def cli(ctx, data):
    """Manage a team's users, projects and shared tasks."""
    ctx.obj = data


def command(*, write=False):
    """Load only after option parsing, then save successful changes."""
    def register(fn):
        @click.pass_obj
        @wraps(fn)
        def run(path, **options):
            try:
                tracker = load(path)
                result = fn(tracker, **options)
                if write:
                    save(path, tracker)
                click.echo(result)
            except (ValueError, OSError) as error:
                raise click.ClickException(str(error)) from error
        return cli.command()(run)
    return register


def table(items, headers):
    rows = [item.row() for item in items]
    return tabulate(rows, headers=headers, disable_numparse=True) if rows else "No matches."


@command(write=True)
@click.option("--name", required=True)
def add_user(db, name):
    """Create a user."""
    return f"Added user {db.add_user(name).name}."


@command()
def list_users(db):
    """Show all users."""
    return table(db.all(User), ["User"])


@command(write=True)
@click.option("--name", required=True)
@click.option("--new-name", required=True)
def edit_user(db, name, new_name):
    """Rename a user across all projects and tasks."""
    db.rename(db.get(User, name), new_name)
    return "User updated."


@command(write=True)
@click.option("--user", required=True)
@click.option("--title", required=True)
def add_project(db, user, title):
    """Create a project for an existing user."""
    return f"Added project {db.add_project(title, user).name}."


@command()
@click.option("--user", help="Filter by owner.")
@click.option("--search", default="", help="Match part of a project title.")
def list_projects(db, user, search):
    """List projects or search by owner and title."""
    return table(db.projects(user, search), ["Project", "Owner"])


@command(write=True)
@click.option("--project", required=True)
@click.option("--title", help="New title.")
@click.option("--user", help="New owner.")
def edit_project(db, project, title, user):
    """Rename or transfer a project."""
    if title is None and user is None:
        raise click.UsageError("Supply --title or --user.")
    item = db.get(Project, project)
    owner = db.get(User, user) if user is not None else item.owner
    if title is not None:
        db.rename(item, title)
    item.owner = owner
    return "Project updated."


@command(write=True)
@click.option("--project", multiple=True, required=True, help="Repeat to share a task.")
@click.option("--title", required=True)
@click.option("--contributor", multiple=True, help="Repeat for each user.")
def add_task(db, project, title, contributor):
    """Add an open task to one or more projects."""
    return f"Added task {db.add_task(title, project, contributor).name}."


@command()
@click.option("--project", help="Filter by project.")
def list_tasks(db, project):
    """Show task status, projects and contributors."""
    return table(db.tasks(project), ["Task", "Status", "Projects", "Contributors"])


@command(write=True)
@click.option("--task", required=True)
@click.option("--title", help="New title.")
@click.option("--project", multiple=True, help="Replace project links. Repeat for each.")
@click.option("--contributor", multiple=True, help="Replace contributors. Repeat for each.")
@click.option("--clear-contributors", is_flag=True)
def edit_task(db, task, title, project, contributor, clear_contributors):
    """Change a task's title, projects or contributors."""
    if clear_contributors and contributor:
        raise click.UsageError("Cannot clear and set contributors together.")
    if title is None and not (project or contributor or clear_contributors):
        raise click.UsageError("Supply at least one change.")
    people = () if clear_contributors else (contributor or None)
    db.edit_task(db.get(Task, task), title, project, people)
    return "Task updated."


@command(write=True)
@click.option("--task", required=True)
@click.option("--reopen", is_flag=True, help="Return the task to open status.")
def complete_task(db, task, reopen):
    """Mark a task complete across every linked project."""
    db.get(Task, task).complete = not reopen
    return "Task reopened." if reopen else "Task completed."


@command(write=True)
@click.argument("kind", type=click.Choice(["user", "project", "task"]))
@click.argument("name")
@click.confirmation_option(prompt="Delete this record?")
def delete(db, kind, name):
    """Delete a record by name or title. Linked users and projects are protected."""
    model = {"user": User, "project": Project, "task": Task}[kind]
    db.remove(db.get(model, name))
    return f"Deleted {kind} {name}."

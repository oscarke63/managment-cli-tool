# Team project tracker

A local Python CLI for an administrator managing multiple developers, their projects and shared tasks. Each command reads a JSON file. Successful changes are saved immediately.

## Setup

Use Python 3.10 or later. From the directory containing `main.py`, install Pipenv and the dependencies, then enter the environment.

```bash
python3 -m pip install --user pipenv
python3 -m pipenv install --dev
python3 -m pipenv shell
python main.py --help
```

Click handles commands, validation and confirmation prompts. Tabulate formats the lists. The development dependencies include pytest.

## First project

Start with the default empty tracker. Run each creation command once.

```bash
python main.py add-user --name "Alex"
python main.py add-user --name "Sam"
python main.py list-users
python main.py add-project --user "Alex" --title "CLI Tool"
python main.py add-project --user "Sam" --title "Docs"
python main.py list-projects --user "Alex" --search "cli"
python main.py add-task --project "CLI Tool" --title "Implement add-task"
python main.py add-task --project "CLI Tool" --project "Docs" --title "Review help" --contributor Alex --contributor Sam
python main.py complete-task --task "Review help"
python main.py list-tasks --project "Docs"
```

The last command shows **Review help** as **Done** in both projects. To browse every record of a type, run its list command without filters. Project searches match part of the title and ignore case.

## Changes and deletion

```bash
python main.py edit-user --name Sam --new-name Pat
python main.py edit-project --project Docs --title Guide --user Alex
python main.py edit-task --task "Review help" --title "Review guide" --project Guide --contributor Pat
python main.py complete-task --task "Review guide" --reopen
python main.py edit-task --task "Review guide" --clear-contributors
python main.py delete task "Review guide"
python main.py delete project Guide
python main.py delete user Pat
```

- User names, project titles and task titles must each be unique within their type across the file. Matching ignores case and surrounding spaces.
- Each project has one owner. A task belongs to at least one project and can have multiple contributors. Renaming a record preserves links.
- When editing a task, repeat `--project` or `--contributor` for every link to keep in that group. Omitted groups stay unchanged. Use `--clear-contributors` to remove everyone.
- Deletion asks for confirmation. Deleting a shared task removes it everywhere. Reassign or remove dependencies before deleting a user or project.
- Append `--help` to any command for its options.

## Files and recovery

The first write creates `data/tracker.json`, which Git ignores. To inspect the supplied example without changing your own records, run

```bash
python main.py --data data/example.json list-tasks
```

Put `--data PATH` before the command each time to use a separate file. A new path starts empty. The included `data/empty.json` shows the initial format.

This simulates team members locally. There are no logins or concurrent write locks. Run one command at a time. The storage module writes a temporary file before replacing the original. If loading fails, back up the file, check its JSON and linked names against the example, or restore a known good copy.

## Development

`main.py` launches the CLI. In `tracker/`, `cli.py` handles input and output, `models.py` defines entities and relationship rules, and `storage.py` converts between JSON and linked objects.

Run the tests inside the environment with `python -m pytest -q`. Tests use temporary files and cover command workflows, invalid input, linked records, corrupted data and failed writes.

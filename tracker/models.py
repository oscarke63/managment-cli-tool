"""Names identify entities within each collection, ignoring case."""
from dataclasses import dataclass, field


def clean(value: str) -> str:
    if not isinstance(value, str) or not value.strip() or not value.strip().isprintable():
        raise ValueError("Use a nonempty, single-line name or title.")
    return value.strip()


@dataclass
class Entity:
    name: str

    def __post_init__(self):
        self.name = clean(self.name)

    def row(self):
        return [self.name]


@dataclass
class User(Entity):
    pass


@dataclass
class Project(Entity):
    owner: User

    def row(self):
        return [self.name, self.owner.name]


@dataclass
class Task(Entity):
    projects: list[Project]
    contributors: list[User] = field(default_factory=list)
    complete: bool = False

    def __post_init__(self):
        super().__post_init__()
        if not self.projects or type(self.complete) is not bool:
            raise ValueError("Tasks need a project and a boolean completion status.")

    def row(self):
        return [
            self.name, "Done" if self.complete else "Open",
            ", ".join(p.name for p in self.projects),
            ", ".join(u.name for u in self.contributors) or "—",
        ]


class Tracker:
    def __init__(self):
        self._items = {User: [], Project: [], Task: []}

    def all(self, kind):
        return tuple(self._items[kind])

    def get(self, kind, name):
        key = clean(name).casefold()
        for item in self._items[kind]:
            if item.name.casefold() == key:
                return item
        raise ValueError(f"{kind.__name__} '{name}' does not exist.")

    def _check_unique(self, kind, name, exclude=None):
        for item in self._items[kind]:
            if item is not exclude and item.name.casefold() == name.casefold():
                raise ValueError(f"{kind.__name__} '{name}' already exists.")

    def _add(self, item):
        self._check_unique(type(item), item.name)
        self._items[type(item)].append(item)
        return item

    def add_user(self, name):
        return self._add(User(name))

    def add_project(self, title, user):
        return self._add(Project(title, self.get(User, user)))

    def _resolve(self, kind, names):
        if not isinstance(names, (tuple, list)):
            raise ValueError("Expected a list of names.")
        items = []
        for name in names:
            item = self.get(kind, name)
            if item in items:
                raise ValueError(f"Repeated {kind.__name__.lower()} '{name}'.")
            items.append(item)
        return items

    def add_task(self, title, projects, contributors=(), complete=False):
        return self._add(Task(title, self._resolve(Project, projects),
                              self._resolve(User, contributors), complete))

    def rename(self, item, name):
        name = clean(name)
        self._check_unique(type(item), name, item)
        item.name = name

    def edit_task(self, task, title=None, projects=(), contributors=None):
        links = self._resolve(Project, projects) if projects else task.projects
        people = (self._resolve(User, contributors)
                  if contributors is not None else task.contributors)
        if title is not None:
            self.rename(task, title)
        task.projects, task.contributors = links, people

    def projects(self, user=None, search=""):
        owner = self.get(User, user) if user is not None else None
        return [p for p in self.all(Project) if (owner is None or p.owner is owner)
                and search.casefold() in p.name.casefold()]

    def tasks(self, project=None):
        if project is None:
            return self.all(Task)
        target = self.get(Project, project)
        return [t for t in self.all(Task) if target in t.projects]

    def remove(self, item):
        if isinstance(item, User) and (
            any(p.owner is item for p in self.all(Project))
            or any(item in t.contributors for t in self.all(Task))
        ):
            raise ValueError("Reassign projects and remove contributor links first.")
        if isinstance(item, Project) and self.tasks(item.name):
            raise ValueError("Move or delete linked tasks first.")
        self._items[type(item)].remove(item)

# Django Todo List

Manage tasks with optional deadlines and shared tags. The home page shows unfinished tasks first and sorts each group by creation time, newest first. Use **Complete** or **Undo** to change a task's status.

## Run locally

Use Python 3.12 and Git. The project uses Django 5.2 and SQLite.

```sh
git clone --branch dev https://github.com/MaksymMurtazin/django-todo-list.git
cd django-todo-list
python -m venv .venv
```

Activate the virtual environment with `source .venv/bin/activate` on Linux or macOS, or `.\.venv\Scripts\Activate.ps1` in Windows PowerShell.

```sh
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open [Home](http://127.0.0.1:8000/) to add tasks or [Tags](http://127.0.0.1:8000/tags/) to create tags. Each task can have several tags. Tag names are stored in lowercase, so `Home` and `home` identify the same tag. Deleting a tag keeps the tasks that used it. Times are displayed and entered in the Europe/Kyiv time zone.

When upgrading an existing database, back it up before running `python manage.py migrate`. Migration 0002 merges duplicate tags and keeps their task associations. Rolling back the migration cannot restore the original spellings.

For the three tasks and tags shown in the pull request, run `python manage.py loaddata demo` after migration on an empty database. The fixture uses fixed IDs and can overwrite records with those IDs.

## Tests

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

This app is for local use. It has one shared list and requires no sign-in. Development settings generate a temporary secret key when `DJANGO_SECRET_KEY` is unset.

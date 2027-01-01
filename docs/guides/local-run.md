# Running locally

All commands run from the repository root with `scripts/se.py`, which works the same on Linux, macOS and Windows.

## Prerequisites

| Tool | Used for |
| --- | --- |
| Python 3.12 or later | The repository tool and Django services |
| Git | Working with the repository |
| Docker with Compose v2.24+ (for example Docker Desktop) | Running services, their databases and contract mocks |

Create one virtual environment at the root of the repository and install the tool's packages:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r scripts/requirements.txt
```

Activate it again in every new terminal. All commands in this guide use it. On Linux and macOS, if `python` is not found, run the first command with `python3`; after the activation, `python` works. If PowerShell refuses to run the activation script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

## Start your service

1. Create the Django project in your team's folder. One member does this once per team. Only missing files are added; your README and the documents from Phase 4 stay as they are.

   ```bash
   python scripts/se.py new-service s4
   ```

2. Run the service with its database, then open <http://localhost:9104/health/>. Each team's port is in the [services table](../../README.md).

   ```bash
   python scripts/se.py up s4
   ```

3. Install the service's packages and create your first app:

   ```bash
   pip install -r services/s4/requirements.txt -r services/s4/requirements-dev.txt
   cd services/s4/src
   python manage.py startapp trails
   ```

   Add the app to `INSTALLED_APPS` in `config/settings.py` and its addresses to `config/urls.py`. After each change to the models, run `python manage.py makemigrations` in the same folder and commit the new files.

4. Go back to the root of the repository and run `up s4` again. It builds the service with your changes and applies the migrations.

5. Put your tests in `services/s4/tests/`. Before opening a PR, run the same test as CI:

   ```bash
   python scripts/se.py test s4
   ```

Build on your Phase 4 work: the models follow `docs/design/data-model.md`, and the addresses, parameters and responses follow your contract in `contracts/s4/openapi.yaml`.

## While you work

| Need | What to do |
| --- | --- |
| See the errors of the service | `docker logs se1-s4-web-1` |
| See error details in the browser, or set the address of another service | Copy `services/s4/.env.example` to `services/s4/.env`, then run `up s4` again. Never commit `.env`. |
| Run a Django command on the service's database, such as loading sample data | `docker exec se1-s4-web-1 python manage.py loaddata trails` |
| Start with an empty database | `python scripts/se.py down`, then `docker volume rm se1_s4-db` |

## Commands

| Command | What it does |
| --- | --- |
| `python scripts/se.py check` | The checks CI runs on every PR: catalog, generated files, `srs.md` structure, document links and forbidden files |
| `python scripts/se.py validate s4` | Check the [Docker contract](docker.md) and Compose configuration |
| `python scripts/se.py build s4` | Build runtime and test images |
| `python scripts/se.py test s4` | Run the tests and check `/health/` in a separate copy; a service started with `up` keeps running |
| `python scripts/se.py integration` | Probe all services that have code together |
| `python scripts/se.py up s1 s4` | Run only the selected teams together |
| `python scripts/se.py up` | Build and run every service that has code |
| `python scripts/se.py up s4` | Build and run one service and its database |
| `python scripts/se.py down` | Stop everything started by `up` |
| `python scripts/se.py mock s5a` | Run a mock of a published contract on that service's port |
| `python scripts/se.py fix s4` | Format a service's Python code before opening a PR |

## Running a Django service without Docker

For quick changes, you can run a service without Docker, using a local SQLite database. In `services/s4`:

```bash
python src/manage.py migrate
python src/manage.py runserver 9104
pytest                            # the service's tests
```

A model that uses PostgreSQL features works only in Docker.

## Calling another service

Read the address of every other service from the environment, as `.env.example` and `src/config/settings.py` show for `S5A_URL`. While that service is not ready, use a mock built from its contract:

1. Start the mock in a second terminal and leave it running: `python scripts/se.py mock s5a`.
2. In your service's `.env`, set `S5A_URL=http://host.docker.internal:9105`, then run `python scripts/se.py up s4`.

When the service itself is ready, set `S5A_URL=http://s5a-web:8000` and run both with `python scripts/se.py up s4 s5a`.

## Map data with PostGIS

A service that stores points, routes or areas as geometry can use PostGIS, the map extension of PostgreSQL. In the service's folder:

1. In `compose.yaml`, set the image of `s4-db` to `postgis/postgis:17-3.5-alpine`.
2. In `Dockerfile`, add `RUN apt-get update && apt-get install -y --no-install-recommends gdal-bin` after the `ENV` lines.
3. In `src/config/settings.py`, add `django.contrib.gis` to `INSTALLED_APPS` and set `ENGINE` to `django.contrib.gis.db.backends.postgis`.

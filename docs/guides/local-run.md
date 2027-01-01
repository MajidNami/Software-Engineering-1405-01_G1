# Running locally

All commands run from the repository root with `scripts/se.py`, which works the same on Linux, macOS and Windows.

## Prerequisites

| Tool | Used for |
| --- | --- |
| Python 3.12 or later | The repository tool and Django services |
| Git | Working with the repository |
| Docker with Compose v2.24+ (for example Docker Desktop) | Running services, their databases and contract mocks |

Install the tool's dependencies once:

```bash
pip install -r scripts/requirements.txt
```

## Commands

| Command | What it does |
| --- | --- |
| `python scripts/se.py check` | The checks CI runs on every PR: catalog, generated files, `srs.md` structure, document links and forbidden files |
| `python scripts/se.py validate s4` | Check the [Docker contract](docker.md) and Compose configuration |
| `python scripts/se.py build s4` | Build runtime and test images |
| `python scripts/se.py test s4` | Run tests and probe HTTP readiness in an isolated project |
| `python scripts/se.py integration` | Probe all development teams together |
| `python scripts/se.py up s1 s4` | Run only the selected teams together |
| `python scripts/se.py up` | Build and run every service that has code |
| `python scripts/se.py up s4` | Build and run one service and its database |
| `python scripts/se.py down` | Stop everything started by `up` |
| `python scripts/se.py mock c1` | Run a mock of a published contract on that service's port |
| `python scripts/se.py fix s4` | Format a service's Python code before opening a PR |

After `up s4`, the service listens on its own port, for example `http://localhost:9104/health/`. Each team's port is in the [services table](../../README.md).

## Running a Django service without Docker

For fast iteration, you can run a service without Docker, using a local SQLite database:

```bash
cd services/s4
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
python src/manage.py migrate
python src/manage.py runserver 9104
pytest                            # the service's tests
```

Put local settings in a `.env` file created from `.env.example`. Never commit `.env`.

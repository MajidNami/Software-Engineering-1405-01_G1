# Docker contract for student teams

Use any framework, database and workers. The course tools use Docker Compose to build and test each team. Install the Python tools from the [local guide](local-run.md) and Docker with Compose v2.24 or newer.

## Start a team

For Django, run the following from the repository root, substituting your team code.

```bash
python scripts/se.py new-service s4
python scripts/se.py validate s4
python scripts/se.py test s4
python scripts/se.py up s4
```

The generator fills missing files and preserves existing work. For another stack, supply the same interface in your own folder. See the [Django skeleton](../../services/_template/) for an example. The generator replaces the placeholders with actual team codes and ports.

## Required interface

- Provide a README, Dockerfile, `.dockerignore`, `.env.example` and `compose.yaml`. Keep local secrets, generated output and private data out of all build contexts. Use example values that work on a clean runner without a real secret or a local `.env`.
- Name services, networks and volumes with the lowercase team prefix, for example `s4-web`, `s4-db` and `s4-private`. Use lowercase letters, digits and hyphens. Each service declares either a local build or an upstream image. Local builds can select a Dockerfile, target and build arguments within the team folder.
- Build `s4-web` locally. Listen on all container interfaces on port 8000. Publish only this port, preferably as `127.0.0.1:9104:8000` for S4. Use the [catalog](../../catalog/services.yaml) port for your team. Respond to unauthenticated `GET /health/` with HTTP 200 when ready. Include required dependencies in readiness.
- Provide `s4-test` with `profiles: [test]`. Run the team's own tests by default. Exit zero on success and nonzero on failure. Declare dependencies and readiness checks if tests need a database. Only this service uses a profile. Coaches review test quality.
- Join web to the default API network. Put each team's other containers on team networks only. Join web to the private network when it needs database access. Other teams can reach a provider in a combined run at an address such as `http://s4-web:8000/health/`. Use published contracts for application requests. Avoid startup dependencies on another team's containers.
- Declare plain, project-local named volumes with short mounts such as `s4-data:/var/lib/data`. Log to standard output and error. Keep secrets in environment variables. Only a team-local `.env` may be used as an environment file.
- Keep the full definition in a single Compose file. The course CLI accepts a restricted subset. Host bind mounts, the Docker socket, privileged containers, host networking, external storage, extra capabilities, arbitrary includes and cross-team builds are forbidden. Check Dockerfiles and commands during review. A passing validator cannot establish the safety of arbitrary code.

## Reproduce CI

Use `python scripts/se.py build s4` for an image build including the test profile. Use `python scripts/se.py test s4` to build, run the test container and start the runtime services. The CLI waits up to 180 seconds for Compose readiness, then retries the HTTP probe for 45 seconds. It removes the temporary test project's containers and volumes on exit. Stop an existing stack using the same ports first.

Run `docker compose up --build` inside your team folder for standalone development. Use `docker compose down` there to stop it. Run the course CLI from the repository root for [combined runs](local-run.md). Local development data persists across normal shutdowns.

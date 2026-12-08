# Final Project – Develop an Advanced Feature and Finalize the Application (Report/History Feature)

FastAPI application where logged-in users manage their own calculations with full
**BREAD** (Browse, Read, Edit, Add, Delete), secured with JWT. The final-project feature is a
**Report/History** section: a statistics summary of the user's calculations, exposed by an API
endpoint and shown on the dashboard. It includes unit / integration / Playwright E2E tests and a
GitHub Actions pipeline that scans the image with Trivy and pushes it to Docker Hub.

- **Docker Hub:** https://hub.docker.com/r/jing212/final-project-is601
- **GitHub Repo:** https://github.com/Jing212/Final-project-IS601

## New Feature: Calculation Statistics

`GET /calculations/stats` (requires `Authorization: Bearer <access_token>`) summarises only the
current user's calculations:

```json
{
  "total": 3,
  "by_type": {"addition": 2, "division": 1},
  "average_operands": 2.33,
  "average_result": 4.67,
  "most_used_type": "addition"
}
```

| Field | Meaning |
| --- | --- |
| `total` | Number of saved calculations |
| `by_type` | Count per operation type |
| `average_operands` | Average number of inputs per calculation (2 decimals) |
| `average_result` | Average of all results (2 decimals) |
| `most_used_type` | Most frequent operation (`null` when there are no calculations) |

How it is built:

- **Logic:** `app/operations/stats.py` – pure function `compute_stats(calculations)`, no DB access, easy to unit test.
- **Schema:** `StatsResponse` (Pydantic) in `app/schemas/calculation.py` validates the response.
- **Route:** `GET /calculations/stats` in `app/main.py`. It is declared **before** `/calculations/{calc_id}`, otherwise `stats` would be parsed as a UUID and return 400.
- **UI:** a Statistics card on `/dashboard` (`templates/dashboard.html`) filled by `loadStats()`, which refreshes on page load and after every add / delete.
- **Database:** no schema change, so **no Alembic migration is needed**.

## BREAD Endpoints

All endpoints require `Authorization: Bearer <access_token>` and only touch the
current user's calculations.

| Operation | Endpoint | Notes |
| --- | --- | --- |
| Browse | `GET /calculations` | All calculations of the logged-in user |
| Read | `GET /calculations/{id}` | 400 for an invalid UUID, 404 if not found / not yours |
| Edit | `PUT /calculations/{id}` | Updates inputs and recomputes the result |
| Add | `POST /calculations` | `{"type": "addition", "inputs": [10, 5]}` |
| Delete | `DELETE /calculations/{id}` | 204 on success, 404 if not found / not yours |
| Stats | `GET /calculations/stats` | Summary described above |

Supported operations: addition, subtraction, multiplication, division (division by zero is rejected).

Auth endpoints: `POST /auth/register`, `POST /auth/login` (returns a JWT). Health check: `GET /health`.

## Front-End

| Page | URL |
| --- | --- |
| Register | http://localhost:8000/register |
| Login | http://localhost:8000/login |
| Dashboard (Statistics / Browse / Add / Delete) | http://localhost:8000/dashboard |
| View a calculation (Read) | `/dashboard/view/{id}` |
| Edit a calculation | `/dashboard/edit/{id}` |
| API docs (Swagger) | http://localhost:8000/docs |
| pgAdmin | http://localhost:5050 |

Client-side validation: at least two numeric inputs (comma-separated), valid operation
type, no division by zero, plus email format / password strength on registration.
The JWT is stored in `localStorage`; missing or expired tokens redirect to `/login`.

## Run the Application

Requirements: Docker Desktop.

```bash
docker compose up --build
```

Then open http://localhost:8000/register, create an account, log in and add a few
calculations on the dashboard to see the Statistics card update.

Run without Docker for the app itself:

```bash
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
docker compose up -d db          # PostgreSQL only
uvicorn app.main:app --reload
```

## Run the Tests

Start PostgreSQL first (`docker compose up -d db`), then:

```bash
playwright install chromium      # one-time browser download

pytest tests/unit -v --no-cov                              # unit tests
pytest tests/integration -v --no-cov                       # integration tests
pytest tests/e2e/test_stats_ui.py -v --no-cov              # Playwright statistics E2E tests
pytest tests/e2e/test_bread_ui.py -v --no-cov              # Playwright BREAD E2E tests
pytest                                                     # everything, with coverage
```

> The test session drops and recreates the database tables, so data in your local
> database is removed. Afterwards run `docker compose restart web`.

### Statistics tests

| Level | File | What it checks |
| --- | --- | --- |
| Unit | `tests/unit/test_stats.py` | `compute_stats`: empty list, single item, several types, missing results |
| Integration | `tests/integration/test_stats_route.py` | 401 without token, empty stats for a new user, correct values, update after delete, users cannot see each other's data |
| E2E (positive) | `tests/e2e/test_stats_ui.py` | New user sees 0 / "-"; stats update after adding two calculations; stats update after delete |
| E2E (negative) | `tests/e2e/test_stats_ui.py` | Invalid input leaves total at 0; `/calculations/stats` without token returns 401 |

BREAD E2E cases live in `tests/e2e/test_bread_ui.py` (add, view, edit, delete, invalid input,
division by zero, unauthenticated access, other users' data).

## CI/CD Pipeline

Defined in `.github/workflows/test.yml`, runs on every push / PR to `main`:

1. **test** – PostgreSQL service, installs dependencies and Playwright, runs unit, integration and E2E tests.
2. **security** – builds the image and scans it with Trivy (fails on fixable HIGH/CRITICAL).
3. **deploy** (only on `main`) – builds a multi-arch image and pushes `latest` and the commit SHA to Docker Hub.

Required secrets in the repo's `production` environment (Settings → Environments):
`DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` (Read & Write access token).

```bash
docker pull jing212/final-project-is601:latest
```

## Project Structure

```
app/            FastAPI app (routes, auth/JWT, models, schemas, operations)
templates/      HTML pages (login, register, dashboard, view, edit)
tests/          unit, integration and e2e (Playwright) tests
docs/           screenshots
Dockerfile      Production image
docker-compose.yml
```

## Screenshots

### GitHub Actions
![GitHub Actions success](docs/github-actions.png)

### Docker Hub
![Docker Hub push](docs/docker-hub.png)

### Statistics on the dashboard
![Statistics card](docs/stats-dashboard.png)

### Playwright tests passing
![Playwright tests](docs/playwright-tests.png)

## Reflection

See [REFLECTION.md](REFLECTION.md).

# Disaster Triage Response API

A RESTful backend API built with **FastAPI, PostgreSQL, and SQLAlchemy** for reporting, viewing, and managing disaster incidents.

The API provides JWT-based authentication, role-based access control, incident filtering and pagination, and database migrations using Alembic.

> **Disclaimer:** This is a learning and portfolio project. It is not a certified emergency dispatch system or a life-safety service.

## Features

- **User management:** Register citizen accounts and retrieve user profiles.
- **Secure authentication:** Password hashing and JWT bearer-token authentication.
- **Role-based access control:** Different permissions for citizens and administrators.
- **Incident reporting:** Authenticated users can submit disaster incident reports.
- **Incident management:** Reporters and administrators can update or delete incidents.
- **Public incident feed:** Browse published incidents without authentication.
- **Incident visibility:** Unpublished incidents are accessible only to their owner or an administrator.
- **Filtering and searching:** Filter incidents by severity, category, type, date range, and description.
- **Pagination and sorting:** Control result limits and ordering.
- **PostgreSQL persistence:** Store application data using SQLAlchemy.
- **Database migrations:** Manage schema changes with Alembic.
- **API documentation:** Interactive Swagger UI and ReDoc.
- **Automated testing:** pytest-based test suite with coverage reporting.
- **Code quality:** Ruff linting and randomized test execution.

## Technology Stack

| Technology        | Purpose                                 |
| ----------------- | --------------------------------------- |
| Python 3.14+      | Programming language                    |
| FastAPI           | REST API framework                      |
| PostgreSQL        | Relational database                     |
| SQLAlchemy        | ORM and database operations             |
| Alembic           | Database migrations                     |
| Pydantic          | Request validation and response schemas |
| Pydantic Settings | Environment configuration               |
| python-jose       | JWT authentication                      |
| bcrypt            | Password hashing                        |
| pytest            | Automated testing                       |
| pytest-cov        | Test coverage                           |
| pytest-randomly   | Randomized test execution               |
| Ruff              | Code linting                            |

## Requirements

- Python 3.14 or later.
- PostgreSQL.
- [uv](https://docs.astral.sh/uv/) package manager.
- Git.

## Getting Started

### 1. Clone the repository

```bash
# Clone this repository using its GitHub URL
git clone https://github.com/Kedar13024/Disaster_Triage_Response_API.git
cd dtrapi
```

Replace the repository URL with your actual GitHub repository URL.

### 2. Install dependencies

```bash
uv sync
```

This creates the virtual environment and installs the project dependencies, including the development dependencies.

### 3. Configure environment variables

Create a local environment file from the example:

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**Windows Command Prompt:**

```cmd
copy .env.example .env
```

Edit `.env` with your PostgreSQL credentials and authentication settings.
Generate a secure JWT signing key before starting the application:

**Windows Command Prompt:**

```cmd
python -c "import secrets; print(secrets.token_hex(32))"

Copy the generated 64-character hexadecimal value into .env as SECRET_KEY.
Use a different secret key for each environment. Never share or commit the generated key.

| Variable               | Description                      |
| ---------------------- | -------------------------------- |
| `DATABASE_USER`        | PostgreSQL username              |
| `DATABASE_PASSWORD`    | PostgreSQL password              |
| `DATABASE_HOST`        | PostgreSQL hostname              |
| `DATABASE_PORT`        | PostgreSQL port                  |
| `DATABASE_NAME`        | Application database name        |
| `SECRET_KEY`           | Secret used to sign JWT tokens   |
| `ALGORITHM`            | JWT signing algorithm            |
| `ACCESS_TOKEN_MINUTES` | Access-token lifetime in minutes |

All eight settings are required.

Keep `.env` private. Never commit real database credentials or JWT signing keys.

### 4. Create the PostgreSQL database

Create the database specified by `DATABASE_NAME` in `.env`.

You can use PostgreSQL's command-line tools or a database management application such as pgAdmin.

Ensure PostgreSQL is running and the configured database credentials have permission to access the database.

### 5. Apply database migrations

From the project root, run:

```bash
uv run alembic upgrade head
```

This applies all available migrations to the configured PostgreSQL database.

### 6. Start the development server

```bash
uv run uvicorn main:app --reload
```

The API will be available at:

- API: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## API Endpoints

### Authentication and Users

| Method | Endpoint           | Access | Description                      |
| ------ | ------------------ | ------ | -------------------------------- |
| `POST` | `/users`           | Public | Register a citizen account       |
| `POST` | `/login`           | Public | Authenticate and obtain a JWT    |
| `GET`  | `/users/{user_id}` | Admin  | Retrieve a user's public profile |

### Incidents

| Method   | Endpoint                   | Access               | Description                       |
| -------- | -------------------------- | -------------------- | --------------------------------- |
| `GET`    | `/incidents`               | Public               | List published incidents          |
| `GET`    | `/incidents/my`            | Authenticated        | List the current user's incidents |
| `GET`    | `/incidents/{incident_id}` | Public / Conditional | Retrieve an incident by ID        |
| `POST`   | `/incidents`               | Authenticated        | Report a new incident             |
| `PATCH`  | `/incidents/{incident_id}` | Owner / Admin        | Update an incident                |
| `DELETE` | `/incidents/{incident_id}` | Owner / Admin        | Delete an incident                |

### Additional Route

| Method | Endpoint | Access | Description                    |
| ------ | -------- | ------ | ------------------------------ |
| `GET`  | `/home`  | Public | Return the API welcome message |

## Authentication

The API uses OAuth2 password-form authentication with JWT bearer tokens.

### 1. Register a user

Send a `POST` request to `/users` with:

```json
{
  "user_fullname": "Alex Example",
  "user_phoneno": "+919876543210",
  "user_email": "alex@example.com",
  "user_password": "choose-a-strong-password"
}
```

New accounts are automatically assigned the `citizen` role.

Passwords are hashed before being stored in PostgreSQL.

### 2. Log in

Send a `POST` request to `/login` using form-encoded fields:

| Field      | Value                    |
| ---------- | ------------------------ |
| `username` | Registered email address |
| `password` | Account password         |

A successful response contains:

```json
{
  "access_token": "<access-token>",
  "token_type": "bearer",
  "role": "citizen"
}
```

### 3. Authorize requests

In Swagger UI:

1. Open `/docs`.
2. Click **Authorize**.
3. Enter your registered email and password.
4. Click **Authorize**.

Swagger obtains and applies the JWT bearer token to authenticated requests.

For direct API requests, include:

```text
Authorization: Bearer <access-token>
```

## Incident Filtering and Pagination

The `GET /incidents` endpoint supports the following query parameters:

| Parameter           | Accepted values                     | Default        |
| ------------------- | ----------------------------------- | -------------- |
| `limit`             | Integer from 1 to 100               | `20`           |
| `skip`              | Non-negative integer                | `0`            |
| `severity`          | `low`, `medium`, `high`, `critical` | No filter      |
| `incident_category` | Supported category values           | No filter      |
| `incident_type`     | Supported incident types            | No filter      |
| `start_date`        | ISO datetime                        | No lower bound |
| `end_date`          | ISO datetime                        | No upper bound |
| `search`            | 1–200 characters                    | No filter      |
| `sort_by`           | `newest`, `oldest`, `severity`      | `newest`       |

Example:

```http
GET /incidents?severity=high&sort_by=newest&limit=10
```

The search parameter matches incident descriptions.

Date filtering supports either date bound independently. When both are supplied, the start date must not be later than the end date.

## Reporting an Incident

Authenticated users can submit an incident through `POST /incidents`.

Example request:

```json
{
  "incident_category": "natural_disaster",
  "incident_type": "flood",
  "description": "Rising water reported near the east bridge."
}
```

The API automatically assigns:

- Incident ID.
- Reporting timestamp.
- Authenticated reporter.
- Default severity.
- Default publication state.

The creation endpoint accepts the fields defined by the `IncidentCreate` schema. Reporter identity is derived from the authenticated user rather than the request body.

## Authorization Rules

| Operation                                 | Citizen | Administrator |
| ----------------------------------------- | ------- | ------------- |
| Register account                          | Yes     | Yes           |
| Browse published incidents                | Yes     | Yes           |
| View own unpublished incidents            | Yes     | Yes           |
| View another user's unpublished incidents | No      | Yes           |
| Report incidents                          | Yes     | Yes           |
| Update own incidents                      | Yes     | Yes           |
| Update another user's incidents           | No      | Yes           |
| Delete own incidents                      | Yes     | Yes           |
| Delete another user's incidents           | No      | Yes           |
| Retrieve user profiles                    | No      | Yes           |

Public incident reads support optional authentication. Missing or invalid credentials do not prevent access to published incidents.

## Running Tests

The test suite uses a separate PostgreSQL database named:

```text
dtr_db_test
```

The database connection credentials are loaded from `.env`.

Create the test database before running the tests.

Run the complete test suite:

```bash
uv run pytest
```

Run tests with coverage:

```bash
uv run pytest --cov=backend --cov-report=term-missing backend/tests/
```

Run tests in randomized order:

```bash
uv run pytest
```

The project includes `pytest-randomly` for randomized test execution.

**Important:** The test fixtures create and drop database tables during testing. Use a dedicated, disposable test database. Never point the test configuration at a database containing data you need to preserve.

## Code Quality

Run Ruff:

```bash
uv run ruff check .
```

Automatically fix supported lint issues:

```bash
uv run ruff check . --fix
```

## Database Migrations

Apply migrations:

```bash
uv run alembic upgrade head
```

View the current migration revision:

```bash
uv run alembic current
```

View migration history:

```bash
uv run alembic history
```

View available migration heads:

```bash
uv run alembic heads
```

## Project Structure

```text
dtrapi/
│
├── backend/
│   ├── app/
│   │   └── api/
│   │       └── v1/
│   │           └── endpoints/
│   │               ├── auth.py
│   │               ├── incidents.py
│   │               └── users.py
│   │
│   ├── alembic/
│   │   ├── versions/
│   │   └── env.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   ├── oauth2.py
│   │   └── security.py
│   │
│   ├── database/
│   │   └── database.py
│   │
│   ├── domain/
│   │   └── incident_taxnomy.py
│   │
│   ├── models/
│   │   └── models.py
│   │
│   ├── schemas/
│   │
│   └── tests/
│       └── conftest.py
│
├── main.py
├── alembic.ini
├── pyproject.toml
├── uv.lock
├── .env.example
└── README.md
```

## Current Limitations

- The API is intended for learning and portfolio demonstration, not real emergency dispatch.
- Incident severity is stored as a string.
- There is no responder assignment or incident status workflow.
- Public incident responses include reporter profile information, including email. This exposure should be reviewed before deployment.
- Authentication currently uses access tokens without refresh-token or account recovery functionality.
- Incident category and type are not validated as a matching pair.
- The `responder` role exists, but does not currently have distinct endpoint permissions.

## Future Improvements

Potential future enhancements include:

- Incident status lifecycle and responder assignment.
- Geographic incident filtering and mapping.
- Improved privacy controls for public incident responses.
- Refresh-token authentication.
- More granular role-based permissions.
- Structured logging and monitoring.
- Production deployment and operational hardening.

---

**Built as a backend engineering portfolio project using FastAPI, PostgreSQL, SQLAlchemy, and Alembic.**

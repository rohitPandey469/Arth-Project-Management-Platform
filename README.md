# ARTH Project Management

ARTH is a small project and task management app. You can make a project, add
people who already have accounts, create tasks, assign them to project
members, and keep track of their status.

The backend uses Django REST Framework. The browser app uses React and Vite.
The backend uses SQLite by default when you run it directly. Docker Compose is
configured to use PostgreSQL instead.

## Run it locally on Windows

You need Python, Node.js, and npm installed. Open two PowerShell windows from
the project folder.

In the first window, start the API:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

In the second window, start the React app:

```powershell
cd frontend
npm ci
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) and create an account.
The API is at [http://localhost:8000/api](http://localhost:8000/api). Its
health check is `/api/health`.

The local backend uses `backend/db.sqlite3`. You do not need to create an
environment file to run it this way. The React app defaults to the local API
address above; `frontend/.env` can override it with `VITE_API_URL`.

## Run with Docker Compose

Docker Desktop must be installed and running. The root `.env` file contains
local Compose settings and is ignored by Git. To start the containers, run
this from the project folder:

```powershell
docker compose up --build
```

Compose starts PostgreSQL, waits for it to be ready, runs the Django
migrations, then starts the API and frontend. Open the same browser addresses
listed above. The database is kept in a named volume when the containers stop.
Use `docker compose down -v` only if you mean to remove that database too.

The values in `.env` and `.env.example` are for a local development machine.
Do not use them for a public or production deployment; set your own secret,
database password, allowed hosts, and CORS origins there.

## What you can do

- Register and sign in with an email and password.
- Create projects, update them, and add existing users as members.
- Create tasks with a priority, due date, and optional assignee.
- Search and filter tasks by status or priority, and browse them by page.
- See project and task counts on the dashboard.

Project owners manage project details and membership. Project members can
create and view tasks. A task's creator or assignee can edit it. Only the
project owner can delete a task, and only while it is still Todo. To mark a
task Completed, it needs an assignee, title, and description.

The API enforces these rules; hiding a button in React is only a usability
choice.

## API routes

All API routes start with `/api`. Interactive API documentation is available
at `/api/docs`, with a readable version at `/api/redoc`.

| Route | What it does |
| --- | --- |
| `/auth/register`, `/auth/login` | Create an account and sign in |
| `/auth/logout`, `/auth/token/refresh`, `/auth/me` | End or refresh a session and read the current user |
| `/projects` | List projects you belong to or create one |
| `/projects/{id}` | View, edit, or delete a project |
| `/projects/{id}/members` | View or add project members |
| `/projects/{id}/members/{user_id}` | Remove a member |
| `/projects/{id}/tasks` | View or create tasks in a project |
| `/tasks` | Search, filter, and paginate tasks you can access |
| `/tasks/{id}` | View, edit, or delete a task |
| `/dashboard/stats` | Read counts for your projects and tasks |

Requests use a bearer access token after login. Successful JSON responses
have `success`, `message`, and `data` fields. Errors include a message and
validation details when available. Delete and logout return `204 No Content`
with no response body.

## Data and tests

The main models are the project, its membership records, and tasks. A project
has one owner and multiple members. Each task belongs to one project and has a
creator and optional assignee. The database prevents a user from being added
to the same project more than once.

To run the backend tests and checks:

```powershell
cd backend
python manage.py test projects
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py spectacular --validate
```

For the API flow and data relationships, see
[docs/architecture.md](docs/architecture.md).

## A few notes

- The browser stores JWTs in local storage for this assignment. For a deployed
  service, review this choice and use secure production settings.
- `backend/.env.example` shows the backend settings used in a container. The
  backend does not load that file automatically when run directly; local
  development works with Django's defaults.
- The Compose configuration is included, but Docker was not available in the
  environment where this project was last checked, so its container startup
  has not been verified there.
- No GitHub push has been made.

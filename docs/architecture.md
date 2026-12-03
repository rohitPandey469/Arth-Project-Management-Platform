# How the app is put together

The React app is the part people use in their browser. It sends HTTP requests
to the Django REST Framework API, which validates the requests, checks who is
allowed to do what, and reads or updates the database through Django's ORM.
The browser never talks to the database directly.

The main backend code lives in `backend/projects/`. Models describe users'
projects, project membership, and tasks. Serializers check incoming values and
shape the API responses. Views handle the endpoints, while `policies.py`
contains the project and task access rules. Django migrations keep the
database schema in step with the models.

The main frontend code lives in `frontend/src/`. React Router selects the
screen for the current URL. The pages call a shared Axios client, which adds
the login token and unwraps the API's success response. The front end hides
some actions from users who should not have them, but the API checks
permissions too; changing the browser cannot grant extra access.

Projects have an owner and members. Membership uses a separate
`ProjectMember` model, so the app can record when someone joined and the
database can prevent duplicate memberships. Tasks belong to a project, record
who created them, and can be assigned to one member. Removing a member clears
their assignments in that project but keeps tasks they created.

SQLite is used when running the backend locally, so getting started does not
require a database server. Docker Compose is set up to use PostgreSQL and keep
its data in a named volume. The Compose setup has not been run in this
environment because Docker is unavailable.

The browser sends a JWT access token with API requests. The access token
expires; a refresh token can get another access token. For this assignment,
the browser keeps these tokens in local storage. That keeps the demo simple,
but a deployed app should review token storage and use production-specific
settings and secrets.

See the [README](../README.md) for how to run the app and try its main
features.

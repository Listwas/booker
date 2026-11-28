# booker

personal book‑tracking / reading‑list app, styled after MyAnimeList. python/fastapi backend + react frontend, book data from [open library](https://openlibrary.org).

thesis project.

[run booker locally](#run-with-docker)

![home](docs/home.png)

<details>
<summary>more screenshots</summary>

![library](docs/library.png)
![book page](docs/book.png)

</details>

## what it does

- browse genre feeds, live search, book pages with descriptions and covers
- personal library: statuses (reading / plan / completed / dropped / hold), page progress, rereads, private notes, custom books, filtering and sorting
- community ratings. the score on a card is the real average of what booker users rated that book, and if nobody here rated it yet, it falls back to open library's reader ratings. no fake numbers
- "picked for you" feed based on the subjects of books you already have
- profile stats: pages read, reading time, status breakdown, books finished per month (start/finish dates get tracked automatically), custom avatar and banner
- polish/english interface, plus on-demand description translation (mymemory)
- library export to csv/json, password change, account deletion, login rate limiting
- demo library for logged-out visitors, light/dark theme
- description translation sends the complete text in UTF-8 chunks of up to 500 bytes; descriptions above 5000 bytes show an explicit limit instead of a partial translation. service quota failures leave the original available
- works on phones too: the library turns into cards on small screens, touch targets get bigger, no ios zoom jumps

## deployment

### run with docker

install docker with compose first. on windows, install [docker desktop](https://www.docker.com/products/docker-desktop/) and open cmd. run the following from the project folder, next to `compose.yaml`.

1. generate a local signing key. this command prints the full line for `.env` and works without python installed on your computer.

   ```sh
   docker run --rm python:3.12-slim python -c "import secrets; print('BOOKER_SECRET_KEY=' + secrets.token_urlsafe(48))"
   ```

2. copy `.env.example` to `.env` and replace the empty `BOOKER_SECRET_KEY=` line with the full line printed above. if your `.env` already has a key, keep using it. make sure the file is named `.env` (with the leading dot).

3. build and start booker, then open http://localhost:8000.

   ```sh
   docker compose up -d --build
   ```

use `docker compose down` to stop the app and `docker compose up -d` to start it again. use `--build` again after changing the code. the database is stored in a named volume and survives rebuilds.

keep `.env` private. for public use, put the app behind an HTTPS reverse proxy and keep the signing key stable across restarts.

### run without docker

without docker, use Python 3.12 and Node.js 22.12 or newer from the 22.x line. from a fresh checkout:

```sh
cd frontend
npm ci
npm run build
cd ../backend
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

copy `.env.example` to `.env` in the repository root. run `python -c "import secrets; print('BOOKER_SECRET_KEY=' + secrets.token_urlsafe(48))"` and replace the empty key line in `.env` with the output. from `backend/`, with the virtual environment active:

```sh
uvicorn main:server --env-file ../.env --host 127.0.0.1 --port 8000
```

this serves the built frontend and the API under `/api`. on Windows, activate the virtual environment with `.venv\Scripts\activate` instead of `source`. bind to `0.0.0.0` only when access from other devices is intended.

## development

backend:

```sh
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --env-file ../.env --reload
```

frontend:

```sh
cd frontend
npm ci
npm run dev     # http://localhost:5173
```

the vite dev server proxies `/api` to the backend, so both need to be running. api docs (swagger) are at http://127.0.0.1:8000/docs.

env: `BOOKER_SECRET_KEY` is required for jwt signing. optional: `BOOKER_DATABASE_URL` to move the sqlite file, `VITE_API_BASE` if the api lives somewhere else. use the same key for each run; changing it signs out existing sessions.

the first start creates the database tables and five reading statuses. later starts keep your accounts and library entries. databases from older schemas are not upgraded automatically; start with a new database instead. for the local backend, stop the server and move `backend/booker.db` outside the project before starting it again. this resets accounts and libraries. docker uses its own database in the named volume, so moving the local file does not reset docker data.

## tests

```sh
# from the repository root, after the installation steps above
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest tests/
cd ../frontend
npm ci
npm test
npm run lint
npm run build
```

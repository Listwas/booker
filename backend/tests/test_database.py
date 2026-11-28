import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent


def run_app(db_path, script):
    result = subprocess.run(
        [sys.executable, "-c", script], cwd=BACKEND,
        env={**os.environ, "BOOKER_DATABASE_URL": f"sqlite:///{db_path}"},
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_first_start_creates_usable_database(tmp_path):
    db_path = tmp_path / "booker.db"
    result = run_app(db_path, """
from fastapi.testclient import TestClient
from main import app
import json
with TestClient(app) as client:
    response = client.post('/register', json={
        'username': 'reader', 'email': 'reader@example.com', 'password': 'secret123',
    })
    print(json.dumps({'status': response.status_code}))
""")
    assert result["status"] == 200
    with sqlite3.connect(db_path) as db:
        tables = {row[0] for row in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )}
        assert tables == {"users", "authors", "books", "statuses", "user_books"}
        assert {row[0] for row in db.execute("SELECT name FROM statuses")} == {
            "reading", "plan", "completed", "dropped", "hold",
        }


def test_restart_preserves_library_and_statuses(tmp_path):
    db_path = tmp_path / "booker.db"
    created = run_app(db_path, """
from fastapi.testclient import TestClient
from main import app
import json
with TestClient(app) as client:
    response = client.post('/register', json={
        'username': 'reader', 'email': 'reader@example.com', 'password': 'secret123',
    })
    assert response.status_code == 200
    response = client.post('/login', data={'username': 'reader', 'password': 'secret123'})
    token = response.json()['access_token']
    response = client.post('/list', headers={'Authorization': f'Bearer {token}'},
                           json={'title': 'My book', 'author': 'Someone', 'status': 'reading'})
    assert response.status_code == 200
    print(json.dumps({'token': token, 'book': response.json()}))
""")
    restored = run_app(db_path, f"""
from fastapi.testclient import TestClient
from main import app
import json
with TestClient(app) as client:
    response = client.get('/list', headers={{'Authorization': 'Bearer {created['token']}'}})
    print(json.dumps({{'status': response.status_code, 'books': response.json()}}))
""")
    assert restored["status"] == 200
    assert len(restored["books"]) == 1
    assert restored["books"][0]["id"] == created["book"]["id"]
    assert restored["books"][0]["title"] == "My book"
    assert restored["books"][0]["status"] == "reading"
    with sqlite3.connect(db_path) as db:
        assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM statuses").fetchone()[0] == 5

"""Integration tests: the real FastAPI app, real services and a real database.

By default they use a temporary SQLite file so they run anywhere. To run them against
PostgreSQL (recommended before a demo), set TEXEYE_TEST_DATABASE_URL to an EMPTY
test database, e.g. postgresql+psycopg://texeye:pw@localhost:5432/texeye_test
"""
import os
import tempfile

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("httpx")

_tmp = tempfile.mkdtemp()
os.environ["TEXEYE_DATABASE_URL"] = os.environ.get("TEXEYE_TEST_DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ["TEXEYE_ENVIRONMENT"] = "test"
os.environ["TEXEYE_PASSWORD_MIN_LENGTH"] = "8"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

import app.models  # noqa: E402,F401
from app.access_control.models import Role, User  # noqa: E402
from app.access_control.passwords import hash_password  # noqa: E402
from app.data_access.db import Base, reset_engine_for_tests  # noqa: E402
from app.main import create_app  # noqa: E402
from app.machine_hardware.models import Machine  # noqa: E402
from app.quality_grading.models import DefectType  # noqa: E402
from seed.seed import sync_roles  # noqa: E402

PW = "Strong-Pass-1"
USERS = {"admin": "Administrator", "op1": "Floor Operator", "op2": "Floor Operator",
         "inv": "Inventory Manager", "qi": "Quality Inspector", "pm": "Production Manager"}


@pytest.fixture()
def engine():
    url = os.environ["TEXEYE_DATABASE_URL"]
    # TestClient runs the app in another thread, so SQLite must allow cross-thread use.
    eng = create_engine(url, connect_args={"check_same_thread": False} if url.startswith("sqlite") else {})
    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    with Session(eng) as db:
        roles = sync_roles(db)
        for uname, rname in USERS.items():
            db.add(User(name=uname.upper(), username=uname, password_hash=hash_password(PW), is_active=True,
                        role_id=roles[rname].role_id))
        db.add_all([Machine(name="Inspection Machine 1"), Machine(name="Inspection Machine 2")])
        db.add_all([DefectType(name="Hole"), DefectType(name="Stain")])
        db.commit()
    reset_engine_for_tests(eng)
    yield eng
    eng.dispose()


@pytest.fixture()
def client(engine):
    with TestClient(create_app()) as c:
        yield c


def web(client: TestClient, username: str, password: str = PW) -> TestClient:
    """Sign in through the web flow; the cookie stays on the client."""
    r = client.post("/api/auth/sign-in", json={"username": username, "password": password, "client": "web"})
    assert r.status_code == 200, r.text
    client.headers["X-TexEye-Client"] = "web"
    return client


def mobile_token(client: TestClient, username: str, password: str = PW) -> dict:
    r = client.post("/api/auth/sign-in", json={"username": username, "password": password, "client": "mobile"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['data']['token']}"}


@pytest.fixture()
def make_client(engine):
    clients = []

    def _make():
        c = TestClient(create_app())
        c.__enter__()
        clients.append(c)
        return c
    yield _make
    for c in clients:
        c.__exit__(None, None, None)


def role_id(engine, name: str) -> int:
    with Session(engine) as db:
        return db.query(Role).filter(Role.name == name).one().role_id

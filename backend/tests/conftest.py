import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["DEMO_MODE"] = "1"
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
# Empty (not removed) so a developer's real keys in backend/.env can never leak into tests.
for _k in ("LLM_PROVIDER", "LLM_API_KEY", "LLM_MODEL"):
    os.environ[_k] = ""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client():
    with TestClient(app) as c:
        c.post("/demo/reset")
        yield c

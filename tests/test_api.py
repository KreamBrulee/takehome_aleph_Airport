"""A bad request gets a clear error, not a crash."""

import pytest
from fastapi.testclient import TestClient

from stand_allocation.api import app

client = TestClient(app)


@pytest.mark.parametrize(
    "method, path, status",
    [
        ("GET", "/stands/NOPE", 404),
        ("POST", "/flights/nope", 404),
        ("POST", "/flights/bad.name", 400),
        ("POST", "/allocations/nope", 400),
    ],
)
def test_bad_request_is_refused(method, path, status):
    assert client.request(method, path).status_code == status

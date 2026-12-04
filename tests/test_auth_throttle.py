import pytest

from .conftest import PASSWORD

LOGIN_URL = "/api/auth/login"
REGISTER_URL = "/api/auth/register"


@pytest.mark.django_db
def test_login_is_throttled_after_ten_attempts(api_client, user):
    for _ in range(10):
        response = api_client.post(
            LOGIN_URL, {"phone": "+380500000001", "password": "wrong-password"}, format="json"
        )
        assert response.status_code == 401

    response = api_client.post(
        LOGIN_URL, {"phone": "+380500000001", "password": PASSWORD}, format="json"
    )

    assert response.status_code == 429
    assert response.json()["error"]["status"] == 429
    assert "access" not in response.json()


def test_login_works_within_limit(api_client, user):
    response = api_client.post(
        LOGIN_URL, {"phone": "+380500000001", "password": PASSWORD}, format="json"
    )

    assert response.status_code == 200
    assert "access" in response.json()


@pytest.mark.django_db
def test_register_is_throttled(api_client):
    for _ in range(10):
        api_client.post(REGISTER_URL, {}, format="json")

    response = api_client.post(REGISTER_URL, {}, format="json")

    assert response.status_code == 429

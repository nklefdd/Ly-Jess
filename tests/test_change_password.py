import pytest

from .conftest import PASSWORD

pytestmark = pytest.mark.django_db

URL = "/api/auth/change-password"
NEW_PASSWORD = "Maple!Harbor519"


def payload(**overrides):
    data = {
        "old_password": PASSWORD,
        "new_password": NEW_PASSWORD,
        "new_password_confirmation": NEW_PASSWORD,
    }
    data.update(overrides)
    return data


def test_user_changes_password(auth_client, user):
    response = auth_client.post(URL, payload(), format="json")

    assert response.status_code == 204
    user.refresh_from_db()
    assert user.check_password(NEW_PASSWORD)
    assert not user.check_password(PASSWORD)


def test_can_log_in_with_new_password(auth_client, api_client, user):
    auth_client.post(URL, payload(), format="json")

    response = api_client.post(
        "/api/auth/login", {"username": user.username, "password": NEW_PASSWORD}, format="json"
    )

    assert response.status_code == 200


def test_without_token_returns_401(api_client, user):
    response = api_client.post(URL, payload(), format="json")

    assert response.status_code == 401


def test_wrong_old_password(auth_client, user):
    response = auth_client.post(URL, payload(old_password="Wrong!Pass000"), format="json")

    assert response.status_code == 400
    assert "old_password" in response.json()["error"]["details"]
    user.refresh_from_db()
    assert user.check_password(PASSWORD)


def test_passwords_do_not_match(auth_client, user):
    response = auth_client.post(
        URL, payload(new_password_confirmation="Other!Pass123"), format="json"
    )

    assert response.status_code == 400
    assert "new_password_confirmation" in response.json()["error"]["details"]


def test_new_password_same_as_old(auth_client, user):
    response = auth_client.post(
        URL, payload(new_password=PASSWORD, new_password_confirmation=PASSWORD), format="json"
    )

    assert response.status_code == 400
    assert "new_password" in response.json()["error"]["details"]


@pytest.mark.parametrize("weak", ["12345678", "password"])
def test_weak_new_password(auth_client, user, weak):
    response = auth_client.post(
        URL, payload(new_password=weak, new_password_confirmation=weak), format="json"
    )

    assert response.status_code == 400
    assert "new_password" in response.json()["error"]["details"]


def test_missing_fields(auth_client, user):
    response = auth_client.post(URL, {}, format="json")

    assert response.status_code == 400
    details = response.json()["error"]["details"]
    assert {"old_password", "new_password", "new_password_confirmation"} <= details.keys()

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


def test_password_change_revokes_sessions_on_other_devices(auth_client, api_client, user):
    credentials = {"username": user.username, "password": PASSWORD}
    first = api_client.post("/api/auth/login", credentials, format="json").json()
    second = api_client.post("/api/auth/login", credentials, format="json").json()

    assert auth_client.post(URL, payload(), format="json").status_code == 204

    for session in (first, second):
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {session["access"]}')
        assert api_client.get("/api/auth/me").status_code == 401
        api_client.credentials()
        refresh = api_client.post(
            "/api/auth/refresh", {"refresh": session["refresh"]}, format="json"
        )
        assert refresh.status_code == 401

    credentials["password"] = NEW_PASSWORD
    login = api_client.post("/api/auth/login", credentials, format="json")
    assert login.status_code == 200
    refresh = api_client.post(
        "/api/auth/refresh", {"refresh": login.json()["refresh"]}, format="json"
    )
    assert refresh.status_code == 200
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.json()["access"]}')
    assert api_client.get("/api/auth/me").status_code == 200


def test_rejected_password_change_keeps_sessions_valid(auth_client, api_client, user):
    credentials = {"phone": user.phone, "password": PASSWORD}
    login = api_client.post("/api/auth/login", credentials, format="json")
    assert login.status_code == 200
    assert auth_client.post(URL, payload(old_password="wrong"), format="json").status_code == 400

    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {login.json()["access"]}')
    assert api_client.get("/api/auth/me").status_code == 200
    refresh = api_client.post(
        "/api/auth/refresh", {"refresh": login.json()["refresh"]}, format="json"
    )
    assert refresh.status_code == 200

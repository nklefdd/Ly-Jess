import pytest
from django.core.cache import cache
from django.db import connections
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User

PASSWORD = "River!Amber872"


@pytest.fixture(scope="session")
def django_db_modify_db_settings(
    django_db_modify_db_settings_parallel_suffix, request, tmp_path_factory,
):
    if any(item.get_closest_marker("browser") for item in request.session.items):
        test_database = tmp_path_factory.mktemp("browser-db") / "storefront.sqlite3"
        connections["default"].settings_dict["TEST"]["NAME"] = str(test_database)


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="olena", email="olena@example.com", phone="+380500000001",
        password=PASSWORD,
    )


@pytest.fixture
def admin(db):
    return User.objects.create_user(
        username="admin", email="admin@example.com", phone="+380500000002",
        password=PASSWORD, is_staff=True,
    )


def client_for(user):
    client = APIClient()
    token = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


@pytest.fixture
def auth_client(user):
    return client_for(user)


@pytest.fixture
def admin_client(admin):
    return client_for(admin)


@pytest.fixture(autouse=True)
def clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()

from json import dumps

import requests
from django.core.cache import cache

from orders.nova_poshta import PARCEL_LOCKER_TYPE, verified_city_name

CITY_ID = "8d5a980d-391c-11dd-90d9-001a92567626"


def test_directory_search_and_city_scoped_branches(auth_client, settings, monkeypatch):
    cache.clear()
    settings.NOVA_POSHTA_API_KEY = ""
    calls = []

    def post(url, *, json, timeout, allow_redirects):
        calls.append((json["calledMethod"], json["methodProperties"]))
        response = requests.Response()
        response.status_code = 200
        data = [{"Ref": CITY_ID, "Description": "Київ", "AreaDescription": "Київська"}]
        if json["calledMethod"] == "getWarehouses":
            data = [{"Ref": "branch-67", "Description": "Відділення №67: вул. Данькевича, 16"}]
        response._content = dumps({
            "success": True, "data": data, "info": {"totalCount": 44},
        }).encode()
        return response

    monkeypatch.setattr("orders.nova_poshta.requests.post", post)
    cities = auth_client.get("/api/delivery/cities", {"q": "К"})
    assert cities.status_code == 200
    result = cities.json()
    assert result["next_page"] == 2
    assert len(result["results"]) == 1
    city = result["results"][0]
    assert verified_city_name(city.pop("selection")) == "Київ"
    assert city == {"id": CITY_ID, "name": "Київ", "region": "Київська"}
    assert auth_client.get("/api/delivery/cities", {"q": "К"}).status_code == 200
    page_two = auth_client.get("/api/delivery/cities", {"q": "К", "page": 2})
    assert page_two.json()["next_page"] is None
    branches = auth_client.get("/api/delivery/branches", {"city": CITY_ID, "q": "67"})
    assert branches.status_code == 200
    assert branches.json()[0]["name"].startswith("Відділення №67")
    assert calls == [
        ("getCities", {"FindByString": "К", "Page": "1", "Limit": "30"}),
        ("getCities", {"FindByString": "К", "Page": "2", "Limit": "30"}),
        ("getWarehouses", {"CityRef": CITY_ID, "FindByString": "67", "Limit": "12"}),
    ]


def test_directory_rejects_bad_requests_and_reports_outage(api_client, auth_client, monkeypatch):
    cache.clear()

    def timeout(*args, **kwargs):
        raise requests.Timeout

    monkeypatch.setattr("orders.nova_poshta.requests.post", timeout)
    assert api_client.get("/api/delivery/cities", {"q": "Львів"}).status_code == 401
    assert auth_client.get("/api/delivery/cities", {"q": ""}).json() == {
        "results": [], "next_page": None,
    }
    assert auth_client.get("/api/delivery/branches", {"city": "invalid"}).status_code == 400
    assert auth_client.get("/api/delivery/cities", {"q": "Львів"}).status_code == 503


def test_locker_search_returns_working_lockers_with_coordinates(auth_client, monkeypatch):
    def lookup(method, **properties):
        assert method == "getWarehouses"
        assert properties == {
            "CityRef": CITY_ID, "FindByString": "67",
            "TypeOfWarehouseRef": PARCEL_LOCKER_TYPE, "limit": 60,
        }
        return [
            {"Ref": "a", "Description": "Відділення №67", "CategoryOfWarehouse": "Branch"},
            {
                "Ref": "b", "Description": "Поштомат №67", "CategoryOfWarehouse": "Postomat",
                "Latitude": "50.52", "Longitude": "30.61", "WarehouseStatus": "Working",
            },
            {
                "Ref": "c", "Description": "Поштомат №167", "CategoryOfWarehouse": "Postomat",
                "WarehouseStatus": "Closed",
            },
        ]

    monkeypatch.setattr("orders.nova_poshta.directory_lookup", lookup)
    response = auth_client.get(
        "/api/delivery/branches", {"city": CITY_ID, "q": "67", "kind": "locker", "limit": 60},
    )
    assert response.status_code == 200
    assert response.json() == [
        {"id": "b", "name": "Поштомат №67", "kind": "locker", "coordinates": [50.52, 30.61]},
    ]


def test_locker_map_loads_points_from_later_pages(auth_client, monkeypatch):
    cache.clear()

    def post(url, *, json, timeout, allow_redirects):
        params = json["methodProperties"]
        assert params["Limit"] == "1000"
        assert params["TypeOfWarehouseRef"] == PARCEL_LOCKER_TYPE
        rows = [] if params["Page"] == "1" else [{
            "Ref": "locker-5875", "Description": "Поштомат №5875: просп. Леоніда Каденюка, 12",
            "CategoryOfWarehouse": "Postomat", "Latitude": "50.447352", "Longitude": "30.628836",
        }]
        response = requests.Response()
        response.status_code = 200
        response._content = dumps({
            "success": True, "data": rows, "info": {"totalCount": 1001},
        }).encode()
        return response

    monkeypatch.setattr("orders.nova_poshta.requests.post", post)
    url = "/api/delivery/lockers"
    response = auth_client.get(url, {"city": CITY_ID})
    assert response.json() == {"results": [], "next_page": 2}
    response = auth_client.get(url, {"city": CITY_ID, "page": 2})
    assert response.json() == {
        "next_page": None,
        "results": [{
            "id": "locker-5875", "name": "Поштомат №5875: просп. Леоніда Каденюка, 12",
            "kind": "locker", "coordinates": [50.447352, 30.628836],
        }],
    }

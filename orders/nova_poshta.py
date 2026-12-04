from hashlib import sha256

import requests
from django.conf import settings
from django.core import signing
from django.core.cache import cache
from rest_framework.exceptions import APIException

API_URL = "https://api.novaposhta.ua/v2.0/json/"
RESULT_LIMIT = 12
CITY_PAGE_SIZE = 30
LOCKER_MAP_PAGE_SIZE = 1000
CITY_SELECTION_SALT = "orders.nova-poshta-city"
PARCEL_LOCKER_TYPE = "f9316480-5f2d-425d-bc2c-ac7cd29decf0"


class DirectoryUnavailable(APIException):
    status_code = 503
    default_detail = "Довідник Нової пошти тимчасово недоступний."


def directory_lookup(method, *, limit=RESULT_LIMIT, **properties):
    rows, _ = directory_page(method, limit=limit, **properties)
    return rows


def directory_page(method, *, limit=RESULT_LIMIT, map_points=False, **properties):
    key = sha256(repr((method, limit, map_points, properties)).encode()).hexdigest()
    cache_key = f"nova-poshta-page:{key}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    payload = {
        "modelName": "AddressGeneral",
        "calledMethod": method,
        "methodProperties": {**properties, "Limit": str(limit)},
    }
    if settings.NOVA_POSHTA_API_KEY:
        payload["apiKey"] = settings.NOVA_POSHTA_API_KEY
    try:
        response = requests.post(API_URL, json=payload, timeout=4, allow_redirects=False)
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise DirectoryUnavailable() from exc

    if not isinstance(data, dict) or not data.get("success"):
        raise DirectoryUnavailable()
    if not isinstance(data.get("data"), list):
        raise DirectoryUnavailable()
    rows = [row for row in data["data"][:limit] if isinstance(row, dict)]
    info = data.get("info")
    total = info.get("totalCount") if isinstance(info, dict) else None
    if map_points:
        total = (
            total if type(total) is int
            else (int(properties["Page"]) - 1) * limit + len(rows) + (len(rows) == limit)
        )
        rows = [point for point in warehouse_points(rows, "locker") if point["coordinates"]]
    result = (rows, total if type(total) is int else None)
    cache.set(cache_key, result, timeout=900)
    return result


def city_selection(city_id, name):
    return signing.dumps({"id": city_id, "name": name}, salt=CITY_SELECTION_SALT)


def verified_city_name(selection):
    return signing.loads(selection, salt=CITY_SELECTION_SALT, max_age=86400)["name"]


def delivery_points(city_id, term, kind, limit):
    properties = {"CityRef": city_id, "FindByString": term}
    if kind == "locker":
        properties["TypeOfWarehouseRef"] = PARCEL_LOCKER_TYPE
    lookup_limit = max(60, limit) if kind == "branch" else limit
    rows = directory_lookup("getWarehouses", limit=lookup_limit, **properties)
    return list(warehouse_points(rows, kind))[:limit]


def locker_map_page(city_id, term, page):
    rows, total = directory_page(
        "getWarehouses", CityRef=city_id, FindByString=term, Page=str(page),
        TypeOfWarehouseRef=PARCEL_LOCKER_TYPE, limit=LOCKER_MAP_PAGE_SIZE, map_points=True,
    )
    next_page = page + 1 if page * LOCKER_MAP_PAGE_SIZE < total else None
    return {"results": rows, "next_page": next_page}


def warehouse_points(rows, kind):
    for row in rows:
        if not row.get("Ref") or not row.get("Description"):
            continue
        if row.get("WarehouseStatus", "Working") != "Working":
            continue
        is_locker = (row.get("CategoryOfWarehouse") == "Postomat"
                     or row.get("TypeOfWarehouse") == PARCEL_LOCKER_TYPE)
        point_kind = "locker" if is_locker else "branch"
        if kind and kind != point_kind:
            continue
        yield {
            "id": row["Ref"],
            "name": row["Description"][:120],
            "kind": point_kind,
            "coordinates": point_coordinates(row),
        }


def point_coordinates(row):
    try:
        latitude, longitude = float(row["Latitude"]), float(row["Longitude"])
    except (KeyError, ValueError, TypeError):
        return None
    if -90 <= latitude <= 90 and -180 <= longitude <= 180 and (latitude or longitude):
        return [latitude, longitude]
    return None

def test_openapi_schema_lists_main_endpoints(api_client, db):
    response = api_client.get("/api/schema", {"format": "json"})

    assert response.status_code == 200
    paths = response.json()["paths"]
    for path in ["/api/auth/login", "/api/products", "/api/orders", "/api/cart"]:
        assert path in paths


def test_swagger_page_is_public(api_client, db):
    response = api_client.get("/api/docs")

    assert response.status_code == 200
    assert b"swagger" in response.content.lower()

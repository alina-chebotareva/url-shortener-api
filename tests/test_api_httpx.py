import pytest
from uuid import uuid4
from httpx import ASGITransport, AsyncClient

from app.main import app


def unique_name(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:8]}"


@pytest.mark.anyio
async def test_root_httpx():
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "URL Shortener API"}


@pytest.mark.anyio
async def test_health_httpx():
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.anyio
async def test_register_user_httpx():
    username = unique_name("httpxuser")
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post(
            "/register",
            json={"username": username, "password": "123456"}
        )

    assert response.status_code == 200
    assert response.json()["message"] == "User registered successfully"


@pytest.mark.anyio
async def test_register_invalid_body_httpx():
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/register", json={})

    assert response.status_code in (400, 422)


@pytest.mark.anyio
async def test_login_user_httpx():
    username = unique_name("httpxlogin")
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post("/register", json={"username": username, "password": "123456"})

        response = await ac.post(
            "/login",
            json={"username": username, "password": "123456"}
        )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


@pytest.mark.anyio
async def test_login_invalid_user_httpx():
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post(
            "/login",
            json={"username": "wronguser", "password": "wrongpass"}
        )

    assert response.status_code == 401


@pytest.mark.anyio
async def test_create_short_link_without_auth_httpx():
    alias = unique_name("alias")
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post(
            "/links/shorten",
            json={
                "original_url": "https://example.com",
                "custom_alias": alias,
                "expires_at": None
            }
        )

    assert response.status_code == 200
    data = response.json()
    assert data["short_code"] == alias


@pytest.mark.anyio
async def test_create_short_link_invalid_body_httpx():
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/links/shorten", json={})

    assert response.status_code in (400, 422)


@pytest.mark.anyio
async def test_create_short_link_invalid_url_httpx():
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post(
            "/links/shorten",
            json={"original_url": "not-a-url"}
        )

    assert response.status_code in (400, 422)


@pytest.mark.anyio
async def test_duplicate_alias_httpx():
    alias = unique_name("dup")
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post(
            "/links/shorten",
            json={
                "original_url": "https://dup1.com",
                "custom_alias": alias
            }
        )

        response = await ac.post(
            "/links/shorten",
            json={
                "original_url": "https://dup2.com",
                "custom_alias": alias
            }
        )

    assert response.status_code == 400


@pytest.mark.anyio
async def test_search_link_httpx():
    alias = unique_name("search")
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post(
            "/links/shorten",
            json={
                "original_url": "https://searchtest.com",
                "custom_alias": alias
            }
        )

        response = await ac.get(
            "/links/search",
            params={"original_url": "https://searchtest.com/"}
        )

    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.anyio
async def test_search_not_found_httpx():
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get(
            "/links/search",
            params={"original_url": "https://no-such-link.com"}
        )

    assert response.status_code == 404


@pytest.mark.anyio
async def test_redirect_httpx():
    alias = unique_name("redirect")
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post(
            "/links/shorten",
            json={
                "original_url": "https://redirect-httpx.com",
                "custom_alias": alias
            }
        )

        response = await ac.get(f"/links/{alias}", follow_redirects=False)

    assert response.status_code in (302, 307)


@pytest.mark.anyio
async def test_redirect_not_found_httpx():
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/links/not_exist_alias", follow_redirects=False)

    assert response.status_code == 404


@pytest.mark.anyio
async def test_link_stats_httpx():
    alias = unique_name("stats")
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post(
            "/links/shorten",
            json={
                "original_url": "https://statstest.com",
                "custom_alias": alias
            }
        )

        response = await ac.get(f"/links/{alias}/stats")

    assert response.status_code == 200


@pytest.mark.anyio
async def test_link_stats_not_found_httpx():
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/links/not_existing_alias/stats")

    assert response.status_code == 404


@pytest.mark.anyio
async def test_update_link_with_auth_httpx():
    username = unique_name("owner")
    alias = unique_name("update")
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post("/register", json={"username": username, "password": "123456"})
        login = await ac.post("/login", json={"username": username, "password": "123456"})
        token = login.json()["access_token"]

        await ac.post(
            "/links/shorten",
            json={
                "original_url": "https://before-update.com",
                "custom_alias": alias
            },
            headers={"Authorization": f"Bearer {token}"}
        )

        response = await ac.put(
            f"/links/{alias}",
            json={"original_url": "https://after-update.com"},
            headers={"Authorization": f"Bearer {token}"}
        )

    assert response.status_code == 200
    assert response.json() == {"message": "Link updated"}


@pytest.mark.anyio
async def test_delete_link_with_auth_httpx():
    username = unique_name("owner")
    alias = unique_name("delete")
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post("/register", json={"username": username, "password": "123456"})
        login = await ac.post("/login", json={"username": username, "password": "123456"})
        token = login.json()["access_token"]

        await ac.post(
            "/links/shorten",
            json={
                "original_url": "https://before-delete.com",
                "custom_alias": alias
            },
            headers={"Authorization": f"Bearer {token}"}
        )

        response = await ac.delete(
            f"/links/{alias}",
            headers={"Authorization": f"Bearer {token}"}
        )

    assert response.status_code == 200
    assert response.json() == {"message": "Link deleted"}


@pytest.mark.anyio
async def test_delete_link_without_auth_httpx():
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.delete("/links/some_alias")

    assert response.status_code in (401, 403)


@pytest.mark.anyio
async def test_update_link_forbidden_for_another_user_httpx():
    owner = unique_name("owner")
    other = unique_name("other")
    alias = unique_name("forbidden")
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post("/register", json={"username": owner, "password": "123456"})
        login1 = await ac.post("/login", json={"username": owner, "password": "123456"})
        token1 = login1.json()["access_token"]

        await ac.post(
            "/links/shorten",
            json={
                "original_url": "https://owner-link.com",
                "custom_alias": alias
            },
            headers={"Authorization": f"Bearer {token1}"}
        )

        await ac.post("/register", json={"username": other, "password": "123456"})
        login2 = await ac.post("/login", json={"username": other, "password": "123456"})
        token2 = login2.json()["access_token"]

        response = await ac.put(
            f"/links/{alias}",
            json={"original_url": "https://hacked.com"},
            headers={"Authorization": f"Bearer {token2}"}
        )

    assert response.status_code == 403
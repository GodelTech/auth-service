from typing import Any, Optional
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi import status
from httpx import AsyncClient

from src.business_logic.services.jwt_token import JWTService

REDIRECT_URI = "http://127.0.0.1:8888/callback/"
NONCE = "n-0S6_WzA2Mj"


async def authorize(
    client: AsyncClient, response_type: str, nonce: Optional[str]
) -> dict[str, list[str]]:
    params = {
        "client_id": "test_client",
        "response_type": response_type,
        "scope": "openid profile",
        "redirect_uri": REDIRECT_URI,
        "username": "TestClient",
        "password": "test_password",
    }
    if nonce is not None:
        params["nonce"] = nonce
    response = await client.request(
        "POST",
        "/authorize/",
        data=params,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == status.HTTP_302_FOUND
    return parse_qs(urlparse(response.headers["Location"]).query)


async def exchange_code(client: AsyncClient, code: str) -> dict[str, Any]:
    response = await client.request(
        "POST",
        "/token/",
        data={
            "client_id": "test_client",
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": REDIRECT_URI,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == status.HTTP_200_OK
    return response.json()


async def decode(token: str) -> dict[str, Any]:
    return await JWTService().decode_token_no_aud_iss_check(token=token)


@pytest.mark.usefixtures("engine", "pre_test_setup")
@pytest.mark.asyncio
class TestAuthorizationCodeFlowNonce:
    async def test_code_flow_id_token_carries_nonce(
        self, client: AsyncClient
    ) -> None:
        query = await authorize(client, "code", NONCE)
        tokens = await exchange_code(client, query["code"][0])
        id_token = await decode(tokens["id_token"])
        assert id_token["nonce"] == NONCE

    async def test_code_flow_without_nonce_has_no_nonce_claim(
        self, client: AsyncClient
    ) -> None:
        query = await authorize(client, "code", None)
        tokens = await exchange_code(client, query["code"][0])
        id_token = await decode(tokens["id_token"])
        assert "nonce" not in id_token

    async def test_nonce_is_not_shared_between_codes(
        self, client: AsyncClient
    ) -> None:
        first = await authorize(client, "code", "first-nonce")
        second = await authorize(client, "code", "second-nonce")
        second_tokens = await exchange_code(client, second["code"][0])
        first_tokens = await exchange_code(client, first["code"][0])
        first_claims = await decode(first_tokens["id_token"])
        second_claims = await decode(second_tokens["id_token"])
        assert first_claims["nonce"] == "first-nonce"
        assert second_claims["nonce"] == "second-nonce"

    async def test_refresh_token_grant_id_token_has_no_nonce(
        self, client: AsyncClient
    ) -> None:
        query = await authorize(client, "code", NONCE)
        tokens = await exchange_code(client, query["code"][0])
        response = await client.request(
            "POST",
            "/token/",
            data={
                "client_id": "test_client",
                "grant_type": "refresh_token",
                "refresh_token": tokens["refresh_token"],
                "redirect_uri": REDIRECT_URI,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        assert response.status_code == status.HTTP_200_OK
        assert "nonce" not in await decode(response.json()["id_token"])

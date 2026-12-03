from typing import Any, Optional
from urllib.parse import parse_qs, urlparse

import mock
import pytest

from src.business_logic.authorization.dto import AuthRequestModel
from src.business_logic.authorization.service_impls import (
    IdTokenAuthService,
    IdTokenTokenAuthService,
)
from src.business_logic.jwt_manager import JWTManager

NONCE = "n-0S6_WzA2Mj"


def make_service(service_class: Any) -> Any:
    user_repo = mock.MagicMock()
    user_repo.get_user_by_username = mock.AsyncMock(
        return_value=mock.MagicMock(id=1)
    )
    return service_class(
        client_validator=mock.AsyncMock(),
        redirect_uri_validator=mock.AsyncMock(),
        scope_validator=mock.AsyncMock(),
        user_credentials_validator=mock.AsyncMock(),
        user_repo=user_repo,
        jwt_manager=JWTManager(),
    )


def make_request(response_type: str, nonce: Optional[str]) -> AuthRequestModel:
    return AuthRequestModel(
        client_id="test_client",
        response_type=response_type,
        scope="openid profile",
        redirect_uri="http://127.0.0.1:8888/callback/",
        username="TestClient",
        password="test_password",
        nonce=nonce,
    )


async def get_id_token_claims(
    service_class: Any, response_type: str, nonce: Optional[str]
) -> dict[str, Any]:
    service = make_service(service_class)
    redirect_url = await service.get_redirect_url(
        make_request(response_type, nonce)
    )
    id_token = parse_qs(urlparse(redirect_url).query)["id_token"][0]
    return await JWTManager().decode_token_no_aud_iss_check(token=id_token)


IMPLICIT_SERVICES = [
    (IdTokenAuthService, "id_token"),
    (IdTokenTokenAuthService, "id_token token"),
]


@pytest.mark.asyncio
class TestImplicitFlowNonce:
    @pytest.mark.parametrize("service_class, response_type", IMPLICIT_SERVICES)
    async def test_id_token_carries_nonce(
        self, service_class: Any, response_type: str
    ) -> None:
        claims = await get_id_token_claims(service_class, response_type, NONCE)
        assert claims["nonce"] == NONCE

    @pytest.mark.parametrize("service_class, response_type", IMPLICIT_SERVICES)
    async def test_id_token_without_nonce_has_no_nonce_claim(
        self, service_class: Any, response_type: str
    ) -> None:
        claims = await get_id_token_claims(service_class, response_type, None)
        assert "nonce" not in claims

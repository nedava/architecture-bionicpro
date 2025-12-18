from functools import lru_cache

import httpx
import jwt
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose.exceptions import JWKError
from jose import jwk, JWTError

from Task2.api_app.config import KEYCLOAK_JWKS_URL


security = HTTPBearer()


class KeycloakAuth:
    def __init__(self, jwks_url: str):
        self.jwks_url = jwks_url

    @lru_cache()
    def get_jwks(self):
        """Кэшированное получение JWKS"""
        try:
            response = httpx.get(self.jwks_url)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to fetch JWKS: {str(e)}"
            )

    def get_public_key(self, token: str):
        """Получение публичного ключа для верификации токена"""
        try:
            # Получаем заголовок токена без валидации
            unverified_header = jwt.get_unverified_header(token)

            # Получаем JWKS
            jwks = self.get_jwks()

            # Ищем подходящий ключ
            for key in jwks.get("keys", []):
                if key["kid"] == unverified_header.get("kid"):
                    return jwk.construct(key)

            raise HTTPException(
                status_code=401,
                detail="No matching key found in JWKS"
            )
        except (JWTError, JWKError) as e:
            raise HTTPException(
                status_code=401,
                detail=f"Invalid token header: {str(e)}"
            )

    async def validate_token(self, token: str):
        """Валидация JWT токена"""
        try:
            # Получаем публичный ключ
            public_key = self.get_public_key(token)

            # Декодируем и валидируем токен
            payload = jwt.decode(
                token,
                public_key.to_pem(),
                algorithms=["RS256"],
                options={
                    "verify_signature": True,
                }
            )

            return payload

        except Exception as e:
            raise HTTPException(
                status_code=401,
                detail=f"Invalid token: {str(e)}"
            )


auth = KeycloakAuth(KEYCLOAK_JWKS_URL)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """Зависимость для получения текущего пользователя"""
    if credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication scheme"
        )

    token = credentials.credentials
    return await auth.validate_token(token)

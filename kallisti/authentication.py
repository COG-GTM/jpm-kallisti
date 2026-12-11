from django.conf import settings
from kallisticore.authentication import KallistiUser
from kallisticore.lib.authentication.jwt import JwtHandler
from rest_framework import authentication
from rest_framework.exceptions import AuthenticationFailed


class JWTAuthentication(authentication.BaseAuthentication):
    """Verifies the bearer JWT against KALLISTI_AUTH_JWKS_URI and
    KALLISTI_AUTH_JWT_AUDIENCE, and rejects every request when they are
    not configured."""

    def authenticate(self, request):
        jwks_uri = getattr(settings, 'KALLISTI_AUTH_JWKS_URI', '') or \
            getattr(settings, 'KALLISTI_AUTH_JWKS_URL', '')
        audience = getattr(settings, 'KALLISTI_AUTH_JWT_AUDIENCE', '')
        if not (jwks_uri and audience):
            raise AuthenticationFailed(
                'Kallisti API authentication is not configured.')

        token_type, _, access_token = \
            request.META.get('HTTP_AUTHORIZATION', '').partition(' ')
        if token_type != 'Bearer' or not access_token:
            raise AuthenticationFailed('Invalid user token.')

        try:
            claims = JwtHandler(jwks_uri, audience).decode(access_token) or {}
        except Exception:
            raise AuthenticationFailed('Invalid user token.')

        token_audience = claims.get('aud')
        if audience not in (token_audience if isinstance(token_audience, list)
                            else [token_audience]):
            raise AuthenticationFailed('Invalid token audience.')
        if 'exp' not in claims:
            raise AuthenticationFailed('Token has no expiry.')

        claim_key = getattr(settings, 'KALLISTI_CLAIM_USER_ID_KEY', 'sub')
        user_id = claims.get(claim_key)
        if not user_id:
            raise AuthenticationFailed('Cannot check user token.')
        return KallistiUser(user_id=user_id, claims=claims), None

    def authenticate_header(self, request):
        return 'Bearer'

from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.test import override_settings
from django.urls import reverse
from kallisticore.authentication import KallistiUser
from rest_framework import status
from rest_framework.test import APITestCase

from kallisti.authentication import JWTAuthentication
from kallisti.permissions import IsAuthenticatedUser

EXPERIMENT = {
    'name': 'pod termination',
    'description': 'terminate a pod',
    'metadata': {},
    'parameters': {},
    'steps': [{'step': 'Wait', 'do': 'cm.wait',
               'where': {'time_in_seconds': 1}}]
}


class TestChaosApiRequiresAuthentication(APITestCase):

    def test_default_auth_and_permission_classes_are_not_permissive(self):
        self.assertIs(settings.KALLISTI_API_AUTH_CLASS, JWTAuthentication)
        self.assertIs(settings.KALLISTI_API_PERMISSION_CLASS,
                      IsAuthenticatedUser)

    def test_unauthenticated_experiment_list_is_rejected(self):
        response = self.client.get(reverse('experiment-list'))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unauthenticated_experiment_create_is_rejected(self):
        response = self.client.post(reverse('experiment-list'), EXPERIMENT,
                                    format='json')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unauthenticated_trial_create_is_rejected(self):
        response = self.client.post(reverse('trial-list'), {}, format='json')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @override_settings(KALLISTI_AUTH_JWKS_URI='',
                       KALLISTI_AUTH_JWT_AUDIENCE='')
    def test_bearer_token_rejected_when_jwt_verification_not_configured(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer a.b.c')

        response = self.client.get(reverse('experiment-list'))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @override_settings(KALLISTI_AUTH_JWKS_URI='https://idp.example/jwks',
                       KALLISTI_AUTH_JWT_AUDIENCE='kallisti')
    def test_invalid_bearer_token_is_rejected(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer a.b.c')

        with mock.patch('kallisti.authentication.JwtHandler') as handler:
            handler.return_value.decode.side_effect = Exception(
                'GET http://jwks.internal/keys?secret=x failed')
            response = self.client.get(reverse('experiment-list'))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data['detail'], 'Invalid user token.')

    @override_settings(KALLISTI_AUTH_JWKS_URI='https://idp.example/jwks',
                       KALLISTI_AUTH_JWT_AUDIENCE='kallisti')
    def test_verified_bearer_token_is_accepted(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer a.b.c')

        with mock.patch('kallisti.authentication.JwtHandler') as handler:
            handler.return_value.decode.return_value = {
                'sub': 'alice', 'aud': 'kallisti', 'exp': 4102444800}
            response = self.client.get(reverse('experiment-list'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        handler.assert_called_once_with('https://idp.example/jwks',
                                        'kallisti')

    @override_settings(KALLISTI_AUTH_JWKS_URI='https://idp.example/jwks',
                       KALLISTI_AUTH_JWT_AUDIENCE='kallisti')
    def test_bearer_token_without_audience_is_rejected(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer a.b.c')

        with mock.patch('kallisti.authentication.JwtHandler') as handler:
            handler.return_value.decode.return_value = {'sub': 'alice'}
            response = self.client.get(reverse('experiment-list'))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @override_settings(KALLISTI_AUTH_JWKS_URI='https://idp.example/jwks',
                       KALLISTI_AUTH_JWT_AUDIENCE='kallisti')
    def test_bearer_token_without_expiry_is_rejected(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer a.b.c')

        with mock.patch('kallisti.authentication.JwtHandler') as handler:
            handler.return_value.decode.return_value = {'sub': 'alice',
                                                        'aud': 'kallisti'}
            response = self.client.get(reverse('experiment-list'))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @override_settings(KALLISTI_AUTH_JWKS_URI='',
                       KALLISTI_AUTH_JWKS_URL='https://idp.example/jwks',
                       KALLISTI_AUTH_JWT_AUDIENCE='kallisti')
    def test_legacy_jwks_url_setting_is_used(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer a.b.c')

        with mock.patch('kallisti.authentication.JwtHandler') as handler:
            handler.return_value.decode.return_value = {
                'sub': 'alice', 'aud': 'kallisti', 'exp': 4102444800}
            response = self.client.get(reverse('experiment-list'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        handler.assert_called_once_with('https://idp.example/jwks',
                                        'kallisti')

    def test_trial_stop_denies_anonymous_user_from_auth_class(self):
        anonymous = (KallistiUser('anonymous_user'), None)

        with mock.patch.object(JWTAuthentication, 'authenticate',
                               return_value=anonymous):
            response = self.client.put(
                reverse('trial-stop', args=['00000000-0000-0000-0000-'
                                            '000000000000']))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @override_settings(KALLISTI_AUTH_JWKS_URI='https://idp.example/jwks',
                       KALLISTI_AUTH_JWT_AUDIENCE='kallisti')
    def test_api_root_accepts_verified_bearer_token(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer a.b.c')

        with mock.patch('kallisti.authentication.JwtHandler') as handler:
            handler.return_value.decode.return_value = {
                'sub': 'alice', 'aud': 'kallisti', 'exp': 4102444800}
            response = self.client.get(reverse('api-root'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_unauthenticated_api_root_is_rejected(self):
        response = self.client.get(reverse('api-root'))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_swagger_schema_stays_public(self):
        response = self.client.get('/swagger.json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)


class TestIsAuthenticatedUser(APITestCase):

    def _has_permission(self, user):
        return IsAuthenticatedUser().has_permission(
            mock.Mock(user=user), None)

    def test_anonymous_kallisti_user_is_denied(self):
        self.assertFalse(self._has_permission(KallistiUser('anonymous_user')))

    def test_kallisti_user_without_id_is_denied(self):
        self.assertFalse(self._has_permission(KallistiUser(None)))

    def test_missing_user_is_denied(self):
        self.assertFalse(self._has_permission(None))

    def test_identified_kallisti_user_is_allowed(self):
        self.assertTrue(self._has_permission(KallistiUser('alice')))

    def test_custom_principal_with_user_id_is_allowed(self):
        self.assertTrue(self._has_permission(SimpleNamespace(user_id='bob')))

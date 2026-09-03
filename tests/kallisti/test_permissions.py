from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.test import SimpleTestCase
from django.urls import reverse
from kallisticore.authentication import (
    DefaultAuthentication, ExternalJWTAuthentication, KallistiUser)
from kallisticore.permissions import DefaultUserPermission
from rest_framework import status
from rest_framework.test import APIRequestFactory, APITestCase

from kallisti.permissions import AuthenticatedUserPermission


class TestAuthenticatedUserPermission(SimpleTestCase):
    def setUp(self):
        self.permission = AuthenticatedUserPermission()
        self.request = APIRequestFactory().get('/api/v1/experiment')

    def test_rejects_anonymous_kallisti_user(self):
        self.request.user = KallistiUser('anonymous_user')
        self.assertFalse(self.permission.has_permission(self.request, None))

    def test_rejects_user_without_id(self):
        self.request.user = KallistiUser(user_id=None)
        self.assertFalse(self.permission.has_permission(self.request, None))

    def test_rejects_non_kallisti_user(self):
        self.request.user = AnonymousUser()
        self.assertFalse(self.permission.has_permission(self.request, None))

    def test_allows_authenticated_kallisti_user(self):
        self.request.user = KallistiUser('alice', claims={'sub': 'alice'})
        self.assertTrue(self.permission.has_permission(self.request, None))


class TestApiFailsClosed(APITestCase):
    def test_default_classes_are_not_the_permissive_defaults(self):
        self.assertIsNot(settings.KALLISTI_API_AUTH_CLASS,
                         DefaultAuthentication)
        self.assertIsNot(settings.KALLISTI_API_PERMISSION_CLASS,
                         DefaultUserPermission)
        self.assertIs(settings.KALLISTI_API_AUTH_CLASS,
                      ExternalJWTAuthentication)
        self.assertIs(settings.KALLISTI_API_PERMISSION_CLASS,
                      AuthenticatedUserPermission)

    def test_experiment_api_rejects_unauthenticated_request(self):
        response = self.client.get(reverse('experiment-list'), format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        response = self.client.post(reverse('experiment-list'), data={},
                                    format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_experiment_api_rejects_malformed_token(self):
        response = self.client.get(reverse('experiment-list'), format='json',
                                   HTTP_AUTHORIZATION='Bearer not-a-jwt')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

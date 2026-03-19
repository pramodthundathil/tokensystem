from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.contrib.auth import get_user_model

User = get_user_model()

class AuthenticationAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin_user = User.objects.create_user(
            username='adminuser',
            password='testpassword123',
            role=User.RoleChoices.ADMIN
        )
        self.login_url = reverse('token_obtain_pair')
        self.refresh_url = reverse('token_refresh')

    def test_login_returns_jwt_with_custom_claims(self):
        data = {
            'username': 'adminuser',
            'password': 'testpassword123'
        }
        res = self.client.post(self.login_url, data)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        
        # Check standard JWT fields
        self.assertIn('access', res.data)
        self.assertIn('refresh', res.data)
        
        # Check custom user object in response
        self.assertIn('user', res.data)
        self.assertEqual(res.data['user']['username'], 'adminuser')
        self.assertEqual(res.data['user']['role'], User.RoleChoices.ADMIN)

    def test_token_refresh(self):
        # Get initial token
        data = {
            'username': 'adminuser',
            'password': 'testpassword123'
        }
        res = self.client.post(self.login_url, data)
        refresh_token = res.data['refresh']

        # Request new access token using refresh token
        refresh_data = {'refresh': refresh_token}
        refresh_res = self.client.post(self.refresh_url, refresh_data)
        
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        self.assertIn('access', refresh_res.data)

    def test_invalid_login(self):
        data = {
            'username': 'adminuser',
            'password': 'wrongpassword'
        }
        res = self.client.post(self.login_url, data)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

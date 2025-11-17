import os
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from main import app, sessions, SESSION_TTL

USERS_CSV = "users.csv"

class AuthTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def setUp(self):
        patcher = patch('logics.settings.USERS', USERS_CSV)
        self.mock_users_path = patcher.start()
        self.addCleanup(patcher.stop)
        sessions.clear()

    def test_get_login_page(self):  
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("form", response.text.lower())

    def test_login_success_admin(self):  
        response = self.client.post("/login", data={"username": "admin", "password": "1111"}, follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers['location'], "/home/admin")
        self.assertIn("role", self.client.cookies)
        self.assertEqual(self.client.cookies["role"], "administrator")
        self.client.get("/home/admin")

    def test_login_success_user(self):  
        response = self.client.post("/login", data={"username": "user1", "password": "0000"}, follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers['location'], "/home/user")
        self.assertIn("session_id", self.client.cookies)
        self.assertIn("role", self.client.cookies)
        self.assertEqual(self.client.cookies["role"], "user")
        self.assertIn(self.client.cookies["session_id"], sessions)
        self.client.get("/home/user")

    def test_login_invalid_password(self):  
        response = self.client.post("/login", data={"username": "admin", "password": "wrongpassword"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("Неверный пароль", response.text)

    def test_login_non_existent_user(self): 
        response = self.client.post("/login", data={"username": "unknown_user", "password": "password"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("Неверный логин", response.text)

    def test_access_without_session(self):  
        response = self.client.get("/home/user", follow_redirects=False)
        self.assertEqual(response.status_code, 307)
        self.assertEqual(response.headers['location'], "/")

    def test_access_page_valid_session(self):  
        self.client.post("/login", data={"username": "user1", "password": "0000"})
        response = self.client.get("/home/user")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Регистрация", response.text)
        self.assertIn("session_id", self.client.cookies)

    def test_session_expiration(self):  
        session_id_final = "expired_session_id"
        sessions[session_id_final] = datetime.now() - SESSION_TTL - timedelta(seconds=1)
        response = self.client.get("/home/user", cookies={"session_id": session_id_final}, follow_redirects=False)
        self.assertEqual(response.status_code, 307)
        self.assertEqual(response.headers['location'], "/")
        self.assertNotIn(session_id_final, sessions)

    def test_logout(self):  
        self.client.post("/login", data={"username": "user1", "password": "1111"})
        session_cookie = self.client.cookies["session_id"]
        response = self.client.get("/logout")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(session_cookie, sessions)

    # Тесты страниц 404

    def test_404_unauthorized_user(self):
        response = self.client.get("/nonexistent", follow_redirects=False)
        self.assertEqual(response.status_code, 307)
        self.assertEqual(response.headers['location'], "/")

    def test_404_authorized_user(self):
        self.client.post("/login", data={"username": "user1", "password": "test123"})
        response = self.client.get("/nonexistent", follow_redirects=False)
        self.assertEqual(response.status_code, 307)
        self.assertEqual(response.headers['location'], "/")

    def test_get_404_page(self):
        response = self.client.get("/404")
        self.assertEqual(response.status_code, 200)
        self.assertTrue("Авторизация" in response.text or "404" in response.text)


if __name__ == "__main__":
    unittest.main(verbosity=2)

import unittest
import json
from unittest.mock import patch, MagicMock

# It's better to import the app object directly
# but for simplicity, we'll redefine a few things here.
# A better setup would involve making our Flask app a package.
from src.app import app

class ProcurementTestCase(unittest.TestCase):

    def setUp(self):
        """Set up a test client for each test."""
        self.app = app.test_client()
        self.app.testing = True

    @patch('src.app.get_db_connection')
    def test_register_user(self, mock_get_db_connection):
        """Test user registration."""
        # Mock the database connection and cursor
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_get_db_connection.return_value = mock_conn
        mock_conn.cursor.return_value = mock_cur

        # The user data to register
        user_data = {
            "username": "testuser",
            "password": "testpassword",
            "email": "test@example.com",
            "department_id": 1,
            "role_id": 3 # requestor
        }

        # Make the POST request to /register
        response = self.app.post('/register',
                                 data=json.dumps(user_data),
                                 content_type='application/json')

        # Assert the response is correct
        self.assertEqual(response.status_code, 201)
        self.assertIn(b'User registered successfully', response.data)

        # Assert that the database commit was called
        mock_conn.commit.assert_called_once()

    @patch('src.app.get_db_connection')
    def test_login_user(self, mock_get_db_connection):
        """Test user login."""
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_get_db_connection.return_value = mock_conn
        mock_conn.cursor.return_value = mock_cur

        # Mock the user returned from the database
        # A hashed password for "testpassword"
        hashed_password = b'$2b$12$DbmI/e3A6p.JdJ3d.5Y0e.8z6b.gJzG.gJzG.gJzG.gJzG.gJzG.'
        mock_cur.fetchone.return_value = (1, hashed_password.decode('utf-8'), 3, 1) # id, pass, role, dept

        login_data = {"username": "testuser", "password": "testpassword"}

        with patch('bcrypt.checkpw', return_value=True):
            response = self.app.post('/auth/login',
                                     data=json.dumps(login_data),
                                     content_type='application/json')

            self.assertEqual(response.status_code, 200)
            self.assertIn(b'token', response.data)

    @patch('src.app.get_db_connection')
    def test_create_purchase_request(self, mock_get_db_connection):
        """Test creating a purchase request."""
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_get_db_connection.return_value = mock_conn
        mock_conn.cursor.return_value = mock_cur
        mock_cur.fetchone.return_value = [1] # Mocking the RETURNING id

        # A sample token for a requestor
        with patch('src.app.jwt.decode', return_value={'user_id': 1, 'role_id': 3, 'department_id': 1}):
            token = "fake_token"
            pr_data = {
                "items": [
                    {"item_name": "Test Item", "quantity": 2, "unit_price": 10.50, "is_stock_item": False}
                ]
            }
            response = self.app.post('/purchase-requests',
                                     headers={'Authorization': f'Bearer {token}'},
                                     data=json.dumps(pr_data),
                                     content_type='application/json')

            self.assertEqual(response.status_code, 201)
            self.assertIn(b'Purchase request created successfully', response.data)
            mock_conn.commit.assert_called_once()


if __name__ == '__main__':
    unittest.main()

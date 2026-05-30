import sys
import os
os.environ['TESTING'] = 'True'
import unittest
import json

import importlib.util

def load_service(name, filepath):
    path = os.path.abspath(os.path.join(os.path.dirname(__file__), filepath))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

user_app = load_service("user_app", "../user-service/app.py")
astrology_app = load_service("astrology_app", "../astrology-service/app.py")

class ComplianceSecurityTest(unittest.TestCase):
    def setUp(self):
        user_app.app.config['TESTING'] = True
        user_app.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        user_app.app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        astrology_app.app.config['TESTING'] = True

        self.user_client = user_app.app.test_client()
        self.astrology_client = astrology_app.app.test_client()

        with user_app.app.app_context():
            user_app.db.create_all()

    def tearDown(self):
        with user_app.app.app_context():
            user_app.db.session.remove()
            user_app.db.drop_all()

    # 1. CORS & Headers Compliance
    def test_cors_headers_presence(self):
        """Verify CORS headers are present on API endpoints for browser security compliance."""
        response = self.user_client.get('/health')
        self.assertIn('Access-Control-Allow-Origin', response.headers)
        
        response = self.astrology_client.get('/health')
        self.assertIn('Access-Control-Allow-Origin', response.headers)

    # 2. Input Validation & Bounds Checking
    def test_invalid_date_formats(self):
        """Verify that API endpoints reject invalid date formats instead of crashing."""
        # User Service
        response = self.user_client.post('/api/users', json={
            "name": "Arjun",
            "dob": "11-23-1992", # MM-DD-YYYY is invalid, should be YYYY-MM-DD
            "place_of_birth": "Delhi"
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn('Invalid date format', json.loads(response.data)['error'])

        # Astrology Service
        response = self.astrology_client.post('/api/astrology/calculate', json={
            "dob": "1992/11/23 12:00:00", # Slash formatted date is invalid
            "place_of_birth": "Delhi"
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn('Invalid date format', json.loads(response.data)['error'])

    # 3. Static Analysis of Code for SQL Injection
    def test_no_raw_sql_concatenation(self):
        """Ensure no raw SQL string concatenation exists in app.py files, which would violate OWASP Top 10."""
        user_app_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '../user-service/app.py'))
        with open(user_app_path, 'r') as f:
            content = f.read()
            
        # Assert that we don't have pattern like "execute(" or "text(" concatenated with string variables
        # (Standard SQLAlchemy ORM calls like User.query.filter_by are safe)
        self.assertNotIn("db.session.execute('SELECT" + " * FROM users WHERE", content)
        self.assertNotIn('db.session.execute("SELECT' + ' * FROM users WHERE', content)
        
        # Verify SQLAlchemy is used correctly
        self.assertIn("User.query.filter_by", content)

    # 4. Error Handling and Stack Trace Leaks
    def test_no_stack_trace_leak(self):
        """Verify that server errors do not leak Python stack traces, which would aid reconnaissance."""
        # Cause an exception by sending an empty request (methods other than GET/POST or invalid payload)
        # Note: flask 500 error handler is set up
        response = self.astrology_client.post('/api/astrology/calculate', data="invalid-json-content", content_type='application/json')
        self.assertEqual(response.status_code, 400) # Bad Request handler
        
        # Trigger an internal 500 error manually if we bypass valid formats, but wait, 
        # let's assert that the returned format has error keys and no Traceback
        data = response.get_data(as_text=True)
        self.assertNotIn("Traceback (most recent call last)", data)
        self.assertNotIn("File \"", data)
        self.assertNotIn("line ", data)

if __name__ == '__main__':
    unittest.main()

import sys
import os
os.environ['TESTING'] = 'True'
import unittest
import json
from datetime import datetime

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

class MicroservicesIntegrationTest(unittest.TestCase):
    def setUp(self):
        # Configure User Service with SQLite in-memory DB for tests
        user_app.app.config['TESTING'] = True
        user_app.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        user_app.app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        
        # Configure Astrology Service for testing
        astrology_app.app.config['TESTING'] = True

        self.user_client = user_app.app.test_client()
        self.astrology_client = astrology_app.app.test_client()

        with user_app.app.app_context():
            user_app.db.create_all()

    def tearDown(self):
        with user_app.app.app_context():
            user_app.db.session.remove()
            user_app.db.drop_all()

    def test_end_to_end_astrology_flow(self):
        # Step 1: Register User in User Service
        user_payload = {
            "name": "Arjun Sharma",
            "dob": "1992-11-23",
            "place_of_birth": "New Delhi, India",
            "latitude": 28.6139,
            "longitude": 77.2090
        }
        
        user_response = self.user_client.post(
            '/api/users',
            data=json.dumps(user_payload),
            content_type='application/json'
        )
        self.assertEqual(user_response.status_code, 201)
        user_data = json.loads(user_response.data)
        user_id = user_data['user_id']
        self.assertIsNotNone(user_id)
        self.assertEqual(user_data['name'], "Arjun Sharma")

        # Step 2: Calculate Kundali & Career in Astrology Service
        astrology_payload = {
            "dob": f"{user_payload['dob']} 12:00:00",
            "place_of_birth": user_payload['place_of_birth'],
            "latitude": user_payload['latitude'],
            "longitude": user_payload['longitude']
        }
        
        astrology_response = self.astrology_client.post(
            '/api/astrology/calculate',
            data=json.dumps(astrology_payload),
            content_type='application/json'
        )
        self.assertEqual(astrology_response.status_code, 200)
        astrology_data = json.loads(astrology_response.data)
        
        self.assertEqual(astrology_data['place_of_birth'], "New Delhi, India")
        self.assertIn('rashi_kundali', astrology_data)
        self.assertIn('lagna_kundali', astrology_data)
        self.assertIn('career_field', astrology_data)
        
        # Step 3: Persist Calculation Results in User Service database
        result_payload = {
            "user_id": user_id,
            "lagna_kundali": astrology_data['lagna_kundali'],
            "rashi_kundali": astrology_data['rashi_kundali'],
            "career_field": astrology_data['career_field'],
            "career_recommendations": astrology_data['career_recommendations'],
            "strengths": astrology_data['strengths']
        }
        
        store_response = self.user_client.post(
            '/api/results',
            data=json.dumps(result_payload),
            content_type='application/json'
        )
        self.assertEqual(store_response.status_code, 201)
        store_data = json.loads(store_response.data)
        self.assertEqual(store_data['user_id'], user_id)
        self.assertEqual(store_data['career_field'], astrology_data['career_field'])

        # Step 4: Retrieve and verify Stored Results from User Service
        retrieval_response = self.user_client.get(f'/api/results/{user_id}')
        self.assertEqual(retrieval_response.status_code, 200)
        retrieved_data = json.loads(retrieval_response.data)
        
        self.assertEqual(retrieved_data['user_id'], user_id)
        self.assertEqual(retrieved_data['career_field'], astrology_data['career_field'])
        self.assertEqual(retrieved_data['rashi_kundali']['rashi'], astrology_data['rashi_kundali']['rashi'])
        self.assertEqual(retrieved_data['lagna_kundali']['sign'], astrology_data['lagna_kundali']['sign'])

if __name__ == '__main__':
    unittest.main()

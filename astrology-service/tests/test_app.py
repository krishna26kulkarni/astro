import sys
import os
from datetime import datetime
import pytest

# Add parent directory to path so app can be imported
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import app, get_rashi_from_date, get_lagna_from_birth_data, get_career_recommendations, Zodiac

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

# 1. Unit Tests for calculation logic

def test_get_rashi_from_date():
    # Aries: Mar 21 - Apr 19
    rashi = get_rashi_from_date(datetime(2026, 4, 10))
    assert rashi['name'] == 'Aries'
    assert rashi['element'] == 'Fire'
    assert 'Courageous' in rashi['traits']

    # Virgo: Aug 23 - Sep 22
    rashi_virgo = get_rashi_from_date(datetime(2026, 9, 5))
    assert rashi_virgo['name'] == 'Virgo'
    assert rashi_virgo['element'] == 'Earth'

    # Pisces: Feb 19 - Mar 20
    rashi_pisces = get_rashi_from_date(datetime(2026, 3, 1))
    assert rashi_pisces['name'] == 'Pisces'
    assert rashi_pisces['element'] == 'Water'

def test_get_lagna_from_birth_data():
    lagna = get_lagna_from_birth_data('1990-05-15', '12:00:00', 19.0760, 72.8777)
    assert lagna is not None
    assert 'sign' in lagna
    assert 'nakshatra' in lagna
    assert 'degrees' in lagna
    assert len(lagna['characteristics']) > 0

    # Test error handling with malformed input
    assert get_lagna_from_birth_data('invalid-date', '12:00:00') is None

def test_get_career_recommendations():
    rashi_props = Zodiac.ARIES.value
    lagna_props = {
        'sign': 'Taurus',
        'symbol': '♉',
        'lord': 'Venus',
        'element': 'Earth',
        'nakshatra': 'Rohini',
        'nakshatra_lord': 'Moon',
        'degrees': 45.0,
        'characteristics': []
    }
    
    recommendations = get_career_recommendations(rashi_props, lagna_props)
    assert 'primary_career' in recommendations
    assert len(recommendations['alternative_careers']) > 0
    assert len(recommendations['strengths']) > 0

# 2. Service Endpoints Tests

def test_health_endpoint(client):
    response = client.get('/health')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'healthy'
    assert data['service'] == 'astrology-service'

def test_ready_endpoint(client):
    response = client.get('/ready')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'ready'

def test_get_zodiacs(client):
    response = client.get('/api/astrology/zodiacs')
    assert response.status_code == 200
    data = response.get_json()
    assert 'aries' in data
    assert data['aries']['name'] == 'Aries'

def test_get_nakshatras(client):
    response = client.get('/api/astrology/nakshatras')
    assert response.status_code == 200
    data = response.get_json()
    assert 'nakshatras' in data
    assert len(data['nakshatras']) == 27
    assert data['nakshatras'][0]['name'] == 'Ashwini'

def test_get_careers(client):
    response = client.get('/api/astrology/careers')
    assert response.status_code == 200
    data = response.get_json()
    assert 'Aries' in data
    assert 'Engineer' in data['Aries']

def test_get_zodiac_for_date_valid(client):
    response = client.get('/api/astrology/zodiac/1990-05-15')
    assert response.status_code == 200
    data = response.get_json()
    assert data['date'] == '1990-05-15'
    assert data['zodiac']['name'] == 'Taurus'

def test_get_zodiac_for_date_invalid(client):
    response = client.get('/api/astrology/zodiac/invalid-date')
    assert response.status_code == 400
    data = response.get_json()
    assert 'error' in data

def test_calculate_astrology_valid(client):
    payload = {
        'dob': '1990-05-15 12:00:00',
        'place_of_birth': 'Mumbai, India',
        'latitude': 19.0760,
        'longitude': 72.8777
    }
    response = client.post('/api/astrology/calculate', json=payload)
    assert response.status_code == 200
    data = response.get_json()
    assert data['birth_date'] == '1990-05-15 12:00:00'
    assert data['place_of_birth'] == 'Mumbai, India'
    assert 'rashi_kundali' in data
    assert 'lagna_kundali' in data
    assert 'career_field' in data
    assert 'career_recommendations' in data

def test_calculate_astrology_missing_fields(client):
    # Missing dob
    payload = {
        'place_of_birth': 'Mumbai, India'
    }
    response = client.post('/api/astrology/calculate', json=payload)
    assert response.status_code == 400
    assert 'dob is required' in response.get_json()['error']

    # Missing place_of_birth
    payload = {
        'dob': '1990-05-15 12:00:00'
    }
    response = client.post('/api/astrology/calculate', json=payload)
    assert response.status_code == 400
    assert 'place_of_birth is required' in response.get_json()['error']

def test_calculate_astrology_invalid_date(client):
    payload = {
        'dob': 'invalid-date-format',
        'place_of_birth': 'Mumbai, India'
    }
    response = client.post('/api/astrology/calculate', json=payload)
    assert response.status_code == 400
    assert 'Invalid date format' in response.get_json()['error']

def test_404_error_handler(client):
    response = client.get('/non-existent-endpoint')
    assert response.status_code == 404
    assert response.get_json()['error'] == 'Endpoint not found'

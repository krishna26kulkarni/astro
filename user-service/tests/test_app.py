import sys
import os
import pytest
from datetime import datetime

# Add parent directory to path so app can be imported
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import app, db, User, AstrologyResult

@pytest.fixture
def client():
    # Configure app for testing with in-memory SQLite database
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            yield client
            db.session.remove()
            db.drop_all()

# 1. Model Tests

def test_user_model(client):
    with app.app_context():
        dob = datetime.strptime('1990-05-15', '%Y-%m-%d').date()
        user = User(
            name='Jane Doe',
            dob=dob,
            place_of_birth='Paris, France',
            latitude=48.8566,
            longitude=2.3522
        )
        db.session.add(user)
        db.session.commit()

        retrieved = User.query.filter_by(name='Jane Doe').first()
        assert retrieved is not None
        assert retrieved.name == 'Jane Doe'
        assert retrieved.place_of_birth == 'Paris, France'
        assert retrieved.latitude == 48.8566
        
        user_dict = retrieved.to_dict()
        assert user_dict['name'] == 'Jane Doe'
        assert user_dict['dob'] == '1990-05-15'

def test_astrology_result_model(client):
    with app.app_context():
        dob = datetime.strptime('1990-05-15', '%Y-%m-%d').date()
        user = User(name='Jane Doe', dob=dob, place_of_birth='Paris')
        db.session.add(user)
        db.session.commit()

        result = AstrologyResult(
            user_id=user.id,
            lagna_kundali={'sign': 'Leo'},
            rashi_kundali={'rashi': 'Aries'},
            career_field='Engineering',
            career_recommendations=['Tech', 'Design'],
            strengths=['Logical thinking']
        )
        db.session.add(result)
        db.session.commit()

        retrieved = AstrologyResult.query.filter_by(user_id=user.id).first()
        assert retrieved is not None
        assert retrieved.career_field == 'Engineering'
        assert retrieved.rashi_kundali['rashi'] == 'Aries'

# 2. Endpoint Tests

def test_health_check_healthy(client):
    response = client.get('/health')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'healthy'
    assert data['service'] == 'user-service'

def test_ready_check_ready(client):
    response = client.get('/ready')
    assert response.status_code == 200
    assert response.get_json()['status'] == 'ready'

def test_create_user_success(client):
    payload = {
        'name': 'Raj Patel',
        'dob': '1995-08-21',
        'place_of_birth': 'Ahmedabad, India',
        'latitude': 23.0225,
        'longitude': 72.5714
    }
    response = client.post('/api/users', json=payload)
    assert response.status_code == 201
    data = response.get_json()
    assert data['name'] == 'Raj Patel'
    assert 'user_id' in data

    # Test duplicate check returns 200 with existing ID
    response2 = client.post('/api/users', json=payload)
    assert response2.status_code == 200
    data2 = response2.get_json()
    assert data2['message'] == 'User already exists'
    assert data2['user_id'] == data['user_id']

def test_create_user_missing_fields(client):
    # Name missing
    response = client.post('/api/users', json={'dob': '1995-08-21', 'place_of_birth': 'Ahmedabad'})
    assert response.status_code == 400
    assert 'Name is required' in response.get_json()['error']

    # DOB missing
    response = client.post('/api/users', json={'name': 'Raj', 'place_of_birth': 'Ahmedabad'})
    assert response.status_code == 400
    assert 'Date of birth is required' in response.get_json()['error']

    # Place of birth missing
    response = client.post('/api/users', json={'name': 'Raj', 'dob': '1995-08-21'})
    assert response.status_code == 400
    assert 'Place of birth is required' in response.get_json()['error']

def test_create_user_invalid_date(client):
    response = client.post('/api/users', json={'name': 'Raj', 'dob': 'invalid-date', 'place_of_birth': 'Ahmedabad'})
    assert response.status_code == 400
    assert 'Invalid date format' in response.get_json()['error']

def test_get_user_not_found(client):
    response = client.get('/api/users/non-existent-id')
    assert response.status_code == 404
    assert 'User not found' in response.get_json()['error']

def test_get_user_success(client):
    payload = {'name': 'Raj', 'dob': '1995-08-21', 'place_of_birth': 'Ahmedabad'}
    create_res = client.post('/api/users', json=payload)
    user_id = create_res.get_json()['user_id']

    response = client.get(f'/api/users/{user_id}')
    assert response.status_code == 200
    assert response.get_json()['name'] == 'Raj'

def test_update_user_success(client):
    payload = {'name': 'Raj', 'dob': '1995-08-21', 'place_of_birth': 'Ahmedabad'}
    create_res = client.post('/api/users', json=payload)
    user_id = create_res.get_json()['user_id']

    update_payload = {
        'name': 'Rajesh Patel',
        'place_of_birth': 'Gandhinagar, India',
        'latitude': 23.2156,
        'longitude': 72.6369
    }
    response = client.put(f'/api/users/{user_id}', json=update_payload)
    assert response.status_code == 200
    data = response.get_json()
    assert data['name'] == 'Rajesh Patel'
    assert data['place_of_birth'] == 'Gandhinagar, India'

def test_update_user_not_found(client):
    response = client.put('/api/users/non-existent-id', json={'name': 'Raj'})
    assert response.status_code == 404

def test_delete_user_success(client):
    payload = {'name': 'Raj', 'dob': '1995-08-21', 'place_of_birth': 'Ahmedabad'}
    create_res = client.post('/api/users', json=payload)
    user_id = create_res.get_json()['user_id']

    # Store results for user first
    result_payload = {
        'user_id': user_id,
        'career_field': 'Business'
    }
    client.post('/api/results', json=result_payload)

    # Delete
    response = client.delete(f'/api/users/{user_id}')
    assert response.status_code == 200
    assert 'User deleted successfully' in response.get_json()['message']

    # Confirm user and cascade result deletion
    assert client.get(f'/api/users/{user_id}').status_code == 404
    assert client.get(f'/api/results/{user_id}').status_code == 404

def test_delete_user_not_found(client):
    response = client.delete('/api/users/non-existent-id')
    assert response.status_code == 404

def test_list_users(client):
    # Insert two users
    client.post('/api/users', json={'name': 'User 1', 'dob': '1990-01-01', 'place_of_birth': 'City 1'})
    client.post('/api/users', json={'name': 'User 2', 'dob': '1990-01-02', 'place_of_birth': 'City 2'})

    response = client.get('/api/users?page=1&per_page=10')
    assert response.status_code == 200
    data = response.get_json()
    assert data['total'] == 2
    assert len(data['users']) == 2

def test_store_results_invalid_user(client):
    response = client.post('/api/results', json={'user_id': 'non-existent-id', 'career_field': 'Arts'})
    assert response.status_code == 404

def test_store_results_missing_userid(client):
    response = client.post('/api/results', json={'career_field': 'Arts'})
    assert response.status_code == 400

def test_get_results_not_found(client):
    response = client.get('/api/results/non-existent-id')
    assert response.status_code == 404

def test_results_history(client):
    payload = {'name': 'Raj', 'dob': '1995-08-21', 'place_of_birth': 'Ahmedabad'}
    create_res = client.post('/api/users', json=payload)
    user_id = create_res.get_json()['user_id']

    # Insert two results
    client.post('/api/results', json={'user_id': user_id, 'career_field': 'Arts'})
    client.post('/api/results', json={'user_id': user_id, 'career_field': 'Science'})

    # Get history
    history_res = client.get(f'/api/results/{user_id}/history')
    assert history_res.status_code == 200
    history_data = history_res.get_json()
    assert len(history_data['results']) == 2
    assert history_data['results'][0]['career_field'] == 'Science' # latest first

    # Get latest result
    latest_res = client.get(f'/api/results/{user_id}')
    assert latest_res.status_code == 200
    assert latest_res.get_json()['career_field'] == 'Science'

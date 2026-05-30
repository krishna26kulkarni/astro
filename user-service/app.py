# user-service/app.py

from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import uuid
import os
import logging
from werkzeug.exceptions import HTTPException

app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database Configuration
db_user = os.environ.get('DB_USER', 'postgres')
db_password = os.environ.get('DB_PASSWORD', 'password')
db_host = os.environ.get('DB_HOST', 'localhost')
db_port = os.environ.get('DB_PORT', '5432')
db_name = os.environ.get('DB_NAME', 'astrology_db')

if os.environ.get('TESTING') == 'True':
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = (
        f'postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}'
    )
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Database Models
class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(255), nullable=False)
    dob = db.Column(db.Date, nullable=False)
    place_of_birth = db.Column(db.String(255), nullable=False)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationship to results
    results = db.relationship('AstrologyResult', backref='user', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'user_id': self.id,
            'name': self.name,
            'dob': self.dob.isoformat(),
            'place_of_birth': self.place_of_birth,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'created_at': self.created_at.isoformat()
        }


class AstrologyResult(db.Model):
    __tablename__ = 'astrology_results'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    lagna_kundali = db.Column(db.JSON, nullable=True)
    rashi_kundali = db.Column(db.JSON, nullable=True)
    career_field = db.Column(db.String(255), nullable=True)
    career_recommendations = db.Column(db.JSON, nullable=True)
    strengths = db.Column(db.JSON, nullable=True)
    calculated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'lagna_kundali': self.lagna_kundali,
            'rashi_kundali': self.rashi_kundali,
            'career_field': self.career_field,
            'career_recommendations': self.career_recommendations,
            'strengths': self.strengths,
            'calculated_at': self.calculated_at.isoformat()
        }


# Health Check Endpoint
@app.route('/health', methods=['GET'])
def health():
    try:
        # Check database connectivity
        db.session.execute(db.text('SELECT 1'))
        return jsonify({'status': 'healthy', 'service': 'user-service'}), 200
    except Exception as e:
        logger.error(f'Health check failed: {str(e)}')
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500


@app.route('/ready', methods=['GET'])
def ready():
    """Readiness probe"""
    try:
        db.session.execute(db.text('SELECT 1'))
        return jsonify({'status': 'ready'}), 200
    except Exception as e:
        return jsonify({'status': 'not_ready', 'error': str(e)}), 503


# User Management Endpoints

@app.route('/api/users', methods=['POST'])
def create_user():
    """Create a new user"""
    try:
        data = request.get_json()
        
        # Validate input
        if not data.get('name'):
            return jsonify({'error': 'Name is required'}), 400
        if not data.get('dob'):
            return jsonify({'error': 'Date of birth is required'}), 400
        if not data.get('place_of_birth'):
            return jsonify({'error': 'Place of birth is required'}), 400
        
        # Validate date format
        try:
            dob = datetime.strptime(data['dob'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
        
        # Check if user already exists (optional)
        existing_user = User.query.filter_by(
            name=data['name'],
            dob=dob,
            place_of_birth=data['place_of_birth']
        ).first()
        
        if existing_user:
            return jsonify({'message': 'User already exists', 'user_id': existing_user.id}), 200
        
        # Create new user
        user = User(
            name=data['name'],
            dob=dob,
            place_of_birth=data['place_of_birth'],
            latitude=data.get('latitude'),
            longitude=data.get('longitude')
        )
        
        db.session.add(user)
        db.session.commit()
        
        logger.info(f'User created: {user.id}')
        return jsonify(user.to_dict()), 201
        
    except HTTPException as e:
        db.session.rollback()
        return jsonify({'error': e.description}), e.code
    except Exception as e:
        db.session.rollback()
        logger.error(f'Error creating user: {str(e)}')
        return jsonify({'error': str(e)}), 500


@app.route('/api/users/<user_id>', methods=['GET'])
def get_user(user_id):
    """Get user profile"""
    try:
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        result = user.to_dict()
        
        # Include latest astrology result if available
        latest_result = AstrologyResult.query.filter_by(user_id=user_id).order_by(
            AstrologyResult.calculated_at.desc()
        ).first()
        
        if latest_result:
            result['latest_astrology_result'] = latest_result.to_dict()
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f'Error retrieving user: {str(e)}')
        return jsonify({'error': str(e)}), 500


@app.route('/api/users/<user_id>', methods=['PUT'])
def update_user(user_id):
    """Update user profile"""
    try:
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        data = request.get_json()
        
        # Update allowed fields
        if 'name' in data:
            user.name = data['name']
        if 'place_of_birth' in data:
            user.place_of_birth = data['place_of_birth']
        if 'latitude' in data:
            user.latitude = data['latitude']
        if 'longitude' in data:
            user.longitude = data['longitude']
        
        db.session.commit()
        logger.info(f'User updated: {user_id}')
        
        return jsonify(user.to_dict()), 200
        
    except Exception as e:
        db.session.rollback()
        logger.error(f'Error updating user: {str(e)}')
        return jsonify({'error': str(e)}), 500


@app.route('/api/users/<user_id>', methods=['DELETE'])
def delete_user(user_id):
    """Delete user and associated data"""
    try:
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        db.session.delete(user)
        db.session.commit()
        logger.info(f'User deleted: {user_id}')
        
        return jsonify({'message': 'User deleted successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        logger.error(f'Error deleting user: {str(e)}')
        return jsonify({'error': str(e)}), 500


@app.route('/api/users', methods=['GET'])
def list_users():
    """List all users (pagination support)"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        users = User.query.paginate(page=page, per_page=per_page)
        
        return jsonify({
            'users': [user.to_dict() for user in users.items],
            'total': users.total,
            'pages': users.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        logger.error(f'Error listing users: {str(e)}')
        return jsonify({'error': str(e)}), 500


# Astrology Results Endpoints

@app.route('/api/results/<user_id>', methods=['GET'])
def get_results(user_id):
    """Get astrology results for a user"""
    try:
        result = AstrologyResult.query.filter_by(user_id=user_id).order_by(
            AstrologyResult.calculated_at.desc()
        ).first()
        
        if not result:
            return jsonify({'error': 'No results found for this user'}), 404
        
        return jsonify(result.to_dict()), 200
        
    except Exception as e:
        logger.error(f'Error retrieving results: {str(e)}')
        return jsonify({'error': str(e)}), 500


@app.route('/api/results/<user_id>/history', methods=['GET'])
def get_results_history(user_id):
    """Get all calculation history for a user"""
    try:
        results = AstrologyResult.query.filter_by(user_id=user_id).order_by(
            AstrologyResult.calculated_at.desc()
        ).all()
        
        if not results:
            return jsonify({'error': 'No results found for this user'}), 404
        
        return jsonify({
            'user_id': user_id,
            'results': [result.to_dict() for result in results]
        }), 200
        
    except Exception as e:
        logger.error(f'Error retrieving results history: {str(e)}')
        return jsonify({'error': str(e)}), 500


@app.route('/api/results', methods=['POST'])
def store_results():
    """Store astrology calculation results"""
    try:
        data = request.get_json()
        
        if not data.get('user_id'):
            return jsonify({'error': 'user_id is required'}), 400
        
        # Verify user exists
        user = User.query.get(data['user_id'])
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        result = AstrologyResult(
            user_id=data['user_id'],
            lagna_kundali=data.get('lagna_kundali'),
            rashi_kundali=data.get('rashi_kundali'),
            career_field=data.get('career_field'),
            career_recommendations=data.get('career_recommendations'),
            strengths=data.get('strengths')
        )
        
        db.session.add(result)
        db.session.commit()
        
        logger.info(f'Results stored for user: {data["user_id"]}')
        return jsonify(result.to_dict()), 201
        
    except Exception as e:
        db.session.rollback()
        logger.error(f'Error storing results: {str(e)}')
        return jsonify({'error': str(e)}), 500


# Error Handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    logger.error(f'Internal server error: {str(error)}')
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        logger.info('Database tables created/verified')
    
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)

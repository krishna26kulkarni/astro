# astrology-service/app.py

from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime, timedelta
import math
import logging
import os
from enum import Enum
from werkzeug.exceptions import HTTPException

app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Zodiac Signs and Properties
class Zodiac(Enum):
    ARIES = {
        'name': 'Aries',
        'symbol': '♈',
        'date_range': ('Mar 21', 'Apr 19'),
        'element': 'Fire',
        'quality': 'Cardinal',
        'ruler': 'Mars',
        'traits': ['Courageous', 'Determined', 'Confident', 'Passionate'],
        'careers': ['Engineer', 'Military', 'Entrepreneurship', 'Sports']
    }
    TAURUS = {
        'name': 'Taurus',
        'symbol': '♉',
        'date_range': ('Apr 20', 'May 20'),
        'element': 'Earth',
        'quality': 'Fixed',
        'ruler': 'Venus',
        'traits': ['Reliable', 'Patient', 'Practical', 'Loving'],
        'careers': ['Finance', 'Agriculture', 'Art', 'Architecture']
    }
    GEMINI = {
        'name': 'Gemini',
        'symbol': '♊',
        'date_range': ('May 21', 'Jun 20'),
        'element': 'Air',
        'quality': 'Mutable',
        'ruler': 'Mercury',
        'traits': ['Adaptable', 'Outgoing', 'Intelligent', 'Communicative'],
        'careers': ['Journalism', 'Teaching', 'Sales', 'Writing']
    }
    CANCER = {
        'name': 'Cancer',
        'symbol': '♋',
        'date_range': ('Jun 21', 'Jul 22'),
        'element': 'Water',
        'quality': 'Cardinal',
        'ruler': 'Moon',
        'traits': ['Intuitive', 'Protective', 'Emotional', 'Nurturing'],
        'careers': ['Nursing', 'Hospitality', 'Psychology', 'Social Work']
    }
    LEO = {
        'name': 'Leo',
        'symbol': '♌',
        'date_range': ('Jul 23', 'Aug 22'),
        'element': 'Fire',
        'quality': 'Fixed',
        'ruler': 'Sun',
        'traits': ['Confident', 'Generous', 'Warm-hearted', 'Creative'],
        'careers': ['Entertainment', 'Management', 'Politics', 'Design']
    }
    VIRGO = {
        'name': 'Virgo',
        'symbol': '♍',
        'date_range': ('Aug 23', 'Sep 22'),
        'element': 'Earth',
        'quality': 'Mutable',
        'ruler': 'Mercury',
        'traits': ['Analytical', 'Practical', 'Detail-oriented', 'Helpful'],
        'careers': ['Analysis', 'Programming', 'Healthcare', 'Research']
    }
    LIBRA = {
        'name': 'Libra',
        'symbol': '♎',
        'date_range': ('Sep 23', 'Oct 22'),
        'element': 'Air',
        'quality': 'Cardinal',
        'ruler': 'Venus',
        'traits': ['Diplomatic', 'Fair-minded', 'Social', 'Artistic'],
        'careers': ['Law', 'Design', 'Diplomacy', 'Event Management']
    }
    SCORPIO = {
        'name': 'Scorpio',
        'symbol': '♏',
        'date_range': ('Oct 23', 'Nov 21'),
        'element': 'Water',
        'quality': 'Fixed',
        'ruler': 'Mars',
        'traits': ['Determined', 'Secretive', 'Powerful', 'Passionate'],
        'careers': ['Psychology', 'Investigation', 'Finance', 'Surgery']
    }
    SAGITTARIUS = {
        'name': 'Sagittarius',
        'symbol': '♐',
        'date_range': ('Nov 22', 'Dec 21'),
        'element': 'Fire',
        'quality': 'Mutable',
        'ruler': 'Jupiter',
        'traits': ['Optimistic', 'Generous', 'Free-spirited', 'Philosophical'],
        'careers': ['Philosophy', 'Travel', 'Teaching', 'Adventure']
    }
    CAPRICORN = {
        'name': 'Capricorn',
        'symbol': '♑',
        'date_range': ('Dec 22', 'Jan 19'),
        'element': 'Earth',
        'quality': 'Cardinal',
        'ruler': 'Saturn',
        'traits': ['Disciplined', 'Responsible', 'Self-controlled', 'Ambitious'],
        'careers': ['Management', 'Engineering', 'Government', 'Business']
    }
    AQUARIUS = {
        'name': 'Aquarius',
        'symbol': '♒',
        'date_range': ('Jan 20', 'Feb 18'),
        'element': 'Air',
        'quality': 'Fixed',
        'ruler': 'Saturn',
        'traits': ['Independent', 'Humanitarian', 'Intellectual', 'Progressive'],
        'careers': ['Technology', 'Science', 'Aviation', 'Social Cause']
    }
    PISCES = {
        'name': 'Pisces',
        'symbol': '♓',
        'date_range': ('Feb 19', 'Mar 20'),
        'element': 'Water',
        'quality': 'Mutable',
        'ruler': 'Neptune',
        'traits': ['Compassionate', 'Artistic', 'Intuitive', 'Sensitive'],
        'careers': ['Arts', 'Music', 'Counseling', 'Healthcare']
    }


# Nakshatras (27 lunar mansions in Vedic astrology)
NAKSHATRAS = [
    ('Ashwini', 'Ketu'),
    ('Bharani', 'Venus'),
    ('Krittika', 'Sun'),
    ('Rohini', 'Moon'),
    ('Mrigashirsha', 'Mars'),
    ('Ardra', 'Rahu'),
    ('Punarvasu', 'Jupiter'),
    ('Pushya', 'Saturn'),
    ('Ashlesha', 'Mercury'),
    ('Magha', 'Ketu'),
    ('Purva Phalguni', 'Venus'),
    ('Uttara Phalguni', 'Sun'),
    ('Hasta', 'Moon'),
    ('Chitra', 'Mars'),
    ('Swati', 'Rahu'),
    ('Vishakha', 'Jupiter'),
    ('Anuradha', 'Saturn'),
    ('Jyeshtha', 'Mercury'),
    ('Mula', 'Ketu'),
    ('Purva Ashadha', 'Venus'),
    ('Uttara Ashadha', 'Sun'),
    ('Shravana', 'Moon'),
    ('Dhanishta', 'Mars'),
    ('Shatabhisha', 'Rahu'),
    ('Purva Bhadrapada', 'Jupiter'),
    ('Uttara Bhadrapada', 'Saturn'),
    ('Revati', 'Mercury')
]


def get_rashi_from_date(date_obj):
    """Calculate Rashi (Western zodiac equivalent) from birth date"""
    month = date_obj.month
    day = date_obj.day
    
    for zodiac in Zodiac:
        props = zodiac.value
        parts_start = props['date_range'][0].split()
        start_month = datetime.strptime(parts_start[0], '%b').month
        start_day = int(parts_start[1])
        
        parts_end = props['date_range'][1].split()
        end_month = datetime.strptime(parts_end[0], '%b').month
        end_day = int(parts_end[1])
        
        if month == start_month and day >= start_day:
            return props
        elif month == end_month and day <= end_day:
            return props
    
    return Zodiac.ARIES.value


def get_lagna_from_birth_data(dob_str, time_str='12:00:00', latitude=0.0, longitude=0.0):
    """
    Calculate Lagna (Ascendant) from birth data
    Simplified calculation (real implementation would use complex astronomical formulas)
    """
    try:
        dob = datetime.strptime(dob_str, '%Y-%m-%d')
        time_parts = time_str.split(':')
        hour = int(time_parts[0]) if len(time_parts) > 0 else 12
        minute = int(time_parts[1]) if len(time_parts) > 1 else 0
        
        # Simplified calculation based on birth time and location
        time_factor = (hour * 30 + minute * 0.5) % 360
        location_factor = (latitude * 2 + longitude) % 360
        
        # Calculate day of year factor
        day_of_year = dob.timetuple().tm_yday
        day_factor = (day_of_year * 1) % 360
        
        lagna_degrees = (time_factor + location_factor + day_factor) % 360
        
        # Map to zodiac sign (each sign = 30 degrees)
        sign_index = int(lagna_degrees // 30) % 12
        lagna_sign = list(Zodiac)[sign_index]
        lagna_props = lagna_sign.value
        
        # Determine Nakshatra
        nakshatra_index = int((lagna_degrees / 360) * 27) % 27
        nakshatra_name = NAKSHATRAS[nakshatra_index][0]
        nakshatra_lord = NAKSHATRAS[nakshatra_index][1]
        
        return {
            'sign': lagna_props['name'],
            'symbol': lagna_props['symbol'],
            'lord': lagna_props['ruler'],
            'element': lagna_props['element'],
            'nakshatra': nakshatra_name,
            'nakshatra_lord': nakshatra_lord,
            'degrees': round(lagna_degrees, 2),
            'characteristics': [
                f"Strong in {lagna_props['element'].lower()} energy",
                f"Governed by {lagna_props['ruler']}",
                f"Nakshatra: {nakshatra_name} ruled by {nakshatra_lord}",
                f"Quality: {lagna_props['quality']}"
            ]
        }
    except Exception as e:
        logger.error(f'Error calculating lagna: {str(e)}')
        return None


def get_career_recommendations(rashi_props, lagna_props):
    """Determine career recommendations based on Rashi and Lagna"""
    careers_set = set(rashi_props.get('careers', []))
    
    if lagna_props:
        # Get Lagna sign careers
        lagna_sign = lagna_props.get('sign', '')
        for zodiac in Zodiac:
            if zodiac.value['name'] == lagna_sign:
                careers_set.update(zodiac.value.get('careers', []))
    
    # Primary recommendation (most aligned)
    primary_career = careers_set.pop() if careers_set else 'General Professional'
    
    # Determine strengths based on element and quality
    element = rashi_props.get('element', 'Earth')
    quality = rashi_props.get('quality', 'Fixed')
    
    strengths = [
        f"Element: {element} - Grounded and practical approach",
        f"Quality: {quality} - Strong willpower and dedication",
        f"Ruler: {rashi_props.get('ruler', 'Various')} - Natural leadership qualities"
    ]
    
    # Add element-specific strengths
    element_strengths = {
        'Fire': ['Courage and confidence', 'Natural leadership', 'Initiative and innovation'],
        'Earth': ['Practicality and stability', 'Reliability and hard work', 'Material success'],
        'Air': ['Communication and adaptability', 'Intellectual prowess', 'Social networking'],
        'Water': ['Intuition and emotional intelligence', 'Creativity and imagination', 'Empathy']
    }
    
    strengths.extend(element_strengths.get(element, []))
    
    return {
        'primary_career': primary_career,
        'alternative_careers': list(careers_set)[:3],
        'strengths': strengths[:5]
    }


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'astrology-service'}), 200


@app.route('/ready', methods=['GET'])
def ready():
    """Readiness probe"""
    return jsonify({'status': 'ready'}), 200


@app.route('/api/astrology/calculate', methods=['POST'])
def calculate_astrology():
    """
    Calculate complete astrology profile
    
    Expected JSON:
    {
        "dob": "YYYY-MM-DD HH:MM:SS",
        "place_of_birth": "City, Country",
        "latitude": float,
        "longitude": float
    }
    """
    try:
        data = request.get_json()
        
        # Validate input
        if not data.get('dob'):
            return jsonify({'error': 'dob is required'}), 400
        if not data.get('place_of_birth'):
            return jsonify({'error': 'place_of_birth is required'}), 400
        
        dob_str = data['dob']
        place = data['place_of_birth']
        lat = data.get('latitude', 0.0)
        lon = data.get('longitude', 0.0)
        
        # Parse date
        try:
            dob = datetime.strptime(dob_str[:10], '%Y-%m-%d')
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD HH:MM:SS'}), 400
        
        # Calculate Rashi (Western zodiac)
        rashi_props = get_rashi_from_date(dob)
        
        # Calculate Lagna (Ascendant) 
        time_str = dob_str[11:] if len(dob_str) > 10 else '12:00:00'
        lagna_data = get_lagna_from_birth_data(dob_str[:10], time_str, lat, lon)
        
        # Get career recommendations
        career_data = get_career_recommendations(rashi_props, lagna_data)
        
        result = {
            'birth_date': dob_str,
            'place_of_birth': place,
            'latitude': lat,
            'longitude': lon,
            'rashi_kundali': {
                'rashi': rashi_props['name'],
                'symbol': rashi_props['symbol'],
                'ruler': rashi_props['ruler'],
                'element': rashi_props['element'],
                'quality': rashi_props['quality'],
                'traits': rashi_props['traits'],
                'natural_careers': rashi_props['careers']
            },
            'lagna_kundali': lagna_data,
            'career_field': career_data['primary_career'],
            'career_recommendations': career_data['alternative_careers'],
            'strengths': career_data['strengths'],
            'calculation_timestamp': datetime.utcnow().isoformat()
        }
        
        logger.info(f'Astrology calculated for {place} born {dob_str}')
        return jsonify(result), 200
        
    except HTTPException as e:
        return jsonify({'error': e.description}), e.code
    except Exception as e:
        logger.error(f'Error in calculation: {str(e)}')
        return jsonify({'error': str(e)}), 500


@app.route('/api/astrology/zodiac/<date_str>', methods=['GET'])
def get_zodiac(date_str):
    """Get zodiac information for a date"""
    try:
        dob = datetime.strptime(date_str, '%Y-%m-%d')
        rashi_props = get_rashi_from_date(dob)
        
        return jsonify({
            'date': date_str,
            'zodiac': rashi_props
        }), 200
        
    except ValueError:
        return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
    except Exception as e:
        logger.error(f'Error retrieving zodiac: {str(e)}')
        return jsonify({'error': str(e)}), 500


@app.route('/api/astrology/nakshatras', methods=['GET'])
def get_nakshatras():
    """Get all Nakshatras"""
    try:
        nakshatra_list = [
            {
                'index': idx + 1,
                'name': name,
                'lord': lord,
                'degrees': f'{idx * (360/27):.2f} - {(idx + 1) * (360/27):.2f}'
            }
            for idx, (name, lord) in enumerate(NAKSHATRAS)
        ]
        
        return jsonify({'nakshatras': nakshatra_list}), 200
        
    except Exception as e:
        logger.error(f'Error retrieving nakshatras: {str(e)}')
        return jsonify({'error': str(e)}), 500


@app.route('/api/astrology/zodiacs', methods=['GET'])
def get_all_zodiacs():
    """Get all zodiac information"""
    try:
        zodiacs = {}
        for zodiac in Zodiac:
            zodiacs[zodiac.name.lower()] = zodiac.value
        
        return jsonify(zodiacs), 200
        
    except Exception as e:
        logger.error(f'Error retrieving zodiacs: {str(e)}')
        return jsonify({'error': str(e)}), 500


@app.route('/api/astrology/careers', methods=['GET'])
def get_all_careers():
    """Get career recommendations for all zodiacs"""
    try:
        careers_by_zodiac = {}
        for zodiac in Zodiac:
            careers_by_zodiac[zodiac.value['name']] = zodiac.value['careers']
        
        return jsonify(careers_by_zodiac), 200
        
    except Exception as e:
        logger.error(f'Error retrieving careers: {str(e)}')
        return jsonify({'error': str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    logger.error(f'Internal server error: {str(error)}')
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    logger.info(f'Starting Astrology Service on port {port}')
    app.run(host='0.0.0.0', port=port, debug=False)

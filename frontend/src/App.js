// frontend/src/App.js - React Frontend

import React, { useState } from 'react';
import axios from 'axios';
import './App.css';

const USER_API_URL = process.env.REACT_APP_USER_API_URL || process.env.REACT_APP_API_URL || 'http://localhost:5000';
const ASTROLOGY_API_URL = process.env.REACT_APP_ASTROLOGY_API_URL || 'http://localhost:5001';

function App() {
  const [formData, setFormData] = useState({
    name: '',
    dob: '',
    place_of_birth: '',
    latitude: '',
    longitude: ''
  });

  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [userId, setUserId] = useState('');

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
    setError('');
  };

  const validateForm = () => {
    if (!formData.name.trim()) {
      setError('Name is required');
      return false;
    }
    if (!formData.dob) {
      setError('Date of Birth is required');
      return false;
    }
    if (!formData.place_of_birth.trim()) {
      setError('Place of Birth is required');
      return false;
    }
    return true;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!validateForm()) return;

    setLoading(true);
    setError('');
    setResults(null);

    try {
      // Step 1: Create user
      const userResponse = await axios.post(`${USER_API_URL}/api/users`, {
        name: formData.name,
        dob: formData.dob,
        place_of_birth: formData.place_of_birth,
        latitude: formData.latitude || null,
        longitude: formData.longitude || null
      });

      const newUserId = userResponse.data.user_id;
      setUserId(newUserId);

      // Step 2: Calculate astrology data
      const calcResponse = await axios.post(`${ASTROLOGY_API_URL}/api/astrology/calculate`, {
        dob: `${formData.dob} 12:00:00`,
        place_of_birth: formData.place_of_birth,
        latitude: formData.latitude || 0,
        longitude: formData.longitude || 0
      });

      // Step 2.5: Store astrology results in user-service
      await axios.post(`${USER_API_URL}/api/results`, {
        user_id: newUserId,
        lagna_kundali: calcResponse.data.lagna_kundali,
        rashi_kundali: calcResponse.data.rashi_kundali,
        career_field: calcResponse.data.career_field,
        career_recommendations: calcResponse.data.career_recommendations,
        strengths: calcResponse.data.strengths
      });

      // Step 3: Fetch results
      const resultsResponse = await axios.get(`${USER_API_URL}/api/results/${newUserId}`);
      
      setResults({
        user: userResponse.data,
        astrology: calcResponse.data,
        stored: resultsResponse.data
      });

    } catch (err) {
      setError(err.response?.data?.error || err.message || 'An error occurred');
      console.error('Error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setFormData({
      name: '',
      dob: '',
      place_of_birth: '',
      latitude: '',
      longitude: ''
    });
    setResults(null);
    setError('');
    setUserId('');
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>Vedic Astrology Calculator</h1>
        <p className="subtitle">Discover your Kundali and Rashi</p>
      </header>

      <main className="app-main">
        {!results ? (
          <form className="astrology-form" onSubmit={handleSubmit}>
            <div className="form-section">
              <h2>Enter Your Birth Details</h2>
              
              <div className="form-group">
                <label htmlFor="name">Full Name *</label>
                <input
                  type="text"
                  id="name"
                  name="name"
                  value={formData.name}
                  onChange={handleInputChange}
                  placeholder="e.g., Rajesh Kumar"
                  required
                />
              </div>

              <div className="form-group">
                <label htmlFor="dob">Date of Birth *</label>
                <input
                  type="date"
                  id="dob"
                  name="dob"
                  value={formData.dob}
                  onChange={handleInputChange}
                  required
                />
              </div>

              <div className="form-group">
                <label htmlFor="place_of_birth">Place of Birth *</label>
                <input
                  type="text"
                  id="place_of_birth"
                  name="place_of_birth"
                  value={formData.place_of_birth}
                  onChange={handleInputChange}
                  placeholder="e.g., Mumbai, India"
                  required
                />
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="latitude">Latitude (Optional)</label>
                  <input
                    type="number"
                    id="latitude"
                    name="latitude"
                    value={formData.latitude}
                    onChange={handleInputChange}
                    placeholder="e.g., 19.0760"
                    step="0.0001"
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="longitude">Longitude (Optional)</label>
                  <input
                    type="number"
                    id="longitude"
                    name="longitude"
                    value={formData.longitude}
                    onChange={handleInputChange}
                    placeholder="e.g., 72.8777"
                    step="0.0001"
                  />
                </div>
              </div>

              {error && <div className="error-message">{error}</div>}

              <div className="form-actions">
                <button 
                  type="submit" 
                  className="btn btn-primary"
                  disabled={loading}
                >
                  {loading ? 'Calculating...' : 'Calculate My Kundali'}
                </button>
              </div>
            </div>
          </form>
        ) : (
          <div className="results-section">
            <h2>Your Astrology Results</h2>
            
            <div className="result-card user-info">
              <h3>User Information</h3>
              <div className="info-grid">
                <div className="info-item">
                  <span className="label">Name:</span>
                  <span className="value">{results.user.name}</span>
                </div>
                <div className="info-item">
                  <span className="label">User ID:</span>
                  <span className="value code">{userId}</span>
                </div>
              </div>
            </div>

            <div className="result-card rashi-info">
              <h3>Rashi (Zodiac Sign)</h3>
              {results.astrology.rashi_kundali && (
                <div className="info-grid">
                  <div className="info-item">
                    <span className="label">Rashi:</span>
                    <span className="value highlight">{results.astrology.rashi_kundali.rashi}</span>
                  </div>
                  <div className="info-item">
                    <span className="label">Ruler:</span>
                    <span className="value">{results.astrology.rashi_kundali.ruler}</span>
                  </div>
                  <div className="info-item">
                    <span className="label">Element:</span>
                    <span className="value">{results.astrology.rashi_kundali.element}</span>
                  </div>
                  <div className="info-item">
                    <span className="label">Quality:</span>
                    <span className="value">{results.astrology.rashi_kundali.quality}</span>
                  </div>
                </div>
              )}
              {results.astrology.rashi_kundali?.traits && (
                <div className="traits">
                  <strong>Traits:</strong>
                  <ul>
                    {results.astrology.rashi_kundali.traits.map((trait, idx) => (
                      <li key={idx}>{trait}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>

            <div className="result-card lagna-info">
              <h3>Lagna (Ascendant)</h3>
              {results.astrology.lagna_kundali && (
                <div className="info-grid">
                  <div className="info-item">
                    <span className="label">Lagna Sign:</span>
                    <span className="value highlight">{results.astrology.lagna_kundali.sign}</span>
                  </div>
                  <div className="info-item">
                    <span className="label">Lagna Lord:</span>
                    <span className="value">{results.astrology.lagna_kundali.lord}</span>
                  </div>
                  <div className="info-item">
                    <span className="label">Nakshatra:</span>
                    <span className="value">{results.astrology.lagna_kundali.nakshatra}</span>
                  </div>
                </div>
              )}
              {results.astrology.lagna_kundali?.characteristics && (
                <div className="characteristics">
                  <strong>Characteristics:</strong>
                  <ul>
                    {results.astrology.lagna_kundali.characteristics.map((char, idx) => (
                      <li key={idx}>{char}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>

            <div className="result-card career-info">
              <h3>Suitable Career Fields</h3>
              <div className="career-recommendation">
                <div className="primary-career">
                  <strong>Primary Recommendation:</strong>
                  <p className="career-field">{results.astrology.career_field}</p>
                </div>
                {results.astrology.career_recommendations && (
                  <div className="alt-careers">
                    <strong>Alternative Fields:</strong>
                    <ul>
                      {results.astrology.career_recommendations.map((career, idx) => (
                        <li key={idx}>{career}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </div>

            {results.astrology.strengths && (
              <div className="result-card strengths-section">
                <h3>Key Strengths</h3>
                <ul>
                  {results.astrology.strengths.map((strength, idx) => (
                    <li key={idx}>{strength}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="result-actions">
              <button className="btn btn-secondary" onClick={handleReset}>
                Calculate Another Profile
              </button>
              <button className="btn btn-success" onClick={() => alert(`Results saved for user: ${userId}`)}>
                Save Results
              </button>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;

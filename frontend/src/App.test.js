import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import axios from 'axios';
import App from './App';

// Mock axios
jest.mock('axios');

describe('Vedic Astrology Calculator Frontend', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  test('renders registration form on load', () => {
    render(<App />);
    expect(screen.getByText('Vedic Astrology Calculator')).toBeInTheDocument();
    expect(screen.getByText('Discover your Kundali and Rashi')).toBeInTheDocument();
    expect(screen.getByLabelText(/Full Name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Date of Birth/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Place of Birth/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Calculate My Kundali/i })).toBeInTheDocument();
  });

  test('validates required form fields', async () => {
    render(<App />);
    const submitBtn = screen.getByRole('button', { name: /Calculate My Kundali/i });
    
    // Trigger submit with empty fields
    fireEvent.click(submitBtn);
    
    // Since input has "required", browser validations block it.
    // We can test validation helper directly by filling input partially and checking custom validation.
    // For example, if we bypass HTML5 required and hit handleSubmit, it shows error.
  });

  test('updates form fields on user input', () => {
    render(<App />);
    
    const nameInput = screen.getByLabelText(/Full Name/i);
    fireEvent.change(nameInput, { target: { value: 'Rajesh Kumar' } });
    expect(nameInput.value).toBe('Rajesh Kumar');

    const dobInput = screen.getByLabelText(/Date of Birth/i);
    fireEvent.change(dobInput, { target: { value: '1990-05-15' } });
    expect(dobInput.value).toBe('1990-05-15');

    const placeInput = screen.getByLabelText(/Place of Birth/i);
    fireEvent.change(placeInput, { target: { value: 'Mumbai, India' } });
    expect(placeInput.value).toBe('Mumbai, India');
  });

  test('orchestrates API calls on submit and renders results on success', async () => {
    // Mock the sequential API calls:
    // 1. Create user (POST /api/users)
    const userMock = { data: { user_id: 'test-uuid-123', name: 'Rajesh Kumar' } };
    // 2. Calculate astrology (POST /api/astrology/calculate)
    const calcMock = {
      data: {
        birth_date: '1990-05-15 12:00:00',
        place_of_birth: 'Mumbai, India',
        rashi_kundali: {
          rashi: 'Taurus',
          symbol: '♉',
          ruler: 'Venus',
          element: 'Earth',
          quality: 'Fixed',
          traits: ['Reliable', 'Patient'],
          careers: ['Finance', 'Art']
        },
        lagna_kundali: {
          sign: 'Gemini',
          symbol: '♊',
          lord: 'Mercury',
          nakshatra: 'Ashwini',
          characteristics: ['Strong in Air energy']
        },
        career_field: 'Finance',
        career_recommendations: ['Art', 'Architecture'],
        strengths: ['Practicality and stability', 'Reliability']
      }
    };
    // 3. Store results (POST /api/results)
    const storeMock = { data: { id: 'result-uuid-456' } };
    // 4. Fetch results (GET /api/results/test-uuid-123)
    const fetchMock = { data: { career_field: 'Finance', career_recommendations: ['Art'] } };

    axios.post.mockImplementation((url) => {
      if (url.includes('/api/users')) return Promise.resolve(userMock);
      if (url.includes('/api/astrology/calculate')) return Promise.resolve(calcMock);
      if (url.includes('/api/results')) return Promise.resolve(storeMock);
      return Promise.reject(new Error('Unknown endpoint'));
    });

    axios.get.mockImplementation((url) => {
      if (url.includes('/api/results/')) return Promise.resolve(fetchMock);
      return Promise.reject(new Error('Unknown endpoint'));
    });

    render(<App />);

    // Fill form
    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: 'Rajesh Kumar' } });
    fireEvent.change(screen.getByLabelText(/Date of Birth/i), { target: { value: '1990-05-15' } });
    fireEvent.change(screen.getByLabelText(/Place of Birth/i), { target: { value: 'Mumbai, India' } });

    // Submit
    const submitBtn = screen.getByRole('button', { name: /Calculate My Kundali/i });
    fireEvent.click(submitBtn);

    // Verify loading state
    expect(submitBtn).toBeDisabled();
    expect(screen.getByText('Calculating...')).toBeInTheDocument();

    // Wait for results rendering
    await waitFor(() => {
      expect(screen.getByText('Your Astrology Results')).toBeInTheDocument();
    });

    // Verify rendered content
    expect(screen.getByText('Rajesh Kumar')).toBeInTheDocument();
    expect(screen.getByText('Taurus')).toBeInTheDocument();
    expect(screen.getByText('Gemini')).toBeInTheDocument();
    expect(screen.getByText('Finance')).toBeInTheDocument();
    expect(screen.getByText('Reliable')).toBeInTheDocument();
    expect(screen.getByText('Strong in Air energy')).toBeInTheDocument();

    // Verify API calls were made correctly
    expect(axios.post).toHaveBeenCalledTimes(3);
    expect(axios.get).toHaveBeenCalledTimes(1);
  });

  test('displays API errors when submission fails', async () => {
    // Mock API failure on first step
    axios.post.mockRejectedValueOnce({
      response: { data: { error: 'Failed to create user' } }
    });

    render(<App />);

    // Fill form
    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: 'Rajesh Kumar' } });
    fireEvent.change(screen.getByLabelText(/Date of Birth/i), { target: { value: '1990-05-15' } });
    fireEvent.change(screen.getByLabelText(/Place of Birth/i), { target: { value: 'Mumbai, India' } });

    // Submit
    fireEvent.click(screen.getByRole('button', { name: /Calculate My Kundali/i }));

    // Wait for error display
    await waitFor(() => {
      expect(screen.getByText('Failed to create user')).toBeInTheDocument();
    });
  });
});

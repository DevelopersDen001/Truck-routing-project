import { API_URL } from './constants'

export async function analyzeTrip(trip) {
  const response = await fetch(`${API_URL}/api/routes/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      origin: trip.origin,
      destination: trip.destination,
      load_lb: Number(trip.loadLb),
      interval_miles: Number(trip.intervalMiles),
      departure_time: new Date(trip.departure).toISOString(),
      demo: trip.demo,
    }),
  })

  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || 'Request failed')
  }
  return data
}

export async function fetchCitySuggestions(query) {
  const response = await fetch(`${API_URL}/api/geocode?q=${encodeURIComponent(query)}`)
  return response.json()
}

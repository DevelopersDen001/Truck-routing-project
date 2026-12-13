import { useState } from 'react'
import { analyzeTrip } from './api'
import { RISK_COLORS, RISK_NAMES, defaultDeparture, toDateTimeInput } from './constants'
import MapView from './components/MapView'
import RouteCard from './components/RouteCard'
import RouteForm from './components/RouteForm'

const HOUR_MS = 60 * 60 * 1000

export default function App() {
  const [trip, setTrip] = useState({
    origin: 'Chicago, IL',
    destination: 'Denver, CO',
    departure: defaultDeparture(),
    loadLb: 42000,
    intervalMiles: 25,
    demo: false,
  })
  const [result, setResult] = useState(null)
  const [selectedId, setSelectedId] = useState(0)
  const [hour, setHour] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const updateField = (field, value) => setTrip((current) => ({ ...current, [field]: value }))

  async function handleSubmit(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)

    try {
      const data = await analyzeTrip(trip)
      setResult(data)
      setSelectedId(data.recommended_id)
      setHour(0)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  // Move the departure field to the suggested time; the user presses Find again
  function useSuggestedDeparture() {
    const shiftMs = result.suggestion.shift_h * HOUR_MS
    updateField('departure', toDateTimeInput(new Date(new Date(trip.departure).getTime() + shiftMs)))
  }

  const heatmapTime = result && new Date(new Date(trip.departure).getTime() + hour * HOUR_MS)

  return (
    <div className="app">
      <aside className="sidebar">
        <header className="brand">
          <h1>Weather-Aware Truck Routing</h1>
          <p>Compare routes by weather risk, load and travel time</p>
        </header>

        <RouteForm trip={trip} onFieldChange={updateField} onSubmit={handleSubmit} loading={loading} />

        {error && <div className="banner error">{error}</div>}

        {result && (
          <>
            <div className="banner good">
              {result.reason}
              {result.demo && <i> (simulated storm)</i>}
            </div>

            {result.suggestion && (
              <div className="banner warn">
                {result.suggestion.message}
                <div>
                  <button type="button" onClick={useSuggestedDeparture}>
                    Use this departure
                  </button>{' '}
                  then press Find
                </div>
              </div>
            )}

            {result.routes.map((route) => (
              <RouteCard
                key={route.id}
                route={route}
                isSelected={route.id === selectedId}
                isRecommended={route.id === result.recommended_id}
                onSelect={() => setSelectedId(route.id)}
              />
            ))}
          </>
        )}

        <div className="legend">
          {RISK_NAMES.map((name, level) => (
            <span key={name}>
              <span style={{ color: RISK_COLORS[level] }}>●</span> {name}
            </span>
          ))}
        </div>
      </aside>

      <main className="map-pane">
        <MapView result={result} selectedId={selectedId} hour={hour} onSelectRoute={setSelectedId} />

        {result && (
          <div className="slider-card">
            Weather heatmap for your load: <b>+{hour} h</b> · {heatmapTime.toLocaleString()}
            <input
              type="range"
              min="0"
              max="47"
              value={hour}
              onChange={(event) => setHour(Number(event.target.value))}
            />
          </div>
        )}
      </main>
    </div>
  )
}

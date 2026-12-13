import CityInput from './CityInput'

const INTERVAL_OPTIONS = [10, 25, 50]

export default function RouteForm({ trip, onFieldChange, onSubmit, loading }) {
  return (
    <form className="card form" onSubmit={onSubmit}>
      <label className="field">
        From
        <CityInput
          id="origin-list"
          value={trip.origin}
          placeholder="Start typing a city"
          onChange={(value) => onFieldChange('origin', value)}
        />
      </label>

      <label className="field">
        To
        <CityInput
          id="destination-list"
          value={trip.destination}
          placeholder="Start typing a city"
          onChange={(value) => onFieldChange('destination', value)}
        />
      </label>

      <label className="field">
        Departure
        <input
          type="datetime-local"
          value={trip.departure}
          onChange={(event) => onFieldChange('departure', event.target.value)}
          required
        />
      </label>

      <div className="row">
        <label className="field">
          Load (lb)
          <input
            type="number"
            min="1"
            max="120000"
            value={trip.loadLb}
            onChange={(event) => onFieldChange('loadLb', event.target.value)}
            required
          />
        </label>

        <label className="field">
          Checkpoints
          <select
            value={trip.intervalMiles}
            onChange={(event) => onFieldChange('intervalMiles', event.target.value)}
          >
            {INTERVAL_OPTIONS.map((miles) => (
              <option key={miles} value={miles}>
                Every {miles} mi
              </option>
            ))}
          </select>
        </label>
      </div>

      <label className="check">
        <input
          type="checkbox"
          checked={trip.demo}
          onChange={(event) => onFieldChange('demo', event.target.checked)}
        />
        Demo storm scenario (simulated)
      </label>

      <button className="primary" disabled={loading}>
        {loading && <span className="spinner" />}
        {loading ? 'Analyzing weather…' : 'Find safest route'}
      </button>
    </form>
  )
}

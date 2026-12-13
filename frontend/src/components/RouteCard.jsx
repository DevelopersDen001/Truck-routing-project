import { RISK_COLORS, RISK_NAMES, formatDuration } from '../constants'

const SUMMARY_KEYS = ['low', 'moderate', 'high', 'severe', 'no_travel']

export default function RouteCard({ route, isSelected, isRecommended, onSelect }) {
  const { summary } = route

  return (
    <div className={`card route ${isSelected ? 'selected' : ''}`} onClick={onSelect}>
      <div className="route-head">
        <span className="route-title">Route {route.id + 1}</span>
        {isRecommended && <span className="badge">★ Recommended</span>}
      </div>

      <div className="stats">
        <div className="stat">
          <b>{route.distance_mi} mi</b>
          <span>Distance</span>
        </div>
        <div className="stat">
          <b>{formatDuration(route.duration_min)}</b>
          <span>Drive time</span>
        </div>
        <div className="stat">
          <b>{route.arrival_local}</b>
          <span>Arrival</span>
        </div>
      </div>

      <div className="risk-bar">
        {SUMMARY_KEYS.map((key, level) => (
          <div
            key={key}
            title={`${RISK_NAMES[level]}: ${summary[`${key}_mi`]} mi`}
            style={{ flex: summary[`${key}_mi`], background: RISK_COLORS[level] }}
          />
        ))}
      </div>

      <div className="risk-notes">
        Severe {summary.severe_mi} mi · High {summary.high_mi} mi · No Travel {summary.no_travel_mi} mi
        · avg risk {summary.avg_risk}
      </div>
    </div>
  )
}

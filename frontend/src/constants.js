export const API_URL = import.meta.env.VITE_API_URL || ''

// Index 0 = Low ... index 4 = No Travel
export const RISK_COLORS = ['#2e7d32', '#f9a825', '#ef6c00', '#c62828', '#111111']
export const RISK_NAMES = ['Low', 'Moderate', 'High', 'Severe', 'No Travel']

export const EMPTY_GEOJSON = { type: 'FeatureCollection', features: [] }

const pad = (n) => String(n).padStart(2, '0')

// Format a Date for <input type="datetime-local">
export function toDateTimeInput(date) {
  const day = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
  return `${day}T${pad(date.getHours())}:00`
}

// Default departure: the next full hour
export function defaultDeparture() {
  return toDateTimeInput(new Date(Date.now() + 60 * 60 * 1000))
}

export function formatDuration(totalMinutes) {
  return `${Math.floor(totalMinutes / 60)}h ${totalMinutes % 60}m`
}

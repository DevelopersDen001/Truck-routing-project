import { useEffect, useState } from 'react'
import { fetchCitySuggestions } from '../api'

const MIN_CHARACTERS = 3
const TYPING_DELAY_MS = 300

// Text box with a dropdown of city suggestions (native <datalist>)
export default function CityInput({ id, value, onChange, placeholder }) {
  const [suggestions, setSuggestions] = useState([])

  useEffect(() => {
    if (value.length < MIN_CHARACTERS) {
      setSuggestions([])
      return
    }

    // Wait until the user stops typing so we don't call the API on every key press
    const timer = setTimeout(async () => {
      try {
        setSuggestions(await fetchCitySuggestions(value))
      } catch {
        setSuggestions([])
      }
    }, TYPING_DELAY_MS)

    return () => clearTimeout(timer)
  }, [value])

  return (
    <>
      <input
        list={id}
        value={value}
        placeholder={placeholder}
        onChange={(event) => onChange(event.target.value)}
        required
      />
      <datalist id={id}>
        {suggestions.map((label) => (
          <option key={label} value={label} />
        ))}
      </datalist>
    </>
  )
}

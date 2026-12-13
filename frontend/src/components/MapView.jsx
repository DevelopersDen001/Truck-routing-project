import { useEffect, useRef, useState } from 'react'
import maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { EMPTY_GEOJSON, RISK_COLORS } from '../constants'

const BASE_STYLE = {
  version: 8,
  sources: {
    osm: {
      type: 'raster',
      tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
      tileSize: 256,
      attribution: '© OpenStreetMap contributors',
    },
  },
  layers: [{ id: 'osm', type: 'raster', source: 'osm' }],
}

function addMapLayers(map) {
  for (const name of ['heat', 'routes', 'checkpoints']) {
    map.addSource(name, { type: 'geojson', data: EMPTY_GEOJSON })
  }

  map.addLayer({
    id: 'heat',
    type: 'heatmap',
    source: 'heat',
    paint: {
      'heatmap-weight': ['interpolate', ['linear'], ['get', 'w'], 1, 0, 5, 1],
      'heatmap-radius': ['interpolate', ['linear'], ['zoom'], 3, 25, 8, 70],
      'heatmap-opacity': 0.6,
      'heatmap-color': [
        'interpolate', ['linear'], ['heatmap-density'],
        0, 'rgba(0,0,0,0)', 0.2, '#f9a825', 0.5, '#ef6c00', 0.8, '#c62828', 1, '#111',
      ],
    },
  })

  map.addLayer({
    id: 'routes',
    type: 'line',
    source: 'routes',
    layout: { 'line-cap': 'round', 'line-join': 'round' },
    paint: { 'line-color': ['get', 'color'], 'line-width': ['get', 'width'] },
  })

  map.addLayer({
    id: 'checkpoints',
    type: 'circle',
    source: 'checkpoints',
    paint: {
      'circle-radius': 6,
      'circle-color': ['get', 'color'],
      'circle-stroke-color': '#fff',
      'circle-stroke-width': 1.5,
    },
  })
}

export default function MapView({ result, selectedId, hour, onSelectRoute }) {
  const containerRef = useRef(null)
  const mapRef = useRef(null)
  const onSelectRef = useRef(onSelectRoute) // always points at the latest callback
  const [mapReady, setMapReady] = useState(false)
  onSelectRef.current = onSelectRoute

  // Create the map once
  useEffect(() => {
    const map = new maplibregl.Map({
      container: containerRef.current,
      style: BASE_STYLE,
      center: [-98, 39],
      zoom: 3.5,
    })

    map.on('load', () => {
      addMapLayers(map)

      map.on('click', 'routes', (event) => onSelectRef.current(event.features[0].properties.id))
      map.on('click', 'checkpoints', (event) => {
        const p = event.features[0].properties
        new maplibregl.Popup()
          .setLngLat(event.lngLat)
          .setHTML(
            `<b>Mile ${p.mile} · ${p.level_name}</b><br>ETA ${p.eta_local}<br>` +
              `Wind ${p.wind} mph · Rain ${p.rain} · Snow ${p.snow} in/hr<br><small>${p.reasons}</small>`
          )
          .addTo(map)
      })

      for (const layer of ['routes', 'checkpoints']) {
        map.on('mouseenter', layer, () => (map.getCanvas().style.cursor = 'pointer'))
        map.on('mouseleave', layer, () => (map.getCanvas().style.cursor = ''))
      }
      setMapReady(true)
    })

    mapRef.current = map
    return () => map.remove()
  }, [])

  // Zoom to the trip whenever a new result arrives
  useEffect(() => {
    if (!mapReady || !result) return
    const bounds = new maplibregl.LngLatBounds()
    result.routes.forEach((route) => route.coords.forEach((point) => bounds.extend(point)))
    mapRef.current.fitBounds(bounds, { padding: 60 })
  }, [mapReady, result])

  // Draw routes and the checkpoints of the selected route
  useEffect(() => {
    if (!mapReady || !result) return
    const map = mapRef.current

    // The selected route is drawn last so it sits on top
    const drawOrder = [...result.routes].sort((a, b) => (a.id === selectedId) - (b.id === selectedId))
    map.getSource('routes').setData({
      type: 'FeatureCollection',
      features: drawOrder.map((route) => ({
        type: 'Feature',
        properties: {
          id: route.id,
          color: route.id === selectedId ? '#1565c0' : '#90a4ae',
          width: route.id === selectedId ? 6 : 4,
        },
        geometry: { type: 'LineString', coordinates: route.coords },
      })),
    })

    const selected = result.routes.find((route) => route.id === selectedId)
    map.getSource('checkpoints').setData({
      type: 'FeatureCollection',
      features: selected.checkpoints.map((checkpoint) => ({
        type: 'Feature',
        geometry: { type: 'Point', coordinates: [checkpoint.lng, checkpoint.lat] },
        properties: {
          ...checkpoint,
          reasons: checkpoint.reasons.join('; ') || 'No elevated conditions',
          color: RISK_COLORS[checkpoint.level - 1],
        },
      })),
    })
  }, [mapReady, result, selectedId])

  // Heatmap: only the map source is updated when the slider moves, React does not re-render the map
  useEffect(() => {
    if (!mapReady || !result) return
    const { points, frames } = result.heat
    mapRef.current.getSource('heat').setData({
      type: 'FeatureCollection',
      features: points.map(([lat, lng], index) => ({
        type: 'Feature',
        properties: { w: frames[hour][index] },
        geometry: { type: 'Point', coordinates: [lng, lat] },
      })),
    })
  }, [mapReady, result, hour])

  return <div ref={containerRef} className="map" />
}

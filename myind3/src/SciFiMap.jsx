import React, { useEffect, useRef } from 'react';
import maplibregl from 'maplibre-gl';
import * as turf from '@turf/turf';
import 'maplibre-gl/dist/maplibre-gl.css';
import './SciFiMap.css';

const SciFiMap = () => {
  const mapContainerRef = useRef(null);
  const mapRef = useRef(null);
  const coordinates = useRef([]);
  const markers = useRef([]);
  const cityMarkers = useRef([]);
  const lineId = 'drawn-line';

  useEffect(() => {
    const map = new maplibregl.Map({
      container: mapContainerRef.current,
      style: 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json',
      center: [78.9629, 20.5937],
      zoom: 4.2,
      pitch: 60,
      bearing: 0
    });

    mapRef.current = map;

    map.on('load', () => {
      addIndiaBorders();
      const startCoords = [77.5946, 12.9716]; // Bangalore
      addSVGMarker(startCoords);
      coordinates.current.push(startCoords);
      initInteractiveDraw();
      listenForEscape();
      loadNewsMarkers();
    });

    map.on('zoom', handleZoomLevel);

    return () => map.remove();
  }, []);

  const initInteractiveDraw = () => {
    mapRef.current.on('contextmenu', (e) => {
      const coords = [e.lngLat.lng, e.lngLat.lat];
      addSVGMarker(coords);
      coordinates.current.push(coords);
      drawLine();
    });
  };

  const addIndiaBorders = () => {
    mapRef.current.addSource('india-border', {
      type: 'geojson',
      data: 'https://raw.githubusercontent.com/Ranjith-K-21/india-state-taluk-geojson_data/main/gadm41_IND_0.json'
    });

    mapRef.current.addLayer({
      id: 'india-border',
      type: 'line',
      source: 'india-border',
      paint: {
        'line-color': '#00f0ff',
        'line-width': 2,
        'line-blur': 4,
        'line-opacity': 0.15
      },
      layout: {
        'line-cap': 'round',
        'line-join': 'round'
      }
    });
  };

  const addSVGMarker = (coords) => {
    const el = document.createElement('div');
    el.style.width = '40px';
    el.style.height = '40px';
    el.style.backgroundImage = "url('marker.svg')";
    el.style.backgroundSize = 'contain';
    el.style.backgroundRepeat = 'no-repeat';
    el.style.filter = 'drop-shadow(0 0 6px #00f0ff)';

    const marker = new maplibregl.Marker({ element: el, anchor: 'bottom' })
      .setLngLat(coords)
      .addTo(mapRef.current);

    markers.current.push(marker);
  };

  const drawLine = () => {
    const lineData = {
      type: 'Feature',
      geometry: {
        type: 'LineString',
        coordinates: coordinates.current
      }
    };

    const distance = turf.length(lineData, { units: 'kilometers' }).toFixed(2);
    displayDistance(distance);

    if (!mapRef.current.getSource(lineId)) {
      mapRef.current.addSource(lineId, { type: 'geojson', data: lineData });
      mapRef.current.addLayer({
        id: lineId,
        type: 'line',
        source: lineId,
        paint: {
          'line-color': '#00f0ff',
          'line-width': 3,
          'line-blur': 1,
          'line-opacity': 0.8
        }
      });
    } else {
      mapRef.current.getSource(lineId).setData(lineData);
    }
  };

  const displayDistance = (km) => {
    let existing = document.getElementById('distance-display');
    if (!existing) {
      existing = document.createElement('div');
      existing.id = 'distance-display';
      existing.className = 'distance-display';
      document.body.appendChild(existing);
    }
    existing.textContent = `Distance: ${km} km`;
  };

  const listenForEscape = () => {
    window.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        coordinates.current = [];

        if (mapRef.current.getSource(lineId)) {
          mapRef.current.getSource(lineId).setData({
            type: 'Feature',
            geometry: { type: 'LineString', coordinates: [] }
          });
        }

        markers.current.forEach(m => m.remove());
        markers.current = [];

        const dist = document.getElementById('distance-display');
        if (dist) dist.textContent = '';
      }
    });
  };

  const loadNewsMarkers = () => {
    fetch('/geo_news.json')
      .then(res => res.json())
      .then(data => {
        data.forEach(item => {
          const el = document.createElement('div');
          el.style.width = '28px';
          el.style.height = '28px';
          el.style.backgroundImage = `url('TemporaryIcon.png')`;
          el.style.backgroundSize = 'contain';
          el.style.backgroundRepeat = 'no-repeat';

          const popup = new maplibregl.Popup({ offset: 25 }).setHTML(
            `<strong>${item.title}</strong><br><em>${item.place}</em>`
          );

          const marker = new maplibregl.Marker(el)
            .setLngLat([item.lon, item.lat])
            .setPopup(popup);

          if (item.category === 'Cities') {
            cityMarkers.current.push(marker);
          } else {
            marker.addTo(mapRef.current); // Sports and India shown always
          }
        });

        handleZoomLevel(); // Initial check
      })
      .catch(err => console.error('Failed to load news:', err));
  };

  const handleZoomLevel = () => {
    const zoom = mapRef.current.getZoom();

    cityMarkers.current.forEach((marker) => {
      const isOnMap = marker._map != null;

      if (zoom > 8 && !isOnMap) {
        marker.addTo(mapRef.current);
      } else if (zoom <= 6.5 && isOnMap) {
        marker.remove();
      }
    });
  };

  return (
    <>
      <div ref={mapContainerRef} id="map" />
      <div className="blue-tint"></div>
      <div className="hud-text">INDIA LIVE ZONES</div>
    </>
  );
};

export default SciFiMap;

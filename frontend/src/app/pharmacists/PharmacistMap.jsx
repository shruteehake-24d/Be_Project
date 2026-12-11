"use client";

import { MapContainer, Marker, Popup, TileLayer } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import styles from "../../styles/Pharmacists.module.css";

const icon = new L.Icon({
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
});

export default function PharmacistMap({ center, pharmacists, onSelect }) {
  return (
    <MapContainer center={center} zoom={14} className={styles.mapContainer} scrollWheelZoom>
      <TileLayer
        attribution='&copy; OpenStreetMap contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <Marker position={center}>
        <Popup>Your current location</Popup>
      </Marker>
      {pharmacists.map((pharmacist, index) => {
        const position = [
          pharmacist.geometry.location.lat,
          pharmacist.geometry.location.lng,
        ];
        return (
          <Marker
            key={`${pharmacist.name}-${index}`}
            position={position}
            icon={icon}
            eventHandlers={{ click: () => onSelect(pharmacist.name) }}
          >
            <Popup>
              <strong>{pharmacist.name}</strong>
              <br />
              {pharmacist.vicinity}
            </Popup>
          </Marker>
        );
      })}
    </MapContainer>
  );
}

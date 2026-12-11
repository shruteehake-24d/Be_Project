"use client";

import { useState } from "react";
import dynamic from "next/dynamic";
import styles from "../../styles/Pharmacists.module.css";

const PharmacistMap = dynamic(() => import("./PharmacistMap"), { ssr: false });

export default function Pharmacists() {
  const [center, setCenter] = useState(null);
  const [pharmacists, setPharmacists] = useState([]);
  const [selected, setSelected] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const findPharmacies = () => {
    if (!navigator.geolocation) {
      setError("Geolocation is not supported by this browser.");
      return;
    }

    setLoading(true);
    setError("");

    navigator.geolocation.getCurrentPosition(
      async ({ coords }) => {
        const userLocation = { lat: coords.latitude, lng: coords.longitude };
        setCenter([userLocation.lat, userLocation.lng]);

        try {
          const response = await fetch("http://127.0.0.1:8000/nearby-pharmacies", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(userLocation),
          });
          const data = await response.json();

          if (!response.ok) {
            throw new Error(data.error || "Unable to find nearby pharmacies.");
          }

          setPharmacists(data.results || []);
          if (!(data.results || []).length) {
            setError("No pharmacies were found within 5 km.");
          }
        } catch (err) {
          setError(err.message || "Failed to connect to the backend.");
        } finally {
          setLoading(false);
        }
      },
      () => {
        setLoading(false);
        setError("Location permission was denied. Please allow location access and try again.");
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 300000 }
    );
  };

  return (
    <div className={styles.container}>
      <h2 className={styles.heading}>Find a Nearby Pharmacy</h2>
      <p>Use your current location to find nearby pharmacies.</p>
      <button className={styles.button} onClick={findPharmacies} disabled={loading}>
        {loading ? "Searching..." : "Find Nearby Pharmacies"}
      </button>

      {error && <p className={styles.error}>{error}</p>}

      {center && (
        <PharmacistMap
          center={center}
          pharmacists={pharmacists}
          onSelect={setSelected}
        />
      )}

      {selected && <h3>Selected: {selected}</h3>}

      {pharmacists.length > 0 && (
        <div className={styles.pharmacistList}>
          {pharmacists.map((pharmacist, index) => (
            <div
              key={`${pharmacist.name}-${index}`}
              className={styles.pharmacistItem}
              onClick={() => setSelected(pharmacist.name)}
            >
              <h4>{pharmacist.name}</h4>
              <p>{pharmacist.vicinity}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

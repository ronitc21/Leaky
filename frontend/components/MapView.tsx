import { useEffect, useRef } from "react";

type MapViewProps = {
  center?: [number, number];
  zoom?: number;
};

export default function MapView({ center = [-96.76, 35.99], zoom = 7 }: MapViewProps) {
  const mapContainer = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    let map: { remove: () => void } | null = null;
    let cancelled = false;

    const initMap = async () => {
      if (!mapContainer.current || cancelled) return;
      const maplibregl = await import("maplibre-gl");
      if (cancelled || !mapContainer.current) return;
      map = new maplibregl.Map({
        container: mapContainer.current,
        style: "https://demotiles.maplibre.org/style.json",
        center,
        zoom,
      });
    };

    initMap();

    return () => {
      cancelled = true;
      if (map) {
        map.remove();
      }
    };
  }, [center, zoom]);

  return <div style={{ height: "320px", borderRadius: "12px" }} ref={mapContainer} />;
}

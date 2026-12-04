import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import type { ThreatPoint } from "../lib/types";
import { activeCase, addThreatPoint, useAppStore } from "../lib/store";

const POINTS: ThreatPoint[] = [
  { id: "new-delhi", lat: 28.6, lon: 77.2, label: "New Delhi", risk: "high", info: "Phishing campaign cluster detected", detail: "Multiple lookalike banking login pages and SMS lures targeting Indian users." },
  { id: "new-york", lat: 40.7, lon: -74.0, label: "New York", risk: "medium", info: "Suspicious URL infrastructure", detail: "Newly registered domains mimicking financial portals are under monitoring." },
  { id: "london", lat: 51.5, lon: -0.1, label: "London", risk: "low", info: "Verified payment gateway", detail: "Known-good payment processor endpoint with no recorded anomalies." },
  { id: "tokyo", lat: 35.7, lon: 139.7, label: "Tokyo", risk: "high", info: "Brand impersonation domain", detail: "Fake storefronts cloning major retailers and injecting payment skimmers." },
  { id: "cape-town", lat: -33.9, lon: 18.4, label: "Cape Town", risk: "medium", info: "Payment anomaly cluster", detail: "Unusual transaction velocity and geo-mismatched card usage." },
  { id: "singapore", lat: 1.3, lon: 103.8, label: "Singapore", risk: "low", info: "Trusted node", detail: "Verified financial institution node with baseline traffic." },
  { id: "sao-paulo", lat: -23.5, lon: -46.6, label: "São Paulo", risk: "high", info: "Fraudulent payment node", detail: "Compromised checkout pages linked to a larger LATAM fraud ring." },
];

function globePosition(point: Pick<ThreatPoint, "lat" | "lon">): THREE.Vector3 {
  const phi = (90 - point.lat) * (Math.PI / 180);
  const theta = point.lon * (Math.PI / 180);
  return new THREE.Vector3(Math.sin(phi) * Math.cos(theta), Math.cos(phi), Math.sin(phi) * Math.sin(theta));
}

function markerColor(risk: ThreatPoint["risk"]): number {
  return risk === "high" ? 0xff6078 : risk === "medium" ? 0xffc857 : 0x3fe0cf;
}

export function GlobeView() {
  const state = useAppStore();
  const caseFile = activeCase(state);
  const points = useMemo(() => [...POINTS, ...(caseFile.threatPoints ?? [])], [caseFile.threatPoints]);
  const containerRef = useRef<HTMLDivElement>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);
  const controlsRef = useRef<OrbitControls | null>(null);
  const [selected, setSelected] = useState<ThreatPoint | null>(null);
  const [status, setStatus] = useState("Loading earth model…");
  const [form, setForm] = useState({ label: "", lat: "", lon: "", risk: "medium" as ThreatPoint["risk"], info: "" });

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(45, container.clientWidth / container.clientHeight, 0.1, 1000);
    camera.position.set(0, 0, 3);
    cameraRef.current = camera;

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setSize(container.clientWidth, container.clientHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.appendChild(renderer.domElement);
    const controls = new OrbitControls(camera, renderer.domElement);
    controlsRef.current = controls;
    controls.enableDamping = true;
    controls.dampingFactor = 0.05;
    controls.minDistance = 1.5;
    controls.maxDistance = 8;

    scene.add(new THREE.AmbientLight(0xffffff, 0.65));
    const directional = new THREE.DirectionalLight(0xffffff, 1);
    directional.position.set(5, 5, 5);
    scene.add(directional);

    const markerGroup = new THREE.Group();
    const markerObjects: THREE.Mesh[] = [];
    for (const point of points) {
      const marker = new THREE.Mesh(
        new THREE.SphereGeometry(0.035, 12, 12),
        new THREE.MeshBasicMaterial({ color: markerColor(point.risk) })
      );
      marker.position.copy(globePosition(point).multiplyScalar(1.04));
      marker.userData.point = point;
      markerObjects.push(marker);
      markerGroup.add(marker);
    }
    scene.add(markerGroup);

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    const selectMarker = (event: PointerEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hit = raycaster.intersectObjects(markerObjects)[0];
      if (hit?.object.userData.point) setSelected(hit.object.userData.point as ThreatPoint);
    };
    renderer.domElement.addEventListener("pointerdown", selectMarker);

    const loader = new GLTFLoader();
    loader.load(
      "/earth.glb",
      (gltf) => {
        const model = gltf.scene;
        const box = new THREE.Box3().setFromObject(model);
        const size = box.getSize(new THREE.Vector3());
        model.position.sub(box.getCenter(new THREE.Vector3()));
        model.scale.setScalar(2 / Math.max(size.x, size.y, size.z));
        scene.add(model);
        setStatus("Earth model loaded. Click a marker to inspect the supplied threat data.");
      },
      (xhr) => {
        if (xhr.total) setStatus(`Loading earth model… ${Math.round((xhr.loaded / xhr.total) * 100)}%`);
      },
      () => {
        scene.add(new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), new THREE.MeshPhongMaterial({ color: 0x15334a, wireframe: true })));
        setStatus("Earth texture unavailable; interactive threat sphere loaded.");
      }
    );

    let raf = 0;
    const animate = () => {
      raf = requestAnimationFrame(animate);
      controls.update();
      renderer.render(scene, camera);
    };
    animate();
    const onResize = () => {
      camera.aspect = container.clientWidth / container.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(container.clientWidth, container.clientHeight);
    };
    window.addEventListener("resize", onResize);

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", onResize);
      renderer.domElement.removeEventListener("pointerdown", selectMarker);
      controls.dispose();
      renderer.dispose();
      markerObjects.forEach((marker) => {
        marker.geometry.dispose();
        (marker.material as THREE.Material).dispose();
      });
      if (container.contains(renderer.domElement)) container.removeChild(renderer.domElement);
    };
  }, [points]);

  useEffect(() => {
    if (!selected || !cameraRef.current || !controlsRef.current) return;
    const target = globePosition(selected);
    controlsRef.current.target.copy(target);
    cameraRef.current.position.copy(target.multiplyScalar(2.5));
    controlsRef.current.update();
  }, [selected]);

  const placeMarker = () => {
    const lat = Number(form.lat);
    const lon = Number(form.lon);
    if (!form.label.trim() || !Number.isFinite(lat) || !Number.isFinite(lon) || lat < -90 || lat > 90 || lon < -180 || lon > 180) return;
    addThreatPoint(caseFile.id, {
      lat,
      lon,
      label: form.label.trim(),
      risk: form.risk,
      info: form.info.trim() || "Investigator-supplied threat observation.",
      detail: form.info.trim() || "No additional detail supplied.",
    });
    setForm({ label: "", lat: "", lon: "", risk: "medium", info: "" });
  };

  return (
    <div className="stack" style={{ gap: 16 }}>
      <div className="page-head">
        <div>
          <div className="eyebrow">Global threat map</div>
          <h1 className="page-title">Geographic threat intelligence</h1>
          <p className="page-sub">Interactive 3D Earth model with clickable threat markers. Locations are investigator-supplied observations, not attribution.</p>
        </div>
      </div>
      <div className="grid-2">
        <section className="card" style={{ padding: 0, overflow: "hidden", minHeight: 420 }}>
          <div ref={containerRef} style={{ width: "100%", height: 420 }} />
          <div className="tiny muted" style={{ padding: "6px 10px" }}>{status}</div>
        </section>
        <section className="card card-pad">
          <div className="card-title" style={{ marginBottom: 10 }}>Threat nodes</div>
          <div className="stack" style={{ gap: 8 }}>
            {points.map((point) => (
              <button key={point.id} type="button" className="dash-row" onClick={() => setSelected(point)}>
                <span className="dash-row-main"><b>{point.label}</b><em>{point.info}</em></span>
                <span className={`badge badge-${point.risk === "high" ? "critical" : point.risk === "medium" ? "medium" : "good"}`}>{point.risk}</span>
              </button>
            ))}
          </div>
          {selected && <div className="card card-pad" style={{ marginTop: 10 }}>
            <b>{selected.label}</b>
            <p style={{ color: "var(--muted)", marginTop: 4, fontSize: 12.5 }}>{selected.info}</p>
            <p style={{ color: "var(--text)", marginTop: 6, fontSize: 12.5, lineHeight: 1.5 }}>{selected.detail}</p>
            <p className="tiny muted" style={{ marginTop: 6 }}>Risk level: {selected.risk}. Marker position: {selected.lat.toFixed(2)}, {selected.lon.toFixed(2)}.</p>
          </div>}
          <div className="card card-pad" style={{ marginTop: 10 }}>
            <div className="label">Add threat data</div>
            <div className="grid-2" style={{ marginTop: 8 }}>
              <input className="input" placeholder="Label" value={form.label} onChange={(e) => setForm({ ...form, label: e.target.value })} />
              <select className="input" value={form.risk} onChange={(e) => setForm({ ...form, risk: e.target.value as ThreatPoint["risk"] })}><option value="low">Low risk</option><option value="medium">Medium risk</option><option value="high">High risk</option></select>
              <input className="input" type="number" min={-90} max={90} step={0.01} placeholder="Latitude" value={form.lat} onChange={(e) => setForm({ ...form, lat: e.target.value })} />
              <input className="input" type="number" min={-180} max={180} step={0.01} placeholder="Longitude" value={form.lon} onChange={(e) => setForm({ ...form, lon: e.target.value })} />
            </div>
            <input className="input" style={{ marginTop: 8 }} placeholder="What was observed?" value={form.info} onChange={(e) => setForm({ ...form, info: e.target.value })} />
            <button className="btn btn-primary btn-sm" style={{ marginTop: 8 }} type="button" disabled={!form.label || !form.lat || !form.lon} onClick={placeMarker}>Place marker</button>
          </div>
        </section>
      </div>
    </div>
  );
}

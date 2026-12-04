import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

const POINTS = [
  { lat: 28.6, lon: 77.2, label: "New Delhi", risk: "high", info: "Phishing campaign cluster detected", detail: "Multiple lookalike banking login pages and SMS lures targeting Indian users. Hosted on rotating disposable domains; credential harvesting confirmed." },
  { lat: 40.7, lon: -74.0, label: "New York", risk: "medium", info: "Suspicious URL infrastructure", detail: "Newly registered domains mimicking financial portals. Low traffic volume but high URL similarity score; monitoring for escalation." },
  { lat: 51.5, lon: -0.1, label: "London", risk: "low", info: "Verified payment gateway", detail: "Known-good payment processor endpoint. Passed integrity checks and certificate validation; no anomalies." },
  { lat: 35.7, lon: 139.7, label: "Tokyo", risk: "high", info: "Brand impersonation domain", detail: "Fake e-commerce storefronts cloning major Japanese retailers. Payment skimmers injected; several victims reported." },
  { lat: -33.9, lon: 18.4, label: "Cape Town", risk: "medium", info: "Payment anomaly cluster", detail: "Unusual transaction velocity and geo-mismatched card usage. Possible mule-account network under investigation." },
  { lat: 1.3, lon: 103.8, label: "Singapore", risk: "low", info: "Trusted node", detail: "Verified financial institution node. Strong authentication and continuous monitoring; baseline traffic only." },
  { lat: -23.5, lon: -46.6, label: "São Paulo", risk: "high", info: "Fraudulent payment node", detail: "Compromised checkout pages injecting card-skimming scripts. Linked to a larger LATAM fraud ring." },
];

export function GlobeView() {
  const containerRef = useRef<HTMLDivElement>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);
  const controlsRef = useRef<OrbitControls | null>(null);
  const [selected, setSelected] = useState<typeof POINTS[number] | null>(null);
  const [status, setStatus] = useState("Loading earth model…");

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

    // lights
    const ambient = new THREE.AmbientLight(0xffffff, 0.6);
    scene.add(ambient);
    const dir = new THREE.DirectionalLight(0xffffff, 1.0);
    dir.position.set(5, 5, 5);
    scene.add(dir);

    const loader = new GLTFLoader();
    loader.load(
      "/earth.glb",
      (gltf) => {
        const model = gltf.scene;
        // center & scale
        const box = new THREE.Box3().setFromObject(model);
        const size = box.getSize(new THREE.Vector3());
        const center = box.getCenter(new THREE.Vector3());
        model.position.sub(center);
        const scale = 2 / Math.max(size.x, size.y, size.z);
        model.scale.setScalar(scale);
        scene.add(model);

        setStatus("Earth model loaded. Drag to rotate, scroll to zoom.");
      },
      (xhr) => {
        if (xhr.total) setStatus(`Loading earth model… ${Math.round((xhr.loaded / xhr.total) * 100)}%`);
      },
      (err) => {
        console.error(err);
        setStatus("Failed to load earth model.");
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
      if (!container) return;
      camera.aspect = container.clientWidth / container.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(container.clientWidth, container.clientHeight);
    };
    window.addEventListener("resize", onResize);

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", onResize);
      controls.dispose();
      renderer.dispose();
      if (container.contains(renderer.domElement)) container.removeChild(renderer.domElement);
    };
  }, []);

  useEffect(() => {
    if (!selected) return;
    const camera = cameraRef.current;
    const controls = controlsRef.current;
    if (!camera || !controls) return;
    const phi = (90 - selected.lat) * (Math.PI / 180);
    const theta = selected.lon * (Math.PI / 180);
    const x = Math.sin(phi) * Math.cos(theta);
    const y = Math.cos(phi);
    const z = Math.sin(phi) * Math.sin(theta);
    controls.target.set(x, y, z);
    camera.position.set(x * 2.5, y * 2.5, z * 2.5);
    controls.update();
  }, [selected]);

  return (
    <div className="stack" style={{ gap: 16 }}>
      <div className="page-head">
        <div>
          <div className="eyebrow">Global threat map</div>
          <h1 className="page-title">Geographic threat intelligence</h1>
          <p className="page-sub">Interactive 3D Earth model (earth.glb). Drag to rotate, scroll to zoom.</p>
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
            {POINTS.map((p) => (
              <button key={p.label} type="button" className="dash-row" onClick={() => setSelected(p)}>
                <span className="dash-row-main">
                  <b>{p.label}</b>
                  <em>{p.info}</em>
                </span>
                <span className={`badge badge-${p.risk === "high" ? "critical" : p.risk === "medium" ? "medium" : "good"}`}>{p.risk}</span>
              </button>
            ))}
          </div>
          {selected && (
            <div className="card card-pad" style={{ marginTop: 10 }}>
              <b>{selected.label}</b>
              <p style={{ color: "var(--muted)", marginTop: 4, fontSize: 12.5 }}>{selected.info}</p>
              <p style={{ color: "var(--text)", marginTop: 6, fontSize: 12.5, lineHeight: 1.5 }}>{selected.detail}</p>
              <p className="tiny muted" style={{ marginTop: 6 }}>Risk level: {selected.risk}. Simulated location — not an attribution.</p>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
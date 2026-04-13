import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const canvas = document.getElementById('bg-canvas');
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x03030a);
scene.fog = new THREE.FogExp2(0x03030a, 0.008);

const camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 0.1, 1000);
camera.position.set(0, -1.2, 22);
camera.lookAt(0, 0, 0);

const renderer = new THREE.WebGLRenderer({ canvas, alpha: false, antialias: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.12;
controls.autoRotate = true;
controls.autoRotateSpeed = 0.45;
controls.enableZoom = false;
controls.enablePan = false;
controls.enableRotate = true;
controls.rotateSpeed = 0.8;

// ========== ТВОЙ КУБ (шейдерный) ==========
const params = {
    speed: 0.16,
    dotLength: 0.09,
    dotDensity: 3.4,
    lineColor: '#2a8cff',
    dotColor: '#aae0ff'
};

function isPointInside(v) {
    const r = 6.0;
    return Math.abs(v.x) < r && Math.abs(v.y) < r && Math.abs(v.z) < r;
}

function isSurface(v, step) {
    if (!isPointInside(v)) return false;
    const dirs = [
        [step,0,0], [-step,0,0], [0,step,0], [0,-step,0], [0,0,step], [0,0,-step]
    ];
    for (let d of dirs) {
        if (!isPointInside(new THREE.Vector3(v.x + d[0], v.y + d[1], v.z + d[2]))) return true;
    }
    return false;
}

function createCubeGeometry() {
    const positions = [];
    const attributes = [];
    const step = 1.3;
    let currentPos = new THREE.Vector3(-5.0, -5.0, -5.0);
    let dist = 0;

    for (let i = 0; i < 3600; i++) {
        const dirs = [
            [step,0,0], [-step,0,0], [0,step,0], [0,-step,0], [0,0,step], [0,0,-step]
        ];
        const dir = dirs[Math.floor(Math.random() * 6)];
        const next = new THREE.Vector3(
            currentPos.x + dir[0],
            currentPos.y + dir[1],
            currentPos.z + dir[2]
        );

        if (isSurface(next, step)) {
            positions.push(currentPos.x, currentPos.y, currentPos.z);
            positions.push(next.x, next.y, next.z);
            attributes.push(dist, dist + step);
            dist += step;
            currentPos.copy(next);
        } else {
            dist += 28;
            for (let t = 0; t < 100; t++) {
                const px = (Math.random() - 0.5) * 12;
                const py = (Math.random() - 0.5) * 12;
                const pz = (Math.random() - 0.5) * 12;
                const test = new THREE.Vector3(px, py, pz).round();
                if (isSurface(test, step)) {
                    currentPos.copy(test);
                    break;
                }
            }
        }
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
    geo.setAttribute('lineDistance', new THREE.Float32BufferAttribute(attributes, 1));
    return geo;
}

const vertexShader = `
    attribute float lineDistance;
    varying float vDistance;
    void main() {
        vDistance = lineDistance;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
`;

const fragmentShader = `
    uniform vec3 colorLine;
    uniform vec3 colorDot;
    uniform float uTime;
    uniform float uSpeed;
    uniform float uDotLength;
    uniform float uDotRepeat;
    uniform vec3 uFogColor;
    uniform float uFogDensity;
    varying float vDistance;

    void main() {
        float alpha = 0.32;
        float distanceState = vDistance - uTime * uSpeed * 10.0;
        float flow = mod(distanceState, uDotRepeat * 12.0);
        float lengthVal = (uDotRepeat * 12.0) * uDotLength;

        float signal = smoothstep((uDotRepeat * 12.0) - lengthVal, (uDotRepeat * 12.0), flow);
        if(flow < (uDotRepeat * 12.0) - lengthVal) signal = 0.0;

        vec3 finalColor = mix(colorLine, colorDot, signal);
        float finalAlpha = max(alpha, signal * 1.4);
        gl_FragColor = vec4(finalColor, finalAlpha);

        float depth = gl_FragCoord.z / gl_FragCoord.w;
        float fogFactor = exp(-uFogDensity * depth);
        fogFactor = clamp(fogFactor, 0.0, 1.0);
        gl_FragColor.rgb = mix(uFogColor, gl_FragColor.rgb, fogFactor);
    }
`;

const material = new THREE.ShaderMaterial({
    vertexShader,
    fragmentShader,
    uniforms: {
        colorLine: { value: new THREE.Color(params.lineColor) },
        colorDot: { value: new THREE.Color(params.dotColor) },
        uTime: { value: 0 },
        uSpeed: { value: params.speed },
        uDotLength: { value: params.dotLength },
        uDotRepeat: { value: params.dotDensity },
        uFogColor: { value: new THREE.Color(0x03030a) },
        uFogDensity: { value: 0.008 }
    },
    transparent: true,
    depthTest: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide
});

const geometry = createCubeGeometry();
const cube = new THREE.LineSegments(geometry, material);
scene.add(cube);

// ========== ЗВЁЗДЫ (100% видимые, яркие) ==========
const starCount = 6000;
const starPositions = new Float32Array(starCount * 3);
for (let i = 0; i < starCount; i++) {
    starPositions[i*3] = (Math.random() - 0.5) * 800;
    starPositions[i*3+1] = (Math.random() - 0.5) * 600;
    starPositions[i*3+2] = (Math.random() - 0.5) * 400 - 100;
}
const starFieldGeometry = new THREE.BufferGeometry();
starFieldGeometry.setAttribute('position', new THREE.BufferAttribute(starPositions, 3));
const starMaterialSimple = new THREE.PointsMaterial({
    color: 0xaaddff,
    size: 0.28,
    transparent: true,
    opacity: 0.95,
    blending: THREE.AdditiveBlending
});
const starsBig = new THREE.Points(starFieldGeometry, starMaterialSimple);
scene.add(starsBig);

// Мелкие звёзды
const starPositionsSmall = new Float32Array(4000 * 3);
for (let i = 0; i < 4000; i++) {
    starPositionsSmall[i*3] = (Math.random() - 0.5) * 1000;
    starPositionsSmall[i*3+1] = (Math.random() - 0.5) * 800;
    starPositionsSmall[i*3+2] = (Math.random() - 0.5) * 600 - 150;
}
const starFieldGeometrySmall = new THREE.BufferGeometry();
starFieldGeometrySmall.setAttribute('position', new THREE.BufferAttribute(starPositionsSmall, 3));
const starMaterialSmall = new THREE.PointsMaterial({
    color: 0x88aaff,
    size: 0.16,
    transparent: true,
    opacity: 0.7,
    blending: THREE.AdditiveBlending
});
const starsSmall = new THREE.Points(starFieldGeometrySmall, starMaterialSmall);
scene.add(starsSmall);

// Анимация звёзд (лёгкое вращение)
function animateStars() {
    starsBig.rotation.y += 0.0002;
    starsBig.rotation.x += 0.0001;
    starsSmall.rotation.y -= 0.0001;
    requestAnimationFrame(animateStars);
}
animateStars();

// ========== АНИМАЦИЯ КУБА ==========
let time = 0;
function animate() {
    requestAnimationFrame(animate);
    time += 0.016;
    material.uniforms.uTime.value = time;
    controls.update();
    renderer.render(scene, camera);
}
animate();

window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
});
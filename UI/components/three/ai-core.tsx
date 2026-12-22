'use client'

import { Canvas, useFrame } from '@react-three/fiber'
import { Sparkles } from '@react-three/drei'
import { useEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'
import { SceneHtml as Html } from '@/components/three/scene-html'

const TEAL = '#20C7B7'
const CYAN = '#42E8DC'
const AMBER = '#F5A623'

function fibonacciSphere(count: number, radius: number) {
  const pts: THREE.Vector3[] = []
  const offset = 2 / count
  const inc = Math.PI * (3 - Math.sqrt(5))
  for (let i = 0; i < count; i++) {
    const y = i * offset - 1 + offset / 2
    const r = Math.sqrt(1 - y * y)
    const phi = i * inc
    pts.push(new THREE.Vector3(Math.cos(phi) * r * radius, y * radius, Math.sin(phi) * r * radius))
  }
  return pts
}

function NeuralShell({ reduced }: { reduced: boolean }) {
  const group = useRef<THREE.Group>(null)
  const { lines, nodes } = useMemo(() => {
    const pts = fibonacciSphere(120, 1.22)
    const segs: number[] = []
    pts.forEach((a, i) => {
      pts.slice(i + 1).forEach((b) => {
        if (a.distanceTo(b) < 0.42) segs.push(a.x, a.y, a.z, b.x, b.y, b.z)
      })
    })
    const lineGeo = new THREE.BufferGeometry()
    lineGeo.setAttribute('position', new THREE.Float32BufferAttribute(segs, 3))
    const nodeGeo = new THREE.BufferGeometry().setFromPoints(pts)
    return { lines: lineGeo, nodes: nodeGeo }
  }, [])

  useFrame((_, dt) => {
    if (group.current && !reduced) group.current.rotation.y += dt * 0.12
  })

  return (
    <group ref={group}>
      <lineSegments geometry={lines}>
        <lineBasicMaterial color={CYAN} transparent opacity={0.28} blending={THREE.AdditiveBlending} depthWrite={false} />
      </lineSegments>
      <points geometry={nodes}>
        <pointsMaterial color={CYAN} size={0.035} transparent opacity={0.9} blending={THREE.AdditiveBlending} depthWrite={false} />
      </points>
    </group>
  )
}

function Core({ reduced }: { reduced: boolean }) {
  const inner = useRef<THREE.Mesh>(null)
  const halo = useRef<THREE.Mesh>(null)
  useFrame(({ clock }) => {
    const t = clock.elapsedTime
    const pulse = reduced ? 1 : 1 + Math.sin(t * 1.6) * 0.035
    inner.current?.scale.setScalar(pulse)
    if (halo.current) {
      halo.current.scale.setScalar(reduced ? 1 : 1 + Math.sin(t * 1.6 + 0.6) * 0.06)
      ;(halo.current.material as THREE.MeshBasicMaterial).opacity = 0.12 + Math.sin(t * 1.6) * 0.03
    }
  })
  return (
    <group>
      <mesh ref={inner}>
        <icosahedronGeometry args={[0.78, 6]} />
        <meshStandardMaterial color="#0d3b3d" emissive={TEAL} emissiveIntensity={1.1} roughness={0.25} metalness={0.4} />
      </mesh>
      <mesh>
        <icosahedronGeometry args={[0.92, 2]} />
        <meshBasicMaterial color={CYAN} wireframe transparent opacity={0.18} />
      </mesh>
      <mesh ref={halo}>
        <sphereGeometry args={[1.55, 48, 48]} />
        <meshBasicMaterial color={TEAL} transparent opacity={0.12} side={THREE.BackSide} blending={THREE.AdditiveBlending} depthWrite={false} />
      </mesh>
      <mesh>
        <sphereGeometry args={[1.08, 48, 48]} />
        <meshBasicMaterial color={CYAN} transparent opacity={0.06} blending={THREE.AdditiveBlending} depthWrite={false} />
      </mesh>
    </group>
  )
}

function OrbitRing({
  radius,
  tilt,
  speed,
  color,
  dots,
  reduced,
}: {
  radius: number
  tilt: [number, number, number]
  speed: number
  color: string
  dots: number
  reduced: boolean
}) {
  const spin = useRef<THREE.Group>(null)
  useFrame((_, dt) => {
    if (spin.current && !reduced) spin.current.rotation.z += dt * speed
  })
  const dotPositions = useMemo(
    () => Array.from({ length: dots }, (_, i) => (i / dots) * Math.PI * 2 + i * 0.37),
    [dots],
  )
  return (
    <group rotation={tilt}>
      <mesh>
        <torusGeometry args={[radius, 0.006, 8, 220]} />
        <meshBasicMaterial color={color} transparent opacity={0.55} blending={THREE.AdditiveBlending} />
      </mesh>
      <mesh>
        <torusGeometry args={[radius, 0.035, 8, 220]} />
        <meshBasicMaterial color={color} transparent opacity={0.05} blending={THREE.AdditiveBlending} depthWrite={false} />
      </mesh>
      <group ref={spin}>
        {dotPositions.map((a, i) => (
          <mesh key={i} position={[Math.cos(a) * radius, Math.sin(a) * radius, 0]}>
            <sphereGeometry args={[i === 0 ? 0.055 : 0.03, 12, 12]} />
            <meshBasicMaterial color={i === 0 ? AMBER : color} />
          </mesh>
        ))}
      </group>
    </group>
  )
}

const LABELS: { text: string; value: string; position: [number, number, number] }[] = [
  { text: 'Demand prediction', value: '91% forecast confidence', position: [-1.75, 2.05, 0] },
  { text: 'Inventory intelligence', value: '2,418 SKUs tracked', position: [1.8, 1.7, 0] },
  { text: 'Network optimization', value: '11 transfers found', position: [1.75, -1.95, 0] },
  { text: 'Risk detection', value: '9 signals live', position: [-1.7, -1.75, 0] },
]

function FloatingLabels({ reduced }: { reduced: boolean }) {
  return (
    <>
      {LABELS.map((l, i) => (
        <Html key={l.text} position={l.position} center zIndexRange={[10, 0]}>
          <div
            className="glass pointer-events-none flex min-w-40 flex-col gap-0.5 rounded-md px-3 py-2 shadow-lg"
            style={{ animation: reduced ? undefined : `float 6s ease-in-out ${i * 0.8}s infinite` }}
          >
            <span className="flex items-center gap-1.5 font-heading text-[10px] uppercase tracking-[0.18em] text-cyan">
              <span className="size-1.5 rounded-full bg-cyan shadow-[0_0_8px_var(--cyan)]" />
              {l.text}
            </span>
            <span className="font-heading text-xs text-foreground/80 tabular">{l.value}</span>
          </div>
        </Html>
      ))}
    </>
  )
}

function ParallaxRig({ children, reduced }: { children: React.ReactNode; reduced: boolean }) {
  const group = useRef<THREE.Group>(null)
  const mouse = useRef({ x: 0, y: 0 })
  useEffect(() => {
    if (reduced) return
    const onMove = (e: PointerEvent) => {
      mouse.current.x = (e.clientX / window.innerWidth) * 2 - 1
      mouse.current.y = (e.clientY / window.innerHeight) * 2 - 1
    }
    window.addEventListener('pointermove', onMove, { passive: true })
    return () => window.removeEventListener('pointermove', onMove)
  }, [reduced])
  useFrame(() => {
    if (!group.current) return
    group.current.rotation.y = THREE.MathUtils.lerp(group.current.rotation.y, mouse.current.x * 0.25, 0.04)
    group.current.rotation.x = THREE.MathUtils.lerp(group.current.rotation.x, mouse.current.y * 0.15, 0.04)
  })
  return <group ref={group}>{children}</group>
}

export default function AICoreScene({ active, reduced, compact }: { active: boolean; reduced: boolean; compact: boolean }) {
  return (
    <Canvas
      frameloop={active ? 'always' : 'never'}
      dpr={[1, compact ? 1.5 : 2]}
      camera={{ position: [0, 0, compact ? 8.4 : 7.2], fov: 45 }}
      gl={{ antialias: true, alpha: true, powerPreference: 'high-performance' }}
    >
      <ambientLight intensity={0.3} />
      <pointLight position={[3, 3, 4]} intensity={30} color={CYAN} />
      <pointLight position={[-4, -2, 2]} intensity={12} color={AMBER} />
      <ParallaxRig reduced={reduced}>
        <Core reduced={reduced} />
        <NeuralShell reduced={reduced} />
        <OrbitRing radius={1.85} tilt={[1.2, 0.2, 0]} speed={0.35} color={CYAN} dots={5} reduced={reduced} />
        <OrbitRing radius={2.35} tilt={[1.75, -0.5, 0.3]} speed={-0.22} color={TEAL} dots={7} reduced={reduced} />
        <OrbitRing radius={2.85} tilt={[0.6, 0.9, 0.2]} speed={0.14} color={AMBER} dots={3} reduced={reduced} />
        <Sparkles count={compact ? 60 : 160} scale={[8, 6, 6]} size={1.6} speed={reduced ? 0 : 0.25} color={CYAN} opacity={0.55} />
        {!compact && <FloatingLabels reduced={reduced} />}
      </ParallaxRig>
    </Canvas>
  )
}

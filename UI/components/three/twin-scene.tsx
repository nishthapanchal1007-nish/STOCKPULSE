'use client'

import { Canvas, useFrame } from '@react-three/fiber'
import { Line, OrbitControls, RoundedBox } from '@react-three/drei'
import { useMemo, useRef } from 'react'
import * as THREE from 'three'
import { SceneHtml as Html } from '@/components/three/scene-html'
import { TWIN_LINKS, TWIN_WAREHOUSES } from '@/lib/data'
import type { Scenario } from '@/lib/types'

const CYAN = '#42E8DC'
const CORAL = '#EF6868'
const AMBER = '#F5A623'

type Phase = 'idle' | 'running' | 'done'

function levelFor(id: string, base: number, scenario: Scenario | null, phase: Phase) {
  if (!scenario || phase === 'idle') return base
  if (scenario.id === 'transfer') return id === 'w-naroda' ? 0.55 : id === 'w-satellite' ? 0.66 : base
  if (!scenario.affected.includes(id)) return base
  if (scenario.id === 'delay-5' && id === 'w-supplier') return 0.4
  if (scenario.id === 'critical-out') return 0.05
  return Math.max(0.08, base * 0.35)
}

function TwinWarehouse({ w, scenario, phase }: { w: (typeof TWIN_WAREHOUSES)[number]; scenario: Scenario | null; phase: Phase }) {
  const fill = useRef<THREE.Mesh>(null)
  const ring = useRef<THREE.Mesh>(null)
  const current = useRef(w.level)
  const affected = phase !== 'idle' && !!scenario?.affected.includes(w.id)
  const target = levelFor(w.id, w.level, scenario, phase)
  useFrame(({ clock }, dt) => {
    current.current = THREE.MathUtils.lerp(current.current, target, Math.min(1, dt * 1.6))
    if (fill.current) {
      fill.current.scale.y = Math.max(0.02, current.current)
      fill.current.position.y = (0.9 * fill.current.scale.y) / 2 + 0.05
      const m = fill.current.material as THREE.MeshStandardMaterial
      const c = current.current < 0.3 ? CORAL : current.current > 0.78 ? AMBER : '#20C7B7'
      m.color.set(c)
      m.emissive.set(c)
    }
    if (ring.current) {
      const m = ring.current.material as THREE.MeshBasicMaterial
      m.opacity = affected ? 0.5 + Math.sin(clock.elapsedTime * 4) * 0.35 : 0.15
      ring.current.scale.setScalar(affected ? 1 + Math.sin(clock.elapsedTime * 2) * 0.08 : 1)
    }
  })
  return (
    <group position={w.position}>
      <RoundedBox args={[1, 1, 0.8]} radius={0.05} position={[0, 0.5, 0]}>
        <meshStandardMaterial color="#1b2a42" transparent opacity={0.45} roughness={0.4} metalness={0.3} />
      </RoundedBox>
      <mesh ref={fill} position={[0, 0.45, 0]}>
        <boxGeometry args={[0.8, 0.9, 0.6]} />
        <meshStandardMaterial color="#20C7B7" emissive="#20C7B7" emissiveIntensity={0.45} transparent opacity={0.85} />
      </mesh>
      <mesh ref={ring} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.01, 0]}>
        <ringGeometry args={[0.75, 0.85, 48]} />
        <meshBasicMaterial color={affected ? CORAL : CYAN} transparent />
      </mesh>
      <Html position={[0, 1.4, 0]} center zIndexRange={[10, 0]}>
        <div className="pointer-events-none flex flex-col items-center whitespace-nowrap rounded-sm border border-border bg-background/90 px-2 py-1">
          <span className="font-heading text-[10px] uppercase tracking-[0.12em] text-foreground">{w.name}</span>
          <span className={`font-heading text-[10px] tabular ${affected ? 'text-coral' : 'text-muted-foreground'}`}>{Math.round(target * 100)}% stock</span>
        </div>
      </Html>
    </group>
  )
}

function Flow({ from, to, factor, highlight, reduced }: { from: THREE.Vector3; to: THREE.Vector3; factor: number; highlight: boolean; reduced: boolean }) {
  const curve = useMemo(() => {
    const mid = from.clone().lerp(to, 0.5)
    mid.y += 0.9
    return new THREE.QuadraticBezierCurve3(from, mid, to)
  }, [from, to])
  const pts = useMemo(() => curve.getPoints(40), [curve])
  const group = useRef<THREE.Group>(null)
  const t = useRef(0)
  useFrame((_, dt) => {
    if (!reduced) t.current += dt * 0.3 * factor
    group.current?.children.forEach((c, i, arr) => c.position.copy(curve.getPoint((t.current + i / arr.length) % 1)))
  })
  const color = highlight ? AMBER : '#2f7f86'
  return (
    <group>
      <Line points={pts} color={color} lineWidth={highlight ? 2.5 : 1.2} transparent opacity={highlight ? 1 : 0.55} />
      <group ref={group}>
        {Array.from({ length: highlight ? 5 : 3 }, (_, i) => (
          <mesh key={i}>
            <boxGeometry args={[0.08, 0.08, 0.08]} />
            <meshBasicMaterial color={highlight ? AMBER : CYAN} />
          </mesh>
        ))}
      </group>
    </group>
  )
}

export default function TwinScene({ active, reduced, scenario, phase }: { active: boolean; reduced: boolean; scenario: Scenario | null; phase: Phase }) {
  const byId = useMemo(() => Object.fromEntries(TWIN_WAREHOUSES.map((w) => [w.id, w])), [])
  const factorFor = (a: string, b: string) => {
    if (!scenario || phase === 'idle') return 1
    if (scenario.id === 'transfer') return (a === 'w-naroda' && b === 'w-satellite') || (a === 'w-satellite' && b === 'w-naroda') ? 2 : 1
    return scenario.affected.includes(a) || scenario.affected.includes(b) ? scenario.flowFactor : 1
  }
  const links = useMemo(() => {
    const base = [...TWIN_LINKS]
    if (scenario?.id === 'transfer' && phase !== 'idle') base.push(['w-naroda', 'w-satellite'])
    return base
  }, [scenario, phase])
  return (
    <Canvas frameloop={active ? 'always' : 'never'} dpr={[1, 1.75]} camera={{ position: [0, 6, 7.5], fov: 40 }} gl={{ alpha: true, antialias: true }}>
      <ambientLight intensity={0.6} />
      <directionalLight position={[4, 8, 4]} intensity={1.3} />
      <pointLight position={[0, 3, 0]} intensity={6} color={CYAN} />
      <gridHelper args={[10, 20, '#1e2e45', '#152238']} />
      {TWIN_WAREHOUSES.map((w) => (
        <TwinWarehouse key={w.id} w={w} scenario={scenario} phase={phase} />
      ))}
      {links.map(([a, b]) => {
        const from = new THREE.Vector3(...byId[a].position).setY(0.6)
        const to = new THREE.Vector3(...byId[b].position).setY(0.6)
        const f = factorFor(a, b)
        const highlight = phase !== 'idle' && f !== 1
        return <Flow key={`${a}-${b}`} from={from} to={to} factor={f} highlight={highlight} reduced={reduced} />
      })}
      <OrbitControls enablePan={false} enableZoom={false} maxPolarAngle={Math.PI / 2.4} enableDamping autoRotate={!reduced} autoRotateSpeed={0.25} />
    </Canvas>
  )
}

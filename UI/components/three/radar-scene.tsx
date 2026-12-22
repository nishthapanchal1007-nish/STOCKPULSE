'use client'

import { Canvas, useFrame } from '@react-three/fiber'
import { useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import { RISK_META, RISK_SIGNALS } from '@/lib/data'
import type { RiskCategory, RiskSignal } from '@/lib/types'

const R = 2.6

function Marker({ signal, dimmed, selected, onSelect, sweep, reduced }: {
  signal: RiskSignal
  dimmed: boolean
  selected: boolean
  onSelect: (s: RiskSignal) => void
  sweep: React.MutableRefObject<number>
  reduced: boolean
}) {
  const [hover, setHover] = useState(false)
  const color = RISK_META[signal.category].color
  const x = Math.cos(signal.angle) * signal.radius * R
  const z = -Math.sin(signal.angle) * signal.radius * R
  const halo = useRef<THREE.Mesh>(null)
  const core = useRef<THREE.Mesh>(null)
  useFrame(({ clock }) => {
    if (!halo.current || !core.current) return
    const diff = ((sweep.current - signal.angle) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2)
    const lit = reduced ? 0.6 : Math.max(0, 1 - diff / 1.6)
    const pulse = reduced ? 1 : 1 + Math.sin(clock.elapsedTime * 3 + signal.angle) * 0.15
    const m = halo.current.material as THREE.MeshBasicMaterial
    m.opacity = dimmed ? 0.05 : 0.15 + lit * 0.6
    halo.current.scale.setScalar((1 + lit * 1.2) * pulse)
    core.current.position.y = 0.25 + (reduced ? 0 : Math.sin(clock.elapsedTime * 1.5 + signal.angle) * 0.06)
  })
  return (
    <group
      position={[x, 0, z]}
      onClick={(e) => {
        e.stopPropagation()
        onSelect(signal)
      }}
      onPointerOver={(e) => {
        e.stopPropagation()
        setHover(true)
        document.body.style.cursor = 'pointer'
      }}
      onPointerOut={() => {
        setHover(false)
        document.body.style.cursor = ''
      }}
    >
      <mesh ref={halo} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.01, 0]}>
        <ringGeometry args={[0.08, 0.16, 32]} />
        <meshBasicMaterial color={color} transparent depthWrite={false} />
      </mesh>
      <mesh position={[0, 0.12, 0]}>
        <cylinderGeometry args={[0.008, 0.008, 0.24, 6]} />
        <meshBasicMaterial color={color} transparent opacity={dimmed ? 0.15 : 0.6} />
      </mesh>
      <mesh ref={core} scale={hover || selected ? 1.6 : 1}>
        <octahedronGeometry args={[0.08, 0]} />
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={dimmed ? 0.1 : 1} transparent opacity={dimmed ? 0.25 : 1} />
      </mesh>
      {/* larger invisible hit target */}
      <mesh position={[0, 0.2, 0]} visible={false}>
        <sphereGeometry args={[0.22, 8, 8]} />
      </mesh>
    </group>
  )
}

function Radar({ filter, signals, selectedId, onSelect, reduced }: {
  filter: RiskCategory | 'all'
  signals: RiskSignal[]
  selectedId: string | null
  onSelect: (s: RiskSignal) => void
  reduced: boolean
}) {
  const beam = useRef<THREE.Group>(null)
  const tilt = useRef<THREE.Group>(null)
  const sweep = useRef(0)
  const rings = useMemo(() => [0.25, 0.5, 0.75, 1], [])
  const beamGeo = useMemo(() => new THREE.CircleGeometry(R, 48, 0, 0.9), [])

  useFrame(({ pointer }, dt) => {
    if (!reduced) sweep.current = (sweep.current + dt * 0.9) % (Math.PI * 2)
    if (beam.current) beam.current.rotation.y = sweep.current - 0.9
    if (tilt.current && !reduced) {
      tilt.current.rotation.x = THREE.MathUtils.lerp(tilt.current.rotation.x, pointer.y * 0.08, dt * 2)
      tilt.current.rotation.z = THREE.MathUtils.lerp(tilt.current.rotation.z, -pointer.x * 0.08, dt * 2)
    }
  })

  return (
    <group ref={tilt}>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.01, 0]}>
        <circleGeometry args={[R, 96]} />
        <meshBasicMaterial color="#0f1a2b" />
      </mesh>
      {rings.map((r) => (
        <mesh key={r} rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry args={[R * r - 0.006, R * r + 0.006, 128]} />
          <meshBasicMaterial color="#20C7B7" transparent opacity={r === 1 ? 0.7 : 0.25} />
        </mesh>
      ))}
      {[0, Math.PI / 4, Math.PI / 2, (3 * Math.PI) / 4].map((a) => (
        <mesh key={a} rotation={[-Math.PI / 2, 0, a]}>
          <planeGeometry args={[R * 2, 0.008]} />
          <meshBasicMaterial color="#20C7B7" transparent opacity={0.15} />
        </mesh>
      ))}
      <group ref={beam}>
        <mesh geometry={beamGeo} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.005, 0]}>
          <meshBasicMaterial color="#42E8DC" transparent opacity={0.16} side={THREE.DoubleSide} depthWrite={false} blending={THREE.AdditiveBlending} />
        </mesh>
        <mesh position={[Math.cos(0.9) * R * 0.5, 0.01, -Math.sin(0.9) * R * 0.5]} rotation={[-Math.PI / 2, 0, 0.9]}>
          <planeGeometry args={[R, 0.02]} />
          <meshBasicMaterial color="#42E8DC" />
        </mesh>
      </group>
      <mesh position={[0, 0.06, 0]}>
        <cylinderGeometry args={[0.1, 0.14, 0.12, 24]} />
        <meshStandardMaterial color="#20C7B7" emissive="#20C7B7" emissiveIntensity={0.8} />
      </mesh>
      {(signals.length > 0 ? signals : RISK_SIGNALS).map((s) => (
        <Marker key={s.id} signal={s} dimmed={filter !== 'all' && s.category !== filter} selected={selectedId === s.id} onSelect={onSelect} sweep={sweep} reduced={reduced} />
      ))}
    </group>
  )
}

export default function RadarScene(props: {
  active: boolean
  reduced: boolean
  filter: RiskCategory | 'all'
  signals?: RiskSignal[]
  selectedId: string | null
  onSelect: (s: RiskSignal | null) => void
}) {
  return (
    <Canvas frameloop={props.active ? 'always' : 'never'} dpr={[1, 1.75]} camera={{ position: [0, 4.6, 4.2], fov: 42 }} gl={{ alpha: true, antialias: true }} onPointerMissed={() => props.onSelect(null)}>
      <ambientLight intensity={0.6} />
      <pointLight position={[0, 3, 0]} intensity={6} color="#42E8DC" />
      <Radar filter={props.filter} signals={props.signals ?? RISK_SIGNALS} selectedId={props.selectedId} onSelect={props.onSelect} reduced={props.reduced} />
    </Canvas>
  )
}

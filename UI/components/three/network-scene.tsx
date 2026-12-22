'use client'

import { Canvas, useFrame } from '@react-three/fiber'
import { Line, OrbitControls } from '@react-three/drei'
import { useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import { SceneHtml as Html } from '@/components/three/scene-html'
import geo from '@/lib/india-geo.json'
import { CLUSTER_EDGES, CLUSTER_NODES, NATIONAL_SOURCES, ROLE_COLORS } from '@/lib/data'
import type { NetworkNode } from '@/lib/types'

const CYAN = '#42E8DC'
const TEAL = '#20C7B7'
const AMBER = '#F5A623'
const CORAL = '#EF6868'

type GeoData = { outline: [number, number][]; cities: Record<string, [number, number]> }
const data = geo as unknown as GeoData

const bounds = data.outline.reduce(
  (b, [x, y]) => ({ minX: Math.min(b.minX, x), maxX: Math.max(b.maxX, x), minY: Math.min(b.minY, y), maxY: Math.max(b.maxY, y) }),
  { minX: Infinity, maxX: -Infinity, minY: Infinity, maxY: -Infinity },
)
const cx = (bounds.minX + bounds.maxX) / 2
const cy = (bounds.minY + bounds.maxY) / 2
const toWorld = ([x, y]: [number, number]): THREE.Vector3 => new THREE.Vector3(x - cx, 0, -(y - cy))

function ArcFlow({ from, to, color, height = 1, speed = 0.35, count = 3, width = 1.5, reduced, opacity = 0.6 }: {
  from: THREE.Vector3
  to: THREE.Vector3
  color: string
  height?: number
  speed?: number
  count?: number
  width?: number
  reduced: boolean
  opacity?: number
}) {
  const curve = useMemo(() => {
    const mid = from.clone().lerp(to, 0.5)
    mid.y += height
    return new THREE.QuadraticBezierCurve3(from, mid, to)
  }, [from, to, height])
  const pts = useMemo(() => curve.getPoints(48), [curve])
  const particles = useRef<THREE.Group>(null)
  useFrame(({ clock }) => {
    particles.current?.children.forEach((c, i) => {
      const t = reduced ? (i + 0.5) / count : (clock.elapsedTime * speed + i / count) % 1
      c.position.copy(curve.getPoint(t))
    })
  })
  return (
    <group>
      <Line points={pts} color={color} lineWidth={width} transparent opacity={opacity} />
      <group ref={particles}>
        {Array.from({ length: count }, (_, i) => (
          <mesh key={i}>
            <sphereGeometry args={[0.035 * width, 10, 10]} />
            <meshBasicMaterial color={color} />
          </mesh>
        ))}
      </group>
    </group>
  )
}

function IndiaView({ reduced }: { reduced: boolean }) {
  const outline = useMemo(() => data.outline.map((p) => toWorld(p)), [])
  const shape = useMemo(() => {
    const s = new THREE.Shape()
    data.outline.forEach(([x, y], i) => (i === 0 ? s.moveTo(x - cx, y - cy) : s.lineTo(x - cx, y - cy)))
    return s
  }, [])
  const ahd = toWorld(data.cities.Ahmedabad)
  const pulse = useRef<THREE.Mesh>(null)
  useFrame(({ clock }) => {
    if (!pulse.current || reduced) return
    const s = 1 + ((clock.elapsedTime * 0.8) % 1) * 3
    pulse.current.scale.setScalar(s)
    ;(pulse.current.material as THREE.MeshBasicMaterial).opacity = 1 - ((clock.elapsedTime * 0.8) % 1)
  })
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 0]}>
        <shapeGeometry args={[shape]} />
        <meshStandardMaterial color="#13213a" roughness={0.9} />
      </mesh>
      <Line points={outline} color={TEAL} lineWidth={1.2} transparent opacity={0.8} />
      {NATIONAL_SOURCES.map((s) => {
        const p = toWorld(data.cities[s.city])
        const color = ROLE_COLORS[s.role]
        return (
          <group key={s.city}>
            <mesh position={p}>
              <sphereGeometry args={[0.07, 16, 16]} />
              <meshBasicMaterial color={color} />
            </mesh>
            <Html position={[p.x, 0.2, p.z]} center zIndexRange={[10, 0]}>
              <span className="pointer-events-none whitespace-nowrap rounded-sm bg-background/80 px-1.5 py-0.5 font-heading text-[10px] text-foreground/80">{s.city}</span>
            </Html>
            <ArcFlow from={p} to={ahd} color={color} height={0.7 + p.distanceTo(ahd) * 0.25} reduced={reduced} width={1.2} />
          </group>
        )
      })}
      <mesh position={ahd}>
        <sphereGeometry args={[0.11, 20, 20]} />
        <meshBasicMaterial color={CYAN} />
      </mesh>
      <mesh ref={pulse} position={[ahd.x, 0.01, ahd.z]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[0.12, 0.15, 32]} />
        <meshBasicMaterial color={CYAN} transparent />
      </mesh>
      <Html position={[ahd.x - 0.15, 0.35, ahd.z]} center zIndexRange={[10, 0]}>
        <span className="pointer-events-none whitespace-nowrap rounded-sm border border-cyan/40 bg-background/90 px-2 py-0.5 font-heading text-[11px] font-semibold uppercase tracking-[0.14em] text-cyan">Ahmedabad hub</span>
      </Html>
    </group>
  )
}

function nodeVec(n: NetworkNode) {
  return new THREE.Vector3(n.position[0], 0, n.position[1])
}

function ClusterNode({ node, selected, onSelect }: { node: NetworkNode; selected: boolean; onSelect: (n: NetworkNode) => void }) {
  const [hover, setHover] = useState(false)
  const isA = node.id === 'dist-a'
  const isB = node.id === 'dist-b'
  const color = isA ? AMBER : isB ? CORAL : ROLE_COLORS[node.role]
  const size = node.role === 'super-stockist' ? 0.2 : node.role === 'distributor' ? 0.16 : node.role === 'wholesaler' ? 0.1 : 0.07
  const height = node.role === 'super-stockist' ? 0.55 : node.role === 'distributor' ? 0.4 : 0.18
  const showLabel = node.role === 'distributor' || node.role === 'super-stockist' || hover || selected
  return (
    <group
      position={nodeVec(node)}
      onClick={(e) => {
        e.stopPropagation()
        onSelect(node)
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
      <mesh position={[0, height / 2, 0]}>
        <cylinderGeometry args={[size * 0.18, size * 0.18, height, 8]} />
        <meshBasicMaterial color={color} transparent opacity={0.5} />
      </mesh>
      <mesh position={[0, height, 0]} scale={hover || selected ? 1.35 : 1}>
        {node.role === 'distributor' || node.role === 'super-stockist' ? <octahedronGeometry args={[size, 0]} /> : <sphereGeometry args={[size, 16, 16]} />}
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.9} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.005, 0]}>
        <ringGeometry args={[size * 1.2, size * 1.6, 32]} />
        <meshBasicMaterial color={color} transparent opacity={selected ? 0.9 : 0.35} />
      </mesh>
      {showLabel && (
        <Html position={[0, height + 0.32, 0]} center zIndexRange={[10, 0]}>
          <span
            className="pointer-events-none whitespace-nowrap rounded-sm border bg-background/90 px-2 py-0.5 font-heading text-[10px] uppercase tracking-[0.12em]"
            style={{ color, borderColor: `${color}55` }}
          >
            {node.name.replace(' Super-Stockist', ' SS')}
          </span>
        </Html>
      )}
    </group>
  )
}

function ClusterView({ reduced, selectedId, onSelect, transferState }: {
  reduced: boolean
  selectedId: string | null
  onSelect: (n: NetworkNode | null) => void
  transferState: 'awaiting' | 'approved' | 'rejected'
}) {
  const byId = useMemo(() => Object.fromEntries(CLUSTER_NODES.map((n) => [n.id, n])), [])
  const ring = useRef<THREE.Mesh>(null)
  useFrame((_, dt) => {
    if (ring.current && !reduced) ring.current.rotation.z += dt * 0.08
  })
  const a = nodeVec(byId['dist-a'])
  const b = nodeVec(byId['dist-b'])
  a.y = 0.4
  b.y = 0.4
  const transferColor = transferState === 'approved' ? TEAL : transferState === 'rejected' ? '#4b5a70' : CYAN
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.01, 0]}>
        <circleGeometry args={[3, 96]} />
        <meshStandardMaterial color="#111c2e" roughness={0.95} />
      </mesh>
      <mesh ref={ring} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[2.96, 3, 128, 1, 0, Math.PI * 1.6]} />
        <meshBasicMaterial color={TEAL} transparent opacity={0.6} />
      </mesh>
      <gridHelper args={[6, 24, '#1e2e45', '#16243a']} />
      {CLUSTER_EDGES.map(([f, t]) => {
        const from = nodeVec(byId[f])
        const to = nodeVec(byId[t])
        return <ArcFlow key={`${f}-${t}`} from={from} to={to} color="#2f6f78" height={0.25} speed={0.25} count={2} width={1} reduced={reduced} opacity={0.5} />
      })}
      {transferState !== 'rejected' && (
        <ArcFlow from={a} to={b} color={transferColor} height={1.5} speed={transferState === 'approved' ? 0.6 : 0.35} count={6} width={3} reduced={reduced} opacity={1} />
      )}
      {CLUSTER_NODES.map((n) => (
        <ClusterNode key={n.id} node={n} selected={selectedId === n.id} onSelect={onSelect} />
      ))}
    </group>
  )
}

export default function NetworkScene({
  active,
  reduced,
  view,
  selectedId,
  onSelect,
  transferState,
}: {
  active: boolean
  reduced: boolean
  view: 'india' | 'cluster'
  selectedId: string | null
  onSelect: (n: NetworkNode | null) => void
  transferState: 'awaiting' | 'approved' | 'rejected'
}) {
  return (
    <Canvas frameloop={active ? 'always' : 'never'} dpr={[1, 1.75]} camera={{ position: [0, 6.5, 6.2], fov: 42 }} onPointerMissed={() => onSelect(null)}>
      <color attach="background" args={['#0B1220']} />
      <ambientLight intensity={0.6} />
      <directionalLight position={[3, 8, 4]} intensity={1.2} />
      <pointLight position={[0, 3, 0]} intensity={6} color={CYAN} />
      {view === 'india' ? (
        <IndiaView reduced={reduced} />
      ) : (
        <ClusterView reduced={reduced} selectedId={selectedId} onSelect={onSelect} transferState={transferState} />
      )}
      <OrbitControls key={view} enablePan={false} minDistance={4} maxDistance={14} maxPolarAngle={Math.PI / 2.4} enableDamping autoRotate={!reduced && view === 'india'} autoRotateSpeed={0.3} />
    </Canvas>
  )
}

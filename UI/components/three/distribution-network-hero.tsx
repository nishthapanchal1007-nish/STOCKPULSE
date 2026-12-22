'use client'

import { Canvas, useFrame } from '@react-three/fiber'
import { Line, Sparkles } from '@react-three/drei'
import { AnimatePresence, motion } from 'framer-motion'
import { ArrowRight, Boxes, Sparkles as SparklesIcon, TrendingDown, X } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import { SceneHtml as Html } from '@/components/three/scene-html'
import { cn } from '@/lib/utils'

const TEAL = '#20C7B7'
const CYAN = '#42E8DC'
const AMBER = '#F5A623'
const CORAL = '#EF6868'
const ICE = '#78B6E5'

type WarehouseId = 'A' | 'B' | 'C' | 'D'

interface WarehouseSpec {
  id: WarehouseId
  label: string
  city: string
  inventoryShort: string
  inventoryBadge: string
  statusTitle: string
  skuFocus: string
  coverDays: string
  aiAction: string
  color: string
  position: [number, number, number]
  rotationY: number
  floatPhase: number
  fill: number
  surplusStacks: boolean
  truckAtDock: boolean
}

/**
 * Projects screen-aligned isometric offsets (u = left/right, v = far/near)
 * onto the XZ ground plane for the [5.8, 5.1, 8.6] camera angle.
 */
function isoPos(u: number, v: number, y = 0): [number, number, number] {
  const rx = 0.829
  const rz = -0.559
  const cx = 0.559
  const cz = 0.829
  return [u * rx + v * cx, y, u * rz + v * cz]
}

const HUB_POSITION: [number, number, number] = isoPos(0, -0.35, 0.28)

const WAREHOUSES: WarehouseSpec[] = [
  {
    id: 'A',
    label: 'DISTRIBUTOR A',
    city: 'Naroda',
    inventoryShort: '300 excess units',
    inventoryBadge: '+300 Surplus',
    statusTitle: 'Available Surplus Stock',
    skuFocus: 'Beverage 500 ml · 780 units on hand',
    coverDays: '48 days stock cover',
    aiAction: 'Transfer 200 units to Distributor B (Satellite) before fresh PO',
    color: AMBER,
    position: isoPos(-1.72, 0.88, 0),
    rotationY: 0.18,
    floatPhase: 0,
    fill: 1.0,
    surplusStacks: true,
    truckAtDock: true,
  },
  {
    id: 'B',
    label: 'DISTRIBUTOR B',
    city: 'Satellite',
    inventoryShort: '200 units shortage',
    inventoryBadge: '-200 Shortage',
    statusTitle: 'Inventory Shortage Detected',
    skuFocus: 'Beverage 500 ml · 42 units remaining',
    coverDays: '1.5 days stock cover',
    aiAction: 'Receive 200 units from Distributor A · Avoid ₹6,800 purchase',
    color: CORAL,
    position: isoPos(1.72, 0.88, 0),
    rotationY: -0.22,
    floatPhase: 1.5,
    fill: 0.22,
    surplusStacks: false,
    truckAtDock: false,
  },
  {
    id: 'C',
    label: 'DISTRIBUTOR C',
    city: 'Chandkheda',
    inventoryShort: 'Balanced stock',
    inventoryBadge: 'Balanced',
    statusTitle: 'Healthy Stock Balance',
    skuFocus: 'Snacks & Staples · 410 units across 6 SKUs',
    coverDays: '14 days stock cover',
    aiAction: 'Target band maintained — no inter-warehouse transfer needed',
    color: TEAL,
    position: isoPos(-1.42, -1.62, 0),
    rotationY: 0.08,
    floatPhase: 3.1,
    fill: 0.68,
    surplusStacks: false,
    truckAtDock: true,
  },
  {
    id: 'D',
    label: 'DISTRIBUTOR D',
    city: 'Maninagar',
    inventoryShort: 'Slow-moving stock',
    inventoryBadge: 'Slow-Moving',
    statusTitle: 'Slow-Moving Inventory',
    skuFocus: 'Detergent Powder 1 kg · 340 aged units',
    coverDays: '36 days stock cover',
    aiAction: 'Prioritize FEFO dispatch and monitor regional velocity shifts',
    color: ICE,
    position: isoPos(1.42, -1.62, 0),
    rotationY: -0.1,
    floatPhase: 4.4,
    fill: 0.78,
    surplusStacks: false,
    truckAtDock: false,
  },
]

function EnvironmentGrid() {
  const rings = useMemo(() => [1.55, 2.55, 3.65], [])
  const spokes = useMemo(() => {
    const segs: [THREE.Vector3, THREE.Vector3][] = []
    for (let i = 0; i < 8; i++) {
      const angle = (i / 8) * Math.PI * 2
      segs.push([
        new THREE.Vector3(Math.cos(angle) * 0.9, -0.62, Math.sin(angle) * 0.9),
        new THREE.Vector3(Math.cos(angle) * 3.85, -0.62, Math.sin(angle) * 3.85),
      ])
    }
    return segs
  }, [])

  return (
    <group>
      <mesh position={[0, -0.64, 0]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <circleGeometry args={[4.4, 64]} />
        <meshStandardMaterial color="#09101d" roughness={0.95} metalness={0.1} transparent opacity={0.78} />
      </mesh>
      {rings.map((r, i) => (
        <mesh key={r} position={[0, -0.62, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry args={[r - 0.012, r, 72]} />
          <meshBasicMaterial color={i === 0 ? CYAN : TEAL} transparent opacity={i === 0 ? 0.22 : 0.11} depthWrite={false} />
        </mesh>
      ))}
      {spokes.map((pts, i) => (
        <Line key={i} points={pts} color={TEAL} lineWidth={0.7} transparent opacity={0.12} />
      ))}
    </group>
  )
}

function CentralAIHub({ reduced, transferFocused }: { reduced: boolean; transferFocused: boolean }) {
  const root = useRef<THREE.Group>(null)
  const core = useRef<THREE.Mesh>(null)
  const cage = useRef<THREE.Mesh>(null)
  const ring = useRef<THREE.Mesh>(null)
  const pulseHalo = useRef<THREE.Mesh>(null)

  useFrame(({ clock }, dt) => {
    const t = clock.elapsedTime
    if (root.current) {
      root.current.position.y = HUB_POSITION[1] + (reduced ? 0 : Math.sin(t * 1.1) * 0.04)
    }
    if (core.current && !reduced) {
      core.current.rotation.y += dt * 0.45
      const mat = core.current.material as THREE.MeshStandardMaterial
      mat.emissiveIntensity = (transferFocused ? 1.7 : 1.25) + Math.sin(t * 2.2) * 0.22
    }
    if (cage.current && !reduced) {
      cage.current.rotation.y -= dt * 0.25
    }
    if (ring.current && !reduced) {
      ring.current.rotation.z += dt * 0.45
    }
    if (pulseHalo.current) {
      const phase = reduced ? 0.35 : (t * 0.45) % 1
      pulseHalo.current.scale.setScalar(1 + phase * 1.45)
      ;(pulseHalo.current.material as THREE.MeshBasicMaterial).opacity = (1 - phase) * 0.32
    }
  })

  return (
    <group ref={root} position={HUB_POSITION}>
      {/* Stepped octagonal architectural pedestal */}
      <mesh position={[0, -0.22, 0]} castShadow receiveShadow>
        <cylinderGeometry args={[0.56, 0.64, 0.09, 8]} />
        <meshStandardMaterial color="#111c2e" metalness={0.65} roughness={0.35} />
      </mesh>
      <mesh position={[0, -0.14, 0]} castShadow receiveShadow>
        <cylinderGeometry args={[0.42, 0.48, 0.07, 8]} />
        <meshStandardMaterial color="#17253b" metalness={0.7} roughness={0.3} />
      </mesh>
      {/* Glowing circuit trim */}
      <mesh position={[0, -0.172, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[0.51, 0.545, 8]} />
        <meshBasicMaterial color={TEAL} transparent opacity={0.85} />
      </mesh>
      {/* Expanding radar pulse ring */}
      <mesh ref={pulseHalo} position={[0, -0.255, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[0.56, 0.59, 32]} />
        <meshBasicMaterial color={CYAN} transparent opacity={0.25} depthWrite={false} blending={THREE.AdditiveBlending} />
      </mesh>

      {/* 4 micro data pylons */}
      {[0, 1, 2, 3].map((idx) => {
        const a = (idx / 4) * Math.PI * 2 + Math.PI / 4
        return (
          <group key={idx} position={[Math.cos(a) * 0.33, 0.08, Math.sin(a) * 0.33]} rotation={[0, -a, 0]}>
            <mesh castShadow>
              <boxGeometry args={[0.045, 0.38, 0.045]} />
              <meshStandardMaterial color="#243754" metalness={0.75} roughness={0.28} />
            </mesh>
            <mesh position={[0, 0.14, 0]}>
              <boxGeometry args={[0.052, 0.05, 0.052]} />
              <meshBasicMaterial color={CYAN} />
            </mesh>
          </group>
        )
      })}

      {/* Central glowing cyan & teal energy core */}
      <mesh ref={core} position={[0, 0.16, 0]}>
        <octahedronGeometry args={[0.2, 0]} />
        <meshStandardMaterial color="#0e4548" emissive={CYAN} emissiveIntensity={1.35} roughness={0.2} metalness={0.5} />
      </mesh>
      <mesh ref={cage} position={[0, 0.16, 0]}>
        <icosahedronGeometry args={[0.28, 0]} />
        <meshBasicMaterial color={TEAL} wireframe transparent opacity={0.48} />
      </mesh>
      <mesh ref={ring} position={[0, 0.16, 0]} rotation={[Math.PI / 2.25, 0.18, 0]}>
        <torusGeometry args={[0.37, 0.009, 8, 64]} />
        <meshBasicMaterial color={CYAN} transparent opacity={0.75} />
      </mesh>

      {/* Soft core glow halo */}
      <mesh position={[0, 0.16, 0]}>
        <sphereGeometry args={[0.42, 24, 24]} />
        <meshBasicMaterial color={TEAL} transparent opacity={0.14} blending={THREE.AdditiveBlending} depthWrite={false} />
      </mesh>

      <pointLight position={[0, 0.35, 0]} color={CYAN} intensity={2.6} distance={4.5} decay={2} />

      <Html position={[0, 0.64, 0]} center zIndexRange={[10, 0]}>
        <div className="glass pointer-events-none flex items-center gap-1.5 whitespace-nowrap rounded-full border-cyan/35 px-2.5 py-1 shadow-[0_0_20px_-6px_var(--cyan)]">
          <span className="size-1.5 rounded-full bg-cyan shadow-[0_0_8px_var(--cyan)]" />
          <span className="font-heading text-[9px] font-semibold uppercase tracking-[0.18em] text-cyan">
            STOCKPULSE AI HUB
          </span>
        </div>
      </Html>
    </group>
  )
}

function WarehouseRacks({
  fill,
  color,
  surplusStacks,
}: {
  fill: number
  color: string
  surplusStacks: boolean
}) {
  const slots = useMemo(() => {
    const total = 9
    const count = Math.max(1, Math.round(fill * total))
    const list: { pos: [number, number, number]; accent: boolean }[] = []
    for (let i = 0; i < count; i++) {
      const level = Math.floor(i / 3)
      const col = i % 3
      list.push({
        pos: [0.22 + (col % 2) * 0.06, 0.11 + level * 0.115, -0.18 + col * 0.16],
        accent: level === 2 || i === 0,
      })
    }
    return list
  }, [fill])

  return (
    <group>
      {/* Rack uprights */}
      {[0.14, 0.36].map((x) =>
        [-0.27, 0.0, 0.25].map((z) => (
          <mesh key={`${x}-${z}`} position={[x, 0.22, z]} castShadow>
            <boxGeometry args={[0.02, 0.38, 0.02]} />
            <meshStandardMaterial color="#3c5273" metalness={0.7} roughness={0.35} />
          </mesh>
        )),
      )}
      {/* Rack shelf beams */}
      {[0.065, 0.18, 0.295].map((y) => (
        <mesh key={y} position={[0.25, y, -0.01]} receiveShadow>
          <boxGeometry args={[0.24, 0.016, 0.54]} />
          <meshStandardMaterial color="#273954" metalness={0.5} roughness={0.5} />
        </mesh>
      ))}
      {/* Boxes inside racks */}
      {slots.map((s, i) => (
        <group key={i} position={s.pos}>
          <mesh castShadow>
            <boxGeometry args={[0.14, 0.085, 0.11]} />
            <meshStandardMaterial
              color={s.accent ? '#2b3e5a' : '#21314a'}
              emissive={color}
              emissiveIntensity={s.accent ? 0.36 : 0.14}
              roughness={0.6}
            />
          </mesh>
          <mesh position={[0, 0.044, 0]}>
            <boxGeometry args={[0.142, 0.012, 0.032]} />
            <meshBasicMaterial color={color} transparent opacity={0.85} />
          </mesh>
        </group>
      ))}
      {/* Surplus pallet stacks staged on loading apron for Warehouse A */}
      {surplusStacks && (
        <group position={[0.22, 0.045, 0.42]}>
          {[
            [-0.1, 0.04, 0],
            [0.06, 0.04, 0.02],
            [-0.02, 0.125, 0.01],
          ].map(([x, y, z], idx) => (
            <group key={idx} position={[x, y, z]}>
              <mesh castShadow>
                <boxGeometry args={[0.12, 0.075, 0.11]} />
                <meshStandardMaterial color="#2f425f" emissive={color} emissiveIntensity={0.42} roughness={0.5} />
              </mesh>
              <mesh position={[0, 0.04, 0]}>
                <boxGeometry args={[0.122, 0.012, 0.03]} />
                <meshBasicMaterial color={color} />
              </mesh>
            </group>
          ))}
        </group>
      )}
    </group>
  )
}

function DistributorWarehouse({
  spec,
  selected,
  hovered,
  reduced,
  onHover,
  onSelect,
}: {
  spec: WarehouseSpec
  selected: boolean
  hovered: boolean
  reduced: boolean
  onHover: (id: WarehouseId | null) => void
  onSelect: (id: WarehouseId) => void
}) {
  const root = useRef<THREE.Group>(null)
  const scaleGroup = useRef<THREE.Group>(null)
  const beacon = useRef<THREE.Mesh>(null)
  const rim = useRef<THREE.Mesh>(null)

  useFrame(({ clock }, dt) => {
    const t = clock.elapsedTime
    if (root.current) {
      root.current.position.y = spec.position[1] + (reduced ? 0 : Math.sin(t * 0.9 + spec.floatPhase) * 0.055)
    }
    if (scaleGroup.current) {
      const targetScale = selected ? 1.07 : hovered ? 1.045 : 1
      const s = THREE.MathUtils.lerp(scaleGroup.current.scale.x, targetScale, Math.min(1, dt * 8))
      scaleGroup.current.scale.setScalar(s)
    }
    if (beacon.current) {
      const mat = beacon.current.material as THREE.MeshStandardMaterial
      const pulse = reduced ? 1 : 0.85 + Math.sin(t * (spec.id === 'B' ? 3.8 : 2.1) + spec.floatPhase) * 0.45
      mat.emissiveIntensity = (hovered || selected ? 1.8 : 1.1) * pulse
    }
    if (rim.current) {
      const mat = rim.current.material as THREE.MeshBasicMaterial
      const base = selected ? 0.95 : hovered ? 0.85 : 0.55
      mat.opacity = reduced ? base : base + Math.sin(t * 2 + spec.floatPhase) * 0.15
    }
  })

  return (
    <group
      ref={root}
      position={spec.position}
      rotation={[0, spec.rotationY, 0]}
      onClick={(e) => {
        e.stopPropagation()
        onSelect(spec.id)
      }}
      onPointerOver={(e) => {
        e.stopPropagation()
        onHover(spec.id)
        document.body.style.cursor = 'pointer'
      }}
      onPointerOut={(e) => {
        e.stopPropagation()
        onHover(null)
        document.body.style.cursor = ''
      }}
    >
      <group ref={scaleGroup}>
        {/* Floating dark architectural plinth */}
        <mesh position={[0, -0.04, 0.05]} castShadow receiveShadow>
          <boxGeometry args={[1.38, 0.08, 1.16]} />
          <meshStandardMaterial color="#121e33" metalness={0.55} roughness={0.42} />
        </mesh>
        <mesh position={[0, -0.095, 0.05]}>
          <boxGeometry args={[1.22, 0.04, 1.02]} />
          <meshStandardMaterial color="#0c1525" metalness={0.7} roughness={0.35} />
        </mesh>
        {/* Glowing status perimeter frame */}
        <mesh ref={rim} position={[0, -0.002, 0.05]}>
          <boxGeometry args={[1.41, 0.014, 1.19]} />
          <meshBasicMaterial color={spec.color} transparent opacity={0.6} />
        </mesh>
        {/* Selection halo */}
        {(selected || hovered) && (
          <mesh position={[0, -0.11, 0.05]} rotation={[-Math.PI / 2, 0, 0]}>
            <ringGeometry args={[0.82, 0.9, 4]} />
            <meshBasicMaterial color={spec.color} transparent opacity={selected ? 0.55 : 0.3} blending={THREE.AdditiveBlending} depthWrite={false} />
          </mesh>
        )}

        {/* Concrete loading apron on front (+Z) */}
        <mesh position={[0, 0.004, 0.41]} receiveShadow>
          <boxGeometry args={[1.28, 0.012, 0.36]} />
          <meshStandardMaterial color="#19273f" roughness={0.85} />
        </mesh>

        {/* Main Industrial Distribution Hall (Left/Back section) */}
        <group position={[-0.22, 0, -0.06]}>
          <mesh position={[0, 0.22, 0]} castShadow receiveShadow>
            <boxGeometry args={[0.72, 0.44, 0.64]} />
            <meshStandardMaterial color="#1c2b44" metalness={0.4} roughness={0.55} />
          </mesh>
          {/* Corrugated facade ribs */}
          {[-0.27, -0.14, 0, 0.14, 0.27].map((x) => (
            <mesh key={x} position={[x, 0.22, 0.324]}>
              <boxGeometry args={[0.025, 0.42, 0.012]} />
              <meshStandardMaterial color="#273a5a" metalness={0.5} roughness={0.45} />
            </mesh>
          ))}
          {/* Stepped industrial roof & skylight */}
          <mesh position={[0, 0.46, 0]} castShadow>
            <boxGeometry args={[0.76, 0.045, 0.68]} />
            <meshStandardMaterial color="#233450" metalness={0.5} roughness={0.4} />
          </mesh>
          <mesh position={[0, 0.498, -0.04]}>
            <boxGeometry args={[0.48, 0.035, 0.36]} />
            <meshStandardMaterial color="#172438" metalness={0.6} roughness={0.35} />
          </mesh>
          {/* Rooftop solar array & HVAC units */}
          <mesh position={[-0.14, 0.525, -0.04]} rotation={[-0.18, 0, 0]}>
            <boxGeometry args={[0.2, 0.014, 0.24]} />
            <meshStandardMaterial color="#193452" metalness={0.8} roughness={0.2} />
          </mesh>
          <mesh position={[0.14, 0.53, -0.1]}>
            <boxGeometry args={[0.12, 0.05, 0.11]} />
            <meshStandardMaterial color="#344968" metalness={0.6} roughness={0.4} />
          </mesh>
          {/* Architectural fascia glow bar + pulsing beacon */}
          <mesh position={[0, 0.43, 0.33]}>
            <boxGeometry args={[0.68, 0.026, 0.018]} />
            <meshBasicMaterial color={spec.color} />
          </mesh>
          <mesh ref={beacon} position={[0.24, 0.54, 0.2]}>
            <cylinderGeometry args={[0.036, 0.044, 0.045, 12]} />
            <meshStandardMaterial color={spec.color} emissive={spec.color} emissiveIntensity={1.2} />
          </mesh>

          {/* 2 Loading Dock Bays on +Z wall */}
          {[-0.18, 0.14].map((dx, idx) => (
            <group key={idx} position={[dx, 0.13, 0.326]}>
              {/* Dark roll-up door */}
              <mesh>
                <boxGeometry args={[0.2, 0.22, 0.02]} />
                <meshStandardMaterial color="#0d1626" roughness={0.7} />
              </mesh>
              {/* Overhead dock canopy */}
              <mesh position={[0, 0.13, 0.05]}>
                <boxGeometry args={[0.24, 0.022, 0.1]} />
                <meshStandardMaterial color="#2c4163" metalness={0.6} />
              </mesh>
              {/* Dock leveler ramp */}
              <mesh position={[0, -0.11, 0.06]} rotation={[0.18, 0, 0]}>
                <boxGeometry args={[0.18, 0.02, 0.11]} />
                <meshStandardMaterial color="#253652" metalness={0.5} />
              </mesh>
              {/* Safety dock bollards */}
              {[-0.115, 0.115].map((bx) => (
                <mesh key={bx} position={[bx, -0.06, 0.03]}>
                  <cylinderGeometry args={[0.012, 0.012, 0.1, 8]} />
                  <meshBasicMaterial color={spec.color} />
                </mesh>
              ))}
            </group>
          ))}
        </group>

        {/* Glass / Cutaway High-Bay Storage Rack Wing (+X side) */}
        <group position={[0.16, 0, -0.06]}>
          {/* Structural steel columns */}
          {[0.08, 0.42].map((x) =>
            [-0.31, 0.31].map((z) => (
              <mesh key={`${x}-${z}`} position={[x, 0.22, z]} castShadow>
                <boxGeometry args={[0.024, 0.44, 0.024]} />
                <meshStandardMaterial color="#344a6b" metalness={0.75} roughness={0.3} />
              </mesh>
            )),
          )}
          {/* Translucent tinted glass bay roof */}
          <mesh position={[0.24, 0.44, 0]}>
            <boxGeometry args={[0.38, 0.018, 0.65]} />
            <meshPhysicalMaterial color="#1f3554" transparent opacity={0.42} roughness={0.15} metalness={0.2} />
          </mesh>
          {/* Interior high-bay racks + boxes */}
          <WarehouseRacks fill={spec.fill} color={spec.color} surplusStacks={spec.surplusStacks} />
        </group>

        {/* Miniature delivery truck docked at apron */}
        {spec.truckAtDock && (
          <group position={[-0.34, 0.055, 0.48]} rotation={[0, Math.PI / 2, 0]}>
            <mesh position={[0, 0.035, 0]} castShadow>
              <boxGeometry args={[0.17, 0.09, 0.09]} />
              <meshStandardMaterial color="#dce6f2" roughness={0.4} metalness={0.2} />
            </mesh>
            <mesh position={[0.11, 0.025, 0]} castShadow>
              <boxGeometry args={[0.06, 0.07, 0.082]} />
              <meshStandardMaterial color={spec.color} roughness={0.4} metalness={0.3} />
            </mesh>
          </group>
        )}

        {/* Warehouse Floating Label */}
        <Html position={[0, 0.78, 0]} center zIndexRange={[10, 0]}>
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation()
              onSelect(spec.id)
            }}
            className={cn(
              'glass group flex flex-col items-start gap-0.5 rounded-md px-2.5 py-1.5 text-left transition-all',
              selected
                ? 'border-cyan/70 bg-background/90 shadow-[0_0_24px_-6px_var(--cyan)]'
                : hovered
                  ? 'border-foreground/30 bg-background/85'
                  : 'hover:border-foreground/25',
            )}
          >
            <span className="flex items-center gap-1.5 whitespace-nowrap font-heading text-[10px] font-semibold uppercase tracking-[0.16em] text-foreground">
              <span
                className="size-1.5 rounded-full"
                style={{ backgroundColor: spec.color, boxShadow: `0 0 8px ${spec.color}` }}
              />
              {spec.label}
            </span>
            <span className="whitespace-nowrap text-[10px] text-muted-foreground">
              {spec.city} · <span style={{ color: spec.color }}>{spec.inventoryShort}</span>
            </span>
          </button>
        </Html>
      </group>
    </group>
  )
}

function HubNetworkLink({
  from,
  to,
  color,
  phase,
  reduced,
}: {
  from: [number, number, number]
  to: [number, number, number]
  color: string
  phase: number
  reduced: boolean
}) {
  const curve = useMemo(() => {
    const start = new THREE.Vector3(from[0], from[1] + 0.14, from[2])
    const end = new THREE.Vector3(to[0], to[1] + 0.25, to[2])
    const mid = start.clone().lerp(end, 0.5)
    mid.y += 0.45
    return new THREE.QuadraticBezierCurve3(start, mid, end)
  }, [from, to])

  const points = useMemo(() => curve.getPoints(36), [curve])
  const packets = useRef<THREE.Group>(null)

  useFrame(({ clock }) => {
    if (!packets.current) return
    packets.current.children.forEach((child, idx) => {
      const dir = idx % 2 === 0 ? 1 : -1
      const base = (idx + 0.35) / packets.current!.children.length
      const progress = reduced ? base : ((clock.elapsedTime * 0.28 + phase * 0.2 + base) % 1)
      const t = dir === 1 ? progress : 1 - progress
      child.position.copy(curve.getPointAt(t))
    })
  })

  return (
    <group>
      <Line points={points} color={color} lineWidth={1.15} transparent opacity={0.32} />
      <group ref={packets}>
        {[0, 1, 2].map((idx) => (
          <mesh key={idx}>
            <sphereGeometry args={[0.028, 10, 10]} />
            <meshBasicMaterial color={idx === 0 ? CYAN : color} />
          </mesh>
        ))}
      </group>
    </group>
  )
}

function StockTransferRoute({
  from,
  to,
  reduced,
  highlighted,
}: {
  from: [number, number, number]
  to: [number, number, number]
  reduced: boolean
  highlighted: boolean
}) {
  const curve = useMemo(() => {
    const start = new THREE.Vector3(from[0] + 0.25, from[1] + 0.12, from[2] + 0.22)
    const end = new THREE.Vector3(to[0] - 0.25, to[1] + 0.12, to[2] + 0.22)
    const mid = start.clone().lerp(end, 0.5)
    mid.y += 1.05
    mid.z += 0.3
    return new THREE.QuadraticBezierCurve3(start, mid, end)
  }, [from, to])

  const coreGeo = useMemo(() => new THREE.TubeGeometry(curve, 64, 0.028, 10, false), [curve])
  const glowGeo = useMemo(() => new THREE.TubeGeometry(curve, 64, 0.075, 10, false), [curve])
  const peakPoint = useMemo(() => curve.getPointAt(0.5), [curve])

  useEffect(() => {
    return () => {
      coreGeo.dispose()
      glowGeo.dispose()
    }
  }, [coreGeo, glowGeo])

  const glowMat = useRef<THREE.MeshBasicMaterial>(null)
  const coreMat = useRef<THREE.MeshStandardMaterial>(null)
  const cargoRefs = useRef<(THREE.Group | null)[]>([])
  const pulseSparkRefs = useRef<(THREE.Mesh | null)[]>([])
  const tangentHelper = useMemo(() => new THREE.Vector3(), [])
  const lookTarget = useMemo(() => new THREE.Vector3(), [])

  const cargoCount = 4
  const sparkCount = 8

  useFrame(({ clock }) => {
    const t = clock.elapsedTime
    const pulse = reduced ? 0.5 : 0.5 + Math.sin(t * 2.6) * 0.5
    if (glowMat.current) {
      glowMat.current.opacity = (highlighted ? 0.34 : 0.2) + pulse * 0.14
    }
    if (coreMat.current) {
      coreMat.current.emissiveIntensity = (highlighted ? 1.85 : 1.25) + pulse * 0.45
    }

    cargoRefs.current.forEach((box, idx) => {
      if (!box) return
      const u = reduced ? (idx + 0.6) / (cargoCount + 0.2) : (t * 0.2 + idx / cargoCount) % 1
      const pos = curve.getPointAt(u)
      box.position.copy(pos)
      box.position.y += 0.04
      curve.getTangentAt(u, tangentHelper)
      lookTarget.copy(box.position).add(tangentHelper)
      box.lookAt(lookTarget)
      const edgeFade = Math.sin(u * Math.PI)
      const s = 0.72 + Math.min(1, edgeFade * 2.4) * 0.38
      box.scale.setScalar(s)
    })

    pulseSparkRefs.current.forEach((spark, idx) => {
      if (!spark) return
      const u = reduced ? (idx + 0.5) / sparkCount : (t * 0.42 + idx / sparkCount) % 1
      spark.position.copy(curve.getPointAt(u))
    })
  })

  return (
    <group>
      {/* Glowing primary transfer conduit */}
      <mesh geometry={coreGeo}>
        <meshStandardMaterial
          ref={coreMat}
          color={TEAL}
          emissive={CYAN}
          emissiveIntensity={1.4}
          roughness={0.2}
          transparent
          opacity={0.95}
        />
      </mesh>
      {/* Soft pulsing teal aura */}
      <mesh geometry={glowGeo}>
        <meshBasicMaterial
          ref={glowMat}
          color={TEAL}
          transparent
          opacity={0.25}
          blending={THREE.AdditiveBlending}
          depthWrite={false}
        />
      </mesh>

      {/* Flowing teal light pulses along the route */}
      {Array.from({ length: sparkCount }, (_, idx) => (
        <mesh
          key={`spark-${idx}`}
          ref={(el) => {
            pulseSparkRefs.current[idx] = el
          }}
        >
          <sphereGeometry args={[0.036, 10, 10]} />
          <meshBasicMaterial color={CYAN} transparent opacity={0.9} />
        </mesh>
      ))}

      {/* Animated 3D cargo boxes moving from Distributor A to Distributor B */}
      {Array.from({ length: cargoCount }, (_, idx) => (
        <group
          key={`cargo-${idx}`}
          ref={(el) => {
            cargoRefs.current[idx] = el
          }}
        >
          {/* Pallet base */}
          <mesh position={[0, -0.045, 0]}>
            <boxGeometry args={[0.15, 0.02, 0.15]} />
            <meshStandardMaterial color="#1f2f47" roughness={0.6} />
          </mesh>
          {/* Cargo crate */}
          <mesh castShadow>
            <boxGeometry args={[0.135, 0.11, 0.135]} />
            <meshStandardMaterial
              color="#293d5c"
              emissive={TEAL}
              emissiveIntensity={0.45}
              roughness={0.45}
              metalness={0.2}
            />
          </mesh>
          {/* Glowing amber/cyan strapping band */}
          <mesh position={[0, 0.015, 0]}>
            <boxGeometry args={[0.142, 0.02, 0.142]} />
            <meshBasicMaterial color={idx % 2 === 0 ? CYAN : AMBER} />
          </mesh>
        </group>
      ))}

      {/* Floating Transfer Label above route peak */}
      <Html position={[peakPoint.x, peakPoint.y + 0.56, peakPoint.z]} center zIndexRange={[12, 0]}>
        <div
          className={cn(
            'glass pointer-events-none flex flex-col items-center rounded-lg border-teal/45 px-3 py-1.5 text-center shadow-[0_0_28px_-6px_var(--teal)] transition-all',
            highlighted && 'border-cyan/80 shadow-[0_0_32px_-4px_var(--cyan)]',
          )}
        >
          <span className="flex items-center gap-1.5 whitespace-nowrap font-heading text-[9px] font-semibold uppercase tracking-[0.2em] text-cyan">
            <span className="size-1.5 animate-pulse rounded-full bg-teal shadow-[0_0_8px_var(--cyan)]" />
            AI RECOMMENDED TRANSFER
          </span>
          <span className="mt-0.5 whitespace-nowrap font-heading text-xs font-semibold tracking-[0.12em] text-foreground tabular">
            200 UNITS
          </span>
        </div>
      </Html>
    </group>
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
    const targetY = reduced ? 0 : mouse.current.x * 0.14
    const targetX = reduced ? 0 : mouse.current.y * 0.08
    group.current.rotation.y = THREE.MathUtils.lerp(group.current.rotation.y, targetY, 0.045)
    group.current.rotation.x = THREE.MathUtils.lerp(group.current.rotation.x, targetX, 0.045)
  })

  return <group ref={group}>{children}</group>
}

interface FloatingPanelCardProps {
  eyebrow: string
  value: string
  subtitle: string
  accent: string
  className?: string
  active?: boolean
  reduced: boolean
  delay?: number
  onClick?: () => void
}

function FloatingPanelCard({
  eyebrow,
  value,
  subtitle,
  accent,
  className,
  active,
  reduced,
  delay = 0,
  onClick,
}: FloatingPanelCardProps) {
  return (
    <motion.button
      type="button"
      onClick={onClick}
      initial={reduced ? false : { opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.65, delay, ease: [0.22, 1, 0.36, 1] }}
      style={{
        animation: reduced ? undefined : `float 6.5s ease-in-out ${delay * 2}s infinite`,
        borderColor: active ? accent : undefined,
      }}
      className={cn(
        'glass pointer-events-auto flex flex-col gap-0.5 rounded-lg px-3 py-2 text-left shadow-xl transition-all hover:-translate-y-0.5 hover:border-foreground/25',
        active && 'bg-card/90 shadow-[0_0_24px_-8px_var(--teal)]',
        className,
      )}
    >
      <span className="flex items-center gap-1.5 font-heading text-[9px] font-semibold uppercase tracking-[0.18em]" style={{ color: accent }}>
        <span className="size-1.5 rounded-full" style={{ backgroundColor: accent, boxShadow: `0 0 8px ${accent}` }} />
        {eyebrow}
      </span>
      <span className="font-heading text-sm font-semibold text-foreground tabular sm:text-base">{value}</span>
      <span className="text-[11px] text-muted-foreground">{subtitle}</span>
    </motion.button>
  )
}

export default function DistributionNetworkHero({
  active,
  reduced,
  compact,
}: {
  active: boolean
  reduced: boolean
  compact: boolean
}) {
  const [hoveredId, setHoveredId] = useState<WarehouseId | null>(null)
  const [selectedId, setSelectedId] = useState<WarehouseId | null>(null)
  const [transferFocused, setTransferFocused] = useState(false)

  const selectedWarehouse = useMemo(
    () => WAREHOUSES.find((w) => w.id === selectedId) ?? null,
    [selectedId],
  )

  const handleSelectWarehouse = (id: WarehouseId) => {
    setTransferFocused(false)
    setSelectedId((prev) => (prev === id ? null : id))
  }

  const handleFocusTransfer = () => {
    setSelectedId(null)
    setTransferFocused((prev) => !prev)
  }

  return (
    <div className="relative size-full select-none">
      {/* 3D Smart Distribution Network Canvas */}
      <div className={cn('size-full', compact && 'pb-24 sm:pb-0')}>
        <Canvas
          shadows
          frameloop={active ? 'always' : 'never'}
          dpr={[1, compact ? 1.5 : 2]}
          camera={{
            position: compact ? [6.4, 5.7, 9.6] : [5.8, 5.1, 8.6],
            fov: compact ? 39 : 37,
          }}
          gl={{ antialias: true, alpha: true, powerPreference: 'high-performance' }}
          onPointerMissed={() => {
            setSelectedId(null)
            setTransferFocused(false)
          }}
        >
          <ambientLight intensity={0.44} color="#b8d4f0" />
          <directionalLight
            position={[6.5, 10, 6]}
            intensity={1.75}
            color="#e2f1ff"
            castShadow
            shadow-mapSize-width={1024}
            shadow-mapSize-height={1024}
            shadow-camera-near={1}
            shadow-camera-far={24}
            shadow-camera-left={-5}
            shadow-camera-right={5}
            shadow-camera-top={5}
            shadow-camera-bottom={-5}
            shadow-bias={-0.0005}
          />
          <directionalLight position={[-6, 4.5, -5]} intensity={0.85} color={CYAN} />
          <pointLight position={WAREHOUSES[0].position} color={AMBER} intensity={1.1} distance={3.2} decay={2} />
          <pointLight position={WAREHOUSES[1].position} color={CORAL} intensity={1.1} distance={3.2} decay={2} />

          <ParallaxRig reduced={reduced}>
            <EnvironmentGrid />
            <CentralAIHub reduced={reduced} transferFocused={transferFocused} />

            {WAREHOUSES.map((spec) => (
              <group key={spec.id}>
                <DistributorWarehouse
                  spec={spec}
                  selected={selectedId === spec.id}
                  hovered={hoveredId === spec.id}
                  reduced={reduced}
                  onHover={setHoveredId}
                  onSelect={handleSelectWarehouse}
                />
                <HubNetworkLink
                  from={HUB_POSITION}
                  to={spec.position}
                  color={spec.color}
                  phase={spec.floatPhase}
                  reduced={reduced}
                />
              </group>
            ))}

            <StockTransferRoute
              from={WAREHOUSES[0].position}
              to={WAREHOUSES[1].position}
              reduced={reduced}
              highlighted={transferFocused || selectedId === 'A' || selectedId === 'B'}
            />

            <Sparkles
              count={compact ? 45 : 105}
              scale={[7.5, 4.5, 7.5]}
              size={1.45}
              speed={reduced ? 0 : 0.22}
              color={CYAN}
              opacity={0.42}
            />
          </ParallaxRig>
        </Canvas>
      </div>

      {/* Desktop / Tablet Floating Glassmorphism Information Panels */}
      {!compact && (
        <div className="pointer-events-none absolute inset-0 z-20">
          <FloatingPanelCard
            eyebrow="EXCESS INVENTORY"
            value="300 Units"
            subtitle="Distributor A · Naroda"
            accent={AMBER}
            reduced={reduced}
            delay={0.2}
            active={selectedId === 'A'}
            onClick={() => handleSelectWarehouse('A')}
            className="absolute top-5 left-2 sm:left-4 min-w-[160px]"
          />
          <FloatingPanelCard
            eyebrow="SHORTAGE DETECTED"
            value="200 Units"
            subtitle="Distributor B · Satellite"
            accent={CORAL}
            reduced={reduced}
            delay={0.35}
            active={selectedId === 'B'}
            onClick={() => handleSelectWarehouse('B')}
            className="absolute top-5 right-2 sm:right-4 min-w-[160px]"
          />
          <FloatingPanelCard
            eyebrow="AI MATCH FOUND"
            value="200 Units"
            subtitle="Transfer recommendation"
            accent={CYAN}
            reduced={reduced}
            delay={0.5}
            active={transferFocused}
            onClick={handleFocusTransfer}
            className="absolute bottom-10 left-2 sm:left-4 min-w-[164px]"
          />
          <FloatingPanelCard
            eyebrow="PURCHASE AVOIDED"
            value="₹6,800"
            subtitle="Illustrative potential"
            accent={TEAL}
            reduced={reduced}
            delay={0.65}
            active={transferFocused}
            onClick={handleFocusTransfer}
            className="absolute bottom-10 right-2 sm:right-4 min-w-[160px]"
          />
        </div>
      )}

      {/* Mobile Compact 2x2 Glassmorphism Summary Grid */}
      {compact && (
        <div className="pointer-events-none absolute inset-x-3 bottom-2 z-20 grid grid-cols-2 gap-1.5">
          <FloatingPanelCard
            eyebrow="EXCESS INVENTORY"
            value="300 Units"
            subtitle="Distributor A · Naroda"
            accent={AMBER}
            reduced={reduced}
            active={selectedId === 'A'}
            onClick={() => handleSelectWarehouse('A')}
            className="px-2.5 py-1.5"
          />
          <FloatingPanelCard
            eyebrow="SHORTAGE DETECTED"
            value="200 Units"
            subtitle="Distributor B · Satellite"
            accent={CORAL}
            reduced={reduced}
            active={selectedId === 'B'}
            onClick={() => handleSelectWarehouse('B')}
            className="px-2.5 py-1.5"
          />
          <FloatingPanelCard
            eyebrow="AI MATCH FOUND"
            value="200 Units"
            subtitle="Transfer recommendation"
            accent={CYAN}
            reduced={reduced}
            active={transferFocused}
            onClick={handleFocusTransfer}
            className="px-2.5 py-1.5"
          />
          <FloatingPanelCard
            eyebrow="PURCHASE AVOIDED"
            value="₹6,800"
            subtitle="Illustrative potential"
            accent={TEAL}
            reduced={reduced}
            active={transferFocused}
            onClick={handleFocusTransfer}
            className="px-2.5 py-1.5"
          />
        </div>
      )}

      {/* Interactive Click-to-Inspect Warehouse Inventory Drawer */}
      <AnimatePresence mode="wait">
        {selectedWarehouse ? (
          <motion.div
            key={selectedWarehouse.id}
            initial={reduced ? false : { opacity: 0, y: 12, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={reduced ? undefined : { opacity: 0, y: 8, scale: 0.98 }}
            transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }}
            className={cn(
              'glass glow-border pointer-events-auto absolute left-1/2 z-30 w-[calc(100%-1.5rem)] max-w-[340px] -translate-x-1/2 rounded-lg p-3 shadow-2xl',
              compact ? 'top-3' : 'bottom-28',
            )}
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <span
                    className="size-2 rounded-full"
                    style={{ backgroundColor: selectedWarehouse.color, boxShadow: `0 0 10px ${selectedWarehouse.color}` }}
                  />
                  <span className="font-heading text-[10px] font-semibold uppercase tracking-[0.18em] text-muted-foreground">
                    {selectedWarehouse.label} · {selectedWarehouse.city}
                  </span>
                </div>
                <h3 className="mt-1 font-heading text-sm font-semibold text-foreground">
                  {selectedWarehouse.statusTitle}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setSelectedId(null)}
                aria-label="Close warehouse details"
                className="rounded-md p-1 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
              >
                <X className="size-3.5" />
              </button>
            </div>

            <div className="mt-2.5 grid grid-cols-2 gap-2 border-y border-border/80 py-2 text-xs">
              <div className="flex items-center gap-1.5 text-foreground/90">
                <Boxes className="size-3.5 shrink-0 text-teal" aria-hidden="true" />
                <span className="truncate">{selectedWarehouse.skuFocus}</span>
              </div>
              <div className="flex items-center gap-1.5 text-muted-foreground">
                <TrendingDown className="size-3.5 shrink-0 text-cyan" aria-hidden="true" />
                <span className="truncate">{selectedWarehouse.coverDays}</span>
              </div>
            </div>

            <p className="mt-2 flex items-start gap-1.5 text-[11px] leading-relaxed text-cyan">
              <SparklesIcon className="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
              <span>{selectedWarehouse.aiAction}</span>
            </p>
          </motion.div>
        ) : (
          <motion.div
            key="hint"
            initial={reduced ? false : { opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={reduced ? undefined : { opacity: 0 }}
            className="pointer-events-none absolute bottom-2 left-1/2 z-20 hidden -translate-x-1/2 items-center gap-2 whitespace-nowrap rounded-full border border-border/70 bg-background/70 px-3 py-1 text-[10px] text-muted-foreground backdrop-blur-md sm:flex"
          >
            <span>Click any warehouse to inspect inventory</span>
            <ArrowRight className="size-3 text-teal" aria-hidden="true" />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

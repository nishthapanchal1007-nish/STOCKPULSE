'use client'

import { Canvas, useFrame } from '@react-three/fiber'
import { OrbitControls } from '@react-three/drei'
import { forwardRef, useImperativeHandle, useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import type { ComponentRef } from 'react'
import { SceneHtml as Html } from '@/components/three/scene-html'

type OrbitControlsImpl = ComponentRef<typeof OrbitControls>
import { RACKS, STATUS_COLORS } from '@/lib/data'
import type { Category, Rack } from '@/lib/types'

const AISLE_GAP = 2.3
const SLOT_GAP = 1.25
const DEFAULT_CAMERA = new THREE.Vector3(9, 8.5, 10)

function rackPosition(rack: Rack): [number, number, number] {
  return [(rack.slot - 2.5) * SLOT_GAP, 0, (rack.aisle - 1.5) * AISLE_GAP - 0.6]
}

function RackModel({
  rack,
  dimmed,
  selected,
  onSelect,
}: {
  rack: Rack
  dimmed: boolean
  selected: boolean
  onSelect: (r: Rack) => void
}) {
  const [hover, setHover] = useState(false)
  const color = STATUS_COLORS[rack.status]
  const fill = rack.quantity / rack.capacity
  const levels = 3
  const boxesPerLevel = 3
  const totalBoxes = Math.max(1, Math.round(fill * levels * boxesPerLevel))
  const glow = useRef<THREE.Mesh>(null)

  useFrame(({ clock }) => {
    if (glow.current) {
      const m = glow.current.material as THREE.MeshBasicMaterial
      m.opacity = selected ? 0.55 + Math.sin(clock.elapsedTime * 4) * 0.2 : hover ? 0.4 : rack.status === 'healthy' ? 0.12 : 0.28
    }
  })

  const boxes = useMemo(() => {
    const list: [number, number, number][] = []
    for (let i = 0; i < totalBoxes; i++) {
      const level = Math.floor(i / boxesPerLevel)
      const col = i % boxesPerLevel
      list.push([(col - 1) * 0.3, 0.32 + level * 0.55, 0])
    }
    return list
  }, [totalBoxes])

  return (
    <group
      position={rackPosition(rack)}
      onClick={(e) => {
        e.stopPropagation()
        onSelect(rack)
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
      {/* uprights */}
      {[-0.5, 0.5].map((x) =>
        [-0.28, 0.28].map((z) => (
          <mesh key={`${x}${z}`} position={[x, 0.85, z]} castShadow>
            <boxGeometry args={[0.04, 1.7, 0.04]} />
            <meshStandardMaterial color="#3a4c66" metalness={0.6} roughness={0.4} transparent opacity={dimmed ? 0.25 : 1} />
          </mesh>
        )),
      )}
      {/* shelves */}
      {[0.1, 0.65, 1.2, 1.7].map((y) => (
        <mesh key={y} position={[0, y, 0]} receiveShadow>
          <boxGeometry args={[1.06, 0.03, 0.6]} />
          <meshStandardMaterial color="#26364f" metalness={0.5} roughness={0.5} transparent opacity={dimmed ? 0.25 : 1} />
        </mesh>
      ))}
      {/* product boxes */}
      {boxes.map((p, i) => (
        <mesh key={i} position={p} castShadow>
          <boxGeometry args={[0.26, 0.4, 0.42]} />
          <meshStandardMaterial
            color={dimmed ? '#1b263a' : '#2b3f5b'}
            emissive={color}
            emissiveIntensity={dimmed ? 0.02 : 0.28}
            roughness={0.7}
            transparent
            opacity={dimmed ? 0.3 : 1}
          />
        </mesh>
      ))}
      {/* status strip */}
      <mesh position={[0, 1.78, 0.31]}>
        <boxGeometry args={[1.06, 0.06, 0.02]} />
        <meshBasicMaterial color={color} transparent opacity={dimmed ? 0.2 : 1} />
      </mesh>
      {/* floor glow / hit area */}
      <mesh ref={glow} position={[0, 0.01, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.2, 0.8]} />
        <meshBasicMaterial color={color} transparent opacity={0.15} depthWrite={false} />
      </mesh>
      {(hover || selected) && !dimmed && (
        <Html position={[0, 2.1, 0]} center zIndexRange={[20, 0]}>
          <span className="pointer-events-none whitespace-nowrap rounded-sm border border-border bg-background/90 px-2 py-0.5 font-heading text-[10px] uppercase tracking-[0.14em] text-foreground">
            {rack.id}
          </span>
        </Html>
      )}
    </group>
  )
}

function Forklift({ reduced }: { reduced: boolean }) {
  const ref = useRef<THREE.Group>(null)
  useFrame(({ clock }) => {
    if (!ref.current || reduced) return
    const t = clock.elapsedTime * 0.25
    const x = Math.sin(t) * 3.4
    ref.current.position.x = x
    ref.current.rotation.y = Math.cos(t) > 0 ? 0 : Math.PI
  })
  return (
    <group ref={ref} position={[0, 0, 0.55]}>
      <mesh position={[0, 0.22, 0]} castShadow>
        <boxGeometry args={[0.55, 0.28, 0.36]} />
        <meshStandardMaterial color="#F5A623" roughness={0.5} />
      </mesh>
      <mesh position={[-0.08, 0.48, 0]}>
        <boxGeometry args={[0.3, 0.25, 0.32]} />
        <meshStandardMaterial color="#1b2a42" transparent opacity={0.85} />
      </mesh>
      <mesh position={[0.32, 0.45, 0]}>
        <boxGeometry args={[0.04, 0.8, 0.3]} />
        <meshStandardMaterial color="#3a4c66" metalness={0.6} />
      </mesh>
      <mesh position={[0.48, 0.1, 0]}>
        <boxGeometry args={[0.32, 0.03, 0.26]} />
        <meshStandardMaterial color="#94A3B8" metalness={0.7} />
      </mesh>
      {[-0.18, 0.18].map((x) =>
        [-0.19, 0.19].map((z) => (
          <mesh key={`${x}${z}`} position={[x, 0.08, z]} rotation={[Math.PI / 2, 0, 0]}>
            <cylinderGeometry args={[0.08, 0.08, 0.05, 16]} />
            <meshStandardMaterial color="#0b1220" />
          </mesh>
        )),
      )}
    </group>
  )
}

function Floor() {
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow position={[0, -0.01, 0]}>
        <planeGeometry args={[11, 12]} />
        <meshStandardMaterial color="#0f1a2b" roughness={0.9} />
      </mesh>
      <gridHelper args={[11, 22, '#1e2e45', '#152238']} position={[0, 0, 0]} />
      {/* aisle markings */}
      {[0, 1, 2].map((i) => (
        <mesh key={i} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.005, (i - 1) * AISLE_GAP + 0.55]}>
          <planeGeometry args={[8, 0.04]} />
          <meshBasicMaterial color="#F5A623" transparent opacity={0.5} />
        </mesh>
      ))}
      {/* loading zone */}
      <group position={[0, 0, 4.85]}>
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.006, 0]}>
          <planeGeometry args={[8, 1.6]} />
          <meshBasicMaterial color="#20C7B7" transparent opacity={0.07} />
        </mesh>
        {[-3, -1, 1, 3].map((x) => (
          <group key={x} position={[x, 0, 0.55]}>
            <mesh position={[0, 0.6, 0.3]}>
              <boxGeometry args={[1.5, 1.2, 0.05]} />
              <meshStandardMaterial color="#1b2a42" metalness={0.4} />
            </mesh>
            <mesh position={[0, 1.25, 0.3]}>
              <boxGeometry args={[1.5, 0.04, 0.06]} />
              <meshBasicMaterial color="#42E8DC" />
            </mesh>
          </group>
        ))}
        {[-2.2, 0.4].map((x) => (
          <mesh key={x} position={[x, 0.18, -0.2]} castShadow>
            <boxGeometry args={[0.8, 0.36, 0.6]} />
            <meshStandardMaterial color="#2b3f5b" />
          </mesh>
        ))}
        <Html position={[-3.6, 0.05, -0.55]} transform rotation={[-Math.PI / 2, 0, 0]} scale={0.4} zIndexRange={[5, 0]}>
          <span className="pointer-events-none font-heading text-xs uppercase tracking-[0.3em] text-teal">Loading zone</span>
        </Html>
      </group>
    </group>
  )
}

export interface WarehouseHandle {
  zoom: (dir: 1 | -1) => void
  rotate: (dir: 1 | -1) => void
  reset: () => void
}

interface WarehouseSceneProps {
  active: boolean
  reduced: boolean
  filter: Category | 'All'
  racks?: Rack[]
  selectedId: string | null
  onSelect: (rack: Rack | null) => void
}

const WarehouseScene = forwardRef<WarehouseHandle, WarehouseSceneProps>(function WarehouseScene(
  { active, reduced, filter, racks, selectedId, onSelect },
  ref,
) {
  const controls = useRef<OrbitControlsImpl>(null)

  useImperativeHandle(ref, () => ({
    zoom(dir) {
      const c = controls.current
      if (!c) return
      const cam = c.object
      const offset = cam.position.clone().sub(c.target)
      const len = THREE.MathUtils.clamp(offset.length() * (dir === 1 ? 0.82 : 1.2), 6, 26)
      cam.position.copy(c.target.clone().add(offset.setLength(len)))
      c.update()
    },
    rotate(dir) {
      const c = controls.current
      if (!c) return
      const cam = c.object
      const offset = cam.position.clone().sub(c.target)
      offset.applyAxisAngle(new THREE.Vector3(0, 1, 0), (dir * Math.PI) / 8)
      cam.position.copy(c.target.clone().add(offset))
      c.update()
    },
    reset() {
      const c = controls.current
      if (!c) return
      c.target.set(0, 0.6, 0)
      c.object.position.copy(DEFAULT_CAMERA)
      c.update()
    },
  }))

  return (
    <Canvas
      shadows
      frameloop={active ? 'always' : 'never'}
      dpr={[1, 1.75]}
      camera={{ position: DEFAULT_CAMERA.toArray(), fov: 38 }}
      onPointerMissed={() => onSelect(null)}
    >
      <color attach="background" args={['#0B1220']} />
      <fog attach="fog" args={['#0B1220', 18, 34]} />
      <hemisphereLight args={['#bfe9ff', '#0b1220', 0.6]} />
      <directionalLight position={[6, 12, 6]} intensity={1.6} castShadow shadow-mapSize={[1024, 1024]} shadow-camera-left={-8} shadow-camera-right={8} shadow-camera-top={8} shadow-camera-bottom={-8} />
      <pointLight position={[0, 4, 0]} intensity={10} color="#42E8DC" distance={12} />
      <Floor />
      {(racks && racks.length > 0 ? racks : RACKS).map((r) => (
        <RackModel key={r.id} rack={r} dimmed={filter !== 'All' && r.category !== filter} selected={selectedId === r.id} onSelect={onSelect} />
      ))}
      <Forklift reduced={reduced} />
      <OrbitControls
        ref={controls}
        target={[0, 0.6, 0]}
        enablePan={false}
        minDistance={6}
        maxDistance={26}
        maxPolarAngle={Math.PI / 2.3}
        enableDamping
        autoRotate={!reduced && !selectedId}
        autoRotateSpeed={0.35}
      />
    </Canvas>
  )
})

export default WarehouseScene

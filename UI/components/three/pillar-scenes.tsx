'use client'

import { Canvas, useFrame } from '@react-three/fiber'
import { Line, RoundedBox } from '@react-three/drei'
import { useMemo, useRef } from 'react'
import * as THREE from 'three'

const TEAL = '#20C7B7'
const CYAN = '#42E8DC'
const AMBER = '#F5A623'
const CORAL = '#EF6868'
const ICE = '#78B6E5'

function PredictScene({ hovered, reduced }: { hovered: boolean; reduced: boolean }) {
  const group = useRef<THREE.Group>(null)
  const bars = useMemo(() => Array.from({ length: 7 }, (_, i) => 0.35 + Math.abs(Math.sin(i * 1.3)) * 0.9 + i * 0.08), [])
  const curve = useMemo(
    () => bars.map((h, i) => new THREE.Vector3(-1.2 + i * 0.4, h + 0.25, 0.35)),
    [bars],
  )
  const pins = useMemo(() => [[-1.1, -0.7], [0.3, -0.9], [1.05, -0.5]] as const, [])
  useFrame(({ clock }, dt) => {
    if (!group.current || reduced) return
    group.current.rotation.y = THREE.MathUtils.lerp(group.current.rotation.y, hovered ? 0.55 : 0.25 + Math.sin(clock.elapsedTime * 0.4) * 0.15, dt * 3)
  })
  return (
    <group ref={group} position={[0, -0.6, 0]}>
      <gridHelper args={[3.6, 12, '#1f3047', '#16243a']} position={[0, 0, 0]} />
      {bars.map((h, i) => (
        <mesh key={i} position={[-1.2 + i * 0.4, h / 2, 0]}>
          <boxGeometry args={[0.18, h, 0.18]} />
          <meshStandardMaterial color={i > 4 ? CYAN : TEAL} emissive={i > 4 ? CYAN : TEAL} emissiveIntensity={i > 4 ? 0.6 : 0.25} transparent opacity={i > 4 ? 0.55 : 0.9} />
        </mesh>
      ))}
      <Line points={curve} color={AMBER} lineWidth={2} dashed={false} />
      {pins.map(([x, z], i) => (
        <group key={i} position={[x, 0.02, z]}>
          <mesh rotation={[-Math.PI / 2, 0, 0]}>
            <ringGeometry args={[0.08, 0.12, 24]} />
            <meshBasicMaterial color={CYAN} />
          </mesh>
          <mesh position={[0, 0.22, 0]}>
            <coneGeometry args={[0.06, 0.2, 12]} />
            <meshStandardMaterial color={CYAN} emissive={CYAN} emissiveIntensity={0.8} />
          </mesh>
        </group>
      ))}
    </group>
  )
}

function PreventScene({ hovered, reduced }: { hovered: boolean; reduced: boolean }) {
  const scanner = useRef<THREE.Mesh>(null)
  const grid = useMemo(() => {
    const cells: { x: number; z: number; h: number; color: string }[] = []
    const palette = [TEAL, TEAL, TEAL, AMBER, CORAL, ICE, TEAL]
    for (let x = 0; x < 6; x++)
      for (let z = 0; z < 4; z++) {
        const k = (x * 7 + z * 3) % palette.length
        cells.push({ x: -1.25 + x * 0.5, z: -0.75 + z * 0.5, h: 0.2 + ((x + z) % 3) * 0.18, color: palette[k] })
      }
    return cells
  }, [])
  useFrame(({ clock }) => {
    if (!scanner.current) return
    const speed = hovered ? 1.6 : 0.8
    scanner.current.position.x = reduced ? 0 : Math.sin(clock.elapsedTime * speed) * 1.5
  })
  return (
    <group position={[0, -0.55, 0]} rotation={[0.15, -0.5, 0]}>
      {grid.map((c, i) => (
        <mesh key={i} position={[c.x, c.h / 2, c.z]}>
          <boxGeometry args={[0.36, c.h, 0.36]} />
          <meshStandardMaterial color={c.color} emissive={c.color} emissiveIntensity={c.color === TEAL ? 0.15 : 0.55} />
        </mesh>
      ))}
      <mesh ref={scanner} position={[0, 0.5, 0]}>
        <boxGeometry args={[0.04, 1.1, 2.3]} />
        <meshBasicMaterial color={CYAN} transparent opacity={0.35} blending={THREE.AdditiveBlending} depthWrite={false} />
      </mesh>
    </group>
  )
}

function Warehouse({ position, color }: { position: [number, number, number]; color: string }) {
  return (
    <group position={position}>
      <RoundedBox args={[0.9, 0.55, 0.7]} radius={0.04} position={[0, 0.275, 0]}>
        <meshStandardMaterial color="#1b2a42" roughness={0.6} metalness={0.3} />
      </RoundedBox>
      <mesh position={[0, 0.6, 0]} rotation={[0, 0, Math.PI / 2]}>
        <cylinderGeometry args={[0.36, 0.36, 0.9, 3, 1, false, 0, Math.PI]} />
        <meshStandardMaterial color="#22344f" />
      </mesh>
      <mesh position={[0, 0.2, 0.355]}>
        <planeGeometry args={[0.4, 0.32]} />
        <meshBasicMaterial color={color} transparent opacity={0.8} />
      </mesh>
    </group>
  )
}

function RebalanceScene({ hovered, reduced }: { hovered: boolean; reduced: boolean }) {
  const curve = useMemo(
    () => new THREE.QuadraticBezierCurve3(new THREE.Vector3(-1.2, 0.3, 0), new THREE.Vector3(0, 1.4, 0), new THREE.Vector3(1.2, 0.3, 0)),
    [],
  )
  const points = useMemo(() => curve.getPoints(40), [curve])
  const boxes = useRef<THREE.Group>(null)
  useFrame(({ clock }) => {
    if (!boxes.current) return
    const speed = hovered ? 0.5 : 0.25
    boxes.current.children.forEach((child, i) => {
      const t = reduced ? (i + 1) / 4 : (clock.elapsedTime * speed + i / 3) % 1
      child.position.copy(curve.getPoint(t))
    })
  })
  return (
    <group position={[0, -0.6, 0]} rotation={[0.2, 0, 0]}>
      <gridHelper args={[3.6, 12, '#1f3047', '#16243a']} />
      <Warehouse position={[-1.2, 0, 0]} color={AMBER} />
      <Warehouse position={[1.2, 0, 0]} color={CORAL} />
      <Line points={points} color={CYAN} lineWidth={2} transparent opacity={0.9} />
      <group ref={boxes}>
        {[0, 1, 2].map((i) => (
          <mesh key={i}>
            <boxGeometry args={[0.14, 0.14, 0.14]} />
            <meshStandardMaterial color={AMBER} emissive={AMBER} emissiveIntensity={0.6} />
          </mesh>
        ))}
      </group>
    </group>
  )
}

export type PillarVariant = 'predict' | 'prevent' | 'rebalance'

export default function PillarScene({
  variant,
  hovered,
  active,
  reduced,
}: {
  variant: PillarVariant
  hovered: boolean
  active: boolean
  reduced: boolean
}) {
  return (
    <Canvas frameloop={active ? 'always' : 'never'} dpr={[1, 1.5]} camera={{ position: [0, 1.6, 3.6], fov: 40 }} gl={{ alpha: true, antialias: true }}>
      <ambientLight intensity={0.5} />
      <directionalLight position={[2, 4, 3]} intensity={1.4} />
      <pointLight position={[0, 2, 1]} intensity={8} color={CYAN} />
      {variant === 'predict' && <PredictScene hovered={hovered} reduced={reduced} />}
      {variant === 'prevent' && <PreventScene hovered={hovered} reduced={reduced} />}
      {variant === 'rebalance' && <RebalanceScene hovered={hovered} reduced={reduced} />}
    </Canvas>
  )
}

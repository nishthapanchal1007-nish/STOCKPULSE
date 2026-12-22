'use client'

import { Canvas, useFrame } from '@react-three/fiber'
import { OrbitControls } from '@react-three/drei'
import { useEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'
import { SceneHtml as Html } from '@/components/three/scene-html'
import type { ForecastPoint } from '@/lib/types'

const SAMPLES = 64
const WIDTH = 7
const HEIGHT = 2.6

function resample(values: (number | undefined)[], count: number) {
  const defined = values.map((v, i) => ({ v, i })).filter((p) => p.v !== undefined) as { v: number; i: number }[]
  return { defined }
}

function useAnimatedLine(target: Float32Array, reduced: boolean) {
  const current = useRef(new Float32Array(target))
  const geometry = useMemo(() => {
    const g = new THREE.BufferGeometry()
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(target), 3))
    return g
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [target.length])
  useFrame((_, dt) => {
    const attr = geometry.getAttribute('position') as THREE.BufferAttribute
    const arr = attr.array as Float32Array
    const k = reduced ? 1 : Math.min(1, dt * 5)
    for (let i = 0; i < arr.length; i++) {
      current.current[i] += (target[i] - current.current[i]) * k
      arr[i] = current.current[i]
    }
    attr.needsUpdate = true
  })
  return geometry
}

function buildLine(points: ForecastPoint[], key: 'historical' | 'predicted' | 'lower' | 'upper', max: number, z: number) {
  const n = Math.max(2, points.length)
  const safeMax = Math.max(1, max)
  const arr: number[] = []
  points.forEach((p, i) => {
    const v = p[key]
    if (v === undefined || !Number.isFinite(v)) return
    arr.push((i / (n - 1)) * WIDTH - WIDTH / 2, (v / safeMax) * HEIGHT, z)
  })
  return arr
}

function padTo(arr: number[], length: number) {
  const out = new Float32Array(length * 3)
  const count = arr.length / 3
  if (count === 0) return out
  if (count === 1) {
    for (let i = 0; i < length; i++) {
      out[i * 3] = arr[0]
      out[i * 3 + 1] = arr[1]
      out[i * 3 + 2] = arr[2]
    }
    return out
  }
  for (let i = 0; i < length; i++) {
    const src = Math.min(count - 1, Math.round((i / (length - 1)) * (count - 1)))
    out[i * 3] = arr[src * 3]
    out[i * 3 + 1] = arr[src * 3 + 1]
    out[i * 3 + 2] = arr[src * 3 + 2]
  }
  return out
}

function Ribbon({ lower, upper, reduced }: { lower: Float32Array; upper: Float32Array; reduced: boolean }) {
  const target = useMemo(() => {
    const n = lower.length / 3
    const out = new Float32Array(n * 2 * 3)
    for (let i = 0; i < n; i++) {
      out.set([lower[i * 3], lower[i * 3 + 1], lower[i * 3 + 2]], i * 6)
      out.set([upper[i * 3], upper[i * 3 + 1], upper[i * 3 + 2]], i * 6 + 3)
    }
    return out
  }, [lower, upper])
  const geometry = useAnimatedLine(target, reduced)
  useEffect(() => {
    const n = target.length / 6
    const idx: number[] = []
    for (let i = 0; i < n - 1; i++) {
      const a = i * 2
      idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2)
    }
    geometry.setIndex(idx)
  }, [geometry, target.length])
  return (
    <mesh geometry={geometry}>
      <meshBasicMaterial color="#42E8DC" transparent opacity={0.14} side={THREE.DoubleSide} depthWrite={false} />
    </mesh>
  )
}

function AnimatedLine({ target, color, reduced }: { target: Float32Array; color: string; reduced: boolean }) {
  const geometry = useAnimatedLine(target, reduced)
  const line = useMemo(() => new THREE.Line(geometry, new THREE.LineBasicMaterial({ color })), [geometry, color])
  return <primitive object={line} />
}

function Graph({ points, reduced }: { points: ForecastPoint[]; reduced: boolean }) {
  const max = Math.max(1, ...points.map((p) => p.upper ?? p.historical ?? 0)) * 1.1
  const hist = useMemo(() => padTo(buildLine(points, 'historical', max, -0.4), SAMPLES), [points, max])
  const pred = useMemo(() => padTo(buildLine(points, 'predicted', max, 0.4), SAMPLES), [points, max])
  const lower = useMemo(() => padTo(buildLine(points, 'lower', max, 0.4), SAMPLES), [points, max])
  const upper = useMemo(() => padTo(buildLine(points, 'upper', max, 0.4), SAMPLES), [points, max])
  const todayIdx = points.findIndex((p) => p.day === 0)
  const denom = Math.max(1, points.length - 1)
  const todayX = points.length > 1 && todayIdx >= 0 ? ((todayIdx - 1) / denom) * WIDTH - WIDTH / 2 : 0

  const bars = useMemo(
    () =>
      points
        .map((p, i) => ({ v: p.historical, x: (i / denom) * WIDTH - WIDTH / 2 }))
        .filter((b) => b.v !== undefined) as { v: number; x: number }[],
    [points, denom],
  )

  return (
    <group position={[0, -1.2, 0]}>
      <gridHelper args={[WIDTH + 0.6, 16, '#1e2e45', '#152238']} position={[0, 0, 0]} scale={[1, 1, 0.35]} />
      {[0.25, 0.5, 0.75, 1].map((f) => (
        <mesh key={f} position={[0, f * HEIGHT, -0.9]}>
          <planeGeometry args={[WIDTH, 0.005]} />
          <meshBasicMaterial color="#1e2e45" />
        </mesh>
      ))}
      {bars.map((b, i) => (
        <mesh key={i} position={[b.x, ((b.v / max) * HEIGHT) / 2, -0.4]}>
          <boxGeometry args={[0.05, (b.v / max) * HEIGHT, 0.05]} />
          <meshBasicMaterial color="#78B6E5" transparent opacity={0.22} />
        </mesh>
      ))}
      <AnimatedLine target={hist} color="#78B6E5" reduced={reduced} />
      <Ribbon lower={lower} upper={upper} reduced={reduced} />
      <AnimatedLine target={pred} color="#42E8DC" reduced={reduced} />
      <mesh position={[todayX, HEIGHT / 2, 0]}>
        <boxGeometry args={[0.01, HEIGHT, 1.2]} />
        <meshBasicMaterial color="#F5A623" transparent opacity={0.35} />
      </mesh>
      <Html position={[todayX, HEIGHT + 0.25, 0]} center zIndexRange={[10, 0]}>
        <span className="pointer-events-none whitespace-nowrap font-heading text-[10px] uppercase tracking-[0.18em] text-amber">Today</span>
      </Html>
      <Html position={[-WIDTH / 2 + 0.6, HEIGHT + 0.25, -0.4]} center zIndexRange={[10, 0]}>
        <span className="pointer-events-none whitespace-nowrap font-heading text-[10px] uppercase tracking-[0.18em] text-ice">Historical</span>
      </Html>
      <Html position={[WIDTH / 2 - 0.6, HEIGHT + 0.25, 0.4]} center zIndexRange={[10, 0]}>
        <span className="pointer-events-none whitespace-nowrap font-heading text-[10px] uppercase tracking-[0.18em] text-cyan">Predicted ± CI</span>
      </Html>
    </group>
  )
}

export default function ForecastScene({ points, active, reduced }: { points: ForecastPoint[]; active: boolean; reduced: boolean }) {
  if (points.length < 2) {
    return null
  }
  return (
    <Canvas frameloop={active ? 'always' : 'never'} dpr={[1, 1.75]} camera={{ position: [1.5, 2.2, 6.6], fov: 42 }} gl={{ alpha: true, antialias: true }}>
      <ambientLight intensity={0.6} />
      <Graph points={points} reduced={reduced} />
      <OrbitControls enablePan={false} enableZoom={false} minPolarAngle={Math.PI / 3.2} maxPolarAngle={Math.PI / 2.1} minAzimuthAngle={-0.7} maxAzimuthAngle={0.7} enableDamping />
    </Canvas>
  )
}

export { resample }

'use client'

import * as React from 'react'
import * as ReactDOM from 'react-dom/client'
import { useFrame, useThree, type ThreeElements } from '@react-three/fiber'
import {
  Matrix4,
  OrthographicCamera,
  PerspectiveCamera,
  Vector3,
  type Camera,
  type Group,
  type Object3D,
} from 'three'

const v1 = new Vector3()
const v2 = new Vector3()
const v3 = new Vector3()

function defaultCalculatePosition(el: Object3D, camera: Camera, size: { width: number; height: number }): [number, number] {
  const objectPos = v1.setFromMatrixPosition(el.matrixWorld)
  objectPos.project(camera)
  const widthHalf = size.width / 2
  const heightHalf = size.height / 2
  return [objectPos.x * widthHalf + widthHalf, -(objectPos.y * heightHalf) + heightHalf]
}

function isObjectBehindCamera(el: Object3D, camera: Camera): boolean {
  const objectPos = v1.setFromMatrixPosition(el.matrixWorld)
  const cameraPos = v2.setFromMatrixPosition(camera.matrixWorld)
  const deltaCamObj = objectPos.sub(cameraPos)
  const camDir = camera.getWorldDirection(v3)
  return deltaCamObj.angleTo(camDir) > Math.PI / 2
}

function objectScale(el: Object3D, camera: Camera): number {
  if (camera instanceof OrthographicCamera) {
    return camera.zoom
  }
  if (camera instanceof PerspectiveCamera) {
    const objectPos = v1.setFromMatrixPosition(el.matrixWorld)
    const cameraPos = v2.setFromMatrixPosition(camera.matrixWorld)
    const vFOV = (camera.fov * Math.PI) / 180
    const dist = objectPos.distanceTo(cameraPos)
    const scaleFOV = 2 * Math.tan(vFOV / 2) * dist
    return scaleFOV > 0 ? 1 / scaleFOV : 1
  }
  return 1
}

function objectZIndex(el: Object3D, camera: Camera, zIndexRange: number[]): number | undefined {
  if (camera instanceof PerspectiveCamera || camera instanceof OrthographicCamera) {
    const objectPos = v1.setFromMatrixPosition(el.matrixWorld)
    const cameraPos = v2.setFromMatrixPosition(camera.matrixWorld)
    const dist = objectPos.distanceTo(cameraPos)
    const A = (zIndexRange[1] - zIndexRange[0]) / (camera.far - camera.near)
    const B = zIndexRange[1] - A * camera.far
    return Math.round(A * dist + B)
  }
  return undefined
}

const epsilon = (value: number) => (Math.abs(value) < 1e-10 ? 0 : value)

function getCSSMatrix(matrix: Matrix4, multipliers: number[], prepend = ''): string {
  let matrix3d = 'matrix3d('
  for (let i = 0; i !== 16; i++) {
    matrix3d += epsilon(multipliers[i] * matrix.elements[i]) + (i !== 15 ? ',' : ')')
  }
  return prepend + matrix3d
}

const getCameraCSSMatrix = ((multipliers: number[]) => (matrix: Matrix4) => getCSSMatrix(matrix, multipliers))([
  1, -1, 1, 1, 1, -1, 1, 1, 1, -1, 1, 1, 1, -1, 1, 1,
])

const getObjectCSSMatrix = ((scaleMultipliers: (f: number) => number[]) => (matrix: Matrix4, factor: number) =>
  getCSSMatrix(matrix, scaleMultipliers(factor), 'translate(-50%,-50%)'))((f) => [
  1 / f,
  1 / f,
  1 / f,
  1,
  -1 / f,
  -1 / f,
  -1 / f,
  -1,
  1 / f,
  1 / f,
  1 / f,
  1,
  1,
  1,
  1,
  1,
])

export type SceneHtmlProps = Omit<ThreeElements['group'], 'ref'> & {
  children?: React.ReactNode
  style?: React.CSSProperties
  className?: string
  wrapperClass?: string
  prepend?: boolean
  center?: boolean
  fullscreen?: boolean
  eps?: number
  portal?: React.RefObject<HTMLElement | null>
  distanceFactor?: number
  sprite?: boolean
  transform?: boolean
  zIndexRange?: [number, number]
  as?: keyof HTMLElementTagNameMap
  pointerEvents?: React.CSSProperties['pointerEvents']
}

/**
 * React 19-safe drop-in replacement for @react-three/drei's <Html> overlay.
 * Defers ReactDOM root unmounting outside active render/commit stacks and guards
 * DOM node removal so unmounting a Canvas or toggling overlays never throws
 * removeChild NotFoundError or synchronous root unmount errors.
 */
export const SceneHtml = React.forwardRef<HTMLDivElement, SceneHtmlProps>(function SceneHtml(
  {
    children,
    eps = 0.001,
    style,
    className,
    prepend,
    center,
    fullscreen,
    portal,
    distanceFactor,
    sprite = false,
    transform = false,
    zIndexRange = [16777271, 0],
    as = 'div',
    wrapperClass,
    pointerEvents = 'auto',
    ...props
  },
  ref,
) {
  const { gl, camera, scene, size, events } = useThree()
  const elRef = React.useRef<HTMLElement | null>(null)
  const rootRef = React.useRef<ReactDOM.Root | null>(null)
  const group = React.useRef<Group>(null)
  const oldZoom = React.useRef(0)
  const oldPosition = React.useRef<[number, number]>([0, 0])
  const transformOuterRef = React.useRef<HTMLDivElement>(null)
  const transformInnerRef = React.useRef<HTMLDivElement>(null)
  const visible = React.useRef(true)

  const target = (portal?.current || (events.connected as HTMLElement | null) || (gl.domElement.parentNode as HTMLElement | null)) ?? null

  const styles = React.useMemo<React.CSSProperties>(() => {
    if (transform) {
      return {
        position: 'absolute',
        top: 0,
        left: 0,
        width: size.width,
        height: size.height,
        transformStyle: 'preserve-3d',
        pointerEvents: 'none',
      }
    }
    return {
      position: 'absolute',
      transform: center ? 'translate3d(-50%,-50%,0)' : 'none',
      ...(fullscreen && {
        top: -size.height / 2,
        left: -size.width / 2,
        width: size.width,
        height: size.height,
      }),
      ...style,
    }
  }, [style, center, fullscreen, size, transform])

  const transformInnerStyles = React.useMemo<React.CSSProperties>(
    () => ({
      position: 'absolute',
      pointerEvents,
    }),
    [pointerEvents],
  )

  React.useEffect(() => {
    if (!group.current || !target) return

    // Allocate a fresh container element per effect mount so ReactDOM.createRoot
    // is never called twice on the same DOM node (including under React Strict Mode).
    const el = document.createElement(as)
    const currentRoot = ReactDOM.createRoot(el)
    elRef.current = el
    rootRef.current = currentRoot
    visible.current = true
    oldZoom.current = 0
    oldPosition.current = [0, 0]

    scene.updateMatrixWorld()
    if (transform) {
      el.style.cssText = 'position:absolute;top:0;left:0;pointer-events:none;overflow:hidden;'
    } else {
      const vec = defaultCalculatePosition(group.current, camera, size)
      el.style.cssText = `position:absolute;top:0;left:0;transform:translate3d(${vec[0]}px,${vec[1]}px,0);transform-origin:0 0;`
    }

    if (wrapperClass) {
      el.className = wrapperClass
    }

    if (prepend) target.prepend(el)
    else target.appendChild(el)

    let cleanedUp = false
    return () => {
      if (cleanedUp) return
      cleanedUp = true
      if (rootRef.current === currentRoot) {
        rootRef.current = null
      }
      if (elRef.current === el) {
        elRef.current = null
      }
      if (el.parentNode) {
        el.parentNode.removeChild(el)
      }
      // Defer root.unmount() out of any active R3F fiber commit on this private container
      setTimeout(() => {
        currentRoot.unmount()
      }, 0)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [target, transform, as, prepend])

  React.useEffect(() => {
    if (elRef.current) {
      elRef.current.className = wrapperClass ?? ''
    }
  }, [wrapperClass])

  React.useEffect(() => {
    const activeRoot = rootRef.current
    if (!activeRoot) return
    if (transform) {
      activeRoot.render(
        <div ref={transformOuterRef} style={styles}>
          <div ref={transformInnerRef} style={transformInnerStyles}>
            <div ref={ref} className={className} style={style}>
              {children}
            </div>
          </div>
        </div>,
      )
    } else {
      activeRoot.render(
        <div ref={ref} style={styles} className={className}>
          {children}
        </div>,
      )
    }
  })

  useFrame(() => {
    const el = elRef.current
    if (!group.current || !el) return
    camera.updateMatrixWorld()
    group.current.updateWorldMatrix(true, false)
    const vec = transform ? oldPosition.current : defaultCalculatePosition(group.current, camera, size)
    if (
      transform ||
      Math.abs(oldZoom.current - camera.zoom) > eps ||
      Math.abs(oldPosition.current[0] - vec[0]) > eps ||
      Math.abs(oldPosition.current[1] - vec[1]) > eps
    ) {
      const behind = isObjectBehindCamera(group.current, camera)
      const nextVisible = !behind
      if (visible.current !== nextVisible) {
        visible.current = nextVisible
        el.style.display = nextVisible ? 'block' : 'none'
      }
      const z = objectZIndex(group.current, camera, zIndexRange)
      if (z !== undefined) {
        el.style.zIndex = `${z}`
      }
      if (transform) {
        const [widthHalf, heightHalf] = [size.width / 2, size.height / 2]
        const fov = camera.projectionMatrix.elements[5] * heightHalf
        const isOrtho = camera instanceof OrthographicCamera
        const cameraMatrix = getCameraCSSMatrix(camera.matrixWorldInverse)
        const cameraTransform = isOrtho
          ? `scale(${fov})translate(${epsilon(-(camera.right + camera.left) / 2)}px,${epsilon((camera.top + camera.bottom) / 2)}px)`
          : `translateZ(${fov}px)`
        let matrix = group.current.matrixWorld
        if (sprite) {
          matrix = camera.matrixWorldInverse.clone().transpose().copyPosition(matrix).scale(group.current.scale)
          matrix.elements[3] = matrix.elements[7] = matrix.elements[11] = 0
          matrix.elements[15] = 1
        }
        el.style.width = `${size.width}px`
        el.style.height = `${size.height}px`
        el.style.perspective = isOrtho ? '' : `${fov}px`
        if (transformOuterRef.current && transformInnerRef.current) {
          transformOuterRef.current.style.transform = `${cameraTransform}${cameraMatrix}translate(${widthHalf}px,${heightHalf}px)`
          transformInnerRef.current.style.transform = getObjectCSSMatrix(matrix, 1 / ((distanceFactor || 10) / 400))
        }
      } else {
        const scale = distanceFactor === undefined ? 1 : objectScale(group.current, camera) * distanceFactor
        el.style.transform = `translate3d(${vec[0]}px,${vec[1]}px,0) scale(${scale})`
      }
      oldPosition.current = vec
      oldZoom.current = camera.zoom
    }
  })

  return <group {...props} ref={group} />
})

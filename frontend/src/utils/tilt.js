/**
 * 轻量 3D 倾斜指令：鼠标移动时让玻璃卡片产生透视与高光。
 * 支持 reduced motion；触屏设备自动跳过。
 */
export default {
  mounted(el, binding) {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    if (window.matchMedia('(hover: none)').matches) return

    const max = Number(binding.value?.max || 6)
    const scale = Number(binding.value?.scale || 1.006)
    let frame = 0

    const reset = () => {
      cancelAnimationFrame(frame)
      el.style.transform = ''
      el.style.setProperty('--tilt-x', '50%')
      el.style.setProperty('--tilt-y', '0%')
    }

    const move = (event) => {
      const rect = el.getBoundingClientRect()
      const px = (event.clientX - rect.left) / rect.width
      const py = (event.clientY - rect.top) / rect.height
      const rotateY = (px - 0.5) * max * 2
      const rotateX = (0.5 - py) * max * 2
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(() => {
        el.style.transform = `perspective(1000px) rotateX(${rotateX.toFixed(2)}deg) rotateY(${rotateY.toFixed(2)}deg) scale3d(${scale}, ${scale}, ${scale})`
        el.style.setProperty('--tilt-x', `${(px * 100).toFixed(1)}%`)
        el.style.setProperty('--tilt-y', `${(py * 100).toFixed(1)}%`)
      })
    }

    el.__tiltMove = move
    el.__tiltReset = reset
    el.addEventListener('pointermove', move, { passive: true })
    el.addEventListener('pointerleave', reset)
  },
  unmounted(el) {
    if (el.__tiltMove) el.removeEventListener('pointermove', el.__tiltMove)
    if (el.__tiltReset) el.removeEventListener('pointerleave', el.__tiltReset)
    delete el.__tiltMove
    delete el.__tiltReset
  }
}

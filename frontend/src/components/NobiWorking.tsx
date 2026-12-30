import { useEffect, useRef } from 'react'

type Props = { className?: string; variant?: 'questionnaire' | 'result' | 'effect' | 'letter' }

// Predecode each pose once. Hold the resting pose, play the gesture, then
// ease back to rest. Updating the two layers doesn't rerender the page.
export function NobiWorking({ className = '', variant = 'questionnaire' }: Props) {
  const ref = useRef<HTMLDivElement>(null)
  const folder = '/nobi/' + variant + '-frames/'
  useEffect(() => {
    const root = ref.current!
    const [back, front] = root.querySelectorAll('img')
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)')
    let cancelled = false,
      timer = 0,
      ready = false,
      visible = true
    let pos = 0
    const poses = [1, 2, 3, 4, 5, 6, 7, 8, 7, 6, 5, 4, 3, 2]
    const durations = [1250, 145, 110, 95, 95, 110, 140, 480, 150, 110, 95, 95, 110, 155]
    const frames = Array.from({ length: 8 }, (_, i) => {
      const image = new Image()
      image.src = folder + 'frame-' + (i + 1) + '.png'
      return image
    })
    function tick() {
      back.src = front.src
      back.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 75, fill: 'forwards' })
      pos = (pos + 1) % poses.length
      front.src = frames[poses[pos] - 1].src
      front.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 75, easing: 'ease-in-out' })
      timer = window.setTimeout(tick, durations[pos])
    }
    function sync() {
      window.clearTimeout(timer)
      if (ready && !cancelled && visible && !document.hidden && !reduce.matches)
        timer = window.setTimeout(tick, durations[pos])
    }
    const observer = new IntersectionObserver((entries) => {
      visible = entries[0].isIntersecting
      sync()
    })
    observer.observe(root)
    Promise.all(frames.map((f) => f.decode()))
      .then(() => {
        ready = true
        sync()
      })
      .catch(() => {})
    reduce.addEventListener('change', sync)
    document.addEventListener('visibilitychange', sync)
    return () => {
      cancelled = true
      clearTimeout(timer)
      observer.disconnect()
      reduce.removeEventListener('change', sync)
      document.removeEventListener('visibilitychange', sync)
    }
  }, [folder])
  return (
    <div ref={ref} className={'nobi-working ' + className} role="img" aria-label="Nobi">
      <img className="nobi-working-frame" src={folder + 'frame-1.png'} alt="" />
      <img className="nobi-working-frame absolute inset-0" src={folder + 'frame-1.png'} alt="" />
    </div>
  )
}

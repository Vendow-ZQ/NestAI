import { useEffect, useState, type ImgHTMLAttributes } from 'react'
import { apiUrl, authFetch } from '@/lib/api'

// Never send the session credential to a URL supplied in a plan or profile.
export function SessionImage({ src, ...props }: ImgHTMLAttributes<HTMLImageElement>) {
  const [loaded, setLoaded] = useState<{ path: string; url: string }>()
  const path = src ? new URL(src, window.location.origin).pathname : ''
  const privateImage = path.startsWith('/uploads/') || path.startsWith('/api/feed-image/')
  useEffect(() => {
    if (!privateImage) return
    const controller = new AbortController()
    let url = ''
    authFetch(apiUrl(path), { signal: controller.signal })
      .then(res => {
        if (!res.ok) throw new Error('Image unavailable')
        return res.blob()
      })
      .then(blob => {
        if (controller.signal.aborted) return
        url = URL.createObjectURL(blob)
        setLoaded({ path, url })
      })
      .catch(() => {})
    return () => {
      controller.abort()
      if (url) URL.revokeObjectURL(url)
    }
  }, [path, privateImage])
  return <img {...props} src={privateImage ? (loaded?.path === path ? loaded.url : undefined) : src} />
}

import { useNavigate, useLocation } from 'react-router-dom'
import { Sprout, Compass, User } from 'lucide-react'
import { useI18n } from '@/lib/i18n'

const tabs = [
  { key: 'grow' as const, labelKey: 'tabGrow' as const, icon: Sprout, path: '/grow' },
  { key: 'next' as const, labelKey: 'tabNext' as const, icon: Compass, path: '/next' },
  { key: 'me' as const, labelKey: 'tabMe' as const, icon: User, path: '/me' },
]

export function CustomTabBar() {
  const navigate = useNavigate()
  const location = useLocation()
  const { t } = useI18n()

  const currentPath = location.pathname
  const current = tabs.find((t) => t.path === currentPath)?.key

  const handleTab = (path: string) => {
    navigate(path + (import.meta.env.DEV && location.search === '?demo=1' ? '?demo=1' : ''))
  }

  return (
    <nav className="journal-tabs">
      {tabs.map(({ key, path, icon: Icon, labelKey }) => (
        <button
          key={key}
          aria-current={current === key ? 'page' : undefined}
          onClick={() => handleTab(path)}
        >
          <Icon size={21} strokeWidth={1.8} />
          {t(labelKey)}
        </button>
      ))}
    </nav>
  )
}

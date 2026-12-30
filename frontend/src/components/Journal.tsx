import type { ReactNode } from 'react'
import type { JournalState } from '@/lib/journal'
import { useUserStore } from '@/stores/user-store'
import { ChevronLeft, RotateCcw } from 'lucide-react'

export function Journal({
  j,
  title,
  intro,
  onBack,
  children,
}: {
  j: JournalState
  title: string
  intro?: ReactNode
  onBack?: () => void
  children: ReactNode
}) {
  const { demo, t, loading, error, reload, navigate, reset } = j
  const user = useUserStore((s) => s.currentUser)
  return (
    <main className="journal">
      <header>
        {onBack ? (
          <button className="link" onClick={onBack} aria-label={t('返回下一步列表', 'Back to Next')}>
            <ChevronLeft size={19} />
            {title}
          </button>
        ) : (
          <h1>{title}</h1>
        )}
        {demo && <span className="tag">{t('体验样例', 'Demo')}</span>}
      </header>
      {intro}
      {error ? (
        <div className="sheet" role="alert">
          {t('这次没能同步。请重新读取后再试。', 'Couldn’t sync. Reload and try again.')}
          <button className="link" onClick={reload}>
            {t('重新读取', 'Reload')}
          </button>
        </div>
      ) : loading ? (
        <p role="status">
          {intro ? t('加载动态…', 'Loading posts…') : t('翻开小本子…', 'Opening your notebook…')}
        </p>
      ) : (
        children
      )}
      {demo && (
        <footer>
          <button onClick={reset}>
            <RotateCcw size={14} />
            {t('重置样例', 'Reset demo')}
          </button>
          <button onClick={() => navigate(user ? '/grow' : '/login')}>
            {t('退出样例', 'Exit demo')}
          </button>
        </footer>
      )}
    </main>
  )
}

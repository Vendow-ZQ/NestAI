import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { api, type Notebook, type SessionListData, type NextActionData } from './api'
import { useI18n } from './i18n'
import { useUserStore } from '@/stores/user-store'

const empty: Notebook = { revision: 0, notes: [], paused: false, attempts: {} }
const demoKey = 'nestai.story.v1'
export const today = () => new Date().toLocaleDateString('sv-SE')
type Copy = (zh: string, en: string) => string

function story(t: Copy) {
  const action: NextActionData = {
    id: 'desk',
    sceneId: 'desk',
    spaceName: t('书桌旁', 'My desk'),
    sessionId: 'desk',
    title: t('给睡前的几行字留个位置', 'A little room to write tonight'),
    previewImage: '/desk-story.svg',
    firstStep: t(
      '把键盘往里推一点，试试能不能摊开笔记本。',
      'Slide the keyboard back and see if your notebook fits.',
    ),
    lifestyleGoal: '',
    estimatedTime: '',
    costRange: '',
    completed: false,
    interventionId: 'desk',
    level: 'low_budget',
  }
  const saved = sessionStorage.getItem(demoKey)
  const book: Notebook = saved
    ? JSON.parse(saved)
    : {
        ...empty,
        notes: [
          {
            kind: 'keep',
            text: t('小熊要放在抬头能看见的地方。', 'Keep the bear where I can see it.'),
            scope: 'desk',
          },
          {
            kind: 'daily',
            text: t('睡前喜欢在这里写几行字。', 'I like to write here before bed.'),
            scope: '',
          },
        ],
        attempts: { desk: { stage: 'trying', step: 0, asked: false, day: '2000-01-01' } },
      }
  return { action, book }
}

export function useJournal(mode: 'feed' | 'full' = 'full') {
  const { language } = useI18n()
  const t: Copy = (zh, en) => (language === 'zh' ? zh : en)
  const navigate = useNavigate()
  const { search } = useLocation()
  const demo = import.meta.env.DEV && search === '?demo=1'
  const user = useUserStore((s) => s.currentUser)
  const uid = user?.id || ''
  const [list, setList] = useState<SessionListData>({ sessions: [], feed: [], nextActions: [] })
  const [book, setBook] = useState<Notebook>(empty)
  const [loading, load] = useState(true)
  const [error, fail] = useState(false)
  const [busy, setBusy] = useState(false)
  const locked = useRef(false)
  const [retry, setRetry] = useState(0)
  const reload = () => setRetry((n) => n + 1)
  useEffect(() => {
    let active = true
    load(true)
    fail(false)
    async function fetchData() {
      if (demo) {
        const { action, book } = story(t)
        setBook(book)
        setList({ sessions: [], feed: [], nextActions: [action] })
      } else {
        const [data, notes] = await Promise.all([
          api.listSessions(uid),
          mode === 'feed' ? empty : api.getLongTermMemory(uid),
        ])
        if (!active) return
        if (!Array.isArray(notes.notes)) throw new Error('Notebook unavailable')
        setList(data)
        setBook(notes)
      }
    }
    fetchData()
      .catch(() => active && fail(true))
      .finally(() => active && load(false))
    return () => {
      active = false
    }
  }, [uid, demo, retry, language, mode])
  async function save(changes: Partial<Notebook>) {
    if (locked.current || loading || error) return false
    locked.current = true
    setBusy(true)
    try {
      const next = { ...book, ...changes }
      if (demo) sessionStorage.setItem(demoKey, JSON.stringify(next))
      setBook(demo ? next : await api.saveBook(next))
      return true
    } catch {
      fail(true)
      return false
    } finally {
      locked.current = false
      setBusy(false)
    }
  }
  const name = demo ? t('小禾', 'River') : user?.displayName
  const reset = () => {
    sessionStorage.removeItem(demoKey)
    reload()
  }
  return {
    demo,
    uid,
    name,
    list,
    book,
    save,
    t,
    loading,
    busy,
    error,
    reload,
    navigate,
    reset,
  }
}
export type JournalState = ReturnType<typeof useJournal>

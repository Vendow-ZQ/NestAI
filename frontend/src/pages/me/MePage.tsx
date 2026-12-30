import { useState } from 'react'
import { Pencil, Plus, Settings2 } from 'lucide-react'
import { SessionImage } from '@/components/SessionImage'
import { Journal } from '@/components/Journal'
import { NobiWorking } from '@/components/NobiWorking'
import { api, type Note } from '@/lib/api'
import { useJournal } from '@/lib/journal'
import { useUserStore } from '@/stores/user-store'

export default function MePage() {
  const j = useJournal()
  const { uid, name, t, demo, list, book, save, busy, navigate } = j
  const key = 'nestai.spaceName.' + uid
  const [custom, rename] = useState(localStorage.getItem(key))
  const space = demo ? t('书桌旁', 'My desk') : custom || t('我的空间', 'My space')
  const [editing, edit] = useState(false)
  const [all, expand] = useState(false)
  const [draft, set] = useState<Note & { index: number }>()
  const kinds = {
    daily: t('你的日常', 'Your routine'),
    keep: t('想保留的东西', 'Things to keep'),
    works: t('试过的办法', 'Things you tried'),
  }
  const spaces = new Map(list.sessions.map((s) => [s.spaceId, space + ' · ' + s.createdAt.slice(0, 10)]))
  if (demo) spaces.set('desk', space)
  const letters = list.sessions.filter((s) => s.letter)
  async function forget(i?: number) {
    if (
      !confirm(
        i === undefined
          ? t(
              '忘掉全部偏好？原来的照片和信仍会保留。',
              'Forget all preferences? Photos and letters will stay.',
            )
          : t('忘掉这条记忆？', 'Forget this memory?'),
      )
    )
      return
    if (await save({ notes: i === undefined ? [] : book.notes.filter((_, n) => n !== i) }))
      set(undefined)
  }
  return (
    <Journal j={j} title={t('我的', 'Me')}>
      <div className="intro">
        <div>
          <h2>{t('Nobi 记得', 'Nobi remembers')}</h2>
          <p className="sub">
            {name} · {space}
          </p>
        </div>
        <NobiWorking className="writing" variant="letter" />
      </div>
      <article className="sheet">
        {book.paused && (
          <p>
            {t(
              '记忆已暂停。之前的偏好不会用于新建议。',
              'Memory paused. New suggestions won’t use these notes.',
            )}
          </p>
        )}
        {!book.notes.length && !book.paused && !draft && (
          <p>{t('我们刚认识。你想让我记住什么？', 'What would you like me to remember?')}</p>
        )}
        {book.notes.slice(0, all ? undefined : 3).map((n, i) => (
          <div className="memory" key={i}>
            <small>{kinds[n.kind]}</small>
            <p>{n.text}</p>
            <div className="line">
              <small>
                {t('你告诉我的', 'From you')} ·{' '}
                {n.scope
                  ? spaces.get(n.scope) || t('仅原空间', 'Original space')
                  : t('所有空间', 'All spaces')}
              </small>
              <button className="link" onClick={() => set({ ...n, index: i })}>
                {t('改一改', 'Edit')}
              </button>
            </div>
          </div>
        ))}
        {book.notes.length > 3 && (
          <button className="link" onClick={() => expand(!all)}>
            {all ? t('收起', 'Less') : t('查看全部', 'View all')}
          </button>
        )}
        {draft ? (
          <form
            key={draft.index}
            onSubmit={async (e) => {
              e.preventDefault()
              const notes = [...book.notes]
              const note = { text: draft.text.trim(), kind: draft.kind, scope: draft.scope }
              if (!note.text) return
              if (draft.index < 0) notes.unshift(note)
              else notes[draft.index] = note
              if (await save({ notes })) set(undefined)
            }}
          >
            <label>
              {t('记在哪一页？', 'Which page?')}
              <select
                value={draft.kind}
                onChange={(e) => set({ ...draft, kind: e.target.value as Note['kind'] })}
              >
                {Object.entries(kinds).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
            <label>
              {t('让 Nobi 记住', 'Remember')}
              <textarea
                autoFocus
                required
                maxLength={160}
                value={draft.text}
                onChange={(e) => set({ ...draft, text: e.target.value })}
              />
            </label>
            <label>
              {t('用在哪儿？', 'Use for')}
              <select value={draft.scope} onChange={(e) => set({ ...draft, scope: e.target.value })}>
                <option value="">{t('所有空间', 'All spaces')}</option>
                {Array.from(spaces, ([id, label]) => (
                  <option key={id} value={id}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            <small>
              {demo
                ? t('仅在本页签体验，不会写入个人档案。', 'Only for this demo tab.')
                : t('未暂停时，相关建议会参考这条记忆。', 'Used for suggestions unless paused.')}
            </small>
            <button disabled={busy || !draft.text.trim()} className="primary">
              {t('记住', 'Save')}
            </button>
            <button type="button" className="link" onClick={() => set(undefined)}>
              {t('取消', 'Cancel')}
            </button>
            {draft.index >= 0 && (
              <button className="link" type="button" onClick={() => forget(draft.index)}>
                {t('忘掉这条', 'Forget this')}
              </button>
            )}
          </form>
        ) : (
          !book.paused && (
            <button
              className="link"
              onClick={() => set({ text: '', index: -1, scope: '', kind: 'daily' })}
            >
              <Plus size={16} />
              {t('告诉 Nobi', 'Tell Nobi')}
            </button>
          )
        )}
      </article>
      {demo && (
        <aside className="letter">
          <b>{t('写给小禾', 'Dear River')}</b>
          <p>
            {t(
              '睡前的几行字，不必写得很长。能有个地方，让你随时摊开本子就好。',
              'Even a few words count. I hope there’s always room to open your notebook.',
            )}
          </p>
          <i>Nobi</i>
        </aside>
      )}
      {letters.map((s) => (
        <button
          className="letter wide"
          key={s.sessionId}
          onClick={() => navigate('/letter?sessionId=' + s.sessionId)}
        >
          {t('给你的信', 'A letter for you')} · {s.updatedAt.slice(0, 10)}
        </button>
      ))}
      {list.sessions.length > 0 && (
        <details>
          <summary>{t('空间记录', 'Space history')}</summary>
          {list.sessions.map((s) => {
            const photo = s.spaceAnalysis.images?.[0]
            const plan = s.interventionPlan && Object.keys(s.interventionPlan).length
            const route = plan
              ? '/result?'
              : s.spaceAnalysis.questions?.length
                ? '/chat?'
                : '/generating?type=space&'
            return (
              <button
                key={s.sessionId}
                className="line py-2"
                onClick={() => j.navigate(route + 'sessionId=' + encodeURIComponent(s.sessionId))}
              >
                {photo && (
                  <SessionImage src={photo} className="w-14 h-14 rounded-xl object-cover" alt="" />
                )}
                <span className="flex-1">
                  {s.createdAt.slice(0, 10)} ·{' '}
                  {plan ? t('查看方案', 'View plan') : t('继续分析', 'Continue')}
                </span>
                →
              </button>
            )
          })}
        </details>
      )}
      <details>
        <summary>
          <Settings2 size={16} />
          {t('设置与隐私', 'Settings & privacy')}
        </summary>
        <button
          className="line"
          disabled={busy}
          onClick={async () => {
            if (await save({ paused: !book.paused })) set(undefined)
          }}
        >
          {book.paused ? t('恢复记忆', 'Resume memory') : t('暂停记忆', 'Pause memory')}
        </button>
        {book.notes.length > 0 && (
          <button className="line" onClick={() => forget()}>
            {t('清空记忆', 'Forget all preferences')}
          </button>
        )}
        {!demo && (
          <>
            {editing ? (
              <form
                onSubmit={(e) => {
                  e.preventDefault()
                  const value = (new FormData(e.currentTarget).get('space') as string).trim()
                  localStorage.setItem(key, value)
                  rename(value)
                  edit(false)
                }}
              >
                <input
                  aria-label={t('空间名称', 'Space name')}
                  name="space"
                  autoFocus
                  defaultValue={space}
                  maxLength={32}
                />
                <button className="link">{t('保存', 'Save')}</button>
              </form>
            ) : (
              <button className="line" onClick={() => edit(true)}>
                {space}
                <Pencil size={16} />
              </button>
            )}
            <button
              className="line"
              onClick={async () => {
                try {
                  await api.logout()
                } finally {
                  useUserStore.getState().clearCurrentUser()
                  window.location.replace('/login')
                }
              }}
            >
              {t('退出登录', 'Sign out')}
            </button>
          </>
        )}
      </details>
    </Journal>
  )
}

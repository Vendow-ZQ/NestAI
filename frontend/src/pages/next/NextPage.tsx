import { useState } from 'react'
import { useLocation } from 'react-router-dom'
import { ChevronRight, Clock3, Trash2, Check } from 'lucide-react'
import { Journal } from '@/components/Journal'
import { SessionImage } from '@/components/SessionImage'
import { api, getPlanItem, type NextActionData } from '@/lib/api'
import { today, useJournal, type JournalState } from '@/lib/journal'

function Action({
  j,
  item,
  detail = false,
}: {
  j: JournalState
  item: NextActionData
  detail?: boolean
}) {
  const { t, book, list, demo, navigate } = j
  const [feedback, show] = useState(false)
  const [choice, choose] = useState<typeof stage>()
  const [withLetter, setWithLetter] = useState(false)
  const [remember, setRemember] = useState(false)
  const [selectedStep, setSelectedStep] = useState<number>()
  const [error, fail] = useState(false)
  const session = list.sessions.find((s) => s.sessionId === item.sessionId)
  const plan = getPlanItem(session?.interventionPlan, item.level)
  const attempt = book.attempts[item.id]
  const stage =
    attempt?.stage ?? (item.completed ? 'helped' : item.progress === 'partial' ? 'partial' : undefined)
  const legacy = item.firstStep === '先确定最常用的一个区域' && item.title === '标准预算升级'
  const trying = stage === 'trying'
  const checkIn = trying && attempt && !attempt.asked && attempt.day < today()
  const steps = demo
    ? [
        item.firstStep,
        t(
          '把笔记本横放在桌沿，试写一行，看看手腕舒服吗？',
          'Turn the notebook sideways and try writing a line.',
        ),
      ]
    : Array.from(
        new Set((plan?.firstSteps?.length ? plan.firstSteps : [item.firstStep]).filter(Boolean)),
      )
  const index = selectedStep ?? (attempt?.step !== undefined && steps[attempt.step] ? attempt.step : 0)
  const step = steps[index] || steps[0]
  const details = '?sessionId=' + item.sessionId + '&level=' + item.level
  const statuses = {
    trying: t('正在试', 'Trying'),
    later: t('以后再试', 'Later'),
    helped: item.completed ? t('已完成', 'Completed') : t('顺手多了', 'Much better'),
    hard: t('有点麻烦', 'Not quite'),
    partial: t('做了一点', 'Partway there'),
  }
  const title = legacy
    ? t('让常用的东西触手可及', 'Keep everyday things close')
    : /预算|升级/.test(item.title)
      ? t('让这里用起来更顺手', 'Make a little room')
      : item.title
  if (!detail) {
    return (
      <button
        type="button"
        className="sheet wide next-summary"
        onClick={() =>
          navigate(
            { search: demo ? '?demo=1' : '', hash: '#' + encodeURIComponent(item.id) },
            { state: { fromList: true } },
          )
        }
      >
        {item.previewImage && <SessionImage src={item.previewImage} alt="" />}
        <span className="line">
          <strong>{title}</strong>
          <ChevronRight size={19} aria-hidden="true" className="shrink-0" />
        </span>
        {step && <span className="next-caption">{step}</span>}
      </button>
    )
  }
  const keep =
    !book.paused && book.notes.find((n) => (!n.scope || n.scope === item.sceneId) && n.kind === 'keep')
  async function remove() {
    if (!confirm(t('从下一步移除这条建议？', 'Remove this suggestion?'))) return
    try {
      await api.dismissNextAction({
        next_action_id: item.id,
        session_id: item.sessionId,
        intervention_id: item.interventionId,
        reason: 'dismissed',
      })
      navigate('/next', { replace: true })
      j.reload()
    } catch {
      fail(true)
    }
  }
  const canRemember =
    !book.paused &&
    step &&
    step.length <= 160 &&
    !book.notes.some((n) => n.text === step && (!n.scope || n.scope === item.sceneId))
  const openFeedback = () => {
    choose(stage)
    setSelectedStep(undefined)
    setRemember(false)
    setWithLetter(false)
    show(true)
  }
  async function saveFeedback() {
    if (!choice || j.busy) return
    const entry = { stage: choice, day: today(), asked: choice !== 'trying', step: index }
    const saved = await j.save({
      attempts: { ...book.attempts, [item.id]: entry },
      ...(choice === 'helped' && canRemember && remember
        ? {
            notes: [{ text: step, scope: item.sceneId, kind: 'works' as const }, ...book.notes],
          }
        : {}),
    })
    if (saved) {
      show(false)
      if (withLetter && !demo)
        navigate(
          '/share' +
            details +
            '&restore=1' +
            (choice === 'partial'
              ? '&progress=partial'
              : choice === 'later'
                ? '&progress=not_started'
                : ''),
        )
    }
  }
  if (feedback)
    return (
      <section className="sheet next-response">
        <h3>
          {checkIn && demo
            ? t('上次写字时，桌面够放笔记本了吗？', 'Did you have room to write?')
            : t('试下来，感觉怎么样？', 'How did it feel?')}
        </h3>
        {steps.length > 1 ? (
          <label className="block mt-3">
            {t('这次试的是哪一步？', 'Which step?')}
            <select
              value={index}
              onChange={(e) => {
                setSelectedStep(Number(e.target.value))
                choose(undefined)
                setRemember(false)
              }}
            >
              {steps.map((text, i) => (
                <option key={text} value={i}>
                  {text}
                </option>
              ))}
            </select>
          </label>
        ) : (
          <p className="sub">{step}</p>
        )}
        {(['trying', 'helped', 'hard', 'partial', 'later'] as const).map((value, i) => (
          <button
            key={value}
            className="line"
            aria-pressed={choice === value}
            onClick={() => {
              choose(value)
              setRemember(false)
            }}
          >
            {
              [
                t('正在试', 'Trying'),
                t('顺手多了', 'Much better'),
                t('有点麻烦', 'Not quite'),
                t('只做了一点', 'Partway there'),
                t('还没试，先放一放', 'Maybe later'),
              ][i]
            }
            {choice === value && <Check size={17} />}
          </button>
        ))}
        {choice === 'helped' && canRemember && (
          <label className="remember-step">
            <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
            {t('以后给这里提建议时，记住这个办法', 'Remember this idea for this space')}
          </label>
        )}
        {!demo && (
          <label className="remember-step">
            <input
              type="checkbox"
              checked={withLetter}
              onChange={(e) => setWithLetter(e.target.checked)}
            />
            {t('保存后补充照片或写信', 'Add photos or request a letter after saving')}
          </label>
        )}
        <button className="primary mt-4" disabled={!choice || j.busy} onClick={saveFeedback}>
          {withLetter ? t('保存并继续', 'Save and continue') : t('保存', 'Save')}
        </button>
        <button className="link wide" onClick={() => show(false)}>
          {t('取消', 'Cancel')}
        </button>
      </section>
    )
  const after = plan?.generatedImages?.render1 || plan?.afterImage
  const before = session?.spaceAnalysis?.images?.[0] || (!after ? item.previewImage : '')
  const changes = [...new Set(plan?.changes || [])].filter((text) => text && !steps.includes(text))
  const why = legacy
    ? t(
        '常用的东西放近一点，桌面就能多留些空白。先试试手边的收纳盒，再决定要不要添置。',
        'Keep everyday items close and leave the rest of the desk clear. Try a container you already own first.',
      )
    : plan?.diagnosis
  const meta = [
    (legacy || plan?.generic) && t('通用建议', 'General idea'),
    demo ? t('约 5 分钟', 'About 5 min') : plan?.estimatedTime || item.estimatedTime,
    demo ? t('不用花钱', 'No cost') : plan?.costRange || item.costRange,
  ]
    .filter(Boolean)
    .join(' · ')
  return (
    <section className="next-detail">
      <article className="sheet">
        <div className="line">
          <span className="tag">
            {stage ? statuses[stage] : t('今天可以试试', 'A small step for today')}
          </span>
          {!demo && (
            <button
              className="remove-action"
              onClick={remove}
              aria-label={t('移除这条建议', 'Remove this suggestion')}
            >
              <Trash2 size={17} />
            </button>
          )}
        </div>
        {error && <p role="alert">{t('移除失败，请重试', 'Try again')}</p>}
        {(before || after) && (
          <div className="plan-images">
            {before && (
              <figure>
                <SessionImage src={before} alt={t('原始空间', 'Original space')} />
                {after && <figcaption>{t('原图', 'Before')}</figcaption>}
              </figure>
            )}
            {after && (
              <figure>
                <SessionImage src={after} alt={t('改造预览', 'AI preview')} />
                <figcaption>{t('改造预览', 'AI preview')}</figcaption>
              </figure>
            )}
          </div>
        )}
        <h3>{title}</h3>
        {meta && (
          <small>
            <Clock3 size={14} />
            {meta}
          </small>
        )}
        {why && <p>{why}</p>}
        {keep && <p className="sub">{keep.text}</p>}
        {changes.length > 0 && (
          <>
            <h4>{t('想做的改变', 'What will change')}</h4>
            <ul>
              {changes.map((change) => (
                <li key={change}>{change}</li>
              ))}
            </ul>
          </>
        )}
        {steps.length > 0 && (
          <>
            <h4>{t('怎么做', 'How to do it')}</h4>
            <ol>
              {steps.map((text) => (
                <li key={text}>{text}</li>
              ))}
            </ol>
          </>
        )}
        {!!plan?.recommendations?.length && (
          <>
            <h4>{t('可以用到', 'What you might need')}</h4>
            <ul>
              {plan.recommendations.map((rec, i) => (
                <li key={i}>
                  {typeof rec === 'string' ? (
                    rec
                  ) : (
                    <>
                      {rec.name} {rec.price && <span className="sub">{rec.price}</span>}
                    </>
                  )}
                </li>
              ))}
            </ul>
          </>
        )}
      </article>
      <div className="progress-dock">
        <button className="primary" onClick={openFeedback}>
          {t('更新进度', 'Update progress')}
        </button>
      </div>
    </section>
  )
}

export default function NextPage() {
  const j = useJournal()
  const { t, book, list } = j
  function rank(a: NextActionData) {
    const stage = book.attempts[a.id]?.stage
    return (!stage && a.completed) || stage === 'helped'
      ? 3
      : stage === 'trying'
        ? 0
        : stage === 'later'
          ? 2
          : 1
  }
  const location = useLocation()
  const actions = [...list.nextActions].sort((a, b) => rank(a) - rank(b))
  const selected = actions.find((item) => '#' + encodeURIComponent(item.id) === location.hash)
  const back = () => {
    if (location.state?.fromList) j.navigate(-1)
    else j.navigate('/next' + location.search, { replace: true })
  }
  return (
    <Journal
      key={selected?.id || 'list'}
      j={j}
      title={t('下一步', 'Next')}
      onBack={selected ? back : undefined}
    >
      {selected ? (
        <Action j={j} item={selected} detail />
      ) : actions.length ? (
        actions.map((item) => <Action key={item.id} j={j} item={item} />)
      ) : (
        <article className="sheet">
          <h3>{t('先看看你常待的地方吧。', 'Let’s start with a familiar corner.')}</h3>
          <p>{t('选好的小改变，会留在这里。', 'Your saved ideas will be here when you’re ready.')}</p>
          <button className="primary" onClick={() => j.navigate('/upload')}>
            {t('选一张照片', 'Choose a photo')}
          </button>
        </article>
      )}
    </Journal>
  )
}

import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'

import { BilingualTitle } from '@/components/BilingualTitle'
import { authFetch, apiUrl } from '@/lib/api'
import { useErrorMessages } from '@/lib/error-messages'
import { useI18n } from '@/lib/i18n'
import { useLifestyleStore } from '@/stores/lifestyle-store'

type Question = {
  q: string
  options: string[]
}

const DEFAULT_QUESTIONS: Question[] = [
  {
    q: '在这里，你最想舒服地做什么？',
    options: ['专心做事', '好好休息', '摆上喜欢的东西', '收拾起来省点力'],
  },
  {
    q: '平时最不顺手的地方在哪儿？',
    options: ['桌面有点挤', '总找不到东西', '光线不太舒服', '现在这样也挺好'],
  },
  {
    q: '这次有什么想保留的？',
    options: ['尽量用现有的东西', '可以添些小物件', '大件家具别动', '墙上不打孔'],
  },
]
const DEFAULT_QUESTIONS_EN: Question[] = [
  {
    q: 'What would you like to do here?',
    options: ['Focus', 'Unwind', 'Display a few favourites', 'Tidy up more easily'],
  },
  {
    q: 'What gets in your way?',
    options: [
      'Not enough desk space',
      'Things are hard to find',
      'The light feels off',
      'I like it as it is',
    ],
  },
  {
    q: 'What should we keep in mind?',
    options: [
      'Use what I own',
      'A few small purchases are fine',
      'Keep the furniture in place',
      'No drilling',
    ],
  },
]

function validQuestionnaire(value: unknown): value is Question[] {
  return (
    Array.isArray(value) &&
    value.length >= 3 &&
    value.slice(0, 3).every((item) => {
      const question = item as Question
      return (
        typeof question?.q === 'string' &&
        question.q.trim().length > 0 &&
        Array.isArray(question.options) &&
        question.options.length >= 4 &&
        question.options
          .slice(0, 4)
          .every((option) => typeof option === 'string' && option.trim().length > 0)
      )
    })
  )
}

function normalizeQuestionnaire(value: Question[]): Question[] {
  return value.slice(0, 3).map((question) => ({
    q: question.q.trim(),
    options: question.options.slice(0, 4).map((option) => option.trim()),
  }))
}

export default function ChatPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { language, t } = useI18n()
  const errorMessages = useErrorMessages()
  const [step, setStep] = useState(0)
  const [answers, setAnswers] = useState<string[][]>([[], [], []])
  const [customInput, setCustomInput] = useState('')
  const [agentFirstMsg, setAgentFirstMsg] = useState('')
  const [questions, setQuestions] = useState<Question[]>(DEFAULT_QUESTIONS)
  const [loadingAnalysis, setLoadingAnalysis] = useState(false)

  const setStoreAspiration = useLifestyleStore((s) => s.setAspiration)
  const setStoreCurrentState = useLifestyleStore((s) => s.setCurrentState)
  const setStoreSoftConstraints = useLifestyleStore((s) => s.setSoftConstraints)

  const sessionId = searchParams.get('sessionId')
  const fallbackQuestions = useMemo(
    () => (language === 'en' ? DEFAULT_QUESTIONS_EN : DEFAULT_QUESTIONS),
    [language],
  )
  const currentQuestion = questions[step] || fallbackQuestions[step]
  const canContinue = useMemo(
    () => answers[step].length > 0 || customInput.trim().length > 0,
    [answers, customInput, step],
  )

  useEffect(() => {
    if (!sessionId) {
      setQuestions(fallbackQuestions)
      return
    }

    setLoadingAnalysis(true)
    authFetch(apiUrl(`/api/sessions/${sessionId}`))
      .then((res) => res.json())
      .then((res) => {
        const data = res.data
        const displaySummary = data?.spaceAnalysis?.display_summary as string | undefined
        const qList = data?.questions as Question[] | undefined

        const generic = data?.spaceAnalysis?.generic || !validQuestionnaire(qList)
        setAgentFirstMsg(
          generic
            ? language === 'zh'
              ? '照片分析暂不可用。可以先用通用问题，聊聊你的日常。'
              : 'Photo analysis is unavailable. Let’s start with a few general questions.'
            : displaySummary || t('chatSessionFallback'),
        )
        setQuestions(
          !generic && validQuestionnaire(qList) ? normalizeQuestionnaire(qList) : fallbackQuestions,
        )
      })
      .catch((err) => {
        console.error('获取 session 失败:', err)
        alert(errorMessages.sessionFailed)
        setQuestions(fallbackQuestions)
      })
      .finally(() => setLoadingAnalysis(false))
  }, [fallbackQuestions, sessionId, t])

  const handleSelectOption = (option: string) => {
    setAnswers((prev) => {
      const next = [...prev]
      const current = next[step]
      next[step] = current.includes(option)
        ? current.filter((item) => item !== option)
        : [...current, option]
      return next
    })
  }

  const commitCurrentAnswer = () => {
    const text = customInput.trim()
    const finalAnswers = answers.map((items) => [...items])
    if (text && !finalAnswers[step].includes(text)) {
      finalAnswers[step].push(text)
    }
    setAnswers(finalAnswers)
    setCustomInput('')
    return finalAnswers
  }

  const handleNext = () => {
    if (loadingAnalysis) return

    const finalAnswers = commitCurrentAnswer()

    if (step === 0) {
      setStoreAspiration(finalAnswers[0])
      setStep(1)
      return
    }

    if (step === 1) {
      setStoreCurrentState(finalAnswers[1])
      setStep(2)
      return
    }

    const constraints = finalAnswers[2]
    setStoreSoftConstraints({
      sharing: constraints.join(' / '),
      budget: constraints.join(' / '),
      wallModification: constraints.join(' / '),
    })

    navigate(
      sessionId
        ? `/generating?type=intervention&sessionId=${sessionId}`
        : '/generating?type=intervention&sceneId=scene-01',
    )
  }

  const handleBack = () => {
    setCustomInput('')
    if (step > 0) {
      setStep(step - 1)
      return
    }
    navigate(-1)
  }

  return (
    <div className="nest-page-shell min-h-full overflow-hidden" style={{ maxWidth: '100vw' }}>
      <div className="nest-page-content flex flex-row items-center px-5 pt-12 pb-4">
        <button
          type="button"
          onClick={handleBack}
          className="w-9 h-9 rounded-full flex items-center justify-center cursor-pointer nest-glass-card"
          aria-label={t('commonBack')}
        >
          <span className="text-ink text-sm">&lt;</span>
        </button>
      </div>

      <div className="nest-page-content px-5 mb-4">
        <BilingualTitle en="LIFESTYLE CHAT" zh={t('chatTitle')} size="lg" />
      </div>

      <div
        className="nest-page-content"
        style={{ overflowY: 'auto', height: 'calc(var(--app-height) - 160px)' }}
      >
        <div className="px-5 mb-5">
          <div className="nest-glass-card rounded-[22px] p-4 mb-4">
            <span className="block text-sm text-ink leading-relaxed">
              {loadingAnalysis ? t('chatLoading') : agentFirstMsg || t('chatFallbackIntro')}
            </span>
          </div>

          <div className="nest-glass-card rounded-[22px] p-4">
            <span className="block text-xs text-[#8e8e93] font-semibold mb-2">{step + 1} / 3</span>
            <span className="block text-[17px] text-ink font-semibold leading-snug">
              {currentQuestion.q}
            </span>
          </div>
        </div>

        <div className="px-5 grid gap-3">
          {currentQuestion.options.map((option) => {
            const selected = answers[step].includes(option)
            return (
              <button
                key={option}
                type="button"
                className={`nest-glass-card rounded-[18px] p-4 cursor-pointer w-full text-left ${selected ? 'ring-1 ring-[#007aff]' : ''}`}
                onClick={() => handleSelectOption(option)}
              >
                <span className={`text-sm ${selected ? 'text-[#007aff] font-semibold' : 'text-ink'}`}>
                  {option}
                </span>
              </button>
            )
          })}
        </div>

        <div className="px-5 mt-4">
          <input
            className="nest-glass-card rounded-[18px] px-4 py-3 text-sm w-full outline-none"
            placeholder={t('chatPlaceholder')}
            value={customInput}
            onChange={(e) => setCustomInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && canContinue) handleNext()
            }}
          />
        </div>

        <div className="px-5 mt-4">
          <button
            type="button"
            className="ios-primary-button rounded-full py-4 flex items-center justify-center cursor-pointer w-full disabled:cursor-default disabled:opacity-35 disabled:shadow-none"
            onClick={handleNext}
            disabled={loadingAnalysis}
          >
            <span className="text-white text-base font-semibold">
              {!canContinue
                ? language === 'zh'
                  ? '跳过这题'
                  : 'Skip this question'
                : step < 2
                  ? t('chatContinue')
                  : t('chatGenerate')}
            </span>
          </button>
        </div>

        <div className="h-24" />
      </div>
    </div>
  )
}

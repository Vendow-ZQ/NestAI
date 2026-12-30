import { SessionImage } from '@/components/SessionImage'
import { useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'

import { BilingualTitle } from '@/components/BilingualTitle'
import { api, authFetch, apiUrl, normalizeLevel } from '@/lib/api'
import { useErrorMessages } from '@/lib/error-messages'
import { useI18n } from '@/lib/i18n'

export default function SharePage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { t, pick } = useI18n()
  const errorMessages = useErrorMessages()
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [progress, setProgress] = useState(() => {
    const preset = searchParams.get('progress')
    return preset === 'not_started' || preset === 'partial' ? preset : ''
  })
  const [savedImages, setSavedImages] = useState<string[]>([])
  const sessionId = searchParams.get('sessionId')
  const level = normalizeLevel(searchParams.get('level'))

  const [files, setFiles] = useState<File[]>([])
  const [previewUrls, setPreviewUrls] = useState<string[]>([])
  const [userFeeling, setUserFeeling] = useState('')
  const [unfinishedText, setUnfinishedText] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    return () => {
      previewUrls.forEach((url) => URL.revokeObjectURL(url))
    }
  }, [previewUrls])

  useEffect(() => {
    if (!sessionId || !searchParams.has('restore')) return
    api.getSession(sessionId).then(({ feedback }) => {
      if (!feedback || feedback.selected_level !== level) return
      setUserFeeling(feedback.user_feeling || '')
      setProgress(current => current || String(feedback.progress || 'partial'))
      setUnfinishedText(feedback.unfinished_steps?.join('、') || '')
      setSavedImages(feedback.after_images || [])
    }).catch(() => alert(errorMessages.letterFailed))
  }, [sessionId, level, searchParams])

  const handleChooseImage = () => {
    fileInputRef.current?.click()
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFiles = e.target.files
    if (!selectedFiles) return

    const nextFiles = Array.from(selectedFiles).slice(0, 3)
    previewUrls.forEach((url) => URL.revokeObjectURL(url))
    setFiles(nextFiles)
    setPreviewUrls(nextFiles.map((file) => URL.createObjectURL(file)))
    e.target.value = ''
  }

  const uploadAfterImages = async () => {
    if (files.length === 0) return savedImages

    const formData = new FormData()
    files.forEach((file) => {
      formData.append('images', file, file.name)
    })

    const res = await authFetch(apiUrl('/api/upload/'), {
      method: 'POST',
      body: formData,
    })

    if (!res.ok) {
      throw new Error(`Upload feedback images failed: ${res.status}`)
    }

    const payload = await res.json()
    return payload.data.urls as string[]
  }

  const handleGenerate = async () => {
    if (!sessionId || !progress || submitting) return
    setSubmitting(true)
    try {
      const afterImages = await uploadAfterImages()
      setSavedImages(afterImages)
      setFiles([])
      const unfinishedSteps = unfinishedText.trim() ? [unfinishedText.trim()] : []
      const job = await api.submitFeedback(sessionId, {
        selected_level: level,
        after_images: afterImages,
        user_feeling: userFeeling.trim(),
        progress,
        unfinished_steps: unfinishedSteps,
      })
      navigate(`/generating?type=letter&sessionId=${sessionId}&level=${level}&jobId=${job.jobId}`, { replace: true })
    } catch (err) {
      console.error('提交变化失败:', err)
      alert(errorMessages.uploadFailed)
      setSubmitting(false)
    }
  }

  return (
    <div className="nest-page-shell min-h-full overflow-hidden" style={{ maxWidth: '100vw' }}>
      <input
        ref={fileInputRef}
        type="file"
        accept="image/*"
        multiple
        className="hidden"
        onChange={handleFileChange}
      />

      <div className="nest-page-content flex flex-row items-center px-5 pt-12 pb-2">
        <button
          type="button"
          onClick={() => navigate(-1)}
          className="w-9 h-9 rounded-full flex items-center justify-center cursor-pointer nest-glass-card"
          aria-label="Back"
        >
          <span className="text-ink text-sm">&lt;</span>
        </button>
      </div>

      <div className="nest-page-content px-5 mb-4">
        <BilingualTitle en="SHARE CHANGES" zh={t('shareTitle')} size="lg" />
      </div>

      <div className="nest-page-content" style={{ overflowY: 'auto', height: 'calc(var(--app-height) - 140px)' }}>
        <div className="px-5 grid gap-5">
          <section>
            <span className="nest-section-label">Step 1</span>
            <div className="nest-glass-card rounded-[22px] overflow-hidden">
              <button
                type="button"
                className="nest-media-stage w-full flex items-center justify-center"
                style={{ aspectRatio: '4 / 3' }}
                onClick={handleChooseImage}
              >
                {savedImages.length && !previewUrls.length ? (
                  <SessionImage src={savedImages[0]} alt={t('shareImageAlt')} className="w-full h-full object-cover" />
                ) : previewUrls.length > 0 ? (
                  <img src={previewUrls[0]} alt={t('shareImageAlt')} className="w-full h-full object-cover" />
                ) : (
                  <span className="text-5xl text-[#8e8e93]" style={{ opacity: 0.55 }}>+</span>
                )}
              </button>
              <div className="p-4 text-center">
                <span className="block text-[17px] font-semibold text-ink">{t('shareImageTitle')}</span>
                <span className="block text-sm text-[#6e6e73] mt-1">{t('shareImageBody')}</span>
              </div>
            </div>

            {previewUrls.length > 1 && (
              <div className="flex gap-2 mt-2">
                {previewUrls.slice(1).map((url) => (
                  <img key={url} src={url} alt={t('shareImageAlt')} className="w-16 h-16 rounded-[14px] object-cover" />
                ))}
              </div>
            )}
          </section>

          <section>
            <span className="nest-section-label">{t('shareStep2')}</span>
            <textarea
              className="nest-glass-card w-full rounded-[22px] p-4 text-sm text-ink outline-none resize-none"
              style={{ minHeight: '104px' }}
              placeholder={t('shareFeelingPlaceholder')}
              value={userFeeling}
              onChange={(e) => setUserFeeling(e.target.value)}
            />
          </section>

          <section>
            <label className="block text-sm mb-3">
              {pick({ zh: '实际完成进度', en: 'Actual progress' })}
              <select className="ml-2 rounded-lg p-2" value={progress} onChange={e => setProgress(e.target.value)}>
                <option value="" disabled>{pick({ zh: '请选择', en: 'Select' })}</option>
                <option value="not_started">{pick({ zh: '尚未开始', en: 'Not started' })}</option>
                <option value="partial">{pick({ zh: '部分完成', en: 'Partially done' })}</option>
                <option value="completed">{pick({ zh: '全部完成', en: 'Completed' })}</option>
                <option value="abandoned">{pick({ zh: '已放弃', en: 'Abandoned' })}</option>
              </select>
            </label>
            {progress === 'completed' && unfinishedText.trim() &&
              <p>{pick({ zh: '还有未完成步骤，请检查进度。', en: 'Check progress against unfinished steps.' })}</p>}
            <span className="nest-section-label">{t('shareStep3')}</span>
            <textarea
              className="nest-glass-card w-full rounded-[22px] p-4 text-sm text-ink outline-none resize-none"
              style={{ minHeight: '92px' }}
              placeholder={t('shareUnfinishedPlaceholder')}
              value={unfinishedText}
              onChange={(e) => setUnfinishedText(e.target.value)}
            />
          </section>

          <button
            type="button"
            className="ios-primary-button w-full rounded-full py-4 flex items-center justify-center cursor-pointer disabled:opacity-60"
            onClick={handleGenerate}
            disabled={!progress || !sessionId || submitting || (progress === 'completed' && !!unfinishedText.trim())}
          >
            <span className="text-white text-lg font-semibold">{submitting ? t('shareSubmitting') : t('shareSubmit')}</span>
          </button>
        </div>

        <div className="h-24" />
      </div>
    </div>
  )
}

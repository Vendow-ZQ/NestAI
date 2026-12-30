import { useMemo, useState } from 'react'
import { Plus, Sprout } from 'lucide-react'
import { Journal } from '@/components/Journal'
import { NobiMascot } from '@/components/NobiMascot'
import { SessionImage } from '@/components/SessionImage'
import { ImageLightbox } from '@/components/ImageLightbox'
import { examples } from '@/lib/mock/feed'
import { useI18n } from '@/lib/i18n'
import { useJournal } from '@/lib/journal'

export default function GrowPage() {
  const j = useJournal('feed')
  const { name, t, list, navigate } = j
  const { isEnglish } = useI18n()
  const samples = useMemo(() => (import.meta.env.DEV ? examples(isEnglish) : []), [isEnglish])
  const ids = new Set(list.feed.map((post) => post.id))
  const posts = [...list.feed, ...samples.filter((post) => !ids.has(post.id))]
  const [preview, setPreview] = useState('')
  const [pet, pat] = useState(false)
  const hour = new Date().getHours()
  const greeting =
    hour < 6
      ? t('你好', 'Hello')
      : hour < 12
        ? t('早上好', 'Good morning')
        : hour < 18
          ? t('下午好', 'Good afternoon')
          : t('晚上好', 'Good evening')
  const intro = (
    <>
      <div className="grow-greeting">
        <div>
          <h2>
            {greeting}
            {t('，', ', ')}
            {name}
            {t('。', '.')}
          </h2>
          <p className="sub">{t('今天想看看哪个角落？', 'Which corner shall we explore?')}</p>
        </div>
        <button
          className={'pet ' + (pet ? 'pat' : '')}
          aria-label={t('摸摸 Nobi', 'Pet Nobi')}
          onClick={() => {
            if (!matchMedia('(prefers-reduced-motion: reduce)').matches) pat(true)
          }}
          onAnimationEnd={(e) => {
            if (e.animationName === 'hop') pat(false)
          }}
        >
          <NobiMascot />
        </button>
      </div>
      <button className="grow-add" onClick={() => navigate('/upload', { state: { choosePhoto: true } })}>
        <Plus size={26} strokeWidth={1.7} />
        <strong>{t('添加照片', 'Add a photo')}</strong>
        <span>{t('拍一张就好，不用特意收拾。', 'No need to tidy up first.')}</span>
      </button>
      <h3 className="grow-feed-title">
        <Sprout size={19} />
        {t('社区动态', 'Community')}
      </h3>
    </>
  )
  return (
    <Journal j={j} title={t('栖巢', 'NestAI')} intro={intro}>
      {!posts.length && (
        <p className="sub">
          {t(
            '还没有人分享空间。你的照片默认仅自己可见。',
            'No shared spaces yet. Your photos are private by default.',
          )}
        </p>
      )}
      <section className="grow-feed">
        {posts.map((item, index) => (
          <button
            key={item.id}
            className="sheet wide"
            onClick={() =>
              item.sessionId
                ? navigate(
                    '/result?sessionId=' +
                      item.sessionId +
                      '&source=grow&feedId=' +
                      encodeURIComponent(item.id),
                  )
                : setPreview(item.image)
            }
          >
            <span className="post-byline">
              <span className="post-avatar" aria-hidden="true">
                {item.userAvatar ? (
                  <SessionImage src={item.userAvatar} alt="" />
                ) : (
                  item.userName?.slice(0, 1) || 'N'
                )}
              </span>
              {item.userName}
              {index >= list.feed.length && <span className="tag">{t('示例', 'Sample')}</span>}
            </span>
            <SessionImage loading={index < 2 ? 'eager' : 'lazy'} src={item.image} alt={item.title} />
            <strong>{item.title}</strong>
            <span className="post-body">{item.description}</span>
          </button>
        ))}
      </section>
      {preview && (
        <ImageLightbox
          src={preview}
          alt={t('社区照片', 'Shared photo')}
          onClose={() => setPreview('')}
        />
      )}
    </Journal>
  )
}

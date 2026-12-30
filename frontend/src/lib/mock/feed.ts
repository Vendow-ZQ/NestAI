import type { FeedItemData } from '../api'
import { MOCK_FEED } from './data'
import seeds from './seed.json'
import { room } from './room'

const authors = ['Yuki', 'Lin', 'Pip', 'Coco', 'Fern', 'Lulu']
const english = [
  ['Room to focus', 'I tucked the cables away. Now I can sit down and start writing.'],
  ['A window seat for daydreams', 'Moving the lamp left me a quiet place to sit and do nothing.'],
  ['A softer light', 'I switched to a 3000K bulb. Even the light under the door looks warmer.'],
  ['A lighter wardrobe', 'Just this season’s clothes. The doors finally close.'],
  ['One book by the bed', 'I left a book on the nightstand and fell asleep without scrolling.'],
  ['A kitchen with an edge', 'A little rug separates the kitchen from the rest of my studio.'],
  ['Afternoon light', 'I cleared the living room first, then decided what I wanted to keep.'],
  ['A soft place to gather', 'Low seats and a round table bring everyone a little closer.'],
  [
    'An easier path through the room',
    'A couple of small moves made it easier to walk, sit and reach things.',
  ],
  [
    'Colour for company',
    'A clear table leaves more room for friends, sunlight and the art on the wall.',
  ],
  ['Vintage red after dark', 'Layers of light soften the reds as the evening settles in.'],
  ['A little green in the studio', 'Plants and a low chair make the industrial space feel softer.'],
  ['A pause by the sea', 'With less in the middle of the room, the view and the lamp take the lead.'],
  [
    'A quiet evening on the curved sofa',
    'A tray and one warm light help me settle in after guests leave.',
  ],
  [
    'Stained glass in the spotlight',
    'Now I can watch the colours change as the sun moves across the room.',
  ],
  ['A round window above the bed', 'Just a book, a lamp and a glass of water beside the bed.'],
  ['Reading by the trees', 'A plant, a lamp and a side table make it easier to sit down with a book.'],
]

export function examples(en: boolean): FeedItemData[] {
  const posts = [
    ...MOCK_FEED.map((p, i) => ({ ...p, userName: authors[i] })),
    ...seeds.map((p, i) => ({
      id: 'seed-' + (i + 1),
      userName: p.user_name,
      title: p.title,
      description: p.description,
      lifestyleKeywords: p.keywords,
      location: '',
    })),
  ]
  return posts.map((p, i) => ({
    ...p,
    title: en ? english[i][0] : p.title,
    description: en ? english[i][1] : p.description,
    image: i === 0 ? '/desk-story.svg' : room(i),
  }))
}

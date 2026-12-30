// Small, self-contained paper cutouts for the development feed.
const at = (x: number, y: number, art: string, scale = 1) =>
  `<g transform="translate(${x} ${y}) scale(${scale})">${art}</g>`
const plant = `<path stroke="#34594b" stroke-width="3" fill="none" d="M0 5Q-1-37-24-48M0 5Q0-48 29-55M0 3L-5-74"/>
<g fill="#487965"><ellipse cx="-8" cy="-69" rx="10" ry="23" transform="rotate(-15 -8 -69)"/><ellipse cx="23" cy="-53" rx="10" ry="24" transform="rotate(42 23 -53)"/></g>
<path fill="#87a375" d="M-2-22Q-50-25-46-61Q-8-58-2-22M2-12Q7-45 46-39Q36-6 2-12"/>
<path fill="#bc714f" d="M-24-4H24L17 36H-17Z"/><rect fill="#e49b72" x="-26" y="-6" width="52" height="8" rx="3"/>`
const lamp = `<path stroke="#53483c" stroke-width="5" d="M0 0V-130M-27 0H27"/><ellipse cy="-100" rx="20" ry="12" fill="#fff1b3"/><path d="M-22-147H22L42-101H-42Z" fill="#ffda88"/>`
const table = `<path stroke="#885a40" stroke-width="6" d="M-41 1L-49 43M41 1L49 43M0 2V33"/><ellipse rx="67" ry="16" fill="#a26a49"/><ellipse cy="-5" rx="67" ry="16" fill="#e3ae78"/><path fill="#fef4df" d="M-12-25H10V-12Q0 2-12-12Z"/><circle cx="12" cy="-18" r="6" fill="none" stroke="#fef4df" stroke-width="3"/>`
const poster = `<rect width="70" height="90" fill="#77543c"/><rect x="4" y="4" width="62" height="82" fill="#fff7de"/><circle cx="29" cy="33" r="18" fill="#e78055"/><path fill="#6e8971" d="M9 79V62Q30 74 61 35V79Z"/>`
const bed = `<rect x="32" y="128" width="308" height="109" rx="19" fill="#916146"/><rect x="40" y="152" width="136" height="66" rx="17" fill="#fff9e9"/><rect x="182" y="152" width="148" height="66" rx="17" fill="#f4ead6"/><rect x="21" y="195" width="336" height="81" rx="17" fill="#fff5df"/><path d="M20 224Q78 219 180 226T357 219V274H20Z" fill="#9daf95"/><path stroke="#d9e0c9" stroke-width="5" d="M22 240H355M22 253H355"/>`
const wardrobe =
  `<rect x="36" y="18" width="290" height="244" rx="4" fill="#986543"/><path fill="#644835" d="M48 32H310V249H48Z"/><path stroke="#eecda0" stroke-width="4" d="M48 61H309"/>` +
  ['#ecd6ba', '#fef0e1', '#bd7659', '#9db5aa', '#717d80']
    .map((c, i) =>
      at(
        90 + i * 43,
        65,
        `<path d="M0 9Q14-10 0-8L-4-4" stroke="#ddd" fill="none"/><path fill="${c}" d="M-9 6L-32 21L-39 77L-26 80L-19 54L-26 155H23L17 55L27 78L38 75L29 20L9 6Q0 17-9 6"/>`,
        1 - i * 0.045,
      ),
    )
    .join('')
const kitchen = `<rect y="119" width="283" height="118" fill="#7e9782"/><path stroke="#446151" stroke-width="2" d="M90 120V235M188 120V235"/><path stroke="#f3c384" stroke-width="6" d="M32 137H59M127 137H151M221 137H252"/><path stroke="#b98152" stroke-width="12" d="M0 114H288M0 52H237"/><path fill="#d06846" d="M42 74H123V96Q119 109 110 109H52Q42 109 42 94Z"/><path stroke="#654234" stroke-width="6" d="M28 81H137M71 67H92"/>`

export function room(i: number) {
  const night = [2, 4, 10, 13].includes(i)
  const color = [
    '#f3bc86',
    '#92ab96',
    '#c7734f',
    '#b26a3e',
    '#c7845a',
    '#c3734a',
    '#dec099',
    '#da9675',
    '#8ca9a1',
    '#edba53',
    '#9b4341',
    '#738782',
    '#98b7c2',
    '#cb9069',
    '#7c9388',
    '#d99461',
    '#d38a4d',
  ][i]
  const chair = [1, 11, 16].includes(i)
  const width = chair ? 144 : i === 8 ? 202 : 278
  const sofa = `<rect width="${width}" height="96" y="-96" rx="36" fill="${color}"/><rect y="-38" width="${width}" height="52" rx="16" fill="${color}"/><rect x="20" width="${width - 40}" height="13" y="-8" rx="5" fill="#49342b" opacity=".16"/>
 <rect x="29" y="-73" width="57" height="54" rx="12" transform="rotate(-12 58 -50)" fill="#fff0ce"/><path stroke="#d6a56b" stroke-width="3" d="M39-35L69-66M49-31L78-60"/><path d="M9 12V25M${width - 12} 12V25" stroke="#795138" stroke-width="9"/>`
  const windowArt = `<clipPath id="pane"><rect width="204" height="160" rx="${i === 15 ? 80 : 2}"/></clipPath><g clip-path="url(#pane)">
 <rect width="204" height="160" fill="${night ? '#394858' : '#bad8df'}"/><circle cx="135" cy="40" r="21" fill="#fff0b3"/>
 <path fill="${i === 12 ? '#5895aa' : '#96af92'}" d="M0 84Q50 62 127 89T204 67V160H0Z"/>
 <path fill="${i === 12 ? '#7dbec4' : '#568271'}" d="M0 94Q67 135 122 106T204 126V160H0Z"/>
 ${i === 14 ? '<path fill="#c65447" d="M0 0H103L0 130Z"/><circle fill="#eab847" cx="150" cy="106" r="53"/>' : ''}
 <path stroke="#fff5df" stroke-width="7" d="M0 70H204M103 0V160"/></g>`
  const right = i % 2 === 0
  const backdrop = at(i === 15 ? 89 : right ? 243 : 32, 18, windowArt) + at(right ? 58 : 327, 37, poster)
  const furniture =
    i === 3
      ? wardrobe
      : i === 5
        ? kitchen
        : [4, 15].includes(i)
          ? bed
          : at(chair ? 146 : i === 8 ? 190 : 96, 206, sofa) +
            at(chair ? 313 : 202, 225, table, chair ? 0.7 : 0.95)
  const art = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 300">
 <defs><linearGradient id="wall" x2="1" y2="1"><stop stop-color="${night ? '#393645' : '#f5e9d5'}"/><stop offset="1" stop-color="${night ? '#945c45' : '#ddc5a8'}"/></linearGradient><radialGradient id="glow"><stop stop-color="#ffe899" stop-opacity=".8"/><stop offset="1" stop-color="#ffbb67" stop-opacity="0"/></radialGradient></defs>
 <rect width="480" height="300" fill="url(#wall)"/>${backdrop}
 <path fill="${night ? '#925c49' : '#cd986c'}" d="M0 218H480V300H0Z"/><path fill="#fff1ce" opacity=".25" d="M${right ? 241 : 30} 218h202l-137 82H${right ? 96 : 0}Z"/>
 <ellipse cx="246" cy="257" rx="193" ry="34" fill="${night ? '#d39a70' : '#f6dbab'}"/>
 <ellipse cx="246" cy="257" rx="174" ry="27" stroke="${color}" stroke-width="2" fill="none"/>
 ${i === 9 ? at(268, 38, poster, 0.74) + at(410, 18, poster, 0.82) : ''}
 ${at(right ? 405 : 65, 226, lamp)}${night ? at(right ? 405 : 65, 110, '<circle r="130" fill="url(#glow)"/>') : ''}
 ${furniture}${at(right && i !== 5 ? 57 : 417, 211, plant, i === 11 ? 1.6 : 1.05)}
 ${i === 11 || i === 16 ? at(104, 203, plant, 1.15) : ''}</svg>`
  return 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(art)
}

type RecordImageKind = 'vehicle' | 'container' | 'person' | 'visit' | 'document'

function hash(value: string) {
  let result = 0
  for (let index = 0; index < value.length; index += 1) result = (result * 31 + value.charCodeAt(index)) | 0
  return Math.abs(result)
}

export function RecordImage({ seed, kind = 'document', className = 'h-11 w-11' }: { seed: string | number; kind?: RecordImageKind; className?: string }) {
  const value = hash(String(seed))
  const hue = (value * 47) % 360
  const bg = `hsl(${hue} 42% 92%)`
  const ink = `hsl(${hue} 38% 36%)`
  const accent = `hsl(${(hue + 34) % 360} 72% 58%)`
  const shape = kind === 'person'
    ? `<circle cx="24" cy="18" r="8" fill="${accent}"/><path d="M10 43c1-9 6-14 14-14s13 5 14 14" fill="${ink}"/>`
    : kind === 'container'
      ? `<rect x="7" y="14" width="34" height="25" rx="3" fill="${ink}"/><path d="M15 15v23m8-23v23m8-23v23m8-23v23" stroke="${bg}" stroke-width="2"/><path d="M10 10h28" stroke="${accent}" stroke-width="3"/>`
      : kind === 'vehicle'
        ? `<path d="M6 31 11 20q2-4 7-5l13-1q5 0 8 5l5 8q2 2 2 5v5H5v-4q0-2 1-2Z" fill="${ink}"/><path d="m16 19 13-1q3 0 5 3l3 5H13z" fill="${bg}"/><circle cx="15" cy="38" r="4" fill="#25352c"/><circle cx="36" cy="38" r="4" fill="#25352c"/>`
        : `<rect x="11" y="7" width="26" height="36" rx="4" fill="${ink}"/><path d="M17 17h14M17 23h14M17 29h10" stroke="${bg}" stroke-width="2"/><circle cx="34" cy="35" r="7" fill="${accent}"/>`
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><rect width="48" height="48" rx="12" fill="${bg}"/><circle cx="40" cy="8" r="14" fill="${accent}" opacity=".18"/>${shape}</svg>`
  return <img src={`data:image/svg+xml,${encodeURIComponent(svg)}`} alt="" aria-hidden="true" className={`shrink-0 rounded-xl ${className}`} />
}

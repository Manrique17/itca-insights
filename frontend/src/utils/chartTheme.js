// Chart.js cannot read CSS custom properties, so the token values are mirrored here.
export const TONES = {
  retention: '#2f6f73',
  loss: '#a6372e',
  warning: '#c9922b',
  neutral: '#56636d',
}

// Extra series (breakdowns) use a muted, distinguishable sequence anchored on the brand tones.
export const SERIES_SEQUENCE = ['#2f6f73', '#a6372e', '#c9922b', '#3d5a80', '#7a6c5d', '#5b8e7d', '#8e5572', '#56636d']

export const GRID_COLOR = '#d5dad7'
export const INK = '#1f2a33'
export const INK_MUTED = '#56636d'
export const FONT_FAMILY = "'Public Sans Variable', 'Segoe UI', system-ui, sans-serif"

export function colorFor(dataset, index) {
  return TONES[dataset.tone] ?? SERIES_SEQUENCE[index % SERIES_SEQUENCE.length]
}

// Chart.js renders an array label as several lines; long category names are wrapped by words.
export function wrapLabel(label, maxLength = 22) {
  if (typeof label !== 'string' || label.length <= maxLength) return label
  const lines = []
  let line = ''
  for (const word of label.split(' ')) {
    if (line && `${line} ${word}`.length > maxLength) {
      lines.push(line)
      line = word
    } else {
      line = line ? `${line} ${word}` : word
    }
  }
  if (line) lines.push(line)
  return lines
}

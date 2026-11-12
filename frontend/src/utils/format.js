const LOCALE = 'es-SV'

const integer = new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 0 })
const decimal = new Intl.NumberFormat(LOCALE, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const percent = new Intl.NumberFormat(LOCALE, { style: 'percent', minimumFractionDigits: 1, maximumFractionDigits: 1 })
const signedPercent = new Intl.NumberFormat(LOCALE, {
  style: 'percent',
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
  signDisplay: 'exceptZero',
})

export const NOT_AVAILABLE = 'N/D'

export function formatValue(value, format = 'number') {
  if (value === null || value === undefined || Number.isNaN(value)) return NOT_AVAILABLE
  switch (format) {
    case 'percent':
      return percent.format(value)
    case 'signed-percent':
      return signedPercent.format(value)
    case 'decimal':
      return decimal.format(value)
    default:
      return integer.format(value)
  }
}

const dateTime = new Intl.DateTimeFormat(LOCALE, { dateStyle: 'long', timeStyle: 'short' })

// The API returns PostgreSQL timestamps such as "2026-11-11 03:22:14.37738+00".
export function formatDateTime(value) {
  if (!value) return ''
  const iso = value.replace(' ', 'T').replace(/([+-]\d{2})$/, '$1:00')
  const date = new Date(iso)
  return Number.isNaN(date.getTime()) ? '' : dateTime.format(date)
}

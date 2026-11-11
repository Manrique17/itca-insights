import http from './http'

// Every call resolves to the API envelope: { data, meta }.
async function get(url, params = {}) {
  const { data } = await http.get(url, { params })
  return data
}

export const fetchFilters = () => get('/filters')
export const fetchSummary = (params) => get('/summary', params)
export const fetchEnrollmentTrends = (params) => get('/enrollment/trends', params)
export const fetchDropout = (params) => get('/dropout', params)
export const fetchCareer = (code, params) => get(`/careers/${encodeURIComponent(code)}`, params)
export const fetchAlerts = (params) => get('/alerts', params)
export const fetchComparison = (params) => get('/institutional/comparison', params)

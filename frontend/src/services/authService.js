import http from './http'

export async function login(email, password) {
  const { data } = await http.post('/auth/login', { email, password })
  return data.data
}

export async function me() {
  const { data } = await http.get('/auth/me')
  return data.data
}

export async function logout() {
  await http.post('/auth/logout')
}

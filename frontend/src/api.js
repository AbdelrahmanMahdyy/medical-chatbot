async function request(url, options) {
  const res = await fetch(url, options)
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(data.detail || res.statusText)
  return data
}

export const sendChat = (message, sessionId) =>
  request('/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId }),
  })

export const transcribe = (wavBlob) => {
  const form = new FormData()
  form.append('file', wavBlob, 'voice.wav')
  return request('/transcribe', { method: 'POST', body: form })
}

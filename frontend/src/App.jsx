import { useEffect, useRef, useState } from 'react'
import { sendChat, transcribe } from './api.js'
import { toWav, useRecorder } from './audio.js'
import ActionCard from './ActionCard.jsx'

const SUGGESTIONS = [
  "I've had a severe headache and fever for two days",
  'Who are the cardiologists at the Riyadh branch?',
  'What specializations are available in Alexandria?',
  'عندي كحة ناشفة من أسبوع',
]

// Reviewers can append ?debug to the URL to see each raw JSON response; patients never see it.
const DEBUG = new URLSearchParams(window.location.search).has('debug')

function Message({ m }) {
  const [showJson, setShowJson] = useState(false)
  if (m.role === 'user') return <div className="msg user" dir="auto">{m.text}</div>
  if (m.role === 'error') return <div className="msg error">{m.text}</div>
  if (m.pending) return <div className="msg bot typing"><span /><span /><span /></div>
  const r = m.response
  return (
    <div className={`msg bot ${r.action ? 'action' : ''}`}>
      {r.transcribed_text !== undefined && <><div className="tag">You said</div><div dir="auto">{r.transcribed_text}</div></>}
      {r.answer !== undefined && <div dir="auto">{r.answer}</div>}
      {r.action && <ActionCard response={r} debug={DEBUG} />}
      {DEBUG && <button className="json-toggle" onClick={() => setShowJson(!showJson)}>{showJson ? 'Hide' : 'Show'} JSON</button>}
      {DEBUG && showJson && <pre>{JSON.stringify(r, null, 2)}</pre>}
    </div>
  )
}

export default function App() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [sessionId, setSessionId] = useState(null)
  const [busy, setBusy] = useState(false)
  const [recording, setRecording] = useState(false)
  const recorder = useRef(useRecorder())
  const logRef = useRef(null)

  useEffect(() => { logRef.current?.scrollTo(0, logRef.current.scrollHeight) }, [messages])

  const push = (m) => setMessages((ms) => [...ms, m])
  const replaceLast = (m) => setMessages((ms) => [...ms.slice(0, -1), m])

  async function send(text) {
    push({ role: 'user', text })
    push({ role: 'bot', pending: true })
    setBusy(true)
    try {
      const data = await sendChat(text, sessionId)
      setSessionId(data.session_id)
      replaceLast({ role: 'bot', response: data.response })
    } catch (e) {
      replaceLast({ role: 'error', text: `Something went wrong: ${e.message}` })
    } finally {
      setBusy(false)
    }
  }

  async function toggleMic() {
    if (!recording) {
      try { await recorder.current.start(); setRecording(true) }
      catch { push({ role: 'error', text: 'Microphone permission was denied.' }) }
      return
    }
    setRecording(false)
    setBusy(true)
    push({ role: 'bot', pending: true })
    try {
      const wav = await toWav(await recorder.current.stop())
      const data = await transcribe(wav)
      replaceLast({ role: 'bot', response: data })
      setBusy(false)
      if (data.transcribed_text) await send(data.transcribed_text)
    } catch (e) {
      replaceLast({ role: 'error', text: `Transcription failed: ${e.message}` })
      setBusy(false)
    }
  }

  function submit(e) {
    e.preventDefault()
    const text = input.trim()
    if (!text || busy) return
    setInput('')
    send(text)
  }

  return (
    <div className="app">
      <header>
        <div>
          <div className="brand">Nile Crescent Medical Group</div>
          <div className="sub">AI assistant · English / العربية</div>
        </div>
        <button className="ghost" onClick={() => { setMessages([]); setSessionId(null) }}>New chat</button>
      </header>

      <main ref={logRef}>
        {messages.length === 0 && (
          <div className="welcome">
            <h1>How can we help you today?</h1>
            <p>Describe your symptoms, ask about our doctors and branches, or book an appointment.<br />
              <span dir="rtl">صف أعراضك، أو اسأل عن الأطباء والفروع، أو احجز موعداً.</span></p>
            <div className="suggestions">
              {SUGGESTIONS.map((s) => <button key={s} dir="auto" onClick={() => send(s)}>{s}</button>)}
            </div>
            <p className="disclaimer">This assistant gives general guidance, not a diagnosis. In an emergency call your local emergency number.</p>
          </div>
        )}
        {messages.map((m, i) => <Message key={i} m={m} />)}
      </main>

      <form onSubmit={submit}>
        <button type="button" className={`mic ${recording ? 'recording' : ''}`} onClick={toggleMic}
                disabled={busy && !recording} title={recording ? 'Stop and send' : 'Speak (Arabic or English)'}>
          {recording ? '■' : '🎤'}
        </button>
        <input dir="auto" value={input} onChange={(e) => setInput(e.target.value)}
               placeholder={recording ? 'Listening… press ■ to send' : 'Type a message… اكتب رسالتك'} disabled={recording} />
        <button type="submit" disabled={busy || !input.trim()}>Send</button>
      </form>
    </div>
  )
}

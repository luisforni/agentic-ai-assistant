import { useEffect, useRef, useState } from 'react'

const AGENT_LABELS = {
  kb:          { label: 'KB Agent',          icon: '📚', color: '#6366f1' },
  salesforce:  { label: 'Salesforce Agent',  icon: '🏢', color: '#0ea5e9' },
  action:      { label: 'Action Agent',      icon: '⚡', color: '#f59e0b' },
  general:     { label: 'General',           icon: '🤖', color: '#6b7280' },
  blocked:     { label: 'Blocked',           icon: '🚫', color: '#ef4444' },
}

const bubbleRadius = (role) =>
  role === 'user' ? '18px 18px 4px 18px' : '4px 18px 18px 18px'

function AgentBadge({ route }) {
  if (!route) return null
  const { label, icon, color } = AGENT_LABELS[route] ?? AGENT_LABELS.general
  return (
    <div style={{
      display: 'inline-flex', alignItems: 'center', gap: 4,
      fontSize: 11, color, fontWeight: 500,
      marginBottom: 4, opacity: 0.85,
    }}>
      <span>{icon}</span>
      <span>{label}</span>
    </div>
  )
}

export default function App() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [models, setModels] = useState([])
  const [model, setModel] = useState('')
  const [ollamaOk, setOllamaOk] = useState(null)
  const [streaming, setStreaming] = useState(false)
  const bottomRef = useRef(null)
  const textareaRef = useRef(null)

  useEffect(() => {
    fetch('/health')
      .then(r => r.json())
      .then(d => {
        setOllamaOk(d.ollama === 'connected')
        if (d.models?.length) {
          setModels(d.models)
          setModel(d.default_model || d.models[0])
        }
      })
      .catch(() => setOllamaOk(false))
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const autoResize = (e) => {
    e.target.style.height = 'auto'
    e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px'
  }

  const send = async () => {
    const text = input.trim()
    if (!text || streaming) return

    const history = messages.map(m => ({ role: m.role, content: m.content }))
    setMessages(prev => [
      ...prev,
      { role: 'user', content: text },
      { role: 'assistant', content: '', agent: null },
    ])
    setInput('')
    if (textareaRef.current) textareaRef.current.style.height = '24px'
    setStreaming(true)

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text, model, history }),
      })

      const reader = res.body.getReader()
      const decoder = new TextDecoder()

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        const chunk = decoder.decode(value)
        for (const line of chunk.split('\n')) {
          if (!line.startsWith('data: ')) continue
          const payload = line.slice(6)
          if (payload === '[DONE]') break
          try {
            const { content, error, meta } = JSON.parse(payload)
            if (error) throw new Error(error)
            if (meta?.route) {
              setMessages(prev => {
                const updated = [...prev]
                updated[updated.length - 1] = { ...updated[updated.length - 1], agent: meta.route }
                return updated
              })
            }
            if (content) {
              setMessages(prev => {
                const updated = [...prev]
                const last = updated[updated.length - 1]
                updated[updated.length - 1] = { ...last, content: last.content + content }
                return updated
              })
            }
          } catch { /* ignore parse errors */ }
        }
      }
    } catch (e) {
      setMessages(prev => {
        const updated = [...prev]
        updated[updated.length - 1] = { ...updated[updated.length - 1], content: `Error: ${e.message}` }
        return updated
      })
    } finally {
      setStreaming(false)
    }
  }

  const onKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() }
  }

  const canSend = !streaming && input.trim()

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100dvh', maxWidth: 800, margin: '0 auto' }}>

      {/* Header */}
      <header style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '14px 20px', borderBottom: '1px solid var(--border)',
        background: 'var(--surface)', flexShrink: 0,
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={{
            width: 32, height: 32, borderRadius: 8, background: 'var(--accent)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 700, fontSize: 16,
          }}>A</div>
          <span style={{ fontSize: 16, fontWeight: 600 }}>AskOps</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12, color: 'var(--text-muted)' }}>
          <div style={{ width: 7, height: 7, borderRadius: '50%', background: ollamaOk ? '#22c55e' : '#ef4444' }} />
          {ollamaOk === null ? 'connecting…' : ollamaOk ? 'Ollama connected' : 'Ollama unreachable'}
        </div>
      </header>

      {/* Model selector */}
      {models.length > 0 && (
        <div style={{
          display: 'flex', alignItems: 'center', gap: 8, padding: '8px 20px',
          background: 'var(--surface)', borderBottom: '1px solid var(--border)', flexShrink: 0,
        }}>
          <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>Model</span>
          <select
            style={{
              background: 'var(--surface2)', border: '1px solid var(--border)', borderRadius: 6,
              color: 'var(--text)', fontSize: 12, padding: '4px 8px', cursor: 'pointer', outline: 'none',
            }}
            value={model} onChange={e => setModel(e.target.value)}
          >
            {models.map(m => <option key={m} value={m}>{m}</option>)}
          </select>
        </div>
      )}

      {/* Messages */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '20px', display: 'flex', flexDirection: 'column', gap: 16 }}>
        {messages.length === 0 ? (
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 12, color: 'var(--text-muted)' }}>
            <div style={{ fontSize: 40 }}>🤖</div>
            <div style={{ fontSize: 18, fontWeight: 600, color: 'var(--text)' }}>AskOps Assistant</div>
            <div style={{ fontSize: 13, textAlign: 'center', maxWidth: 340, lineHeight: 1.6 }}>
              Powered by Ollama · {model || 'loading…'}<br />
              <span style={{ opacity: 0.7 }}>Agentes: KB · Salesforce · Action · Supervisor</span>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginTop: 8, width: '100%', maxWidth: 340 }}>
              {[
                'How do I reset a user\'s password?',
                'What\'s the status of case #2?',
                'Escalate ticket #1',
                'What is the SLA for critical issues?',
              ].map(q => (
                <button key={q} onClick={() => { setInput(q); textareaRef.current?.focus() }}
                  style={{
                    background: 'var(--surface2)', border: '1px solid var(--border)', borderRadius: 8,
                    color: 'var(--text-muted)', fontSize: 12, padding: '8px 12px', cursor: 'pointer',
                    textAlign: 'left', transition: 'border-color 0.15s',
                  }}>
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg, i) => (
            <div key={i} style={{ display: 'flex', flexDirection: 'column', alignItems: msg.role === 'user' ? 'flex-end' : 'flex-start' }}>
              {msg.role === 'assistant' && <AgentBadge route={msg.agent} />}
              <div style={{
                ...(msg.role === 'assistant'
                  ? { width: '82%' }
                  : { maxWidth: '82%', width: 'fit-content' }),
                padding: '10px 14px',
                borderRadius: bubbleRadius(msg.role),
                background: msg.role === 'user' ? 'var(--user-bubble)' : 'var(--assistant-bubble)',
                fontSize: 14, lineHeight: 1.65, whiteSpace: 'pre-wrap', wordBreak: 'break-word',
                overflowWrap: 'break-word',
                border: msg.role === 'assistant' ? '1px solid var(--border)' : 'none',
              }}>
                {msg.content || (streaming && i === messages.length - 1
                  ? <span style={{ color: 'var(--text-muted)' }}>▍</span>
                  : null)}
              </div>
            </div>
          ))
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div style={{ padding: '12px 20px 16px', background: 'var(--surface)', borderTop: '1px solid var(--border)', flexShrink: 0 }}>
        <div style={{
          display: 'flex', gap: 10, alignItems: 'flex-end',
          background: 'var(--surface2)', border: '1px solid var(--border)',
          borderRadius: 16, padding: '8px 12px',
        }}>
          <textarea
            ref={textareaRef}
            style={{
              flex: 1, background: 'transparent', border: 'none', outline: 'none',
              color: 'var(--text)', fontSize: 14, lineHeight: 1.5, resize: 'none',
              fontFamily: 'inherit', minHeight: 24, maxHeight: 120,
            }}
            value={input}
            onChange={e => { setInput(e.target.value); autoResize(e) }}
            onKeyDown={onKeyDown}
            placeholder="Preguntá algo… (Enter para enviar, Shift+Enter para nueva línea)"
            rows={1}
            disabled={streaming}
          />
          <button
            style={{
              background: canSend ? 'var(--accent)' : 'var(--border)',
              border: 'none', borderRadius: 8, width: 34, height: 34, flexShrink: 0,
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              cursor: canSend ? 'pointer' : 'default', transition: 'background 0.15s',
            }}
            onClick={send} disabled={!canSend}
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <line x1="22" y1="2" x2="11" y2="13" /><polygon points="22 2 15 22 11 13 2 9 22 2" />
            </svg>
          </button>
        </div>
      </div>
    </div>
  )
}

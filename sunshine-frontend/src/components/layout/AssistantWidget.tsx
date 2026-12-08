import { FormEvent, useEffect, useRef, useState } from 'react'
import { Bot, MessageCircle, Send, Sparkles, X } from 'lucide-react'
import { api } from '@/lib/api'

type Turn = { role: 'user' | 'assistant'; content: string }
type Answer = { answer: string; mode: 'ai' | 'guide' }

const suggestions = [
  '¿Cómo registro una camioneta?',
  '¿Cómo registro un contenedor?',
  '¿Cómo agrego una foto al movimiento?'
]

export function AssistantWidget() {
  const [open, setOpen] = useState(false)
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState<Turn[]>([])
  const [mode, setMode] = useState<'ai' | 'guide'>('guide')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => { scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' }) }, [messages, sending, open])
  useEffect(() => { api.get<{ mode: 'ai' | 'guide' }>('/asistente/estado').then((status) => setMode(status.mode)).catch(() => undefined) }, [])

  const ask = async (value = question) => {
    const text = value.trim()
    if (!text || sending) return
    const history = messages.slice(-8)
    setMessages((current) => [...current, { role: 'user', content: text }])
    setQuestion('')
    setSending(true)
    setError('')
    try {
      const result = await api.post<Answer>('/asistente/preguntar', { question: text, history })
      setMode(result.mode)
      setMessages((current) => [...current, { role: 'assistant', content: result.answer }])
    } catch {
      setError('No pude responder en este momento. Revisa tu conexión e inténtalo otra vez.')
    } finally {
      setSending(false)
    }
  }

  const submit = (event: FormEvent<HTMLFormElement>) => { event.preventDefault(); void ask() }

  return <div className="fixed bottom-24 right-4 z-[60] flex flex-col items-end gap-3 md:bottom-6 md:right-6">
    {open && <section className="flex h-[min(70vh,560px)] w-[min(92vw,390px)] flex-col overflow-hidden rounded-2xl border border-orange-900/10 bg-white shadow-2xl" aria-label="Asistente Sunshine">
      <header className="flex items-center justify-between bg-gradient-to-r from-[#973712] to-[#de5a16] px-4 py-3 text-white">
        <div className="flex items-center gap-3"><span className="flex h-9 w-9 items-center justify-center rounded-xl bg-white/10 text-sunshine-200"><Bot className="h-5 w-5"/></span><div><h2 className="text-sm font-semibold">Asistente Sunshine</h2><p className="mt-0.5 flex items-center gap-1 text-[10px] text-sunshine-50/80"><Sparkles className="h-3 w-3"/>{mode === 'ai' ? 'IA activa' : 'Guía de la aplicación'}</p></div></div>
        <button type="button" onClick={() => setOpen(false)} aria-label="Cerrar asistente" className="rounded-lg p-2 text-white/75 transition hover:bg-white/10 hover:text-white"><X className="h-4 w-4"/></button>
      </header>
      <div ref={scrollRef} className="flex-1 space-y-3 overflow-y-auto bg-[#fdf9f4] p-4" aria-live="polite">
        {messages.length === 0 && <div className="rounded-xl border border-orange-100 bg-white p-4 shadow-sm"><p className="text-sm font-semibold text-gray-900">¿En qué te ayudo?</p><p className="mt-1 text-xs leading-5 text-gray-500">Consulta cómo usar los módulos y los procesos de la aplicación.</p><div className="mt-3 space-y-2">{suggestions.map((item) => <button key={item} type="button" onClick={() => void ask(item)} className="block w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-left text-xs font-medium text-[#973712] transition hover:border-orange-300 hover:bg-orange-50">{item}</button>)}</div></div>}
        {messages.map((item, index) => <div key={`${item.role}-${index}`} className={`max-w-[88%] whitespace-pre-wrap rounded-2xl px-3.5 py-2.5 text-sm leading-5 ${item.role === 'user' ? 'ml-auto rounded-br-md bg-[#973712] text-white' : 'rounded-bl-md border border-gray-200 bg-white text-gray-700 shadow-sm'}`}>{item.content}</div>)}
        {sending && <div className="w-fit rounded-2xl rounded-bl-md border border-gray-200 bg-white px-3.5 py-2.5 text-xs text-gray-500">Preparando respuesta…</div>}
        {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-xs text-red-700">{error}</p>}
      </div>
      <div className={`border-t px-4 py-2 text-[10px] leading-4 ${mode === 'ai' ? 'border-orange-100 bg-orange-50/80 text-orange-900' : 'border-orange-100 bg-orange-50/80 text-orange-900'}`}>{mode === 'ai' ? 'Las preguntas se envían al proveedor de IA configurado. No incluyas claves ni información sensible.' : 'Guía local. Para responder preguntas abiertas con IA generativa, el administrador debe configurar AI_API_KEY en el archivo .env y reiniciar la API.'}</div>
      <form onSubmit={submit} className="flex items-end gap-2 border-t border-gray-100 bg-white p-3">
        <textarea value={question} onChange={(event) => setQuestion(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); void ask() } }} maxLength={2000} rows={1} placeholder="Escribe tu pregunta…" aria-label="Tu pregunta" className="max-h-24 min-h-10 flex-1 resize-y rounded-xl border border-gray-200 px-3 py-2.5 text-sm text-gray-800 outline-none placeholder:text-gray-400 focus:border-sunshine-600 focus:ring-2 focus:ring-sunshine-100" />
        <button type="submit" disabled={!question.trim() || sending} aria-label="Enviar pregunta" className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-sunshine-600 text-white transition hover:bg-sunshine-700 disabled:cursor-not-allowed disabled:opacity-40"><Send className="h-4 w-4"/></button>
      </form>
    </section>}
    <button type="button" onClick={() => setOpen((value) => !value)} aria-label={open ? 'Cerrar asistente' : 'Abrir asistente de ayuda'} className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#973712] text-white shadow-xl ring-4 ring-white transition hover:-translate-y-0.5 hover:bg-[#bc4412] focus-visible:outline-none focus-visible:ring-orange-300">
      {open ? <X className="h-6 w-6"/> : <span className="relative"><MessageCircle className="h-6 w-6"/><Sparkles className="absolute -right-2 -top-2 h-3.5 w-3.5 text-orange-300"/></span>}
    </button>
  </div>
}


import { useState } from 'react'
import { Link } from 'react-router-dom'
import { askSlotSaver } from './api'

export default function AskSlotSaver() {
  const [message, setMessage] = useState('')

  const [messages, setMessages] = useState([
    {
      sender: 'assistant',
      text: 'Hello! I can help staff understand appointment risks, review waitlist information, and explore clinic policies. What would you like to know?',
    },
  ])

  const [loading, setLoading] = useState(false)

  async function handleSend(e) {
    e.preventDefault()

    if (!message.trim() || loading) return

    const userMessage = message.trim()

    setMessages((previous) => [
      ...previous,
      { sender: 'user', text: userMessage },
    ])

    setMessage('')
    setLoading(true)

    try {
      const result = await askSlotSaver(userMessage)

      setMessages((previous) => [
        ...previous,
        {
          sender: 'assistant',
          text: result.answer,
          sources: result.sources || [],
          match: result.match,
        },
      ])
    } catch (err) {
      setMessages((previous) => [
        ...previous,
        {
          sender: 'assistant',
          text: `Sorry, I couldn't process your question. ${err.message}`,
          sources: [],
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <section>
      <Link to="/" className="text-sm text-blue-600 hover:underline">
        ← Back to Tomorrow's Board
      </Link>

      <div className="mt-5 overflow-hidden rounded-lg border border-slate-200 bg-white">
        <div className="border-b border-slate-200 p-5">
          <h2 className="text-xl font-semibold">Ask SlotSaver</h2>
          <p className="mt-1 text-sm text-slate-500">
            Your AI assistant for appointment and clinic policy support
          </p>
        </div>

        <div className="min-h-80 space-y-4 bg-slate-50 p-5">
          {messages.map((item, index) => (
            <div
              key={index}
              className={`flex ${
                item.sender === 'user'
                  ? 'justify-end'
                  : 'justify-start'
              }`}
            >
              <div
                className={`max-w-lg rounded-lg p-4 shadow-sm ${
                  item.sender === 'user'
                    ? 'bg-blue-600 text-white'
                    : 'bg-white text-slate-700'
                }`}
              >
                <p className="mb-1 text-xs font-semibold">
                  {item.sender === 'user'
                    ? 'You'
                    : 'SlotSaver Assistant'}
                </p>

                <p className="whitespace-pre-wrap text-sm">
                  {item.text}
                </p>

                {item.sources?.length > 0 && (
                  <div className="mt-4 border-t border-slate-200 pt-3">
                    <p className="mb-2 text-xs font-semibold">
                      Policy Sources
                    </p>

                    {item.sources.map((source, sourceIndex) => (
                      <div
                        key={sourceIndex}
                        className="mb-3 rounded-md bg-slate-50 p-3 text-slate-700"
                      >
                        <p className="text-xs font-semibold">
                          {source.title}
                        </p>

                        <p className="mt-1 text-xs text-slate-500">
                          {source.source_file}
                        </p>

                        <p className="mt-2 text-xs">
                          {source.content}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <p className="text-sm text-slate-500">
              SlotSaver is thinking...
            </p>
          )}
        </div>

        <form
          onSubmit={handleSend}
          className="flex gap-3 border-t border-slate-200 p-4"
        >
          <input
            type="text"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Ask SlotSaver a question..."
            disabled={loading}
            className="min-w-0 flex-1 rounded-md border border-slate-300 px-3 py-2 text-sm"
          />

          <button
            type="submit"
            disabled={!message.trim() || loading}
            className="rounded-md bg-blue-600 px-5 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? 'Sending...' : 'Send'}
          </button>
        </form>
      </div>
    </section>
  )
}

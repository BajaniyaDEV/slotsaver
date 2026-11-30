
import { useState } from 'react'
import { Link } from 'react-router-dom'

export default function AskSlotSaver() {
  const [message, setMessage] = useState('')

  const [messages, setMessages] = useState([
    {
      sender: 'assistant',
      text: 'Hello! I can help staff understand appointment risks, review waitlist information, and explore scheduling options. What would you like to know?',
    },
  ])

  function handleSend(e) {
    e.preventDefault()

    if (!message.trim()) return

    const userMessage = message.trim()

    setMessages((previous) => [
      ...previous,
      { sender: 'user', text: userMessage },
      {
        sender: 'assistant',
        text: 'Thank you for your question! This is a demo response. The live SlotSaver AI assistant will be connected when the AI service is available.',
      },
    ])

    setMessage('')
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
            Your AI assistant for appointment and waitlist support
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

                <p className="text-sm">{item.text}</p>
              </div>
            </div>
          ))}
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
            className="min-w-0 flex-1 rounded-md border border-slate-300 px-3 py-2 text-sm"
          />

          <button
            type="submit"
            disabled={!message.trim()}
            className="rounded-md bg-blue-600 px-5 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            Send
          </button>
        </form>

      </div>
    </section>
  )
}

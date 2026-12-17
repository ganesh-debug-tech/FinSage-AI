import { useEffect, useRef, useState } from "react";

import { getApiErrorMessage } from "../services/api.js";
import { fetchChatHistory, sendChatMessage } from "../services/chat.js";

const SUGGESTIONS = [
  "How much did I spend this month?",
  "Show my spending by category",
  "What's my balance?",
  "How are my budgets?",
  "How are my savings goals?",
  "How much will I spend by the end of the month?",
  "What if I cut Food spending by 20%?",
  "What should I do to improve my finances?",
];

const INTENT_LABELS = {
  spending_total: "Spending",
  category_spending: "Categories",
  income_total: "Income",
  balance: "Balance",
  overview: "Overview",
  budget_status: "Budgets",
  goal_progress: "Goals",
  recent_transactions: "Recent activity",
  spending_forecast: "Forecast",
  what_if: "What-if",
  recommendations: "Advice",
  help: "Help",
  out_of_scope: "Off-topic",
  unknown: "Hint",
};

function MessageBubble({ message }) {
  const isUser = message.role === "user";
  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={
          isUser
            ? "max-w-[85%] rounded-2xl rounded-br-md bg-brand-500 px-4 py-2.5 text-sm leading-relaxed text-white shadow-lg shadow-brand-600/20"
            : "max-w-[85%] rounded-2xl rounded-bl-md border border-white/10 bg-ink-850 px-4 py-2.5 text-sm leading-relaxed text-slate-200"
        }
      >
        <p className="whitespace-pre-line">{message.text}</p>
        {!isUser && (message.intent || message.usedLlm) && (
          <div className="mt-2 flex flex-wrap items-center gap-2 text-[10px] text-slate-500">
            <span className="rounded bg-white/5 px-1.5 py-0.5 font-semibold uppercase tracking-wider">
              {INTENT_LABELS[message.intent] ?? "Answer"}
            </span>
            {message.usedLlm && <span>LLM-polished</span>}
          </div>
        )}
      </div>
    </div>
  );
}

function TypingBubble() {
  return (
    <div className="flex justify-start">
      <div className="flex items-center gap-1.5 rounded-2xl rounded-bl-md border border-white/10 bg-ink-850 px-4 py-3">
        <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-brand-400" />
        <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-brand-400 [animation-delay:120ms]" />
        <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-brand-400 [animation-delay:240ms]" />
      </div>
    </div>
  );
}

export default function Chat() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const scrollRef = useRef(null);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const data = await fetchChatHistory({ limit: 50 });
        if (!active) return;
        const chronological = [...(data.items ?? [])].reverse();
        setMessages(
          chronological.flatMap((item) => [
            { key: `h${item.id}-q`, role: "user", text: item.question },
            { key: `h${item.id}-a`, role: "assistant", text: item.answer },
          ])
        );
      } catch (err) {
        if (active) {
          setError(getApiErrorMessage(err, "Unable to load chat history."));
        }
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const node = scrollRef.current;
    if (node) node.scrollTop = node.scrollHeight;
  }, [messages, sending]);

  async function ask(question) {
    const trimmed = question.trim();
    if (!trimmed || sending) return;

    setError("");
    setInput("");
    setMessages((current) => [
      ...current,
      { key: `u-${Date.now()}`, role: "user", text: trimmed },
    ]);
    setSending(true);

    try {
      const data = await sendChatMessage(trimmed);
      setMessages((current) => [
        ...current,
        {
          key: `a-${data.id}`,
          role: "assistant",
          text: data.answer,
          intent: data.intent,
          usedLlm: data.used_llm,
        },
      ]);
    } catch (err) {
      setError(
        getApiErrorMessage(err, "Unable to get an answer. Please try again.")
      );
    } finally {
      setSending(false);
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    ask(input);
  }

  return (
    <div className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
      <header>
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand-400">
          Phase 7 · AI Assistant
        </p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-white">
          Ask FinSage AI
        </h1>
        <p className="mt-1.5 text-sm text-slate-400">
          Answers are computed deterministically from your own records. Advice is
          educational and limited to your FinSage data — investment, tax, legal and
          medical questions are declined.
        </p>
      </header>

      <section
        aria-label="Chat with FinSage AI"
        className="mt-6 flex h-[62vh] min-h-[430px] flex-col overflow-hidden rounded-2xl border border-white/10 bg-ink-900/60"
      >
        <div
          ref={scrollRef}
          className="flex-1 space-y-4 overflow-y-auto p-4 sm:p-5"
        >
          {loading ? (
            <div className="space-y-3">
              <div className="ml-auto h-12 w-2/3 animate-pulse rounded-2xl bg-white/5" />
              <div className="h-20 w-3/4 animate-pulse rounded-2xl bg-white/5" />
            </div>
          ) : messages.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center gap-3 px-4 text-center">
              <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-400 to-brand-600 text-xl font-extrabold text-white shadow-lg shadow-brand-600/30">
                F
              </span>
              <h2 className="text-lg font-semibold text-white">Your money, explained</h2>
              <p className="max-w-md text-sm leading-relaxed text-slate-400">
                Ask about spending, income, balance, budgets or savings goals — or
                request suggestions. Every figure comes from your own FinSage records.
              </p>
              <div className="mt-2 flex flex-wrap justify-center gap-2">
                {SUGGESTIONS.map((suggestion) => (
                  <button
                    key={suggestion}
                    type="button"
                    onClick={() => ask(suggestion)}
                    className="rounded-full border border-white/10 bg-white/5 px-3 py-1.5 text-xs font-medium text-slate-300 transition hover:border-brand-500/40 hover:bg-brand-500/10 hover:text-brand-200"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((message) => (
              <MessageBubble key={message.key} message={message} />
            ))
          )}
          {sending && <TypingBubble />}
        </div>

        {error && (
          <p
            role="alert"
            className="mx-4 mb-2 rounded-xl border border-rose-400/20 bg-rose-400/5 px-3 py-2 text-xs text-rose-300 sm:mx-5"
          >
            {error}
          </p>
        )}

        {messages.length > 0 && !loading && (
          <div className="flex gap-2 overflow-x-auto border-t border-white/5 px-3 py-2">
            {SUGGESTIONS.slice(0, 3).map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                onClick={() => ask(suggestion)}
                disabled={sending}
                className="shrink-0 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-[11px] font-medium text-slate-400 transition hover:text-slate-200 disabled:opacity-50"
              >
                {suggestion}
              </button>
            ))}
          </div>
        )}

        <form
          onSubmit={handleSubmit}
          className="flex items-center gap-2 border-t border-white/5 p-3"
        >
          <label htmlFor="chat-input" className="sr-only">
            Ask FinSage AI
          </label>
          <input
            id="chat-input"
            type="text"
            value={input}
            onChange={(event) => setInput(event.target.value)}
            maxLength={500}
            placeholder="Ask about your spending, budgets or goals…"
            autoComplete="off"
            className="min-w-0 flex-1 rounded-xl border border-white/10 bg-ink-850 px-3.5 py-2.5 text-sm text-slate-200 outline-none transition placeholder:text-slate-500 focus:border-brand-500/70 focus:ring-2 focus:ring-brand-500/20"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="rounded-xl bg-brand-500 px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-brand-600/30 transition hover:bg-brand-600 disabled:cursor-not-allowed disabled:opacity-50"
          >
            Send
          </button>
        </form>
      </section>

      <p className="mt-3 text-center text-xs text-slate-500">
        Personal-finance questions only · educational, not professional advice ·
        history is private to your account.
      </p>
    </div>
  );
}

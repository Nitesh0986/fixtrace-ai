import React, { useState } from "react";
import { Bot, Send, Sparkles } from "lucide-react";
import { api, getApiErrorMessage } from "../services/api";

interface AssistantRecord {
  code: string;
  title: string;
  location: string;
  detail: string;
}

const QUICK_PROMPTS = [
  "Which interventions need immediate attention?",
  "Which interventions remain unverified?",
  "Which inspections are overdue?",
  "Which locations have deteriorating infrastructure?",
];

export const AssistantPanel: React.FC = () => {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [answer, setAnswer] = useState<string | null>(null);
  const [records, setRecords] = useState<AssistantRecord[]>([]);
  const [error, setError] = useState<string | null>(null);

  const ask = async (q: string) => {
    if (!q.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.post<{ answer: string; records: AssistantRecord[] }>(
        "/api/analytics/assistant",
        { question: q }
      );
      setAnswer(res.data.answer);
      setRecords(res.data.records || []);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-[#35D6C5]/15 border border-[#35D6C5]/30 flex items-center justify-center text-[#35D6C5]">
            <Bot className="w-4 h-4" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-[#F4F7FC]">AI Inspection Assistant</h3>
            <p className="text-xs text-[#94A3B8]">Queries live intervention, inspection & alert records</p>
          </div>
        </div>
        <span className="inline-flex items-center gap-1 text-[11px] text-[#35D6C5]">
          <Sparkles className="w-3 h-3" /> Evidence-Grounded
        </span>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {QUICK_PROMPTS.map((p) => (
          <button
            key={p}
            type="button"
            onClick={() => {
              setQuestion(p);
              ask(p);
            }}
            className="text-[11px] px-2.5 py-1 rounded-md bg-[#101827] border border-slate-700/80 text-slate-300 hover:border-[#35D6C5] hover:text-[#35D6C5] transition-colors"
          >
            {p}
          </button>
        ))}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          ask(question);
        }}
        className="flex flex-col sm:flex-row gap-2"
      >
        <input
          type="text"
          aria-label="Ask AI Inspection Assistant"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask about overdue inspections, INT-001 evidence, or priority sites..."
          className="flex-1 min-w-0 bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2 text-sm text-[#F4F7FC] placeholder:text-slate-500 focus:outline-none focus:border-[#35D6C5]"
        />
        <button
          type="submit"
          disabled={loading}
          className="px-4 py-2 rounded-lg bg-[#35D6C5] text-[#080D18] font-semibold text-sm hover:bg-[#2bc0b0] disabled:opacity-50 inline-flex items-center gap-1.5"
        >
          <Send className="w-3.5 h-3.5" />
          {loading ? "Querying..." : "Ask"}
        </button>
      </form>

      {error && (
        <div className="text-xs text-[#FF5C68] bg-[#FF5C68]/10 border border-[#FF5C68]/30 rounded-lg p-3">
          {error}
        </div>
      )}

      {answer && (
        <div className="bg-[#101827] border border-slate-800 rounded-lg p-3.5 space-y-2.5">
          <p className="text-sm text-[#F4F7FC]">{answer}</p>
          {records.length > 0 && (
            <div className="divide-y divide-slate-800">
              {records.map((r) => (
                <div key={r.code} className="py-2 flex items-center justify-between gap-4 text-xs">
                  <div>
                    <span className="font-mono font-semibold text-[#35D6C5] mr-2">{r.code}</span>
                    <span className="text-[#F4F7FC] font-medium">{r.title}</span>
                    <div className="text-[#94A3B8]">{r.location}</div>
                  </div>
                  <span className="text-slate-300 shrink-0 text-right">{r.detail}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

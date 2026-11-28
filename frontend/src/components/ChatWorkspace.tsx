import React, { useState, useRef, useEffect } from 'react';
import {
  RotateCcw,
  Bookmark,
  PlusCircle,
  HelpCircle,
  ArrowUp,
  GraduationCap,
  ShieldCheck,
  ShieldAlert,
  Loader2,
} from 'lucide-react';
import { ChatMessage, Lecture } from '../types/study';
import { FormattedText } from './FormattedText';

interface ChatWorkspaceProps {
  messages: ChatMessage[];
  activeLecture?: Lecture;
  hasReadySources: boolean;
  isSending: boolean;
  onSendMessage: (text: string) => void;
  onResetChat: () => void;
  onOpenCitation: (lectureId: string, slideNumber: number) => void;
  onCreateFlashcardFromMessage: (content: string) => void;
  onQuizMeFromMessage: (content: string) => void;
}

export const ChatWorkspace: React.FC<ChatWorkspaceProps> = ({
  messages,
  activeLecture,
  hasReadySources,
  isSending,
  onSendMessage,
  onResetChat,
  onOpenCitation,
  onCreateFlashcardFromMessage,
  onQuizMeFromMessage,
}) => {
  const [input, setInput] = useState('');
  const listRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Scroll ONLY the internal chat container — never scroll the outer webpage!
  useEffect(() => {
    const el = listRef.current;
    if (el) {
      el.scrollTop = el.scrollHeight;
    }
  }, [messages, isSending]);

  // Keep input focused automatically without ever scrolling the page
  useEffect(() => {
    if (!isSending) {
      inputRef.current?.focus({ preventScroll: true });
    }
  }, [isSending]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isSending) return;
    onSendMessage(input.trim());
    setInput('');
    requestAnimationFrame(() => {
      inputRef.current?.focus({ preventScroll: true });
    });
  };

  return (
    <div className="flex flex-col h-full min-h-0">
      {/* Sub-header Scope Bar */}
      <div className="px-4 py-2 border-b border-slate-100 bg-[#faf9f6] flex items-center justify-between text-[11px] text-slate-500 shrink-0">
        <span className="truncate">
          Scope:{' '}
          <strong className="text-slate-700">
            {activeLecture
              ? `Lecture ${activeLecture.number} (${activeLecture.title})`
              : 'All Indexed Lectures'}
          </strong>
        </span>
        <button
          onClick={onResetChat}
          disabled={messages.length === 0 || isSending}
          className="inline-flex items-center gap-1 text-xs text-slate-500 hover:text-slate-800 disabled:opacity-40 px-2 py-0.5 rounded hover:bg-slate-200/60 transition-colors shrink-0"
        >
          <RotateCcw className="w-3 h-3" />
          Reset Chat
        </button>
      </div>

      {/* Messages (internal scroll only) */}
      <div ref={listRef} className="flex-1 min-h-0 overflow-y-auto p-5 space-y-5">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center max-w-md mx-auto py-8 space-y-3">
            <div className="w-11 h-11 rounded-2xl bg-blue-50 text-[#1d4ed8] flex items-center justify-center">
              <GraduationCap className="w-6 h-6" />
            </div>
            <h3 className="text-sm font-semibold text-slate-900">
              {hasReadySources
                ? 'Ask anything grounded in your analyzed slides'
                : 'Analyze a PDF on the left to unlock Grounded Q&A'}
            </h3>
            <p className="text-xs text-slate-500 leading-relaxed">
              Every answer runs through Hybrid Search (BGE + BM25) and a Cross-Encoder Relevance Gate.
              Click any citation badge to jump directly to that slide in the built-in PDF viewer.
            </p>
            {hasReadySources && (
              <div className="flex flex-wrap justify-center gap-2 pt-2">
                {[
                  'Summarize the key concepts from this lecture',
                  'Explain any diagrams or formulas covered in these slides',
                ].map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    onClick={() => {
                      onSendMessage(prompt);
                      inputRef.current?.focus({ preventScroll: true });
                    }}
                    className="text-xs px-3 py-1.5 rounded-full bg-[#faf9f6] border border-slate-200 hover:border-[#1d4ed8] hover:text-[#1d4ed8] text-slate-600 transition-colors"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            )}
          </div>
        ) : (
          messages.map((msg) =>
            msg.role === 'user' ? (
              <div key={msg.id} className="flex justify-end items-start gap-2.5">
                <div className="max-w-[82%]">
                  <div className="bg-[#f1f0ec] text-slate-800 text-sm leading-relaxed px-4 py-3 rounded-2xl rounded-tr-sm">
                    {msg.content}
                  </div>
                  {msg.timestamp && (
                    <div className="text-[10px] text-slate-400 text-right mt-1">
                      {msg.timestamp}
                    </div>
                  )}
                </div>
                <div className="w-7 h-7 rounded-full bg-[#1d4ed8] text-white text-[10px] font-semibold flex items-center justify-center shrink-0 mt-0.5">
                  ME
                </div>
              </div>
            ) : (
              <div key={msg.id} className="flex items-start gap-2.5">
                <div className="w-7 h-7 rounded-lg bg-blue-50 text-[#1d4ed8] flex items-center justify-center shrink-0 mt-0.5">
                  <GraduationCap className="w-4 h-4" />
                </div>
                <div className="flex-1 bg-[#faf9f6] border border-slate-200/70 rounded-2xl rounded-tl-sm p-4 space-y-3">
                  {msg.status && (
                    <div className="flex items-center gap-1.5 text-[11px] font-medium">
                      {msg.status === 'ANSWERED' ? (
                        <span className="inline-flex items-center gap-1 text-emerald-700 bg-emerald-50 border border-emerald-200/60 px-2 py-0.5 rounded-full">
                          <ShieldCheck className="w-3 h-3" />
                          Grounded ({Math.round((msg.confidence || 0) * 100)}% relevance)
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-amber-700 bg-amber-50 border border-amber-200/60 px-2 py-0.5 rounded-full">
                          <ShieldAlert className="w-3 h-3" />
                          Blocked by Relevance Gate
                        </span>
                      )}
                    </div>
                  )}

                  <FormattedText text={msg.content} />

                  <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-200/60">
                    <div className="flex flex-wrap items-center gap-1.5">
                      {(msg.citations && msg.citations.length > 0 ? msg.citations : []).map(
                        (cite, cIdx) =>
                          cite.lectureId ? (
                            <button
                              key={cIdx}
                              type="button"
                              onClick={() => onOpenCitation(cite.lectureId!, cite.slideNumber)}
                              title="Open this slide in the built-in PDF viewer"
                              className="inline-flex items-center gap-1 text-[11px] font-medium text-[#1d4ed8] bg-blue-50/80 hover:bg-blue-100 px-2 py-0.5 rounded-md transition-colors cursor-pointer"
                            >
                              <Bookmark className="w-3 h-3" />
                              {cite.lectureName}, Slide {cite.slideNumber}
                              {cite.tag === 'DIAGRAM' ? ' [Diagram]' : ''}
                            </button>
                          ) : (
                            <span
                              key={cIdx}
                              className="inline-flex items-center gap-1 text-[11px] font-medium text-[#1d4ed8] bg-blue-50/80 px-2 py-0.5 rounded-md"
                            >
                              <Bookmark className="w-3 h-3" />
                              {cite.lectureName}, Slide {cite.slideNumber}
                              {cite.tag === 'DIAGRAM' ? ' [Diagram]' : ''}
                            </span>
                          )
                      )}
                    </div>

                    {msg.status === 'ANSWERED' && (
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => onCreateFlashcardFromMessage(msg.content)}
                          className="inline-flex items-center gap-1 text-xs font-medium text-slate-600 hover:text-[#1d4ed8] bg-white border border-slate-200 px-2.5 py-1 rounded-full transition-colors"
                        >
                          <PlusCircle className="w-3.5 h-3.5" />
                          Create Flashcard
                        </button>
                        <button
                          onClick={() => onQuizMeFromMessage(msg.content)}
                          className="inline-flex items-center gap-1 text-xs font-medium text-slate-600 hover:text-[#1d4ed8] bg-white border border-slate-200 px-2.5 py-1 rounded-full transition-colors"
                        >
                          <HelpCircle className="w-3.5 h-3.5" />
                          Quiz Me
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )
          )
        )}

        {isSending && (
          <div className="flex items-start gap-2.5">
            <div className="w-7 h-7 rounded-lg bg-blue-50 text-[#1d4ed8] flex items-center justify-center shrink-0">
              <Loader2 className="w-4 h-4 animate-spin" />
            </div>
            <div className="bg-[#faf9f6] border border-slate-200/70 rounded-2xl rounded-tl-sm px-4 py-3 text-xs text-slate-600">
              Searching slides, running Cross-Encoder gate, and generating grounded answer...
            </div>
          </div>
        )}
      </div>

      {/* Full-Width Clickable Composer */}
      <form onSubmit={handleSubmit} className="p-3.5 border-t border-slate-100 shrink-0">
        <div
          onClick={() => inputRef.current?.focus({ preventScroll: true })}
          className="flex items-center bg-[#faf9f6] border border-slate-200 rounded-xl pr-1.5 focus-within:border-[#1d4ed8] focus-within:ring-2 focus-within:ring-blue-100 transition-all cursor-text"
        >
          <input
            ref={inputRef}
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              isSending
                ? 'Generating reply... you can already type your next question'
                : 'Ask a question about your analyzed lectures, diagrams, or formulas...'
            }
            className="flex-1 bg-transparent text-sm text-slate-800 placeholder:text-slate-400 outline-none py-3 pl-4 pr-2"
          />
          <button
            type="submit"
            disabled={!input.trim() || isSending}
            onClick={(e) => e.stopPropagation()}
            className="w-8 h-8 rounded-lg bg-[#1d4ed8] hover:bg-blue-700 disabled:bg-slate-300 text-white flex items-center justify-center transition-colors shrink-0"
            aria-label="Send message"
          >
            {isSending ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <ArrowUp className="w-4 h-4" />
            )}
          </button>
        </div>
      </form>
    </div>
  );
};

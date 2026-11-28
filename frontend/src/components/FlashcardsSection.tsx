import React from 'react';
import { Layers, Plus, Play, Sparkles, Trash2 } from 'lucide-react';
import { FlashcardDeck } from '../types/study';

interface FlashcardsSectionProps {
  subjectTitle: string;
  decks: FlashcardDeck[];
  onOpenNewDeckModal: () => void;
  onStartReview: (deck: FlashcardDeck) => void;
  onDeleteDeck: (deckId: string) => void;
  onGenerateBothFromLectures: () => void;
}

export const FlashcardsSection: React.FC<FlashcardsSectionProps> = ({
  subjectTitle,
  decks,
  onOpenNewDeckModal,
  onStartReview,
  onDeleteDeck,
  onGenerateBothFromLectures,
}) => {
  return (
    <div className="bg-white rounded-xl border border-slate-200/80 p-4">
      <div className="flex items-center justify-between mb-3.5">
        <div className="flex items-center gap-2 min-w-0">
          <div className="w-7 h-7 rounded-lg bg-blue-50 text-[#1d4ed8] flex items-center justify-center shrink-0">
            <Layers className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <h3 className="text-sm font-semibold text-slate-900 leading-tight">
              Flashcards
            </h3>
            <p className="text-[11px] text-slate-500 truncate">{subjectTitle}</p>
          </div>
        </div>

        <button
          onClick={onOpenNewDeckModal}
          className="inline-flex items-center gap-1 text-xs font-medium text-[#1d4ed8] bg-blue-50 hover:bg-blue-100 px-2.5 py-1 rounded-full transition-colors shrink-0"
        >
          <Plus className="w-3.5 h-3.5" />
          Create
        </button>
      </div>

      {decks.length === 0 ? (
        <div className="text-center py-5 px-3 bg-[#faf9f6] rounded-lg border border-dashed border-slate-200">
          <p className="text-xs text-slate-500 mb-2">
            No flashcard decks yet.
          </p>
          <button
            onClick={onOpenNewDeckModal}
            className="text-xs font-medium text-[#1d4ed8] hover:underline"
          >
            Generate flashcards
          </button>
        </div>
      ) : (
        <div className="space-y-2.5 max-h-[220px] overflow-y-auto pr-0.5">
          {decks.map((deck) => {
            const masteryPct = Math.round(
              (deck.masteredCount / Math.max(deck.totalCards, 1)) * 100
            );
            return (
              <div
                key={deck.id}
                className="group p-3 rounded-lg bg-[#faf9f6] border border-slate-200/70"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h4 className="text-xs font-semibold text-slate-900 truncate">
                      {deck.title}
                    </h4>
                    <p className="text-[11px] text-slate-500 mt-0.5">
                      {deck.totalCards} Cards • {deck.lectureRef}
                    </p>
                  </div>

                  {deck.dueToday && deck.dueToday > 0 ? (
                    <span className="text-[11px] font-medium text-amber-700 bg-amber-50 px-2 py-0.5 rounded-full shrink-0">
                      Due: {deck.dueToday}
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full shrink-0">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                      {masteryPct}%
                    </span>
                  )}
                </div>

                <div className="mt-2.5 flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => onDeleteDeck(deck.id)}
                      title="Delete flashcard deck"
                      className="opacity-0 group-hover:opacity-100 p-1 rounded text-slate-400 hover:text-red-600 hover:bg-red-50 transition-all"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                    <span className="text-[11px] text-slate-500">
                      FSRS Spaced Repetition
                    </span>
                  </div>

                  <button
                    onClick={() => onStartReview(deck)}
                    className={`inline-flex items-center gap-1 text-xs font-medium px-3 py-1 rounded-md transition-colors ${
                      deck.dueToday && deck.dueToday > 0
                        ? 'bg-[#1d4ed8] text-white hover:bg-blue-700'
                        : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
                    }`}
                  >
                    <Play className="w-3 h-3 fill-current" />
                    Review
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      <button
        onClick={onGenerateBothFromLectures}
        className="w-full mt-3 py-2 px-3 rounded-lg border border-dashed border-slate-300 hover:border-[#1d4ed8] hover:bg-blue-50/40 text-xs font-medium text-slate-700 hover:text-[#1d4ed8] flex items-center justify-center gap-1.5 transition-colors"
      >
        <Sparkles className="w-3.5 h-3.5 text-[#1d4ed8]" />
        Generate Quiz + Cards from Lectures
      </button>
    </div>
  );
};

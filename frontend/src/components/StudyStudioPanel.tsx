import React, { useMemo, useState } from 'react';
import {
  BookOpenCheck,
  FileQuestion,
  Layers,
  Loader2,
  Play,
  RotateCcw,
  Sparkles,
  Trash2,
} from 'lucide-react';
import {
  FlashcardDeck,
  Lecture,
  NotebookAnalytics,
  Quiz,
} from '../types/study';
import { WeakTopicsCard } from './WeakTopicsCard';

type StudioFilter = 'all' | 'quizzes' | 'flashcards';

interface StudySet {
  id: string;
  title: string;
  lectureRef: string;
  quiz: Quiz | null;
  deck: FlashcardDeck | null;
}

interface StudyStudioPanelProps {
  subjectTitle: string;
  quizzes: Quiz[];
  decks: FlashcardDeck[];
  analytics: NotebookAnalytics | null;
  examDate: string | null;
  activeLecture?: Lecture;
  hasReadySources: boolean;
  isGenerating: boolean;
  onOpenGenerateModal: (mode: 'both' | 'quiz' | 'flashcards', topicTitle?: string) => void;
  onStartQuiz: (quiz: Quiz) => void;
  onStartReview: (deck: FlashcardDeck) => void;
  onDeleteQuiz: (quizId: string) => void;
  onDeleteDeck: (deckId: string) => void;
  onDeleteStudySet: (quizId: string, deckId: string) => void;
  onUpdateExamDate: (dateStr: string | null) => void;
}

function pairKey(title: string, lectureRef: string): string {
  return `${lectureRef.trim().toLowerCase()}::${title.trim().toLowerCase()}`;
}

/**
 * Pairs single-pass Quiz + FlashcardDeck bundles that share the same title & lectureRef
 * while preserving true newest-first chronological ordering for standalone items.
 */
function buildStudySets(quizzes: Quiz[], decks: FlashcardDeck[]): StudySet[] {
  const quizToDeck = new Map<number, number>();
  const deckToQuiz = new Map<number, number>();

  for (let qi = 0; qi < quizzes.length; qi++) {
    const qKey = pairKey(quizzes[qi].title, quizzes[qi].lectureRef);
    for (let di = 0; di < decks.length; di++) {
      if (deckToQuiz.has(di)) continue;
      if (pairKey(decks[di].title, decks[di].lectureRef) === qKey) {
        quizToDeck.set(qi, di);
        deckToQuiz.set(di, qi);
        break;
      }
    }
  }

  const emittedQuizzes = new Set<number>();
  const emittedDecks = new Set<number>();
  const sets: StudySet[] = [];

  let qi = 0;
  let di = 0;

  while (qi < quizzes.length || di < decks.length) {
    while (qi < quizzes.length && emittedQuizzes.has(qi)) qi++;
    while (di < decks.length && emittedDecks.has(di)) di++;
    if (qi >= quizzes.length && di >= decks.length) break;

    if (qi < quizzes.length && !quizToDeck.has(qi)) {
      const q = quizzes[qi];
      sets.push({
        id: `quiz-${q.id}`,
        title: q.title,
        lectureRef: q.lectureRef,
        quiz: q,
        deck: null,
      });
      emittedQuizzes.add(qi);
      qi++;
      continue;
    }

    if (di < decks.length && !deckToQuiz.has(di)) {
      const d = decks[di];
      sets.push({
        id: `deck-${d.id}`,
        title: d.title,
        lectureRef: d.lectureRef,
        quiz: null,
        deck: d,
      });
      emittedDecks.add(di);
      di++;
      continue;
    }

    if (qi < quizzes.length) {
      const matchedDi = quizToDeck.get(qi)!;
      const q = quizzes[qi];
      const d = decks[matchedDi];
      sets.push({
        id: `set-${q.id}-${d.id}`,
        title: q.title,
        lectureRef: q.lectureRef,
        quiz: q,
        deck: d,
      });
      emittedQuizzes.add(qi);
      emittedDecks.add(matchedDi);
      qi++;
    } else if (di < decks.length) {
      const d = decks[di];
      sets.push({
        id: `deck-${d.id}`,
        title: d.title,
        lectureRef: d.lectureRef,
        quiz: null,
        deck: d,
      });
      emittedDecks.add(di);
      di++;
    }
  }

  return sets;
}

export const StudyStudioPanel: React.FC<StudyStudioPanelProps> = ({
  subjectTitle,
  quizzes,
  decks,
  analytics,
  examDate,
  activeLecture,
  hasReadySources,
  isGenerating,
  onOpenGenerateModal,
  onStartQuiz,
  onStartReview,
  onDeleteQuiz,
  onDeleteDeck,
  onDeleteStudySet,
  onUpdateExamDate,
}) => {
  const [filter, setFilter] = useState<StudioFilter>('all');

  const studySets = useMemo(() => buildStudySets(quizzes, decks), [quizzes, decks]);

  const totalDueCards = useMemo(
    () => decks.reduce((sum, d) => sum + (d.dueToday || 0), 0),
    [decks]
  );

  const activeLectureRef = activeLecture ? `Lec ${activeLecture.number}` : null;

  const handlePrimaryGenerate = () => {
    const targetMode =
      filter === 'quizzes'
        ? 'quiz'
        : filter === 'flashcards'
        ? 'flashcards'
        : 'both';
    onOpenGenerateModal(targetMode);
  };

  const subtitle =
    quizzes.length === 0 && decks.length === 0
      ? subjectTitle
      : totalDueCards > 0
      ? `${studySets.length} ${studySets.length === 1 ? 'set' : 'sets'} • ${totalDueCards} due today`
      : `${quizzes.length} ${quizzes.length === 1 ? 'quiz' : 'quizzes'} • ${decks.length} ${
          decks.length === 1 ? 'deck' : 'decks'
        }`;

  return (
    <aside className="bg-white rounded-xl border border-slate-200/80 flex flex-col min-h-[480px] lg:min-h-0 lg:h-full overflow-hidden">
      {/* Unified Header + Single Prominent Generate CTA */}
      <div className="p-3 pb-2.5 border-b border-slate-100 flex items-center justify-between gap-2 shrink-0">
        <div className="flex items-center gap-2 min-w-0">
          <div className="w-7 h-7 rounded-lg bg-blue-50 text-[#1d4ed8] flex items-center justify-center shrink-0">
            <BookOpenCheck className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <h2 className="text-sm font-semibold text-slate-900 leading-tight">
              Study Studio
            </h2>
            <p className="text-[11px] text-slate-500 truncate">{subtitle}</p>
          </div>
        </div>

        <button
          type="button"
          disabled={isGenerating}
          onClick={handlePrimaryGenerate}
          title="Generate grounded 4-option Quiz & FSRS-6 Flashcards"
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#1d4ed8] hover:bg-blue-700 disabled:bg-blue-400 text-white text-xs font-medium transition-colors shadow-xs shrink-0"
        >
          {isGenerating ? (
            <>
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              <span>Working</span>
            </>
          ) : (
            <>
              <Sparkles className="w-3.5 h-3.5" />
              <span>Generate</span>
            </>
          )}
        </button>
      </div>

      {/* Live Generation Banner */}
      {isGenerating && (
        <div className="mx-3 mt-2.5 px-3 py-2 rounded-lg bg-blue-50/90 border border-blue-200 flex items-center gap-2 text-[11px] font-medium text-[#1d4ed8] shrink-0">
          <Loader2 className="w-3.5 h-3.5 animate-spin shrink-0" />
          <span className="leading-snug">
            Generating grounded Quiz &amp; Flashcards...
          </span>
        </div>
      )}

      {/* Compact Segmented Filter */}
      <div className="px-3 pt-2.5 pb-1.5 shrink-0">
        <div className="grid grid-cols-3 bg-slate-100 p-0.5 rounded-lg text-[11px] font-medium">
          <button
            type="button"
            onClick={() => setFilter('all')}
            className={`inline-flex items-center justify-center gap-1 py-1 px-1.5 rounded-md transition-colors ${
              filter === 'all'
                ? 'bg-white text-[#1d4ed8] shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <span>All</span>
            {studySets.length > 0 && (
              <span
                className={`text-[10px] px-1.5 rounded-full ${
                  filter === 'all'
                    ? 'bg-blue-50 text-[#1d4ed8]'
                    : 'bg-slate-200/80 text-slate-500'
                }`}
              >
                {studySets.length}
              </span>
            )}
          </button>

          <button
            type="button"
            onClick={() => setFilter('quizzes')}
            className={`inline-flex items-center justify-center gap-1 py-1 px-1.5 rounded-md transition-colors ${
              filter === 'quizzes'
                ? 'bg-white text-[#1d4ed8] shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <span>Quizzes</span>
            {quizzes.length > 0 && (
              <span
                className={`text-[10px] px-1.5 rounded-full ${
                  filter === 'quizzes'
                    ? 'bg-blue-50 text-[#1d4ed8]'
                    : 'bg-slate-200/80 text-slate-500'
                }`}
              >
                {quizzes.length}
              </span>
            )}
          </button>

          <button
            type="button"
            onClick={() => setFilter('flashcards')}
            className={`inline-flex items-center justify-center gap-1 py-1 px-1.5 rounded-md transition-colors ${
              filter === 'flashcards'
                ? 'bg-white text-[#1d4ed8] shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <span>Cards</span>
            {totalDueCards > 0 ? (
              <span className="text-[10px] font-semibold px-1.5 rounded-full bg-amber-100 text-amber-800">
                {totalDueCards}
              </span>
            ) : (
              decks.length > 0 && (
                <span
                  className={`text-[10px] px-1.5 rounded-full ${
                    filter === 'flashcards'
                      ? 'bg-blue-50 text-[#1d4ed8]'
                      : 'bg-slate-200/80 text-slate-500'
                  }`}
                >
                  {decks.length}
                </span>
              )
            )}
          </button>
        </div>
      </div>

      {/* Independent Scrollable Study List */}
      <div className="flex-1 min-h-[140px] overflow-y-auto px-3 py-2 space-y-2.5">
        {filter === 'all' && (
          <>
            {studySets.length === 0 ? (
              <div className="text-center py-7 px-3.5 bg-[#faf9f6] rounded-xl border border-dashed border-slate-200 space-y-2.5">
                <div className="inline-flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-xl bg-blue-50 text-[#1d4ed8]">
                  <FileQuestion className="w-4 h-4" />
                  <span className="text-xs font-semibold">+</span>
                  <Layers className="w-4 h-4" />
                </div>
                <div className="space-y-1">
                  <p className="text-xs font-semibold text-slate-800">
                    No study sets yet
                  </p>
                  <p className="text-[11px] text-slate-500 leading-relaxed">
                    {hasReadySources
                      ? 'Synthesize a 4-option MCQ quiz and FSRS-6 flashcard deck together in a single pass.'
                      : 'Analyze a lecture PDF in Course Sources first to unlock grounded quizzes and flashcards.'}
                  </p>
                </div>
                <button
                  type="button"
                  disabled={isGenerating}
                  onClick={() => onOpenGenerateModal('both')}
                  className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-white border border-slate-200 hover:border-[#1d4ed8] text-xs font-medium text-[#1d4ed8] hover:bg-blue-50/40 transition-colors"
                >
                  <Sparkles className="w-3.5 h-3.5" />
                  Generate Quiz + Flashcards
                </button>
              </div>
            ) : (
              studySets.map((set) => {
                const { quiz, deck } = set;
                const dueCount = deck?.dueToday ?? 0;
                const masteryPct = deck
                  ? Math.round((deck.masteredCount / Math.max(deck.totalCards, 1)) * 100)
                  : 0;
                const isScopedMatch =
                  activeLectureRef !== null && set.lectureRef === activeLectureRef;

                const quizCompleted =
                  quiz?.status === 'completed' &&
                  quiz.score !== null &&
                  quiz.score !== undefined;

                return (
                  <div
                    key={set.id}
                    className={`group p-3 rounded-xl border transition-all space-y-2.5 ${
                      isScopedMatch
                        ? 'bg-blue-50/35 border-blue-200/90'
                        : 'bg-[#faf9f6] border-slate-200/80 hover:border-slate-300'
                    }`}
                  >
                    {/* Top Row: Source Badge, Status Pills & Delete */}
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0 flex-1 space-y-1">
                        <div className="flex items-center flex-wrap gap-1.5">
                          <span className="text-[10px] font-semibold text-[#1d4ed8] bg-blue-50 border border-blue-100 px-1.5 py-0.5 rounded truncate max-w-[130px]">
                            {set.lectureRef}
                          </span>

                          {quizCompleted && (
                            <span
                              className={`inline-flex items-center gap-1 text-[10px] font-semibold px-1.5 py-0.5 rounded-full ${
                                quiz!.score! >= 60
                                  ? 'text-emerald-700 bg-emerald-50'
                                  : 'text-red-700 bg-red-50'
                              }`}
                            >
                              <span
                                className={`w-1.5 h-1.5 rounded-full ${
                                  quiz!.score! >= 60 ? 'bg-emerald-500' : 'bg-red-500'
                                }`}
                              />
                              {quiz!.score}%
                            </span>
                          )}

                          {dueCount > 0 && (
                            <span className="text-[10px] font-semibold text-amber-700 bg-amber-50 border border-amber-200/60 px-1.5 py-0.5 rounded-full">
                              {dueCount} Due
                            </span>
                          )}
                        </div>

                        <h4
                          className="text-xs font-semibold text-slate-900 leading-snug truncate"
                          title={set.title}
                        >
                          {set.title}
                        </h4>
                      </div>

                      <button
                        type="button"
                        onClick={() => {
                          if (quiz && deck) {
                            onDeleteStudySet(quiz.id, deck.id);
                          } else if (quiz) {
                            onDeleteQuiz(quiz.id);
                          } else if (deck) {
                            onDeleteDeck(deck.id);
                          }
                        }}
                        title={
                          quiz && deck
                            ? 'Delete study set (quiz & flashcards)'
                            : quiz
                            ? 'Delete quiz'
                            : 'Delete flashcard deck'
                        }
                        className="opacity-0 group-hover:opacity-100 p-1 rounded text-slate-400 hover:text-red-600 hover:bg-red-50 transition-all shrink-0"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>

                    {/* Compact Visual Counts Row */}
                    <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-slate-600">
                      {quiz && (
                        <span className="inline-flex items-center gap-1 bg-white border border-slate-200/80 px-2 py-0.5 rounded-md">
                          <FileQuestion className="w-3 h-3 text-[#1d4ed8]" />
                          <span>{quiz.questionCount} Qs</span>
                          {!quizCompleted && (
                            <span className="text-[10px] text-slate-400">• Ready</span>
                          )}
                        </span>
                      )}

                      {deck && (
                        <span className="inline-flex items-center gap-1 bg-white border border-slate-200/80 px-2 py-0.5 rounded-md">
                          <Layers className="w-3 h-3 text-[#1d4ed8]" />
                          <span>{deck.totalCards} Cards</span>
                          <span className="text-[10px] text-emerald-700 font-medium">
                            • {masteryPct}%
                          </span>
                        </span>
                      )}
                    </div>

                    {/* Direct Launch Actions */}
                    <div
                      className={`grid gap-1.5 ${
                        quiz && deck ? 'grid-cols-2' : 'grid-cols-1'
                      }`}
                    >
                      {quiz && (
                        <button
                          type="button"
                          onClick={() => onStartQuiz(quiz)}
                          className={`inline-flex items-center justify-center gap-1.5 text-xs font-medium py-1.5 px-2.5 rounded-lg transition-colors ${
                            quiz.status === 'completed'
                              ? 'bg-white border border-slate-200 text-slate-700 hover:border-[#1d4ed8] hover:text-[#1d4ed8]'
                              : 'bg-[#1d4ed8] text-white hover:bg-blue-700'
                          }`}
                        >
                          {quiz.status === 'completed' ? (
                            <>
                              <RotateCcw className="w-3 h-3 shrink-0" />
                              <span>Retake</span>
                            </>
                          ) : (
                            <>
                              <Play className="w-3 h-3 fill-current shrink-0" />
                              <span>Quiz</span>
                            </>
                          )}
                        </button>
                      )}

                      {deck && (
                        <button
                          type="button"
                          onClick={() => onStartReview(deck)}
                          className={`inline-flex items-center justify-center gap-1.5 text-xs font-medium py-1.5 px-2.5 rounded-lg transition-colors ${
                            dueCount > 0 && (!quiz || quiz.status === 'completed')
                              ? 'bg-[#1d4ed8] text-white hover:bg-blue-700'
                              : dueCount > 0
                              ? 'bg-blue-50 border border-blue-200 text-[#1d4ed8] hover:bg-blue-100'
                              : 'bg-white border border-slate-200 text-slate-700 hover:border-[#1d4ed8] hover:text-[#1d4ed8]'
                          }`}
                        >
                          <Layers className="w-3 h-3 shrink-0" />
                          <span>{dueCount > 0 ? `Review (${dueCount})` : 'Cards'}</span>
                        </button>
                      )}
                    </div>
                  </div>
                );
              })
            )}
          </>
        )}

        {filter === 'quizzes' && (
          <>
            {quizzes.length === 0 ? (
              <div className="text-center py-6 px-3 bg-[#faf9f6] rounded-xl border border-dashed border-slate-200 space-y-2">
                <FileQuestion className="w-5 h-5 text-slate-400 mx-auto" />
                <p className="text-xs text-slate-500">No 4-option MCQ quizzes yet.</p>
                <button
                  type="button"
                  disabled={isGenerating}
                  onClick={() => onOpenGenerateModal('quiz')}
                  className="text-xs font-medium text-[#1d4ed8] hover:underline"
                >
                  Generate quiz from lectures
                </button>
              </div>
            ) : (
              quizzes.map((quiz) => (
                <div
                  key={quiz.id}
                  className="group p-3 rounded-xl bg-[#faf9f6] border border-slate-200/80 hover:border-slate-300 transition-colors"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <h4
                        className="text-xs font-semibold text-slate-900 truncate"
                        title={quiz.title}
                      >
                        {quiz.title}
                      </h4>
                      <p className="text-[11px] text-slate-500 mt-0.5">
                        {quiz.questionCount} Questions • {quiz.lectureRef}
                      </p>
                    </div>

                    {quiz.status === 'completed' &&
                      quiz.score !== null &&
                      quiz.score !== undefined && (
                        <span
                          className={`inline-flex items-center gap-1 text-[11px] font-medium px-2 py-0.5 rounded-full shrink-0 ${
                            quiz.score >= 60
                              ? 'text-emerald-700 bg-emerald-50'
                              : 'text-red-700 bg-red-50'
                          }`}
                        >
                          <span
                            className={`w-1.5 h-1.5 rounded-full ${
                              quiz.score >= 60 ? 'bg-emerald-500' : 'bg-red-500'
                            }`}
                          />
                          {quiz.score}%
                        </span>
                      )}
                    {quiz.status === 'not_started' && (
                      <span className="text-[11px] font-medium text-slate-600 bg-slate-200/70 px-2 py-0.5 rounded-full shrink-0">
                        Ready
                      </span>
                    )}
                  </div>

                  <div className="mt-2.5 flex items-center justify-between">
                    <button
                      type="button"
                      onClick={() => onDeleteQuiz(quiz.id)}
                      title="Delete quiz"
                      className="opacity-0 group-hover:opacity-100 p-1 rounded text-slate-400 hover:text-red-600 hover:bg-red-50 transition-all"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>

                    <button
                      type="button"
                      onClick={() => onStartQuiz(quiz)}
                      className={`inline-flex items-center gap-1 text-xs font-medium px-3 py-1.5 rounded-lg transition-colors ${
                        quiz.status === 'completed'
                          ? 'bg-white border border-slate-200 text-slate-700 hover:border-[#1d4ed8] hover:text-[#1d4ed8]'
                          : 'bg-[#1d4ed8] text-white hover:bg-blue-700'
                      }`}
                    >
                      {quiz.status === 'completed' ? (
                        <>
                          <RotateCcw className="w-3 h-3" />
                          Retake
                        </>
                      ) : (
                        <>
                          <Play className="w-3 h-3 fill-current" />
                          Start Quiz
                        </>
                      )}
                    </button>
                  </div>
                </div>
              ))
            )}
          </>
        )}

        {filter === 'flashcards' && (
          <>
            {decks.length === 0 ? (
              <div className="text-center py-6 px-3 bg-[#faf9f6] rounded-xl border border-dashed border-slate-200 space-y-2">
                <Layers className="w-5 h-5 text-slate-400 mx-auto" />
                <p className="text-xs text-slate-500">No FSRS flashcard decks yet.</p>
                <button
                  type="button"
                  disabled={isGenerating}
                  onClick={() => onOpenGenerateModal('flashcards')}
                  className="text-xs font-medium text-[#1d4ed8] hover:underline"
                >
                  Generate flashcards from lectures
                </button>
              </div>
            ) : (
              decks.map((deck) => {
                const masteryPct = Math.round(
                  (deck.masteredCount / Math.max(deck.totalCards, 1)) * 100
                );
                const dueCount = deck.dueToday ?? 0;

                return (
                  <div
                    key={deck.id}
                    className="group p-3 rounded-xl bg-[#faf9f6] border border-slate-200/80 hover:border-slate-300 transition-colors space-y-2"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <h4
                          className="text-xs font-semibold text-slate-900 truncate"
                          title={deck.title}
                        >
                          {deck.title}
                        </h4>
                        <p className="text-[11px] text-slate-500 mt-0.5">
                          {deck.totalCards} Cards • {deck.lectureRef}
                        </p>
                      </div>

                      {dueCount > 0 ? (
                        <span className="text-[11px] font-medium text-amber-700 bg-amber-50 border border-amber-200/60 px-2 py-0.5 rounded-full shrink-0">
                          Due: {dueCount}
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full shrink-0">
                          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                          {masteryPct}%
                        </span>
                      )}
                    </div>

                    <div className="w-full h-1 bg-slate-200/80 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-emerald-500 transition-all"
                        style={{ width: `${masteryPct}%` }}
                      />
                    </div>

                    <div className="flex items-center justify-between gap-2 pt-0.5">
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
                          FSRS-6 • {deck.masteredCount}/{deck.totalCards} mastered
                        </span>
                      </div>

                      <button
                        type="button"
                        onClick={() => onStartReview(deck)}
                        className={`inline-flex items-center gap-1 text-xs font-medium px-3 py-1.5 rounded-lg transition-colors ${
                          dueCount > 0
                            ? 'bg-[#1d4ed8] text-white hover:bg-blue-700'
                            : 'bg-white border border-slate-200 text-slate-700 hover:border-[#1d4ed8] hover:text-[#1d4ed8]'
                        }`}
                      >
                        <Play className="w-3 h-3 fill-current" />
                        Review
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </>
        )}
      </div>

      {/* Collapsible Mastery & Study Plan Dock */}
      <WeakTopicsCard
        analytics={analytics}
        examDate={examDate}
        onUpdateExamDate={onUpdateExamDate}
        onPracticeTopic={(topicName) => onOpenGenerateModal('both', topicName)}
      />
    </aside>
  );
};

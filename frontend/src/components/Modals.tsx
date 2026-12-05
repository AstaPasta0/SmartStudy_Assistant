import React, { useState } from 'react';
import {
  X,
  RotateCw,
  CheckCircle2,
  XCircle,
  Loader2,
  Sparkles,
} from 'lucide-react';
import { Quiz, FlashcardDeck, Lecture } from '../types/study';

const ACCENT_COLORS = [
  { name: 'Blue', value: '#1d4ed8' },
  { name: 'Teal', value: '#0f766e' },
  { name: 'Amber', value: '#b45309' },
  { name: 'Purple', value: '#6d28d9' },
  { name: 'Emerald', value: '#047857' },
];

interface CreateNotebookModalProps {
  onClose: () => void;
  onCreate: (payload: {
    title: string;
    course_code: string;
    semester: string;
    description: string;
    accent_color: string;
    exam_date: string | null;
  }) => Promise<void>;
}

export const CreateNotebookModal: React.FC<CreateNotebookModalProps> = ({
  onClose,
  onCreate,
}) => {
  const [title, setTitle] = useState('');
  const [courseCode, setCourseCode] = useState('CS 429');
  const [semester, setSemester] = useState('Spring 2026');
  const [description, setDescription] = useState('');
  const [examDate, setExamDate] = useState('');
  const [accentColor, setAccentColor] = useState('#1d4ed8');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || submitting) return;
    setSubmitting(true);
    try {
      await onCreate({
        title: title.trim(),
        course_code: courseCode.trim() || 'COURSE',
        semester: semester.trim() || 'Spring 2026',
        description: description.trim(),
        accent_color: accentColor,
        exam_date: examDate || null,
      });
      onClose();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-xl border border-slate-200 w-full max-w-md p-5 shadow-lg">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-base font-semibold text-slate-900">
            Create New Subject Notebook
          </h3>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-700">
            <X className="w-4 h-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">
              Subject Name
            </label>
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Machine Learning"
              className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg outline-none focus:border-[#1d4ed8]"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">
                Course Code
              </label>
              <input
                type="text"
                value={courseCode}
                onChange={(e) => setCourseCode(e.target.value)}
                placeholder="CS 429"
                className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg outline-none focus:border-[#1d4ed8]"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">
                Semester
              </label>
              <input
                type="text"
                value={semester}
                onChange={(e) => setSemester(e.target.value)}
                placeholder="Spring 2026"
                className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg outline-none focus:border-[#1d4ed8]"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">
              Key Topics / Description
            </label>
            <input
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="e.g., Gradient descent, backpropagation, CNNs, optimization."
              className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg outline-none focus:border-[#1d4ed8]"
            />
          </div>

          <div className="grid grid-cols-2 gap-3 items-center">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">
                Upcoming Exam Date (Optional)
              </label>
              <input
                type="date"
                value={examDate}
                onChange={(e) => setExamDate(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-200 rounded-lg outline-none focus:border-[#1d4ed8]"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">
                Folder Accent
              </label>
              <div className="flex items-center gap-2 pt-1">
                {ACCENT_COLORS.map((c) => (
                  <button
                    key={c.value}
                    type="button"
                    onClick={() => setAccentColor(c.value)}
                    title={c.name}
                    className={`w-6 h-6 rounded-full transition-transform ${
                      accentColor === c.value ? 'scale-110 ring-2 ring-offset-2 ring-slate-400' : ''
                    }`}
                    style={{ backgroundColor: c.value }}
                  />
                ))}
              </div>
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-3.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100 rounded-lg"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-1.5 px-4 py-1.5 text-xs font-medium bg-[#1d4ed8] text-white rounded-lg hover:bg-blue-700 disabled:opacity-60"
            >
              {submitting && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
              Create Notebook
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

interface GenerateStudyModalProps {
  initialMode: 'both' | 'quiz' | 'flashcards';
  lectures: Lecture[];
  activeLectureId: string | null;
  sourceText?: string | null;
  initialTitle?: string;
  onClose: () => void;
  onGenerate: (payload: {
    lecture_id: string | null;
    title: string | null;
    num_items: number;
    source_text: string | null;
    mode: 'both' | 'quiz' | 'flashcards';
  }) => Promise<void>;
}

export const GenerateStudyModal: React.FC<GenerateStudyModalProps> = ({
  initialMode,
  lectures,
  activeLectureId,
  sourceText = null,
  initialTitle = '',
  onClose,
  onGenerate,
}) => {
  const readyLectures = lectures.filter((l) => l.status === 'ready');
  // Only pre-select activeLectureId if that lecture is actually indexed & ready!
  const initialLectureId =
    activeLectureId && readyLectures.some((l) => l.id === activeLectureId)
      ? activeLectureId
      : '';

  const [mode, setMode] = useState<'both' | 'quiz' | 'flashcards'>(initialMode);
  const [lectureId, setLectureId] = useState<string>(initialLectureId);
  const [title, setTitle] = useState(
    initialTitle || (sourceText ? 'Grounded Chat Review' : '')
  );
  const [numItems, setNumItems] = useState(sourceText ? 3 : 5);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (loading) return;
    setError(null);
    setLoading(true);
    try {
      await onGenerate({
        lecture_id: sourceText ? null : lectureId || null,
        title: title.trim() || null,
        num_items: numItems,
        source_text: sourceText,
        mode,
      });
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Generation failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-xl border border-slate-200 w-full max-w-md p-5 shadow-lg">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-[#1d4ed8]" />
            <h3 className="text-base font-semibold text-slate-900">
              Generate Grounded Study Tools
            </h3>
          </div>
          <button
            onClick={onClose}
            disabled={loading}
            className="text-slate-400 hover:text-slate-700 disabled:opacity-40"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1.5">
              What to Generate (Stage 2)
            </label>
            <div className="grid grid-cols-3 gap-2">
              {[
                { id: 'quiz', label: '4-Option Quiz' },
                { id: 'flashcards', label: 'Flashcards' },
                { id: 'both', label: 'Both' },
              ].map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => setMode(opt.id as 'both' | 'quiz' | 'flashcards')}
                  className={`py-2 px-2 rounded-lg border text-xs font-medium transition-colors ${
                    mode === opt.id
                      ? 'border-[#1d4ed8] bg-blue-50 text-[#1d4ed8]'
                      : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          {!sourceText && (
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">
                Source Material
              </label>
              <select
                value={lectureId}
                onChange={(e) => setLectureId(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-200 rounded-lg outline-none focus:border-[#1d4ed8] bg-white"
              >
                <option value="">All Indexed Lectures ({readyLectures.length})</option>
                {readyLectures.map((l) => (
                  <option key={l.id} value={l.id}>
                    Lecture {l.number}: {l.title} ({l.slidesCount} slides)
                  </option>
                ))}
              </select>
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">
                Custom Title (Optional)
              </label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Auto from lecture"
                className="w-full px-3 py-2 text-xs border border-slate-200 rounded-lg outline-none focus:border-[#1d4ed8]"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">
                Items to Generate
              </label>
              <input
                type="number"
                min={1}
                max={8}
                value={numItems}
                onChange={(e) => setNumItems(Math.max(1, Math.min(8, Number(e.target.value))))}
                className="w-full px-3 py-2 text-xs border border-slate-200 rounded-lg outline-none focus:border-[#1d4ed8]"
              />
            </div>
          </div>

          {error && (
            <div className="text-xs text-red-700 bg-red-50 border border-red-200 rounded-lg p-2.5">
              {error}
            </div>
          )}

          {loading && (
            <div className="flex items-center gap-2 text-xs text-[#1d4ed8] bg-blue-50 border border-blue-200 rounded-lg p-3">
              <Loader2 className="w-4 h-4 animate-spin shrink-0" />
              <span>
                Running local Qwen3-VL + duplicate &amp; distractor filters...
              </span>
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              disabled={loading}
              onClick={onClose}
              className="px-3.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100 rounded-lg disabled:opacity-40"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading || (!sourceText && readyLectures.length === 0)}
              className="inline-flex items-center gap-1.5 px-4 py-1.5 text-xs font-medium bg-[#1d4ed8] text-white rounded-lg hover:bg-blue-700 disabled:bg-slate-300"
            >
              {loading && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
              Generate
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

interface QuizRunnerModalProps {
  quiz: Quiz;
  onClose: () => void;
  onSubmitQuiz: (
    quizId: string,
    answers: { question_id: string; selected_index: number }[]
  ) => Promise<Quiz>;
}

export const QuizRunnerModal: React.FC<QuizRunnerModalProps> = ({
  quiz,
  onClose,
  onSubmitQuiz,
}) => {
  const [index, setIndex] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);
  const [revealed, setRevealed] = useState(false);
  const [answers, setAnswers] = useState<{ question_id: string; selected_index: number }[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [finishedScore, setFinishedScore] = useState<number | null>(null);

  const currentQ = quiz.questions[index];

  const handleCheckOrNext = async () => {
    if (selected === null || !currentQ) return;

    if (!revealed) {
      setRevealed(true);
      return;
    }

    const updatedAnswers = [
      ...answers,
      { question_id: currentQ.id, selected_index: selected },
    ];

    if (index + 1 < quiz.questions.length) {
      setAnswers(updatedAnswers);
      setIndex(index + 1);
      setSelected(null);
      setRevealed(false);
    } else {
      setSubmitting(true);
      try {
        const result = await onSubmitQuiz(quiz.id, updatedAnswers);
        setFinishedScore(result.score ?? 0);
      } finally {
        setSubmitting(false);
      }
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-xl border border-slate-200 w-full max-w-lg p-6 shadow-lg">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-base font-semibold text-slate-900">{quiz.title}</h3>
            <p className="text-xs text-slate-500">
              {quiz.lectureRef}
              {currentQ?.topicName ? ` • Topic: ${currentQ.topicName}` : ''}
            </p>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-700">
            <X className="w-4 h-4" />
          </button>
        </div>

        {finishedScore !== null ? (
          <div className="text-center py-6 space-y-3">
            <CheckCircle2 className="w-10 h-10 text-emerald-500 mx-auto" />
            <h4 className="text-lg font-semibold text-slate-900">Quiz Completed!</h4>
            <p className="text-sm text-slate-600">
              Score:{' '}
              <span className="font-semibold text-[#1d4ed8]">{finishedScore}%</span>
              <br />
              <span className="text-xs text-slate-500">
                Your BKT Mastery &amp; FSRS Study Plan have been updated automatically.
              </span>
            </p>
            <button
              onClick={onClose}
              className="mt-2 px-4 py-2 text-xs font-medium bg-[#1d4ed8] text-white rounded-lg hover:bg-blue-700"
            >
              Back to Workspace
            </button>
          </div>
        ) : !currentQ ? (
          <p className="text-xs text-slate-500 py-6 text-center">No questions in this quiz.</p>
        ) : (
          <div className="space-y-4">
            <div className="text-xs font-medium text-slate-500">
              Question {index + 1} of {quiz.questions.length}
            </div>
            <p className="text-sm font-medium text-slate-900 leading-relaxed">
              {currentQ.question}
            </p>
            <div className="space-y-2">
              {currentQ.options.map((opt, idx) => {
                const isSelected = selected === idx;
                const isRight = idx === currentQ.correctIndex;
                let style = 'border-slate-200 hover:bg-slate-50 text-slate-700';

                if (revealed) {
                  if (isRight) {
                    style = 'border-emerald-500 bg-emerald-50 text-emerald-900 font-medium';
                  } else if (isSelected && !isRight) {
                    style = 'border-red-400 bg-red-50 text-red-900';
                  } else {
                    style = 'border-slate-200 text-slate-400';
                  }
                } else if (isSelected) {
                  style = 'border-[#1d4ed8] bg-blue-50/70 text-[#1d4ed8] font-medium';
                }

                return (
                  <button
                    key={idx}
                    type="button"
                    disabled={revealed}
                    onClick={() => setSelected(idx)}
                    className={`w-full text-left p-3 rounded-lg border text-xs transition-colors flex items-center justify-between gap-2 ${style}`}
                  >
                    <span>
                      <strong className="mr-1.5">{String.fromCharCode(65 + idx)}.</strong>
                      {opt}
                    </span>
                    {revealed && isRight && <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />}
                    {revealed && isSelected && !isRight && <XCircle className="w-4 h-4 text-red-500 shrink-0" />}
                  </button>
                );
              })}
            </div>

            {revealed && currentQ.explanation && (
              <div className="p-3 rounded-lg bg-[#faf9f6] border border-slate-200 text-xs text-slate-700 leading-relaxed">
                <strong className="text-slate-900">Explanation: </strong>
                {currentQ.explanation}
              </div>
            )}

            <div className="flex justify-end pt-2">
              <button
                disabled={selected === null || submitting}
                onClick={handleCheckOrNext}
                className="inline-flex items-center gap-1.5 px-4 py-2 text-xs font-medium bg-[#1d4ed8] disabled:bg-slate-300 text-white rounded-lg hover:bg-blue-700"
              >
                {submitting && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                {!revealed
                  ? 'Check Answer'
                  : index + 1 < quiz.questions.length
                  ? 'Next Question'
                  : 'Finish & Update Mastery'}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

interface FlashcardReviewModalProps {
  deck: FlashcardDeck;
  onClose: () => void;
  onRateCard: (cardId: string, rating: 1 | 2 | 3 | 4) => Promise<void>;
}

export const FlashcardReviewModal: React.FC<FlashcardReviewModalProps> = ({
  deck,
  onClose,
  onRateCard,
}) => {
  const [index, setIndex] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [saving, setSaving] = useState(false);

  const card = deck.cards[index];

  const handleRate = async (rating: 1 | 2 | 3 | 4) => {
    if (!card || saving) return;
    setSaving(true);
    try {
      await onRateCard(card.id, rating);
      setFlipped(false);
      if (index + 1 < deck.cards.length) {
        setIndex(index + 1);
      } else {
        onClose();
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-xl border border-slate-200 w-full max-w-lg p-6 shadow-lg">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-base font-semibold text-slate-900">{deck.title}</h3>
            <p className="text-xs text-slate-500">
              Card {index + 1} of {deck.cards.length}
              {card?.topicName ? ` • ${card.topicName}` : ''}
            </p>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-700">
            <X className="w-4 h-4" />
          </button>
        </div>

        {!card ? (
          <p className="text-xs text-slate-500 py-8 text-center">This deck has no cards yet.</p>
        ) : (
          <>
            <button
              type="button"
              onClick={() => setFlipped(!flipped)}
              className="w-full min-h-[200px] p-6 rounded-xl bg-[#faf9f6] border border-slate-200 hover:border-[#1d4ed8] transition-colors flex flex-col items-center justify-center text-center"
            >
              <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-2">
                {flipped ? 'Answer' : 'Question'}
              </span>
              <p className="text-sm sm:text-base font-medium text-slate-800 leading-relaxed">
                {flipped ? card.back : card.front}
              </p>
              <span className="inline-flex items-center gap-1 text-[11px] text-[#1d4ed8] mt-4">
                <RotateCw className="w-3 h-3" />
                Click to flip
              </span>
            </button>

            {flipped ? (
              <div className="mt-4 space-y-2">
                <p className="text-[11px] text-center text-slate-500">
                  Rate recall to update your FSRS-6 spaced repetition interval:
                </p>
                <div className="grid grid-cols-4 gap-2">
                  {[
                    { rating: 1 as const, label: 'Again', cls: 'bg-red-50 text-red-700 border-red-200 hover:bg-red-100' },
                    { rating: 2 as const, label: 'Hard', cls: 'bg-amber-50 text-amber-700 border-amber-200 hover:bg-amber-100' },
                    { rating: 3 as const, label: 'Good', cls: 'bg-blue-50 text-[#1d4ed8] border-blue-200 hover:bg-blue-100' },
                    { rating: 4 as const, label: 'Easy', cls: 'bg-emerald-50 text-emerald-700 border-emerald-200 hover:bg-emerald-100' },
                  ].map((btn) => (
                    <button
                      key={btn.rating}
                      disabled={saving}
                      onClick={() => handleRate(btn.rating)}
                      className={`py-2 rounded-lg border text-xs font-semibold transition-colors disabled:opacity-50 ${btn.cls}`}
                    >
                      {btn.label}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="flex justify-end mt-4">
                <button
                  onClick={() => setFlipped(true)}
                  className="px-4 py-2 text-xs font-medium bg-[#1d4ed8] text-white rounded-lg hover:bg-blue-700"
                >
                  Show Answer
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};

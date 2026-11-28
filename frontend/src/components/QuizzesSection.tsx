import React from 'react';
import { FileQuestion, Plus, RotateCcw, Play, Trash2 } from 'lucide-react';
import { Quiz } from '../types/study';

interface QuizzesSectionProps {
  subjectTitle: string;
  quizzes: Quiz[];
  onOpenNewQuizModal: () => void;
  onStartQuiz: (quiz: Quiz) => void;
  onDeleteQuiz: (quizId: string) => void;
}

export const QuizzesSection: React.FC<QuizzesSectionProps> = ({
  subjectTitle,
  quizzes,
  onOpenNewQuizModal,
  onStartQuiz,
  onDeleteQuiz,
}) => {
  return (
    <div className="bg-white rounded-xl border border-slate-200/80 p-4">
      <div className="flex items-center justify-between mb-3.5">
        <div className="flex items-center gap-2 min-w-0">
          <div className="w-7 h-7 rounded-lg bg-blue-50 text-[#1d4ed8] flex items-center justify-center shrink-0">
            <FileQuestion className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <h3 className="text-sm font-semibold text-slate-900 leading-tight">
              Quizzes
            </h3>
            <p className="text-[11px] text-slate-500 truncate">{subjectTitle}</p>
          </div>
        </div>

        <button
          onClick={onOpenNewQuizModal}
          className="inline-flex items-center gap-1 text-xs font-medium text-[#1d4ed8] bg-blue-50 hover:bg-blue-100 px-2.5 py-1 rounded-full transition-colors shrink-0"
        >
          <Plus className="w-3.5 h-3.5" />
          New
        </button>
      </div>

      {quizzes.length === 0 ? (
        <div className="text-center py-5 px-3 bg-[#faf9f6] rounded-lg border border-dashed border-slate-200">
          <p className="text-xs text-slate-500 mb-2">
            No 4-option MCQ quizzes yet.
          </p>
          <button
            onClick={onOpenNewQuizModal}
            className="text-xs font-medium text-[#1d4ed8] hover:underline"
          >
            Generate from your lectures
          </button>
        </div>
      ) : (
        <div className="space-y-2.5 max-h-[240px] overflow-y-auto pr-0.5">
          {quizzes.map((quiz) => (
            <div
              key={quiz.id}
              className="group p-3 rounded-lg bg-[#faf9f6] border border-slate-200/70"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <h4 className="text-xs font-semibold text-slate-900 truncate">
                    {quiz.title}
                  </h4>
                  <p className="text-[11px] text-slate-500 mt-0.5">
                    {quiz.questionCount} Questions • {quiz.lectureRef}
                  </p>
                </div>

                {quiz.status === 'completed' && quiz.score !== null && quiz.score !== undefined && (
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
                  onClick={() => onStartQuiz(quiz)}
                  className={`inline-flex items-center gap-1 text-xs font-medium px-3 py-1 rounded-md transition-colors ${
                    quiz.status === 'completed'
                      ? 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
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
                      Start
                    </>
                  )}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

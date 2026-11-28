import React from 'react';
import { Activity, Calendar } from 'lucide-react';
import { NotebookAnalytics } from '../types/study';

interface WeakTopicsCardProps {
  analytics: NotebookAnalytics | null;
  examDate: string | null;
  onUpdateExamDate: (dateStr: string | null) => void;
}

export const WeakTopicsCard: React.FC<WeakTopicsCardProps> = ({
  analytics,
  examDate,
  onUpdateExamDate,
}) => {
  const topics = analytics?.topics || [];

  return (
    <div className="bg-white rounded-xl border border-slate-200/80 p-4">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-purple-50 text-purple-700 flex items-center justify-center">
            <Activity className="w-4 h-4" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-slate-900 leading-tight">
              Mastery & Study Plan
            </h3>
            <p className="text-[11px] text-slate-500">Stage 3 • BKT + FSRS-6</p>
          </div>
        </div>

        {analytics && analytics.weak_topics_count > 0 && (
          <span className="text-[11px] font-semibold text-red-700 bg-red-50 px-2 py-0.5 rounded-full">
            {analytics.weak_topics_count} Weak
          </span>
        )}
      </div>

      {/* Exam Date Selector */}
      <div className="flex items-center justify-between gap-2 mb-3 px-2.5 py-2 rounded-lg bg-[#faf9f6] border border-slate-200/70">
        <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-slate-600">
          <Calendar className="w-3.5 h-3.5 text-[#1d4ed8]" />
          Exam Date
        </span>
        <input
          type="date"
          value={examDate || ''}
          onChange={(e) => onUpdateExamDate(e.target.value || null)}
          className="text-[11px] font-medium text-slate-800 bg-transparent outline-none cursor-pointer"
        />
      </div>

      {topics.length === 0 ? (
        <p className="text-xs text-slate-500 text-center py-4 bg-[#faf9f6] rounded-lg border border-dashed border-slate-200">
          Complete a quiz or review flashcards to track weak topics (&lt;60%) and FSRS decay.
        </p>
      ) : (
        <div className="space-y-2 max-h-[210px] overflow-y-auto pr-0.5">
          {topics.map((t) => {
            const barColor =
              t.status === 'weak'
                ? 'bg-red-500'
                : t.status === 'moderate'
                ? 'bg-amber-500'
                : 'bg-emerald-500';
            const badgeStyle =
              t.status === 'weak'
                ? 'text-red-700 bg-red-50'
                : t.status === 'moderate'
                ? 'text-amber-700 bg-amber-50'
                : 'text-emerald-700 bg-emerald-50';

            return (
              <div
                key={t.topic_name}
                className="p-2.5 rounded-lg bg-[#faf9f6] border border-slate-200/70 space-y-1.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-800 truncate">
                    {t.topic_name}
                  </span>
                  <span className={`text-[10px] font-semibold px-1.5 py-0.5 rounded-full ${badgeStyle}`}>
                    {Math.round(t.effective_score_pct)}%
                  </span>
                </div>

                <div className="w-full h-1.5 bg-slate-200 rounded-full overflow-hidden">
                  <div
                    className={`h-full ${barColor} transition-all`}
                    style={{ width: `${Math.min(100, Math.max(4, t.effective_score_pct))}%` }}
                  />
                </div>

                <div className="flex items-center justify-between text-[10px] text-slate-500">
                  <span>{t.recommended_action}</span>
                  <span>
                    BKT {Math.round(t.bkt_mastery_pct)}% • FSRS {Math.round(t.fsrs_retrievability_pct)}%
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

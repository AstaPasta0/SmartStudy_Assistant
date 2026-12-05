import React, { useMemo, useState } from 'react';
import {
  Activity,
  Calendar,
  ChevronDown,
  ChevronUp,
  Sparkles,
  X,
} from 'lucide-react';
import { NotebookAnalytics } from '../types/study';

interface WeakTopicsCardProps {
  analytics: NotebookAnalytics | null;
  examDate: string | null;
  onUpdateExamDate: (dateStr: string | null) => void;
  onPracticeTopic?: (topicName: string) => void;
  defaultExpanded?: boolean;
}

function getLocalExamCountdown(examDate: string | null): {
  days: number;
  shortLabel: string;
  longLabel: string;
  badgeClass: string;
} | null {
  if (!examDate || !examDate.trim()) return null;
  const parts = examDate.trim().split('-').map(Number);
  if (parts.length !== 3 || parts.some((n) => Number.isNaN(n))) return null;
  const [y, m, d] = parts;
  const examLocal = new Date(y, m - 1, d);
  const now = new Date();
  const todayLocal = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const diffDays = Math.round(
    (examLocal.getTime() - todayLocal.getTime()) / (1000 * 60 * 60 * 24)
  );

  if (diffDays < 0) {
    const ago = Math.abs(diffDays);
    return {
      days: diffDays,
      shortLabel: 'Past exam',
      longLabel: ago === 1 ? 'Exam passed yesterday' : `Exam passed ${ago}d ago`,
      badgeClass: 'text-slate-600 bg-slate-100 border-slate-200',
    };
  }
  if (diffDays === 0) {
    return {
      days: 0,
      shortLabel: 'Exam today',
      longLabel: 'Exam is today',
      badgeClass: 'text-red-700 bg-red-50 border-red-200/70',
    };
  }
  if (diffDays === 1) {
    return {
      days: 1,
      shortLabel: '1d left',
      longLabel: 'Exam tomorrow',
      badgeClass: 'text-amber-700 bg-amber-50 border-amber-200/70',
    };
  }
  return {
    days: diffDays,
    shortLabel: `${diffDays}d left`,
    longLabel: `${diffDays} days until exam`,
    badgeClass:
      diffDays <= 7
        ? 'text-amber-700 bg-amber-50 border-amber-200/70'
        : 'text-blue-700 bg-blue-50 border-blue-200/70',
  };
}

export const WeakTopicsCard: React.FC<WeakTopicsCardProps> = ({
  analytics,
  examDate,
  onUpdateExamDate,
  onPracticeTopic,
  defaultExpanded = false,
}) => {
  const [expanded, setExpanded] = useState(defaultExpanded);

  const activeTopics = useMemo(
    () => (analytics?.topics || []).filter((t) => (t.attempts_count || 0) > 0),
    [analytics]
  );

  const hasAttempts = activeTopics.length > 0;
  const countdown = useMemo(() => getLocalExamCountdown(examDate), [examDate]);

  const avgScore = useMemo(() => {
    if (!hasAttempts) return null;
    if (
      analytics?.overall_mastery_pct !== undefined &&
      analytics.overall_mastery_pct !== null
    ) {
      return Math.max(0, Math.min(100, Math.round(analytics.overall_mastery_pct)));
    }
    const raw =
      activeTopics.reduce((sum, t) => sum + t.effective_score_pct, 0) /
      activeTopics.length;
    return Math.max(0, Math.min(100, Math.round(raw)));
  }, [analytics, activeTopics, hasAttempts]);

  const weakCount = useMemo(
    () => activeTopics.filter((t) => t.effective_score_pct < 60).length,
    [activeTopics]
  );

  const subtitle = hasAttempts
    ? `${avgScore}% mastery • ${activeTopics.length} ${
        activeTopics.length === 1 ? 'topic' : 'topics'
      }${countdown ? ` • ${countdown.shortLabel}` : ''}`
    : countdown
    ? `${countdown.longLabel} • No attempts yet`
    : 'No attempts yet • BKT + FSRS-6';

  return (
    <div className="border-t border-slate-200/80 bg-white shrink-0 flex flex-col min-h-0">
      <button
        type="button"
        onClick={() => setExpanded((prev) => !prev)}
        className="w-full px-3 py-2.5 flex items-center justify-between gap-2 hover:bg-slate-50/90 transition-colors text-left shrink-0"
      >
        <div className="flex items-center gap-2 min-w-0">
          <div className="w-6 h-6 rounded-lg bg-purple-50 text-purple-700 flex items-center justify-center shrink-0">
            <Activity className="w-3.5 h-3.5" />
          </div>
          <div className="min-w-0">
            <h3 className="text-xs font-semibold text-slate-900 leading-tight truncate">
              Mastery &amp; Study Plan
            </h3>
            <p className="text-[10px] text-slate-500 truncate">{subtitle}</p>
          </div>
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          {hasAttempts ? (
            weakCount > 0 ? (
              <span className="text-[10px] font-semibold text-red-700 bg-red-50 border border-red-200/60 px-2 py-0.5 rounded-full">
                {weakCount} Weak
              </span>
            ) : (avgScore ?? 0) >= 80 ? (
              <span className="text-[10px] font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200/60 px-2 py-0.5 rounded-full">
                Strong
              </span>
            ) : (
              <span className="text-[10px] font-semibold text-amber-700 bg-amber-50 border border-amber-200/60 px-2 py-0.5 rounded-full">
                Building
              </span>
            )
          ) : countdown ? (
            <span
              className={`text-[10px] font-semibold border px-2 py-0.5 rounded-full ${countdown.badgeClass}`}
            >
              {countdown.shortLabel}
            </span>
          ) : null}

          {expanded ? (
            <ChevronDown className="w-4 h-4 text-slate-400" />
          ) : (
            <ChevronUp className="w-4 h-4 text-slate-400" />
          )}
        </div>
      </button>

      {expanded && (
        <div className="px-3 pb-3 pt-2 space-y-2.5 border-t border-slate-100 bg-[#faf9f6]/60 min-h-0">
          {/* Exam Date Picker + Clear + Countdown */}
          <div className="flex items-center justify-between gap-1.5 px-2.5 py-1.5 rounded-lg bg-white border border-slate-200/80">
            <div className="flex items-center gap-1.5 min-w-0">
              <Calendar className="w-3.5 h-3.5 text-[#1d4ed8] shrink-0" />
              <span className="text-[11px] font-medium text-slate-600 shrink-0">
                Exam
              </span>
              {countdown && (
                <span
                  className={`text-[9px] font-semibold border px-1.5 py-0.2 rounded-full truncate ${countdown.badgeClass}`}
                >
                  {countdown.shortLabel}
                </span>
              )}
            </div>

            <div className="flex items-center gap-1 shrink-0">
              <input
                type="date"
                value={examDate || ''}
                onChange={(e) => {
                  const nextVal = e.target.value.trim();
                  onUpdateExamDate(nextVal ? nextVal : null);
                }}
                className="text-[11px] font-medium text-slate-800 bg-transparent outline-none cursor-pointer"
              />
              {examDate && (
                <button
                  type="button"
                  onClick={() => onUpdateExamDate(null)}
                  title="Clear exam date"
                  className="p-0.5 rounded text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors"
                >
                  <X className="w-3 h-3" />
                </button>
              )}
            </div>
          </div>

          {!hasAttempts ? (
            <div className="text-center py-3.5 px-2.5 bg-white rounded-lg border border-dashed border-slate-200">
              <p className="text-[11px] text-slate-500 leading-relaxed">
                No attempts yet — complete a quiz or review cards to track mastery.
              </p>
            </div>
          ) : (
            <div className="space-y-2 max-h-[175px] overflow-y-auto pr-0.5">
              {activeTopics.map((t) => {
                const clampedPct = Math.max(
                  0,
                  Math.min(100, t.effective_score_pct)
                );
                const roundedPct = Math.round(clampedPct);
                const isWeak = clampedPct < 60;
                const isModerate = clampedPct >= 60 && clampedPct < 80;

                const barColor = isWeak
                  ? 'bg-red-500'
                  : isModerate
                  ? 'bg-amber-500'
                  : 'bg-emerald-500';
                const badgeStyle = isWeak
                  ? 'text-red-700 bg-red-50 border-red-200/60'
                  : isModerate
                  ? 'text-amber-700 bg-amber-50 border-amber-200/60'
                  : 'text-emerald-700 bg-emerald-50 border-emerald-200/60';

                return (
                  <div
                    key={t.topic_name}
                    className="p-2.5 rounded-lg bg-white border border-slate-200/80 space-y-1.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span
                        className="text-xs font-semibold text-slate-800 truncate"
                        title={t.topic_name}
                      >
                        {t.topic_name}
                      </span>
                      <span
                        className={`text-[10px] font-semibold border px-1.5 py-0.5 rounded-full shrink-0 ${badgeStyle}`}
                      >
                        {roundedPct}%
                      </span>
                    </div>

                    <div className="w-full h-1.5 bg-slate-100 rounded-full overflow-hidden">
                      <div
                        className={`h-full ${barColor} transition-all duration-300`}
                        style={{
                          width: `${Math.min(100, Math.max(4, clampedPct))}%`,
                        }}
                      />
                    </div>

                    <div className="flex items-center justify-between gap-1.5 text-[10px] text-slate-500">
                      <span className="truncate" title={t.recommended_action}>
                        {t.recommended_action}
                      </span>
                      <span className="shrink-0">
                        BKT {Math.round(t.bkt_mastery_pct)}% • Ret{' '}
                        {Math.round(t.fsrs_retrievability_pct)}%
                      </span>
                    </div>

                    {isWeak && onPracticeTopic && (
                      <div className="pt-0.5 flex items-center justify-between gap-2">
                        <span className="text-[10px] text-slate-400">
                          {t.attempts_count}{' '}
                          {t.attempts_count === 1 ? 'attempt' : 'attempts'}
                        </span>
                        <button
                          type="button"
                          onClick={() => onPracticeTopic(t.topic_name)}
                          className="inline-flex items-center gap-1 text-[10px] font-semibold text-[#1d4ed8] bg-blue-50 hover:bg-blue-100 border border-blue-200/80 px-2 py-0.5 rounded-md transition-colors"
                        >
                          <Sparkles className="w-2.5 h-2.5" />
                          Practice Topic
                        </button>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

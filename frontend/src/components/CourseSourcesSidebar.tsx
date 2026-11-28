import React, { useState, useRef } from 'react';
import {
  FolderOpen,
  Search,
  FileText,
  Plus,
  Loader2,
  AlertCircle,
  Trash2,
  Eye,
  Sparkles,
  CheckCircle2,
  Clock,
  BookOpenCheck,
  Pause,
  Play,
  X,
  Zap,
} from 'lucide-react';
import { Lecture } from '../types/study';

interface CourseSourcesSidebarProps {
  lectures: Lecture[];
  activeLectureId: string | null;
  onSelectLecture: (id: string | null) => void;
  onViewPdf: (lecture: Lecture, page?: number) => void;
  onUploadPdfs: (files: File[]) => void;
  onAnalyzeLecture: (lectureId: string, mode?: 'full' | 'fast' | 'vision_only') => void;
  onPauseLecture: (lectureId: string) => void;
  onCancelLecture: (lectureId: string) => void;
  onAnalyzeBatch: (lectureIds: string[], mode?: 'full' | 'fast' | 'vision_only') => void;
  onDeleteLecture: (id: string) => void;
}

export const CourseSourcesSidebar: React.FC<CourseSourcesSidebarProps> = ({
  lectures,
  activeLectureId,
  onSelectLecture,
  onViewPdf,
  onUploadPdfs,
  onAnalyzeLecture,
  onPauseLecture,
  onCancelLecture,
  onAnalyzeBatch,
  onDeleteLecture,
}) => {
  const [filter, setFilter] = useState('');
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const filteredLectures = lectures.filter((lec) =>
    `${lec.number} ${lec.title}`.toLowerCase().includes(filter.toLowerCase())
  );

  const pendingLectures = lectures.filter(
    (l) => l.status === 'uploaded' || l.status === 'paused' || l.status === 'error'
  );

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const fileList = e.target.files;
    if (fileList && fileList.length > 0) {
      onUploadPdfs(Array.from(fileList));
      e.target.value = '';
    }
  };

  const toggleSelect = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const handleAnalyzeSelected = () => {
    const valid = selectedIds.filter((id) =>
      lectures.some(
        (l) => l.id === id && (l.status === 'uploaded' || l.status === 'paused' || l.status === 'error')
      )
    );
    if (valid.length === 0) return;
    onAnalyzeBatch(valid, 'full');
    setSelectedIds([]);
  };

  const selectedPendingCount = selectedIds.filter((id) =>
    lectures.some(
      (l) => l.id === id && (l.status === 'uploaded' || l.status === 'paused' || l.status === 'error')
    )
  ).length;

  return (
    <aside className="bg-white rounded-xl border border-slate-200/80 p-3 flex flex-col h-full min-h-0">
      <div className="flex items-center justify-between mb-2 shrink-0">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
          <FolderOpen className="w-4 h-4 text-[#1d4ed8]" />
          Course Sources
        </div>
        <span className="text-[11px] font-medium text-slate-500 bg-slate-100 px-2 py-0.5 rounded-full">
          {lectures.length} {lectures.length === 1 ? 'PDF' : 'PDFs'}
        </span>
      </div>

      <div className="relative mb-2 shrink-0">
        <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          placeholder="Filter lecture PDFs..."
          className="w-full pl-8 pr-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg outline-none focus:border-[#1d4ed8] focus:bg-white transition-colors"
        />
      </div>

      {selectedPendingCount > 0 ? (
        <button
          onClick={handleAnalyzeSelected}
          className="w-full mb-2 py-1.5 px-3 rounded-lg bg-[#1d4ed8] hover:bg-blue-700 text-white text-xs font-medium flex items-center justify-center gap-1.5 transition-colors shadow-xs shrink-0"
        >
          <Sparkles className="w-3.5 h-3.5" />
          Analyze Selected ({selectedPendingCount})
        </button>
      ) : pendingLectures.length > 1 ? (
        <button
          onClick={() => onAnalyzeBatch(pendingLectures.map((l) => l.id), 'full')}
          className="w-full mb-2 py-1.5 px-3 rounded-lg bg-blue-50 hover:bg-blue-100 text-[#1d4ed8] text-[11px] font-semibold flex items-center justify-center gap-1.5 transition-colors shrink-0"
        >
          <Sparkles className="w-3 h-3" />
          Queue All {pendingLectures.length} Unanalyzed PDFs
        </button>
      ) : null}

      {lectures.length > 0 && (
        <button
          onClick={() => onSelectLecture(null)}
          className={`w-full text-left px-2.5 py-1.5 mb-2 rounded-lg border text-xs font-medium transition-all flex items-center justify-between shrink-0 ${
            activeLectureId === null
              ? 'bg-blue-50/70 border-blue-200 text-[#1d4ed8]'
              : 'bg-slate-50/60 border-transparent hover:bg-slate-100 text-slate-600'
          }`}
        >
          <span>All Indexed Lectures</span>
          {activeLectureId === null && (
            <span className="w-1.5 h-1.5 rounded-full bg-[#1d4ed8]" />
          )}
        </button>
      )}

      <div className="flex-1 min-h-0 overflow-y-auto space-y-2 pr-0.5">
        {filteredLectures.map((lecture) => {
          const isActive = lecture.id === activeLectureId;
          const isUploaded = lecture.status === 'uploaded';
          const isQueued = lecture.status === 'queued';
          const isProcessing = lecture.status === 'processing';
          const isPaused = lecture.status === 'paused';
          const isReady = lecture.status === 'ready';
          const isError = lecture.status === 'error';
          const pendingVision = lecture.pendingVisionPages || 0;
          const pct =
            lecture.slidesCount > 0
              ? Math.round((lecture.processedPages / lecture.slidesCount) * 100)
              : 0;

          return (
            <div
              key={lecture.id}
              onClick={() => onSelectLecture(lecture.id)}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') onSelectLecture(lecture.id);
              }}
              className={`group w-full text-left p-2.5 rounded-lg border transition-all cursor-pointer ${
                isActive
                  ? 'bg-blue-50/70 border-blue-200 text-slate-900'
                  : 'bg-[#faf9f6] border-slate-200/70 hover:bg-slate-50 text-slate-700'
              }`}
            >
              <div className="flex items-start gap-2">
                {(isUploaded || isPaused || isError) && (
                  <input
                    type="checkbox"
                    checked={selectedIds.includes(lecture.id)}
                    onClick={(e) => e.stopPropagation()}
                    onChange={() => toggleSelect(lecture.id)}
                    title="Select to queue for analysis"
                    className="mt-1 accent-[#1d4ed8] cursor-pointer shrink-0"
                  />
                )}

                {isProcessing ? (
                  <Loader2 className="w-4 h-4 mt-0.5 shrink-0 text-[#1d4ed8] animate-spin" />
                ) : isQueued ? (
                  <Clock className="w-4 h-4 mt-0.5 shrink-0 text-amber-500" />
                ) : isPaused ? (
                  <Pause className="w-4 h-4 mt-0.5 shrink-0 text-amber-600" />
                ) : isError ? (
                  <AlertCircle className="w-4 h-4 mt-0.5 shrink-0 text-red-500" />
                ) : isReady ? (
                  <CheckCircle2 className="w-4 h-4 mt-0.5 shrink-0 text-emerald-600" />
                ) : (
                  <FileText className="w-4 h-4 mt-0.5 shrink-0 text-slate-400" />
                )}

                <div className="min-w-0 flex-1">
                  <div
                    className={`text-xs font-semibold leading-snug truncate ${
                      isActive ? 'text-[#1d4ed8]' : 'text-slate-800'
                    }`}
                  >
                    {lecture.number}. {lecture.title}
                  </div>

                  {isProcessing ? (
                    <div className="mt-1.5 space-y-1">
                      <div className="flex items-center justify-between text-[10px] text-[#1d4ed8] font-medium">
                        <span className="truncate">
                          {lecture.stageDetail || `Reading ${lecture.processedPages}/${lecture.slidesCount || '?'}`}
                        </span>
                        <span className="shrink-0 ml-1">{pct}%</span>
                      </div>
                      <div className="w-full h-1.5 bg-blue-100 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-[#1d4ed8] transition-all duration-300"
                          style={{ width: `${Math.max(pct, 6)}%` }}
                        />
                      </div>
                    </div>
                  ) : isQueued ? (
                    <div className="text-[10px] text-amber-700 font-medium mt-0.5">
                      Queued {lecture.queuePosition ? `(#${lecture.queuePosition})` : '— waiting'}
                    </div>
                  ) : isPaused ? (
                    <div className="text-[10px] text-amber-700 font-medium mt-0.5">
                      Paused ({lecture.processedPages}/{lecture.slidesCount} pages saved)
                    </div>
                  ) : isError ? (
                    <div className="text-[10px] text-red-600 mt-0.5 line-clamp-2">
                      {lecture.errorMessage || 'Analysis failed.'}
                    </div>
                  ) : isReady ? (
                    <div className="flex items-center flex-wrap gap-1.5 text-[11px] text-slate-500 mt-0.5">
                      <span>
                        {lecture.slidesCount} slides • {pendingVision > 0 ? 'Text Ready' : 'Full AI'}
                      </span>
                      {lecture.diagramPages > 0 && (
                        <span
                          title={`${lecture.diagramPages} visual slide(s) analyzed with Vision`}
                          className="inline-flex items-center gap-0.5 text-[10px] text-teal-700 bg-teal-50 px-1.5 rounded"
                        >
                          <Eye className="w-2.5 h-2.5" />
                          {lecture.diagramPages}
                        </span>
                      )}
                    </div>
                  ) : (
                    <div className="text-[11px] text-slate-500 mt-0.5">
                      {lecture.slidesCount} slides • Not analyzed yet
                    </div>
                  )}
                </div>

                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteLecture(lecture.id);
                  }}
                  title="Delete PDF"
                  className="opacity-0 group-hover:opacity-100 p-1 rounded text-slate-400 hover:text-red-600 hover:bg-red-50 transition-all shrink-0"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>

              {/* Action Row: View + Analyze / Fast / +Vision Later / Pause / Resume / Cancel */}
              <div className="mt-2 pt-2 border-t border-slate-200/60 flex flex-wrap items-center justify-between gap-1.5">
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    onViewPdf(lecture);
                  }}
                  className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-600 hover:text-[#1d4ed8] px-2 py-0.5 rounded bg-white border border-slate-200 transition-colors"
                >
                  <BookOpenCheck className="w-3 h-3" />
                  View
                </button>

                <div className="flex items-center gap-1">
                  {(isProcessing || isQueued) && (
                    <>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onPauseLecture(lecture.id);
                        }}
                        title="Pause so other PDFs can analyze"
                        className="inline-flex items-center gap-0.5 text-[11px] font-medium text-amber-700 bg-amber-50 hover:bg-amber-100 border border-amber-200 px-2 py-0.5 rounded transition-colors"
                      >
                        <Pause className="w-3 h-3" />
                        Pause
                      </button>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onCancelLecture(lecture.id);
                        }}
                        title="Cancel analysis"
                        className="inline-flex items-center text-[11px] font-medium text-red-700 bg-red-50 hover:bg-red-100 border border-red-200 px-1.5 py-0.5 rounded transition-colors"
                      >
                        <X className="w-3 h-3" />
                      </button>
                    </>
                  )}

                  {isPaused && (
                    <>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onAnalyzeLecture(lecture.id, 'full');
                        }}
                        className="inline-flex items-center gap-1 text-[11px] font-semibold text-white bg-[#1d4ed8] hover:bg-blue-700 px-2 py-0.5 rounded transition-colors"
                      >
                        <Play className="w-3 h-3 fill-current" />
                        Resume
                      </button>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onCancelLecture(lecture.id);
                        }}
                        title="Cancel & discard paused progress"
                        className="inline-flex items-center text-[11px] font-medium text-red-700 bg-red-50 hover:bg-red-100 border border-red-200 px-1.5 py-0.5 rounded transition-colors"
                      >
                        <X className="w-3 h-3" />
                      </button>
                    </>
                  )}

                  {isReady && pendingVision > 0 && (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onAnalyzeLecture(lecture.id, 'vision_only');
                      }}
                      title={`Run Vision AI on the ${pendingVision} skipped diagram/scan slide(s) without re-reading text`}
                      className="inline-flex items-center gap-1 text-[11px] font-semibold text-teal-800 bg-teal-50 hover:bg-teal-100 border border-teal-200 px-2 py-0.5 rounded transition-colors"
                    >
                      <Eye className="w-3 h-3" />
                      +Vision ({pendingVision})
                    </button>
                  )}

                  {(isUploaded || isError) && (
                    <>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onAnalyzeLecture(lecture.id, 'fast');
                        }}
                        title="Instant text indexing (< 1s) — you can still click +Vision later!"
                        className="inline-flex items-center gap-0.5 text-[11px] font-medium text-slate-700 bg-white hover:bg-slate-100 border border-slate-200 px-1.5 py-0.5 rounded transition-colors"
                      >
                        <Zap className="w-3 h-3 text-amber-500" />
                        Fast
                      </button>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onAnalyzeLecture(lecture.id, 'full');
                        }}
                        title="Full AI Analysis (Text + Vision Diagrams)"
                        className="inline-flex items-center gap-1 text-[11px] font-semibold text-white bg-[#1d4ed8] hover:bg-blue-700 px-2 py-0.5 rounded transition-colors"
                      >
                        <Sparkles className="w-3 h-3" />
                        {isError ? 'Retry' : 'Analyze'}
                      </button>
                    </>
                  )}
                </div>
              </div>
            </div>
          );
        })}

        {filteredLectures.length === 0 && (
          <div className="text-center py-8 px-3">
            <p className="text-xs text-slate-400">
              {lectures.length === 0
                ? 'Upload one or multiple PDFs below. You choose which ones to analyze.'
                : 'No matching lectures found.'}
            </p>
          </div>
        )}
      </div>

      <div className="pt-2.5 mt-2.5 border-t border-slate-100 shrink-0">
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf"
          multiple
          onChange={handleFileChange}
          className="hidden"
        />
        <button
          onClick={() => fileInputRef.current?.click()}
          className="w-full py-2 px-3 rounded-lg border border-dashed border-slate-300 hover:border-[#1d4ed8] hover:bg-blue-50/40 text-xs font-medium text-[#1d4ed8] flex items-center justify-center gap-1.5 transition-colors"
        >
          <Plus className="w-3.5 h-3.5" />
          Upload PDFs (Single or Multiple)
        </button>
      </div>
    </aside>
  );
};

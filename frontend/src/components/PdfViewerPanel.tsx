import React, { useState, useEffect, useRef } from 'react';
import {
  FileText,
  Sparkles,
  MessageSquare,
  Loader2,
  Eye,
  ChevronLeft,
  ChevronRight,
  ZoomIn,
  ZoomOut,
  Download,
  Rows3,
  Square,
  Maximize2,
  Minimize2,
  Pause,
  Play,
  X,
  Zap,
} from 'lucide-react';
import { Lecture } from '../types/study';
import { api } from '../api/client';

interface PdfViewerPanelProps {
  lecture: Lecture | null;
  page: number;
  jumpToken?: number;
  onChangePage: (newPage: number) => void;
  onAnalyzeLecture: (lectureId: string, mode?: 'full' | 'fast' | 'vision_only') => void;
  onPauseLecture: (lectureId: string) => void;
  onCancelLecture: (lectureId: string) => void;
  onAskAiAboutSlide: (lectureId: string, slideNumber: number) => void;
}

export const PdfViewerPanel: React.FC<PdfViewerPanelProps> = ({
  lecture,
  page,
  jumpToken = 0,
  onChangePage,
  onAnalyzeLecture,
  onPauseLecture,
  onCancelLecture,
  onAskAiAboutSlide,
}) => {
  const [viewMode, setViewMode] = useState<'scroll' | 'single'>('scroll');
  const [zoom, setZoom] = useState<number>(100);
  const [isFullscreen, setIsFullscreen] = useState<boolean>(false);
  const [pageInput, setPageInput] = useState<string>(String(page));
  const [imgLoading, setImgLoading] = useState<boolean>(true);

  const scrollContainerRef = useRef<HTMLDivElement>(null);
  const slideRefs = useRef<Record<number, HTMLDivElement | null>>({});

  const totalPages = Math.max(1, lecture?.slidesCount || 1);
  const safePage = Math.max(1, Math.min(page, totalPages));
  const renderDpi = zoom > 125 || isFullscreen ? 210 : 160;

  useEffect(() => {
    setPageInput(String(safePage));
    if (viewMode === 'single') {
      setImgLoading(true);
    }
  }, [safePage, lecture?.id, viewMode]);

  useEffect(() => {
    if (!isFullscreen) return;
    const onEsc = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setIsFullscreen(false);
    };
    window.addEventListener('keydown', onEsc);
    return () => window.removeEventListener('keydown', onEsc);
  }, [isFullscreen]);

  const scrollInternalToPage = (targetPage: number, smooth = true) => {
    const container = scrollContainerRef.current;
    const targetEl = slideRefs.current[targetPage];
    if (!container || !targetEl) return;
    const topPos = Math.max(0, targetEl.offsetTop - 12);
    container.scrollTo({ top: topPos, behavior: smooth ? 'smooth' : 'auto' });
  };

  useEffect(() => {
    if (viewMode !== 'scroll' || !lecture || jumpToken === 0) return;
    requestAnimationFrame(() => scrollInternalToPage(safePage, true));
  }, [jumpToken, lecture?.id, viewMode]);

  useEffect(() => {
    if (viewMode !== 'scroll' || !lecture || !scrollContainerRef.current) return;
    const root = scrollContainerRef.current;
    const observer = new IntersectionObserver(
      (entries) => {
        let bestPage: number | null = null;
        let bestRatio = 0;
        for (const entry of entries) {
          if (entry.isIntersecting && entry.intersectionRatio > bestRatio) {
            const num = Number((entry.target as HTMLElement).dataset.pageNum);
            if (!Number.isNaN(num)) {
              bestRatio = entry.intersectionRatio;
              bestPage = num;
            }
          }
        }
        if (bestPage !== null && bestPage !== safePage) {
          setPageInput(String(bestPage));
          onChangePage(bestPage);
        }
      },
      { root, threshold: [0.3, 0.55, 0.8] }
    );

    for (let p = 1; p <= totalPages; p++) {
      const node = slideRefs.current[p];
      if (node) observer.observe(node);
    }
    return () => observer.disconnect();
  }, [viewMode, lecture?.id, totalPages, safePage, onChangePage, isFullscreen]);

  useEffect(() => {
    if (viewMode !== 'single' || !lecture || safePage >= totalPages) return;
    const pre = new Image();
    pre.src = api.lectureSlideImageUrl(lecture.id, safePage + 1, renderDpi);
  }, [viewMode, lecture, safePage, totalPages, renderDpi]);

  useEffect(() => {
    if (viewMode !== 'single' || !lecture) return;
    const onKey = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA') return;
      if (e.key === 'ArrowLeft' && safePage > 1) {
        onChangePage(safePage - 1);
      } else if (e.key === 'ArrowRight' && safePage < totalPages) {
        onChangePage(safePage + 1);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [viewMode, lecture, safePage, totalPages, onChangePage]);

  const handleWheelZoom = (e: React.WheelEvent<HTMLDivElement>) => {
    if (e.ctrlKey || e.metaKey) {
      e.preventDefault();
      const delta = e.deltaY < 0 ? 15 : -15;
      setZoom((z) => Math.max(50, Math.min(300, z + delta)));
    }
  };

  if (!lecture) {
    return (
      <div className="h-full flex flex-col items-center justify-center text-center p-8 text-slate-500 space-y-2">
        <FileText className="w-10 h-10 text-slate-300" />
        <h3 className="text-sm font-semibold text-slate-800">No PDF Selected</h3>
        <p className="text-xs max-w-xs">
          Click <strong>View</strong> on any uploaded lecture in the left sidebar to read slides linearly, zoom up to 300%, or expand to Fullscreen.
        </p>
      </div>
    );
  }

  const isUploaded = lecture.status === 'uploaded';
  const isQueued = lecture.status === 'queued';
  const isProcessing = lecture.status === 'processing';
  const isPaused = lecture.status === 'paused';
  const isReady = lecture.status === 'ready';
  const isError = lecture.status === 'error';
  const pendingVision = lecture.pendingVisionPages || 0;

  const jumpToPage = (target: number) => {
    const clamped = Math.max(1, Math.min(target, totalPages));
    onChangePage(clamped);
    setPageInput(String(clamped));
    if (viewMode === 'scroll') {
      scrollInternalToPage(clamped, true);
    }
  };

  const commitPageInput = () => {
    const num = parseInt(pageInput, 10);
    if (!Number.isNaN(num)) {
      jumpToPage(num);
    } else {
      setPageInput(String(safePage));
    }
  };

  const containerClass = isFullscreen
    ? 'fixed inset-0 z-50 bg-white flex flex-col'
    : 'flex flex-col h-full min-h-0';

  return (
    <div className={containerClass}>
      {/* SINGLE Ultra-Compact Slim Toolbar (maximizes vertical PDF reading area!) */}
      <div className="px-3 py-1.5 border-b border-slate-200/80 bg-[#faf9f6] flex flex-wrap items-center justify-between gap-2 text-xs shrink-0">
        {/* Left: Mode Toggle + Slide Jump + Zoom */}
        <div className="flex items-center flex-wrap gap-1.5">
          {isFullscreen && (
            <span className="text-xs font-semibold text-slate-800 mr-1 max-w-[200px] truncate">
              {lecture.number}. {lecture.title}
            </span>
          )}

          <div className="inline-flex items-center bg-slate-200/70 p-0.5 rounded-md text-[11px] font-medium">
            <button
              type="button"
              onClick={() => setViewMode('scroll')}
              title="Continuous vertical linear scroll"
              className={`inline-flex items-center gap-1 px-2 py-0.5 rounded transition-colors ${
                viewMode === 'scroll'
                  ? 'bg-white text-[#1d4ed8] shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Rows3 className="w-3 h-3" />
              Scroll
            </button>
            <button
              type="button"
              onClick={() => setViewMode('single')}
              title="Single page view (Left/Right arrow keys)"
              className={`inline-flex items-center gap-1 px-2 py-0.5 rounded transition-colors ${
                viewMode === 'single'
                  ? 'bg-white text-[#1d4ed8] shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Square className="w-3 h-3" />
              Page
            </button>
          </div>

          <div className="flex items-center gap-1">
            <button
              type="button"
              disabled={safePage <= 1}
              onClick={() => jumpToPage(safePage - 1)}
              className="p-1 rounded border border-slate-200 bg-white hover:bg-slate-50 disabled:opacity-40 text-slate-700"
              title="Previous slide"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
            </button>
            <input
              type="text"
              value={pageInput}
              onChange={(e) => setPageInput(e.target.value)}
              onBlur={commitPageInput}
              onKeyDown={(e) => {
                if (e.key === 'Enter') commitPageInput();
              }}
              className="w-9 text-center py-0.5 border border-slate-200 bg-white rounded text-[11px] font-semibold text-slate-900 outline-none focus:border-[#1d4ed8]"
            />
            <span className="text-[11px] text-slate-500">/ {totalPages}</span>
            <button
              type="button"
              disabled={safePage >= totalPages}
              onClick={() => jumpToPage(safePage + 1)}
              className="p-1 rounded border border-slate-200 bg-white hover:bg-slate-50 disabled:opacity-40 text-slate-700"
              title="Next slide"
            >
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="flex items-center gap-0.5">
            <button
              type="button"
              onClick={() => setZoom((z) => Math.max(50, z - 20))}
              className="p-1 rounded border border-slate-200 bg-white hover:bg-slate-50 text-slate-600"
              title="Zoom out"
            >
              <ZoomOut className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setZoom(100)}
              className="px-1.5 py-0.5 rounded border border-slate-200 bg-white hover:bg-slate-50 text-[11px] font-semibold text-slate-700 min-w-[44px]"
              title="Reset zoom to 100% (Ctrl+Wheel also zooms)"
            >
              {zoom}%
            </button>
            <button
              type="button"
              onClick={() => setZoom((z) => Math.min(300, z + 20))}
              className="p-1 rounded border border-slate-200 bg-white hover:bg-slate-50 text-slate-600"
              title="Zoom in (up to 300%)"
            >
              <ZoomIn className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* Right: Compact Action Controls */}
        <div className="flex items-center gap-1.5">
          {(isProcessing || isQueued) && (
            <>
              <span className="hidden xl:inline-flex items-center gap-1 text-[10px] font-semibold text-[#1d4ed8] bg-blue-50 border border-blue-200 px-2 py-0.5 rounded-full">
                <Loader2 className="w-3 h-3 animate-spin" />
                {lecture.processedPages}/{lecture.slidesCount}
              </span>
              <button
                onClick={() => onPauseLecture(lecture.id)}
                title="Pause analysis"
                className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-amber-50 hover:bg-amber-100 border border-amber-200 text-amber-800 text-[11px] font-medium"
              >
                <Pause className="w-3 h-3" />
                Pause
              </button>
              <button
                onClick={() => onCancelLecture(lecture.id)}
                title="Cancel analysis"
                className="p-1 rounded-md bg-red-50 hover:bg-red-100 border border-red-200 text-red-700"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </>
          )}

          {isPaused && (
            <>
              <button
                onClick={() => onAnalyzeLecture(lecture.id, 'full')}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-[#1d4ed8] hover:bg-blue-700 text-white text-[11px] font-semibold"
              >
                <Play className="w-3 h-3 fill-current" />
                Resume
              </button>
              <button
                onClick={() => onCancelLecture(lecture.id)}
                title="Cancel"
                className="p-1 rounded-md bg-red-50 hover:bg-red-100 border border-red-200 text-red-700"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </>
          )}

          {(isUploaded || isError) && (
            <>
              <button
                onClick={() => onAnalyzeLecture(lecture.id, 'fast')}
                title="Instant text indexing (< 1s) — you can add Vision later"
                className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-white hover:bg-slate-100 border border-slate-200 text-slate-700 text-[11px] font-medium"
              >
                <Zap className="w-3 h-3 text-amber-500" />
                Fast
              </button>
              <button
                onClick={() => onAnalyzeLecture(lecture.id, 'full')}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-[#1d4ed8] hover:bg-blue-700 text-white text-[11px] font-semibold"
              >
                <Sparkles className="w-3 h-3" />
                {isError ? 'Retry' : 'Analyze'}
              </button>
            </>
          )}

          {isReady && pendingVision > 0 && (
            <button
              onClick={() => onAnalyzeLecture(lecture.id, 'vision_only')}
              title={`Analyze the ${pendingVision} skipped visual slide(s) with Vision AI`}
              className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-teal-50 hover:bg-teal-100 border border-teal-200 text-teal-800 text-[11px] font-semibold"
            >
              <Eye className="w-3 h-3" />
              +Vision ({pendingVision})
            </button>
          )}

          {isReady && (
            <button
              onClick={() => {
                setIsFullscreen(false);
                onAskAiAboutSlide(lecture.id, safePage);
              }}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-[#1d4ed8] hover:bg-blue-700 text-white text-[11px] font-medium"
            >
              <MessageSquare className="w-3 h-3" />
              Explain #{safePage}
            </button>
          )}

          <button
            type="button"
            onClick={() => api.downloadLectureFile(lecture.id, lecture.fileName)}
            title="Download original PDF"
            className="p-1 rounded-md bg-white border border-slate-200 hover:border-slate-300 text-slate-600"
          >
            <Download className="w-3.5 h-3.5" />
          </button>

          <button
            type="button"
            onClick={() => setIsFullscreen((f) => !f)}
            title={isFullscreen ? 'Exit Fullscreen (Esc)' : 'Fullscreen PDF Reader'}
            className={`inline-flex items-center gap-1 px-2 py-1 rounded-md border text-[11px] font-medium transition-colors ${
              isFullscreen
                ? 'bg-slate-900 border-slate-900 text-white hover:bg-slate-800'
                : 'bg-white border-slate-200 text-slate-700 hover:border-[#1d4ed8] hover:text-[#1d4ed8]'
            }`}
          >
            {isFullscreen ? <Minimize2 className="w-3.5 h-3.5" /> : <Maximize2 className="w-3.5 h-3.5" />}
          </button>
        </div>
      </div>

      {/* Maximized Slide Viewport */}
      {viewMode === 'scroll' ? (
        <div
          ref={scrollContainerRef}
          onWheel={handleWheelZoom}
          className="flex-1 min-h-0 overflow-auto bg-slate-200/75 p-3 sm:p-4 relative"
        >
          <div className="space-y-5">
            {Array.from({ length: totalPages }, (_, idx) => {
              const pNum = idx + 1;
              const imgUrl = api.lectureSlideImageUrl(lecture.id, pNum, renderDpi);
              return (
                <div
                  key={`${lecture.id}-p-${pNum}`}
                  data-page-num={pNum}
                  ref={(el) => {
                    slideRefs.current[pNum] = el;
                  }}
                  style={{ width: `${zoom}%` }}
                  className="mx-auto space-y-1"
                >
                  <div className="flex items-center justify-between px-1 text-[11px] text-slate-600">
                    <span className="font-semibold">
                      Slide {pNum} / {totalPages}
                    </span>
                    {isReady && (
                      <button
                        type="button"
                        onClick={() => {
                          setIsFullscreen(false);
                          onAskAiAboutSlide(lecture.id, pNum);
                        }}
                        className="text-[#1d4ed8] hover:underline font-medium"
                      >
                        Explain Slide {pNum} →
                      </button>
                    )}
                  </div>
                  <img
                    src={imgUrl}
                    alt={`${lecture.title} — Slide ${pNum}`}
                    loading="lazy"
                    className="w-full h-auto bg-white rounded-lg shadow-md border border-slate-300/80 block"
                  />
                </div>
              );
            })}
          </div>
        </div>
      ) : (
        <div
          onWheel={handleWheelZoom}
          className="flex-1 min-h-0 overflow-auto bg-slate-200/75 p-3 sm:p-4 relative"
        >
          {imgLoading && (
            <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
              <Loader2 className="w-6 h-6 text-[#1d4ed8] animate-spin" />
            </div>
          )}
          <div style={{ width: `${zoom}%` }} className="mx-auto">
            <img
              key={`${lecture.id}-single-${safePage}-${renderDpi}`}
              src={api.lectureSlideImageUrl(lecture.id, safePage, renderDpi)}
              alt={`${lecture.title} — Slide ${safePage}`}
              onLoad={() => setImgLoading(false)}
              onError={() => setImgLoading(false)}
              className="w-full h-auto bg-white rounded-lg shadow-md border border-slate-300/80 block"
            />
          </div>
        </div>
      )}
    </div>
  );
};

import React, { useRef } from 'react';
import {
  BookOpen,
  Search,
  ArrowLeft,
  Upload,
  PanelLeft,
  PanelRight,
  Cpu,
  Power,
} from 'lucide-react';
import { HealthStatus, NotebookSummary } from '../types/study';

interface NavbarProps {
  mode: 'library' | 'workspace';
  health: HealthStatus | null;
  searchQuery?: string;
  onSearchChange?: (q: string) => void;
  notebook?: NotebookSummary;
  deckCount?: number;
  isSidebarOpen?: boolean;
  onToggleSidebar?: () => void;
  isRightPanelOpen?: boolean;
  onToggleRightPanel?: () => void;
  onBackToLibrary?: () => void;
  onUploadPdfs?: (files: File[]) => void;
  onShutdown: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  mode,
  health,
  searchQuery = '',
  onSearchChange,
  notebook,
  deckCount = 0,
  isSidebarOpen = true,
  onToggleSidebar,
  isRightPanelOpen = true,
  onToggleRightPanel,
  onBackToLibrary,
  onUploadPdfs,
  onShutdown,
}) => {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const fileList = e.target.files;
    if (fileList && fileList.length > 0 && onUploadPdfs) {
      onUploadPdfs(Array.from(fileList));
      e.target.value = '';
    }
  };

  const gpuShortName = health?.gpu_name
    ? health.gpu_name.replace(/^NVIDIA\s+GeForce\s+/i, '')
    : health?.device?.toUpperCase() || 'CPU';

  const containerWidth = mode === 'workspace' ? 'w-full px-3 sm:px-5' : 'max-w-[1200px] mx-auto px-4 sm:px-6';

  return (
    <header className="bg-white border-b border-slate-200/80 shrink-0 z-20">
      <div className={`${containerWidth} h-13 flex items-center justify-between gap-4`}>
        <div className="flex items-center gap-4 min-w-0">
          <button
            onClick={onBackToLibrary}
            className="flex items-center gap-2.5 text-left hover:opacity-90 transition-opacity shrink-0"
          >
            <div className="w-8 h-8 rounded-lg bg-[#1d4ed8] text-white flex items-center justify-center shadow-xs">
              <BookOpen className="w-4 h-4" />
            </div>
            <div className="leading-tight">
              <div className="text-sm font-semibold text-slate-900">SmartStudy</div>
              <div className="text-[11px] text-slate-500">Local AI Notebooks</div>
            </div>
          </button>
        </div>

        <div className="flex items-center gap-2.5">
          {mode === 'library' && onSearchChange && (
            <div className="hidden sm:flex items-center gap-2 bg-slate-100/80 border border-slate-200/70 rounded-lg px-3 py-1.5 w-64 text-xs text-slate-500 focus-within:border-[#1d4ed8] focus-within:bg-white transition-colors">
              <Search className="w-3.5 h-3.5 text-slate-400" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => onSearchChange(e.target.value)}
                placeholder="Search notebooks, courses..."
                className="bg-transparent outline-none w-full text-slate-700 placeholder:text-slate-400"
              />
            </div>
          )}

          {health ? (
            <div
              title={
                health.hardware_warning ||
                `${health.gpu_name || health.device.toUpperCase()} (${health.vram_gb ? `${health.vram_gb} GB VRAM` : 'System RAM'}) | Model: ${health.models.vision_chat}`
              }
              className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${
                health.hardware_warning
                  ? 'bg-amber-50 text-amber-800 border-amber-200'
                  : 'bg-emerald-50 text-emerald-700 border-emerald-200/60'
              }`}
            >
              <Cpu className="w-3 h-3" />
              <span>{gpuShortName}</span>
              <span
                className={`w-1.5 h-1.5 rounded-full ${
                  health.hardware_warning ? 'bg-amber-500' : 'bg-emerald-500'
                }`}
              />
            </div>
          ) : (
            <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-amber-50 text-amber-700 text-xs font-medium border border-amber-200/60">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-500 animate-pulse" />
              Connecting...
            </div>
          )}

          <button
            onClick={onShutdown}
            title="Shut down SmartStudy backend, frontend & terminal cleanly"
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-slate-200 hover:border-red-300 hover:bg-red-50 text-xs font-medium text-slate-600 hover:text-red-700 transition-colors"
          >
            <Power className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Shut Down</span>
          </button>
        </div>
      </div>

      {mode === 'workspace' && notebook && (
        <div className="bg-[#faf9f6] border-t border-slate-200/60">
          <div className="w-full px-3 sm:px-5 h-11 flex items-center justify-between gap-3">
            <div className="flex items-center gap-2 min-w-0">
              {onToggleSidebar && (
                <button
                  onClick={onToggleSidebar}
                  className={`p-1.5 rounded-md transition-colors ${
                    isSidebarOpen
                      ? 'text-[#1d4ed8] bg-blue-50/70'
                      : 'text-slate-500 hover:text-slate-800 hover:bg-slate-200/60'
                  }`}
                  title={isSidebarOpen ? 'Hide Course Sources' : 'Show Course Sources'}
                >
                  <PanelLeft className="w-4 h-4" />
                </button>
              )}

              <button
                onClick={onBackToLibrary}
                className="inline-flex items-center gap-1 text-xs text-slate-500 hover:text-slate-900 font-medium shrink-0"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                All Notebooks
              </button>
              <span className="text-slate-300">/</span>

              <div className="flex items-center gap-2 min-w-0">
                <span
                  className="w-2.5 h-2.5 rounded-full shrink-0"
                  style={{ backgroundColor: notebook.accent_color || '#1d4ed8' }}
                />
                <h1 className="text-sm font-semibold text-slate-900 truncate">
                  {notebook.title} ({notebook.course_code})
                </h1>
                <span className="hidden sm:inline-block text-[11px] font-medium px-2 py-0.5 rounded-full bg-slate-200/70 text-slate-600 shrink-0">
                  {notebook.semester}
                </span>
              </div>
            </div>

            <div className="flex items-center gap-2.5 shrink-0">
              <span className="hidden md:inline-flex items-center gap-1.5 text-xs font-medium text-emerald-700 bg-emerald-50 border border-emerald-200/60 px-2.5 py-1 rounded-full">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                {deckCount} {deckCount === 1 ? 'Deck' : 'Decks'} Indexed
              </span>

              {onUploadPdfs && (
                <>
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
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#1d4ed8] hover:bg-blue-700 text-white text-xs font-medium transition-colors shadow-xs"
                  >
                    <Upload className="w-3.5 h-3.5" />
                    Upload PDFs
                  </button>
                </>
              )}

              {onToggleRightPanel && (
                <button
                  onClick={onToggleRightPanel}
                  className={`hidden lg:inline-flex p-1.5 rounded-md transition-colors ${
                    isRightPanelOpen
                      ? 'text-[#1d4ed8] bg-blue-50/70'
                      : 'text-slate-500 hover:text-slate-800 hover:bg-slate-200/60'
                  }`}
                  title={isRightPanelOpen ? 'Hide Study Tools (wider reader)' : 'Show Study Tools'}
                >
                  <PanelRight className="w-4 h-4" />
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </header>
  );
};

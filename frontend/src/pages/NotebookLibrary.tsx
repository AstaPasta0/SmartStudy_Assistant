import React, { useState, useEffect, useCallback } from 'react';
import {
  Plus,
  LayoutGrid,
  List,
  MessageSquare,
  ChevronRight,
  Trash2,
  Archive,
} from 'lucide-react';
import { HealthStatus, NotebookSummary } from '../types/study';
import { api } from '../api/client';
import { Navbar } from '../components/Navbar';
import { CreateNotebookModal } from '../components/Modals';

interface NotebookLibraryProps {
  health: HealthStatus | null;
  onOpenNotebook: (id: string) => void;
  onShutdown: () => void;
}

function formatRelative(iso: string | null): string {
  if (!iso) return 'Just created';
  const dt = new Date(iso);
  const diffMs = Date.now() - dt.getTime();
  const mins = Math.floor(diffMs / 60000);
  if (mins < 2) return 'Updated just now';
  if (mins < 60) return `Updated ${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `Updated ${hrs}h ago`;
  const days = Math.floor(hrs / 24);
  return `Updated ${days}d ago`;
}

export const NotebookLibrary: React.FC<NotebookLibraryProps> = ({
  health,
  onOpenNotebook,
  onShutdown,
}) => {
  const [notebooks, setNotebooks] = useState<NotebookSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [tab, setTab] = useState<'all' | 'active' | 'archived'>('all');
  const [layout, setLayout] = useState<'grid' | 'list'>('grid');
  const [showCreate, setShowCreate] = useState(false);

  const loadNotebooks = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.listNotebooks();
      setNotebooks(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Waiting for SmartStudy backend...');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadNotebooks();
  }, [loadNotebooks]);

  useEffect(() => {
    if (health && error) {
      loadNotebooks();
    }
  }, [health, error, loadNotebooks]);

  const handleCreate = async (payload: {
    title: string;
    course_code: string;
    semester: string;
    description: string;
    accent_color: string;
    exam_date: string | null;
  }) => {
    const created = await api.createNotebook(payload);
    setNotebooks((prev) => [created, ...prev]);
    onOpenNotebook(created.id);
  };

  const handleToggleArchive = async (e: React.MouseEvent, nb: NotebookSummary) => {
    e.stopPropagation();
    const updated = await api.updateNotebook(nb.id, { archived: !nb.archived });
    setNotebooks((prev) => prev.map((item) => (item.id === nb.id ? updated : item)));
  };

  const handleDelete = async (e: React.MouseEvent, nb: NotebookSummary) => {
    e.stopPropagation();
    if (!window.confirm(`Delete "${nb.title}" and all its uploaded slides and quizzes?`)) return;
    await api.deleteNotebook(nb.id);
    setNotebooks((prev) => prev.filter((item) => item.id !== nb.id));
  };

  const activeCount = notebooks.filter((n) => !n.archived).length;
  const archivedCount = notebooks.filter((n) => n.archived).length;

  const filtered = notebooks.filter((nb) => {
    if (tab === 'active' && nb.archived) return false;
    if (tab === 'archived' && !nb.archived) return false;
    const q = search.trim().toLowerCase();
    if (!q) return true;
    return `${nb.title} ${nb.course_code} ${nb.description}`.toLowerCase().includes(q);
  });

  return (
    <div className="min-h-screen bg-[#faf9f6] text-slate-900 flex flex-col">
      <Navbar
        mode="library"
        health={health}
        searchQuery={search}
        onSearchChange={setSearch}
        onShutdown={onShutdown}
      />

      <main className="flex-1 max-w-[1200px] w-full mx-auto px-4 sm:px-6 py-8">
        {health?.hardware_warning && (
          <div className="mb-5 p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">
            <strong>Hardware Notice:</strong> {health.hardware_warning}
          </div>
        )}

        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-6">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">
              My Study Notebooks
            </h1>
            <p className="text-sm text-slate-500 mt-1">
              Create one private workspace per course to upload lecture PDFs, view slides, ask cited questions, and generate quizzes.
            </p>
          </div>

          <button
            onClick={() => setShowCreate(true)}
            className="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-lg bg-[#1d4ed8] hover:bg-blue-700 text-white text-xs font-semibold shadow-xs transition-colors shrink-0"
          >
            <Plus className="w-4 h-4" />
            New Subject Notebook
          </button>
        </div>

        <div className="flex items-center justify-between gap-3 mb-6 pb-3 border-b border-slate-200/70">
          <div className="flex items-center gap-1.5">
            {[
              { id: 'all', label: `All (${notebooks.length})` },
              { id: 'active', label: `Active (${activeCount})` },
              { id: 'archived', label: `Archived (${archivedCount})` },
            ].map((item) => (
              <button
                key={item.id}
                onClick={() => setTab(item.id as 'all' | 'active' | 'archived')}
                className={`px-3 py-1.5 rounded-full text-xs font-medium transition-colors ${
                  tab === item.id
                    ? 'bg-white text-[#1d4ed8] border border-slate-200 shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-1 bg-white border border-slate-200 rounded-lg p-0.5">
            <button
              onClick={() => setLayout('grid')}
              className={`p-1.5 rounded-md ${
                layout === 'grid' ? 'bg-slate-100 text-[#1d4ed8]' : 'text-slate-400 hover:text-slate-700'
              }`}
              title="Grid view"
            >
              <LayoutGrid className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => setLayout('list')}
              className={`p-1.5 rounded-md ${
                layout === 'list' ? 'bg-slate-100 text-[#1d4ed8]' : 'text-slate-400 hover:text-slate-700'
              }`}
              title="List view"
            >
              <List className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {error && (
          <div className="mb-6 p-4 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-800 flex items-center justify-between">
            <span>Backend is starting up or offline ({error}).</span>
            <button
              onClick={loadNotebooks}
              className="px-3 py-1 rounded-md bg-white border border-amber-200 font-medium hover:bg-amber-100"
            >
              Retry
            </button>
          </div>
        )}

        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="h-52 rounded-xl bg-white border border-slate-200/80 animate-pulse p-5"
              />
            ))}
          </div>
        ) : (
          <div
            className={
              layout === 'grid'
                ? 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5'
                : 'space-y-3'
            }
          >
            {filtered.map((nb) => (
              <div
                key={nb.id}
                onClick={() => onOpenNotebook(nb.id)}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') onOpenNotebook(nb.id);
                }}
                style={{ borderTopColor: nb.accent_color || '#1d4ed8' }}
                className="group bg-white rounded-xl border border-slate-200/80 border-t-[3px] p-5 hover:shadow-md hover:border-slate-300 transition-all cursor-pointer flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-3">
                    <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700">
                      <span
                        className="w-1.5 h-1.5 rounded-full"
                        style={{ backgroundColor: nb.accent_color || '#1d4ed8' }}
                      />
                      {nb.course_code}
                    </span>

                    <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                      <button
                        type="button"
                        onClick={(e) => handleToggleArchive(e, nb)}
                        title={nb.archived ? 'Unarchive' : 'Archive notebook'}
                        className="p-1 rounded text-slate-400 hover:text-slate-700 hover:bg-slate-100"
                      >
                        <Archive className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={(e) => handleDelete(e, nb)}
                        title="Delete notebook"
                        className="p-1 rounded text-slate-400 hover:text-red-600 hover:bg-red-50"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>

                  <h2 className="text-lg font-bold text-slate-900 group-hover:text-[#1d4ed8] transition-colors">
                    {nb.title}
                  </h2>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {nb.decks_count} PDF {nb.decks_count === 1 ? 'Deck' : 'Decks'} •{' '}
                    {nb.ready_decks_count ?? 0} indexed • {nb.slides_count} slides
                  </p>

                  {nb.description && (
                    <p className="text-xs text-slate-600 mt-3 line-clamp-2 leading-relaxed">
                      {nb.description}
                    </p>
                  )}

                  {nb.last_question && (
                    <div className="mt-3.5 p-2.5 rounded-lg bg-[#faf9f6] border border-slate-200/60 text-xs text-slate-700">
                      <div className="flex items-center gap-1.5 text-slate-600 truncate">
                        <MessageSquare className="w-3 h-3 text-slate-400 shrink-0" />
                        <span className="truncate">&ldquo;{nb.last_question}&rdquo;</span>
                      </div>
                    </div>
                  )}
                </div>

                <div className="flex items-center justify-between pt-4 mt-4 border-t border-slate-100 text-xs">
                  <span className="text-[11px] text-slate-400">
                    {formatRelative(nb.updated_at)}
                  </span>
                  <span className="inline-flex items-center gap-0.5 font-semibold text-[#1d4ed8]">
                    Open Notebook
                    <ChevronRight className="w-3.5 h-3.5" />
                  </span>
                </div>
              </div>
            ))}

            <button
              onClick={() => setShowCreate(true)}
              className="min-h-[210px] rounded-xl border-2 border-dashed border-slate-300/90 hover:border-[#1d4ed8] hover:bg-blue-50/30 p-6 flex flex-col items-center justify-center text-center transition-all"
            >
              <div className="w-10 h-10 rounded-full bg-white border border-slate-200 flex items-center justify-center text-[#1d4ed8] mb-3 shadow-xs">
                <Plus className="w-5 h-5" />
              </div>
              <div className="text-sm font-semibold text-slate-800">
                Create New Subject Notebook
              </div>
              <p className="text-xs text-slate-500 mt-1 max-w-[220px]">
                Upload lecture PDFs, view slides in-app, and analyze them on demand.
              </p>
            </button>
          </div>
        )}
      </main>

      <footer className="max-w-[1200px] w-full mx-auto px-4 sm:px-6 py-4 border-t border-slate-200/60 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
        <span>SmartStudy AI Student Assistant • v0.1</span>
        <span>100% Local Open-Source Pipeline</span>
      </footer>

      {showCreate && (
        <CreateNotebookModal
          onClose={() => setShowCreate(false)}
          onCreate={handleCreate}
        />
      )}
    </div>
  );
};

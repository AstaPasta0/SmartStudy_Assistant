import React, { useState, useEffect, useRef } from 'react';
import { Power } from 'lucide-react';
import { HealthStatus } from './types/study';
import { api } from './api/client';
import { NotebookLibrary } from './pages/NotebookLibrary';
import { SubjectWorkspace } from './pages/SubjectWorkspace';

function parseNotebookId(pathname: string): string | null {
  const match = pathname.match(/^\/notebook\/([^/]+)$/);
  return match ? decodeURIComponent(match[1]) : null;
}

export function App() {
  const [activeNotebookId, setActiveNotebookId] = useState<string | null>(() =>
    parseNotebookId(window.location.pathname)
  );
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [shutDown, setShutDown] = useState(false);
  const clientIdRef = useRef<string>(
    `tab-${Math.random().toString(36).slice(2, 10)}-${Date.now().toString(36)}`
  );

  useEffect(() => {
    const onPop = () => setActiveNotebookId(parseNotebookId(window.location.pathname));
    window.addEventListener('popstate', onPop);
    return () => window.removeEventListener('popstate', onPop);
  }, []);

  useEffect(() => {
    if (shutDown) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | null = null;

    const checkHealth = async () => {
      try {
        const h = await api.getHealth();
        if (!cancelled) {
          setHealth(h);
          timer = setTimeout(checkHealth, 30000);
        }
      } catch {
        if (!cancelled) {
          setHealth(null);
          timer = setTimeout(checkHealth, 2500);
        }
      }
    };

    checkHealth();
    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [shutDown]);

  useEffect(() => {
    if (shutDown) return;
    const cid = clientIdRef.current;

    const ping = () => {
      api.sendHeartbeat(cid).catch(() => {});
    };
    ping();
    const interval = setInterval(ping, 10000);

    const onVisibility = () => {
      if (document.visibilityState === 'visible') ping();
    };
    const onClose = () => {
      api.notifyTabClosed(cid);
    };

    document.addEventListener('visibilitychange', onVisibility);
    window.addEventListener('pagehide', onClose);
    window.addEventListener('beforeunload', onClose);

    return () => {
      clearInterval(interval);
      document.removeEventListener('visibilitychange', onVisibility);
      window.removeEventListener('pagehide', onClose);
      window.removeEventListener('beforeunload', onClose);
    };
  }, [shutDown]);

  const handleShutdown = async () => {
    if (!window.confirm('Shut down SmartStudy (stops backend, frontend, and terminal)?')) {
      return;
    }
    try {
      await api.shutdownSystem();
    } catch {
      // backend may already be shutting down
    }
    setShutDown(true);
    setHealth(null);
    window.close();
  };

  const openNotebook = (id: string) => {
    window.history.pushState({}, '', `/notebook/${encodeURIComponent(id)}`);
    setActiveNotebookId(id);
  };

  const goHome = () => {
    window.history.pushState({}, '', '/');
    setActiveNotebookId(null);
  };

  if (shutDown) {
    return (
      <div className="min-h-screen bg-[#faf9f6] flex items-center justify-center p-6">
        <div className="bg-white border border-slate-200 rounded-2xl p-8 max-w-md w-full text-center shadow-sm space-y-3">
          <div className="w-12 h-12 rounded-full bg-slate-100 text-slate-700 flex items-center justify-center mx-auto">
            <Power className="w-6 h-6" />
          </div>
          <h1 className="text-lg font-bold text-slate-900">SmartStudy Has Shut Down</h1>
          <p className="text-xs text-slate-500 leading-relaxed">
            The local AI backend, frontend server, and terminal window have stopped cleanly.
            You can safely close this browser tab.
          </p>
        </div>
      </div>
    );
  }

  if (activeNotebookId) {
    return (
      <SubjectWorkspace
        notebookId={activeNotebookId}
        health={health}
        onBackToLibrary={goHome}
        onShutdown={handleShutdown}
      />
    );
  }

  return (
    <NotebookLibrary
      health={health}
      onOpenNotebook={openNotebook}
      onShutdown={handleShutdown}
    />
  );
}

export default App;

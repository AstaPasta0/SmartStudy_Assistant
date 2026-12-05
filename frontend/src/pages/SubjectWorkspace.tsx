import React, { useState, useEffect, useCallback } from 'react';
import { Loader2, Sparkles, FileText, UnfoldHorizontal, FoldHorizontal } from 'lucide-react';
import {
  HealthStatus,
  NotebookDetail,
  Lecture,
  ChatMessage,
  Quiz,
  FlashcardDeck,
  NotebookAnalytics,
} from '../types/study';
import { api } from '../api/client';
import { Navbar } from '../components/Navbar';
import { CourseSourcesSidebar } from '../components/CourseSourcesSidebar';
import { ChatWorkspace } from '../components/ChatWorkspace';
import { PdfViewerPanel } from '../components/PdfViewerPanel';
import { StudyStudioPanel } from '../components/StudyStudioPanel';
import {
  GenerateStudyModal,
  QuizRunnerModal,
  FlashcardReviewModal,
} from '../components/Modals';

interface SubjectWorkspaceProps {
  notebookId: string;
  health: HealthStatus | null;
  onBackToLibrary: () => void;
  onShutdown: () => void;
}

export const SubjectWorkspace: React.FC<SubjectWorkspaceProps> = ({
  notebookId,
  health,
  onBackToLibrary,
  onShutdown,
}) => {
  const [notebook, setNotebook] = useState<NotebookDetail | null>(null);
  const [lectures, setLectures] = useState<Lecture[]>([]);
  const [activeLectureId, setActiveLectureId] = useState<string | null>(null);
  const [isSidebarOpen, setIsSidebarOpen] = useState<boolean>(true);
  const [isRightPanelOpen, setIsRightPanelOpen] = useState<boolean>(true);

  const [centerTab, setCenterTab] = useState<'chat' | 'pdf'>('chat');
  const [viewerLectureId, setViewerLectureId] = useState<string | null>(null);
  const [viewerPage, setViewerPage] = useState<number>(1);
  const [viewerJumpToken, setViewerJumpToken] = useState<number>(0);

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [quizzes, setQuizzes] = useState<Quiz[]>([]);
  const [decks, setDecks] = useState<FlashcardDeck[]>([]);
  const [analytics, setAnalytics] = useState<NotebookAnalytics | null>(null);

  const [loading, setLoading] = useState(true);
  const [isSendingChat, setIsSendingChat] = useState(false);
  const [isGeneratingStudy, setIsGeneratingStudy] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const [generateModal, setGenerateModal] = useState<{
    open: boolean;
    mode: 'both' | 'quiz' | 'flashcards';
    sourceText?: string | null;
    initialTitle?: string;
  }>({ open: false, mode: 'both', sourceText: null, initialTitle: '' });

  const [activeQuiz, setActiveQuiz] = useState<Quiz | null>(null);
  const [activeDeck, setActiveDeck] = useState<FlashcardDeck | null>(null);

  const isCenterExpanded = !isSidebarOpen && !isRightPanelOpen;

  const toggleExpandCenter = () => {
    if (isCenterExpanded) {
      setIsSidebarOpen(true);
      setIsRightPanelOpen(true);
    } else {
      setIsSidebarOpen(false);
      setIsRightPanelOpen(false);
    }
  };

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 4000);
  };

  const refreshAnalytics = useCallback(async () => {
    try {
      const a = await api.getAnalytics(notebookId);
      setAnalytics(a);
    } catch {
      // ignore transient error
    }
  }, [notebookId]);

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    try {
      const [nb, chatData, quizData, deckData, analyticsData] = await Promise.all([
        api.getNotebook(notebookId),
        api.getChatHistory(notebookId),
        api.listQuizzes(notebookId),
        api.listDecks(notebookId),
        api.getAnalytics(notebookId),
      ]);
      setNotebook(nb);
      const lecs = nb.lectures || [];
      setLectures(lecs);
      if (lecs.length > 0) {
        setViewerLectureId(lecs[0].id);
      }
      setMessages(chatData);
      setQuizzes(quizData);
      setDecks(deckData);
      setAnalytics(analyticsData);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load notebook.');
    } finally {
      setLoading(false);
    }
  }, [notebookId]);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  useEffect(() => {
    const activeIds = lectures
      .filter((l) => l.status === 'processing' || l.status === 'queued')
      .map((l) => l.id);
    if (activeIds.length === 0) return;

    const timer = setInterval(async () => {
      try {
        const updates = await Promise.all(
          activeIds.map((id) => api.getLectureStatus(id))
        );
        setLectures((prev) =>
          prev.map((lec) => {
            const match = updates.find((u) => u.id === lec.id);
            return match ? match : lec;
          })
        );
      } catch {
        // ignore transient polling errors
      }
    }, 1200);

    return () => clearInterval(timer);
  }, [lectures]);

  const activeLecture = lectures.find((l) => l.id === activeLectureId);
  // Only scope RAG chat to activeLecture if it is actually indexed & ready; otherwise search All Indexed Lectures!
  const chatScopedLecture = activeLecture?.status === 'ready' ? activeLecture : undefined;
  const viewerLecture =
    lectures.find((l) => l.id === viewerLectureId) ||
    activeLecture ||
    lectures[0] ||
    null;
  const hasReadySources = lectures.some((l) => l.status === 'ready');

  const handleUploadPdfs = async (files: File[]) => {
    try {
      const createdList = await api.uploadLecturePdfs(notebookId, files);
      setLectures((prev) => [...[...createdList].reverse(), ...prev]);
      if (createdList.length > 0) {
        setViewerLectureId(createdList[0].id);
        setViewerPage(1);
        setViewerJumpToken((t) => t + 1);
        setCenterTab('pdf');
      }
      showToast(
        createdList.length === 1
          ? `Uploaded "${createdList[0].fileName}". Click Analyze or Fast whenever ready.`
          : `Uploaded ${createdList.length} PDFs. Choose which ones to analyze.`
      );
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Upload failed.');
    }
  };

  const handleAnalyzeLecture = async (
    lectureId: string,
    mode: 'full' | 'fast' | 'vision_only' = 'full'
  ) => {
    try {
      const updated = await api.analyzeLecture(lectureId, mode);
      setLectures((prev) => prev.map((l) => (l.id === lectureId ? updated : l)));
      showToast(
        mode === 'fast'
          ? `Fast-indexing text for "${updated.title}" (you can click +Vision later)...`
          : mode === 'vision_only'
          ? `Upgrading skipped visual slides on "${updated.title}" with Vision AI...`
          : `Queued "${updated.title}" for full AI analysis.`
      );
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not queue analysis.');
    }
  };

  const handlePauseLecture = async (lectureId: string) => {
    try {
      const updated = await api.pauseLecture(lectureId);
      setLectures((prev) => prev.map((l) => (l.id === lectureId ? updated : l)));
      showToast(`Pausing "${updated.title}" — other queued PDFs can run right away.`);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not pause analysis.');
    }
  };

  const handleCancelLecture = async (lectureId: string) => {
    try {
      const updated = await api.cancelLecture(lectureId);
      setLectures((prev) => prev.map((l) => (l.id === lectureId ? updated : l)));
      showToast(`Cancelled analysis for "${updated.title}".`);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not cancel analysis.');
    }
  };

  const handleAnalyzeBatch = async (
    lectureIds: string[],
    mode: 'full' | 'fast' | 'vision_only' = 'full'
  ) => {
    try {
      const updatedList = await api.analyzeLectureBatch(notebookId, lectureIds, mode);
      const map = new Map(updatedList.map((u) => [u.id, u]));
      setLectures((prev) => prev.map((l) => map.get(l.id) || l));
      showToast(`Queued ${updatedList.length} PDF(s) — analyzing one after another.`);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not queue PDFs.');
    }
  };

  const handleViewPdf = (lecture: Lecture, page = 1) => {
    setViewerLectureId(lecture.id);
    setViewerPage(page);
    setViewerJumpToken((t) => t + 1);
    setCenterTab('pdf');
  };

  const handleOpenCitation = (lectureId: string, slideNumber: number) => {
    setViewerLectureId(lectureId);
    setViewerPage(slideNumber);
    setViewerJumpToken((t) => t + 1);
    setCenterTab('pdf');
  };

  const handleSendMessage = async (
    text: string,
    overrideLectureId?: string | null,
    pageNumber?: number | null
  ) => {
    const scopeLectureId =
      overrideLectureId !== undefined
        ? overrideLectureId
        : chatScopedLecture?.id ?? null;
    setIsSendingChat(true);
    const optimisticUser: ChatMessage = {
      id: `temp-${Date.now()}`,
      role: 'user',
      content: text,
      citations: [],
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };
    setMessages((prev) => [...prev, optimisticUser]);

    try {
      const res = await api.sendChatMessage(notebookId, text, scopeLectureId, pageNumber);
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== optimisticUser.id),
        res.userMessage,
        res.assistantMessage,
      ]);
    } catch (err) {
      setMessages((prev) => prev.filter((m) => m.id !== optimisticUser.id));
      showToast(err instanceof Error ? err.message : 'Chat failed.');
    } finally {
      setIsSendingChat(false);
    }
  };

  const handleAskAiAboutSlide = (lectureId: string, slideNumber: number) => {
    setActiveLectureId(lectureId);
    setCenterTab('chat');
    handleSendMessage(
      `Explain the key concepts and any diagrams on Slide ${slideNumber}.`,
      lectureId,
      slideNumber
    );
  };

  const handleDeleteLecture = async (lectureId: string) => {
    if (!window.confirm('Remove this lecture PDF and its indexed chunks?')) return;
    try {
      await api.deleteLecture(notebookId, lectureId);
      setLectures((prev) => prev.filter((l) => l.id !== lectureId));
      if (activeLectureId === lectureId) setActiveLectureId(null);
      if (viewerLectureId === lectureId) setViewerLectureId(null);
      showToast('Lecture removed.');
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not delete lecture.');
    }
  };

  const handleDeleteQuiz = async (quizId: string) => {
    if (!window.confirm('Delete this quiz?')) return;
    try {
      await api.deleteQuiz(quizId);
      setQuizzes((prev) => prev.filter((q) => q.id !== quizId));
      await refreshAnalytics();
      showToast('Quiz deleted.');
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not delete quiz.');
    }
  };

  const handleDeleteDeck = async (deckId: string) => {
    if (!window.confirm('Delete this flashcard deck?')) return;
    try {
      await api.deleteDeck(deckId);
      setDecks((prev) => prev.filter((d) => d.id !== deckId));
      await refreshAnalytics();
      showToast('Flashcard deck deleted.');
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not delete deck.');
    }
  };

  const handleDeleteStudySet = async (quizId: string, deckId: string) => {
    if (!window.confirm('Delete this study set (quiz and flashcard deck)?')) return;
    try {
      await Promise.all([api.deleteQuiz(quizId), api.deleteDeck(deckId)]);
      setQuizzes((prev) => prev.filter((q) => q.id !== quizId));
      setDecks((prev) => prev.filter((d) => d.id !== deckId));
      await refreshAnalytics();
      showToast('Study set deleted.');
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not delete study set.');
    }
  };

  const handleResetChat = async () => {
    await api.resetChat(notebookId);
    setMessages([]);
  };

  const handleGenerateStudy = async (payload: {
    lecture_id: string | null;
    title: string | null;
    num_items: number;
    source_text: string | null;
    mode: 'both' | 'quiz' | 'flashcards';
  }) => {
    setGenerateModal({ open: false, mode: 'both', sourceText: null, initialTitle: '' });
    setIsGeneratingStudy(true);
    setIsRightPanelOpen(true);
    showToast('Generating grounded Quiz / Flashcards (prioritized ahead of background PDF analysis)...');

    void api
      .generateStudyTools(notebookId, payload)
      .then((res) => {
        if (res.quiz) setQuizzes((prev) => [res.quiz!, ...prev]);
        if (res.deck) setDecks((prev) => [res.deck!, ...prev]);
        showToast('Generated grounded study tools!');
      })
      .catch((err) => {
        showToast(err instanceof Error ? err.message : 'Study generation failed.');
      })
      .finally(() => {
        setIsGeneratingStudy(false);
      });
  };

  const handleSubmitQuiz = async (
    quizId: string,
    answers: { question_id: string; selected_index: number }[]
  ) => {
    const updated = await api.submitQuiz(quizId, answers);
    setQuizzes((prev) => prev.map((q) => (q.id === quizId ? updated : q)));
    await refreshAnalytics();
    return updated;
  };

  const handleRateFlashcard = async (cardId: string, rating: 1 | 2 | 3 | 4) => {
    await api.reviewFlashcard(cardId, rating);
    const [updatedDecks] = await Promise.all([api.listDecks(notebookId), refreshAnalytics()]);
    setDecks(updatedDecks);
    if (activeDeck) {
      const refreshed = updatedDecks.find((d) => d.id === activeDeck.id);
      if (refreshed) setActiveDeck(refreshed);
    }
  };

  const handleUpdateExamDate = async (dateStr: string | null) => {
    if (!notebook) return;
    const normalized = dateStr && dateStr.trim() ? dateStr.trim() : null;
    try {
      const updated = await api.updateNotebook(notebookId, { exam_date: normalized });
      setNotebook((prev) =>
        prev ? { ...prev, exam_date: updated.exam_date ?? null } : prev
      );
      await refreshAnalytics();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not update exam date.');
    }
  };

  if (loading) {
    return (
      <div className="h-screen bg-[#faf9f6] flex items-center justify-center gap-2 text-sm text-slate-500">
        <Loader2 className="w-5 h-5 animate-spin text-[#1d4ed8]" />
        Loading Subject Workspace...
      </div>
    );
  }

  if (!notebook) {
    return (
      <div className="h-screen bg-[#faf9f6] flex flex-col items-center justify-center gap-3 text-sm text-slate-600">
        <p>Notebook not found.</p>
        <button
          onClick={onBackToLibrary}
          className="px-4 py-2 rounded-lg bg-[#1d4ed8] text-white text-xs font-medium"
        >
          Back to Library
        </button>
      </div>
    );
  }

  const gridCols =
    isSidebarOpen && isRightPanelOpen
      ? 'lg:grid-cols-[260px_minmax(0,1fr)_300px]'
      : isSidebarOpen && !isRightPanelOpen
      ? 'lg:grid-cols-[260px_minmax(0,1fr)]'
      : !isSidebarOpen && isRightPanelOpen
      ? 'lg:grid-cols-[minmax(0,1fr)_300px]'
      : 'lg:grid-cols-[minmax(0,1fr)]';

  return (
    <div className="min-h-screen lg:h-screen lg:overflow-hidden bg-[#faf9f6] text-slate-900 flex flex-col">
      <Navbar
        mode="workspace"
        health={health}
        notebook={notebook}
        deckCount={lectures.filter((l) => l.status === 'ready').length}
        isSidebarOpen={isSidebarOpen}
        onToggleSidebar={() => setIsSidebarOpen((prev) => !prev)}
        isRightPanelOpen={isRightPanelOpen}
        onToggleRightPanel={() => setIsRightPanelOpen((prev) => !prev)}
        onBackToLibrary={onBackToLibrary}
        onUploadPdfs={handleUploadPdfs}
        onShutdown={onShutdown}
      />

      {toast && (
        <div className="fixed bottom-5 right-5 z-50 bg-slate-900 text-white text-xs px-4 py-2.5 rounded-lg shadow-lg">
          {toast}
        </div>
      )}

      <main className="flex-1 min-h-0 w-full px-3 sm:px-4 py-2.5 lg:overflow-hidden">
        <div className={`grid grid-cols-1 gap-3 h-full min-h-0 ${gridCols}`}>
          {isSidebarOpen && (
            <div className="min-h-0 lg:h-full">
              <CourseSourcesSidebar
                lectures={lectures}
                activeLectureId={activeLectureId}
                onSelectLecture={setActiveLectureId}
                onViewPdf={handleViewPdf}
                onUploadPdfs={handleUploadPdfs}
                onAnalyzeLecture={handleAnalyzeLecture}
                onPauseLecture={handlePauseLecture}
                onCancelLecture={handleCancelLecture}
                onAnalyzeBatch={handleAnalyzeBatch}
                onDeleteLecture={handleDeleteLecture}
              />
            </div>
          )}

          <section className="bg-white rounded-xl border border-slate-200/80 flex flex-col min-h-[580px] lg:min-h-0 lg:h-full overflow-hidden">
            <div className="px-3 py-1.5 border-b border-slate-200/80 flex items-center justify-between gap-2 bg-white shrink-0">
              <div className="flex items-center gap-2.5 min-w-0">
                <div className="inline-flex items-center bg-slate-100 p-0.5 rounded-lg text-xs font-medium shrink-0">
                  <button
                    onClick={() => setCenterTab('chat')}
                    className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-md transition-colors ${
                      centerTab === 'chat'
                        ? 'bg-white text-[#1d4ed8] shadow-xs'
                        : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    <Sparkles className="w-3.5 h-3.5" />
                    Grounded Chat
                  </button>
                  <button
                    onClick={() => setCenterTab('pdf')}
                    className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-md transition-colors ${
                      centerTab === 'pdf'
                        ? 'bg-white text-[#1d4ed8] shadow-xs'
                        : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    <FileText className="w-3.5 h-3.5" />
                    PDF Viewer
                  </button>
                </div>

                {centerTab === 'pdf' && viewerLecture && (
                  <span className="hidden md:inline text-xs font-medium text-slate-600 truncate">
                    {viewerLecture.number}. {viewerLecture.title}
                  </span>
                )}
              </div>

              <button
                type="button"
                onClick={toggleExpandCenter}
                title={
                  isCenterExpanded
                    ? 'Restore side panels'
                    : 'Expand center panel across the full workspace width'
                }
                className={`hidden lg:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md border text-[11px] font-medium transition-colors shrink-0 ${
                  isCenterExpanded
                    ? 'bg-[#1d4ed8] border-[#1d4ed8] text-white hover:bg-blue-700'
                    : 'bg-slate-50 border-slate-200 text-slate-600 hover:border-[#1d4ed8] hover:text-[#1d4ed8]'
                }`}
              >
                {isCenterExpanded ? (
                  <>
                    <FoldHorizontal className="w-3.5 h-3.5" />
                    Restore Panels
                  </>
                ) : (
                  <>
                    <UnfoldHorizontal className="w-3.5 h-3.5" />
                    Expand Center
                  </>
                )}
              </button>
            </div>

            <div className="flex-1 min-h-0">
              {centerTab === 'chat' ? (
                <ChatWorkspace
                  messages={messages}
                  activeLecture={chatScopedLecture}
                  hasReadySources={hasReadySources}
                  isSending={isSendingChat}
                  onSendMessage={(txt) => handleSendMessage(txt)}
                  onResetChat={handleResetChat}
                  onOpenCitation={handleOpenCitation}
                  onCreateFlashcardFromMessage={(content) =>
                    setGenerateModal({ open: true, mode: 'flashcards', sourceText: content })
                  }
                  onQuizMeFromMessage={(content) =>
                    setGenerateModal({ open: true, mode: 'quiz', sourceText: content })
                  }
                />
              ) : (
                <PdfViewerPanel
                  lecture={viewerLecture}
                  page={viewerPage}
                  jumpToken={viewerJumpToken}
                  onChangePage={setViewerPage}
                  onAnalyzeLecture={handleAnalyzeLecture}
                  onPauseLecture={handlePauseLecture}
                  onCancelLecture={handleCancelLecture}
                  onAskAiAboutSlide={handleAskAiAboutSlide}
                />
              )}
            </div>
          </section>

          {isRightPanelOpen && (
            <div className="min-h-0 lg:h-full">
              <StudyStudioPanel
                subjectTitle={notebook.title}
                quizzes={quizzes}
                decks={decks}
                analytics={analytics}
                examDate={notebook.exam_date}
                activeLecture={chatScopedLecture}
                hasReadySources={hasReadySources}
                isGenerating={isGeneratingStudy}
                onOpenGenerateModal={(mode, topicTitle) =>
                  setGenerateModal({
                    open: true,
                    mode,
                    sourceText: null,
                    initialTitle: topicTitle || '',
                  })
                }
                onStartQuiz={(quiz) => setActiveQuiz(quiz)}
                onStartReview={(deck) => setActiveDeck(deck)}
                onDeleteQuiz={handleDeleteQuiz}
                onDeleteDeck={handleDeleteDeck}
                onDeleteStudySet={handleDeleteStudySet}
                onUpdateExamDate={handleUpdateExamDate}
              />
            </div>
          )}
        </div>
      </main>

      {generateModal.open && (
        <GenerateStudyModal
          initialMode={generateModal.mode}
          lectures={lectures}
          activeLectureId={activeLectureId}
          sourceText={generateModal.sourceText}
          initialTitle={generateModal.initialTitle}
          onClose={() =>
            setGenerateModal({ open: false, mode: 'both', sourceText: null, initialTitle: '' })
          }
          onGenerate={handleGenerateStudy}
        />
      )}

      {activeQuiz && (
        <QuizRunnerModal
          quiz={activeQuiz}
          onClose={() => setActiveQuiz(null)}
          onSubmitQuiz={handleSubmitQuiz}
        />
      )}

      {activeDeck && (
        <FlashcardReviewModal
          deck={activeDeck}
          onClose={() => setActiveDeck(null)}
          onRateCard={handleRateFlashcard}
        />
      )}
    </div>
  );
};

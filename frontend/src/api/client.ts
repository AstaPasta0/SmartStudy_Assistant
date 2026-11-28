import {
  HealthStatus,
  NotebookSummary,
  NotebookDetail,
  Lecture,
  ChatMessage,
  Quiz,
  FlashcardDeck,
  NotebookAnalytics,
} from '../types/study';

const API_BASE = (import.meta.env.VITE_API_URL as string | undefined) || '/api';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const errData = await res.json();
      if (errData?.detail) {
        msg = typeof errData.detail === 'string' ? errData.detail : JSON.stringify(errData.detail);
      }
    } catch {
      // ignore json parse failure
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  lectureSlideImageUrl(lectureId: string, page: number, dpi = 160): string {
    return `${API_BASE}/notebooks/lectures/${encodeURIComponent(lectureId)}/slide/${page}?dpi=${dpi}`;
  },

  async downloadLectureFile(lectureId: string, fileName: string): Promise<void> {
    const res = await fetch(
      `${API_BASE}/notebooks/lectures/${encodeURIComponent(lectureId)}/source-bytes`
    );
    if (!res.ok) throw new Error('Download failed');
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = fileName;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  getHealth(): Promise<HealthStatus> {
    return request<HealthStatus>('/health');
  },

  sendHeartbeat(clientId: string): Promise<{ ok: boolean }> {
    return request<{ ok: boolean }>(`/system/heartbeat?client_id=${encodeURIComponent(clientId)}`, {
      method: 'POST',
    });
  },

  notifyTabClosed(clientId: string): void {
    const url = `${API_BASE}/system/tab-closed?client_id=${encodeURIComponent(clientId)}`;
    if (navigator.sendBeacon) {
      navigator.sendBeacon(url);
    } else {
      fetch(url, { method: 'POST', keepalive: true }).catch(() => {});
    }
  },

  shutdownSystem(): Promise<{ shutting_down: boolean }> {
    return request<{ shutting_down: boolean }>('/system/shutdown', {
      method: 'POST',
    });
  },

  listNotebooks(): Promise<NotebookSummary[]> {
    return request<NotebookSummary[]>('/notebooks');
  },

  createNotebook(payload: {
    title: string;
    course_code: string;
    semester: string;
    description: string;
    accent_color: string;
    exam_date: string | null;
  }): Promise<NotebookSummary> {
    return request<NotebookSummary>('/notebooks', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  },

  getNotebook(notebookId: string): Promise<NotebookDetail> {
    return request<NotebookDetail>(`/notebooks/${notebookId}`);
  },

  updateNotebook(
    notebookId: string,
    payload: Partial<{
      title: string;
      course_code: string;
      semester: string;
      description: string;
      exam_date: string | null;
      archived: boolean;
    }>
  ): Promise<NotebookSummary> {
    return request<NotebookSummary>(`/notebooks/${notebookId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  },

  deleteNotebook(notebookId: string): Promise<{ deleted: boolean }> {
    return request<{ deleted: boolean }>(`/notebooks/${notebookId}`, {
      method: 'DELETE',
    });
  },

  uploadLecturePdfs(notebookId: string, files: File[]): Promise<Lecture[]> {
    const form = new FormData();
    for (const file of files) {
      form.append('files', file);
    }
    return request<Lecture[]>(`/notebooks/${notebookId}/lectures`, {
      method: 'POST',
      body: form,
    });
  },

  analyzeLecture(
    lectureId: string,
    mode: 'full' | 'fast' | 'vision_only' = 'full'
  ): Promise<Lecture> {
    return request<Lecture>(
      `/notebooks/lectures/${lectureId}/analyze?mode=${encodeURIComponent(mode)}`,
      { method: 'POST' }
    );
  },

  pauseLecture(lectureId: string): Promise<Lecture> {
    return request<Lecture>(`/notebooks/lectures/${lectureId}/pause`, {
      method: 'POST',
    });
  },

  cancelLecture(lectureId: string): Promise<Lecture> {
    return request<Lecture>(`/notebooks/lectures/${lectureId}/cancel`, {
      method: 'POST',
    });
  },

  analyzeLectureBatch(
    notebookId: string,
    lectureIds: string[],
    mode: 'full' | 'fast' | 'vision_only' = 'full'
  ): Promise<Lecture[]> {
    return request<Lecture[]>(`/notebooks/${notebookId}/lectures/analyze-batch`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ lecture_ids: lectureIds, mode }),
    });
  },

  getLectureStatus(lectureId: string): Promise<Lecture> {
    return request<Lecture>(`/notebooks/lectures/${lectureId}/status`);
  },

  deleteLecture(notebookId: string, lectureId: string): Promise<{ deleted: boolean }> {
    return request<{ deleted: boolean }>(`/notebooks/${notebookId}/lectures/${lectureId}`, {
      method: 'DELETE',
    });
  },

  getChatHistory(notebookId: string): Promise<ChatMessage[]> {
    return request<ChatMessage[]>(`/notebooks/${notebookId}/chat`);
  },

  sendChatMessage(
    notebookId: string,
    message: string,
    lectureId?: string | null,
    pageNumber?: number | null
  ): Promise<{ userMessage: ChatMessage; assistantMessage: ChatMessage }> {
    return request<{ userMessage: ChatMessage; assistantMessage: ChatMessage }>(
      `/notebooks/${notebookId}/chat`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message,
          lecture_id: lectureId || null,
          page_number: pageNumber ?? null,
        }),
      }
    );
  },

  resetChat(notebookId: string): Promise<{ reset: boolean }> {
    return request<{ reset: boolean }>(`/notebooks/${notebookId}/chat`, {
      method: 'DELETE',
    });
  },

  listQuizzes(notebookId: string): Promise<Quiz[]> {
    return request<Quiz[]>(`/notebooks/${notebookId}/quizzes`);
  },

  listDecks(notebookId: string): Promise<FlashcardDeck[]> {
    return request<FlashcardDeck[]>(`/notebooks/${notebookId}/decks`);
  },

  deleteQuiz(quizId: string): Promise<{ deleted: boolean }> {
    return request<{ deleted: boolean }>(`/quizzes/${quizId}`, {
      method: 'DELETE',
    });
  },

  deleteDeck(deckId: string): Promise<{ deleted: boolean }> {
    return request<{ deleted: boolean }>(`/decks/${deckId}`, {
      method: 'DELETE',
    });
  },

  generateStudyTools(
    notebookId: string,
    payload: {
      lecture_id?: string | null;
      title?: string | null;
      num_items: number;
      source_text?: string | null;
      mode: 'both' | 'quiz' | 'flashcards';
    }
  ): Promise<{ quiz: Quiz | null; deck: FlashcardDeck | null }> {
    return request<{ quiz: Quiz | null; deck: FlashcardDeck | null }>(
      `/notebooks/${notebookId}/study/generate`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      }
    );
  },

  submitQuiz(
    quizId: string,
    answers: { question_id: string; selected_index: number }[]
  ): Promise<Quiz> {
    return request<Quiz>(`/quizzes/${quizId}/submit`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ answers }),
    });
  },

  reviewFlashcard(
    cardId: string,
    rating: 1 | 2 | 3 | 4
  ): Promise<{ id: string; mastered: boolean; dueAt: string }> {
    return request<{ id: string; mastered: boolean; dueAt: string }>(
      `/flashcards/${cardId}/review`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ rating }),
      }
    );
  },

  getAnalytics(notebookId: string): Promise<NotebookAnalytics> {
    return request<NotebookAnalytics>(`/notebooks/${notebookId}/analytics`);
  },
};

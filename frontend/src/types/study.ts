export interface HealthStatus {
  status: string;
  version?: string;
  device: string;
  gpu_name?: string | null;
  compute_cap?: string | null;
  vram_gb?: number | null;
  cuda_verified?: boolean;
  hardware_warning?: string | null;
  vision_mode: string;
  auto_shutdown_on_close?: boolean;
  models: {
    vision_chat: string;
    embedding: string;
    reranker: string;
    embedder_loaded: boolean;
    reranker_loaded: boolean;
    qwen_loaded: boolean;
  };
}

export interface NotebookSummary {
  id: string;
  title: string;
  course_code: string;
  semester: string;
  description: string;
  accent_color: string;
  exam_date: string | null;
  archived: boolean;
  decks_count: number;
  ready_decks_count?: number;
  slides_count: number;
  last_question: string | null;
  updated_at: string | null;
}

export interface Lecture {
  id: string;
  notebook_id: string;
  number: string;
  title: string;
  fileName: string;
  slidesCount: number;
  processedPages: number;
  textPages: number;
  diagramPages: number;
  pendingVisionPages: number;
  status: 'uploaded' | 'queued' | 'processing' | 'paused' | 'ready' | 'error';
  stageDetail?: string;
  queuePosition?: number;
  errorMessage?: string | null;
}

export interface NotebookDetail extends NotebookSummary {
  lectures: Lecture[];
}

export interface Citation {
  lectureId?: string | null;
  lectureName: string;
  slideNumber: number;
  tag?: string;
  relevance?: number;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  citations: Citation[];
  citation?: Citation | null;
  status?: string;
  confidence?: number;
  timestamp?: string;
}

export interface QuizQuestion {
  id: string;
  question: string;
  options: string[];
  correctIndex: number;
  explanation?: string;
  topicName?: string;
}

export interface Quiz {
  id: string;
  title: string;
  lectureRef: string;
  questionCount: number;
  status: 'completed' | 'in_progress' | 'not_started';
  score?: number | null;
  questions: QuizQuestion[];
}

export interface Flashcard {
  id: string;
  front: string;
  back: string;
  topicName?: string;
  mastered: boolean;
  dueAt?: string | null;
}

export interface FlashcardDeck {
  id: string;
  title: string;
  lectureRef: string;
  totalCards: number;
  masteredCount: number;
  dueToday?: number;
  cards: Flashcard[];
}

export interface TopicAnalytics {
  topic_name: string;
  bkt_mastery_pct: number;
  fsrs_retrievability_pct: number;
  effective_score_pct: number;
  attempts_count: number;
  status: 'weak' | 'moderate' | 'mastered';
  recommended_action: string;
  priority_score: number;
  days_until_exam: number | null;
}

export interface NotebookAnalytics {
  notebook_id: string;
  exam_date: string | null;
  days_until_exam?: number | null;
  overall_mastery_pct?: number | null;
  total_attempts?: number;
  weak_topics_count: number;
  topics: TopicAnalytics[];
}

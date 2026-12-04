export interface UserRead {
  id: string;
  email: string;
  is_active: boolean;
  is_superuser: boolean;
  is_verified: boolean;
  full_name: string | null;
  picture_url: string | null;
}

export interface UserUpdate {
  full_name?: string | null;
  picture_url?: string | null;
  password?: string;
}

export interface SessionCreateResponse {
  id: string;
  title: string | null;
  created_at: string;
  updated_at: string;
}

export interface SessionSummary {
  id: string;
  title: string | null;
  created_at: string;
  updated_at: string;
  ingestion_status: "idle" | "processing" | "ready" | "failed" | string;
  ready_for_chat: boolean;
  document_count: number;
}

export interface SessionListResponse {
  sessions: SessionSummary[];
}

export interface ChatMessageRead {
  id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
}

export interface SessionMessagesResponse {
  session_id: string;
  messages: ChatMessageRead[];
}

export interface SessionDocumentRead {
  file_key: string;
  name: string;
}

export interface SessionDocumentsResponse {
  session_id: string;
  documents: SessionDocumentRead[];
}

export interface SessionIngestionStatusResponse {
  session_id: string;
  status: "idle" | "processing" | "ready" | "failed" | string;
  ready_for_chat: boolean;
}

export interface UploadResponse {
  session_id: string;
  message: string;
  file_keys: string[];
  status: string;
}

export interface ChatRequest {
  session_id: string;
  message: string;
}

export interface ChatResponse {
  answer: string;
}

export interface HealthResponse {
  status: "ok";
}

export interface ApiErrorBody {
  detail: string;
}

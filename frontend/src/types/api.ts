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

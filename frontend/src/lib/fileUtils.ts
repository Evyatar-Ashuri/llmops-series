import { SUPPORTED_EXTENSIONS, MAX_FILE_SIZE } from "./constants";

export interface FileValidationResult {
  valid: File[];
  errors: string[];
}

function getExtension(filename: string): string {
  const dot = filename.lastIndexOf(".");
  if (dot === -1) {
    return "";
  }
  return filename.slice(dot).toLowerCase();
}

export function validateFiles(files: File[]): FileValidationResult {
  const valid: File[] = [];
  const errors: string[] = [];

  for (const file of files) {
    const ext = getExtension(file.name);

    if (
      !SUPPORTED_EXTENSIONS.includes(
        ext as (typeof SUPPORTED_EXTENSIONS)[number],
      )
    ) {
      errors.push(`${file.name}: unsupported file type (${ext || "none"})`);
      continue;
    }

    if (file.size > MAX_FILE_SIZE) {
      errors.push(`${file.name}: exceeds 25 MB limit`);
      continue;
    }

    valid.push(file);
  }

  return { valid, errors };
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function truncateSessionId(sessionId: string, length = 8): string {
  return sessionId.slice(0, length);
}

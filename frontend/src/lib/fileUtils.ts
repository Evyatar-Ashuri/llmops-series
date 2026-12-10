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

const STORAGE_ID_PREFIX = /^[0-9a-f]{32}_/;

export function toSafeStorageFilename(filename: string): string {
  const dot = filename.lastIndexOf(".");
  const stem = dot <= 0 ? filename : filename.slice(0, dot);
  const suffix = dot <= 0 ? "" : filename.slice(dot).toLowerCase();
  const safeStem = stem.replace(/[^a-zA-Z0-9_-]/g, "_");
  return `${safeStem}${suffix}`;
}

export function fileKeyBasename(fileKey: string): string {
  const slash = fileKey.lastIndexOf("/");
  return slash === -1 ? fileKey : fileKey.slice(slash + 1);
}

export function displayDocumentName(name: string): string {
  const stripped = name.replace(STORAGE_ID_PREFIX, "");
  return stripped || name;
}

export function matchUploadFileKeys(
  entries: Array<{ id: string; name: string }>,
  fileKeys: string[],
): Map<string, string> {
  if (entries.length === fileKeys.length) {
    return new Map(
      entries.flatMap((entry, index) => {
        const fileKey = fileKeys[index];
        return fileKey ? [[entry.id, fileKey] as const] : [];
      }),
    );
  }

  const pending = entries.map((entry) => ({
    id: entry.id,
    safeName: toSafeStorageFilename(entry.name),
    assigned: false,
  }));
  const assignments = new Map<string, string>();

  for (const fileKey of fileKeys) {
    const safeName = displayDocumentName(fileKeyBasename(fileKey));
    const match = pending.find(
      (entry) => !entry.assigned && entry.safeName === safeName,
    );
    if (!match) {
      continue;
    }

    match.assigned = true;
    assignments.set(match.id, fileKey);
  }

  return assignments;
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

export const SUPPORTED_EXTENSIONS = [
  ".pdf",
  ".docx",
  ".txt",
  ".pptx",
  ".md",
  ".csv",
  ".xlsx",
  ".xls",
] as const;

export const MAX_FILE_SIZE = 25 * 1024 * 1024;

export type SupportedExtension = (typeof SUPPORTED_EXTENSIONS)[number];

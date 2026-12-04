export function formatSessionSidebarLabel(
  title: string | null | undefined,
  documentCount: number,
): string {
  const resolvedTitle = title?.trim() || "Chat";

  if (documentCount <= 0) {
    return resolvedTitle;
  }

  const documentLabel =
    documentCount === 1 ? "1 document" : `${documentCount} documents`;

  return `${resolvedTitle} (${documentLabel})`;
}

interface RoutePlaceholderProps {
  label: string;
}

export function RoutePlaceholder({ label }: RoutePlaceholderProps) {
  return (
    <main className="flex min-h-screen items-center justify-center p-6">
      <p className="text-sm text-slate-400">{label} — Phase 1+</p>
    </main>
  );
}

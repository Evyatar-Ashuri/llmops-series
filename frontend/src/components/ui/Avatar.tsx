interface AvatarProps {
  name: string | null;
  email: string;
  pictureUrl: string | null;
  size?: "sm" | "md";
}

function getInitials(name: string | null, email: string): string {
  if (name) {
    const parts = name.trim().split(/\s+/).filter(Boolean);
    if (parts.length >= 2) {
      return `${parts[0]?.[0] ?? ""}${parts[1]?.[0] ?? ""}`.toUpperCase();
    }
    return (parts[0]?.slice(0, 2) ?? "U").toUpperCase();
  }

  return email.slice(0, 2).toUpperCase();
}

const sizeClasses = {
  sm: "h-8 w-8 text-xs",
  md: "h-10 w-10 text-sm",
} as const;

export function Avatar({
  name,
  email,
  pictureUrl,
  size = "md",
}: AvatarProps) {
  const initials = getInitials(name, email);
  const alt = name ?? email;

  if (pictureUrl) {
    return (
      <img
        src={pictureUrl}
        alt={alt}
        className={`rounded-full object-cover ${sizeClasses[size]}`}
        referrerPolicy="no-referrer"
      />
    );
  }

  return (
    <div
      aria-hidden="true"
      className={`flex items-center justify-center rounded-full bg-sky-500/20 font-medium text-sky-300 ${sizeClasses[size]}`}
    >
      {initials}
    </div>
  );
}

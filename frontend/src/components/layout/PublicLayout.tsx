import { Outlet } from "react-router-dom";

export function PublicLayout() {
  return (
    <div className="h-full overflow-y-auto bg-slate-950 text-slate-100">
      <Outlet />
    </div>
  );
}

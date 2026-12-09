import { NavLink, Outlet } from "react-router-dom";
import {
  LayoutDashboard, Video, Camera, Building2, Users, Calendar,
  ClipboardCheck, FileWarning, ShieldCheck, Settings, UserCog, LogOut
} from "lucide-react";
import { useAuth } from "../hooks/useAuth";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/live", label: "Live Monitoring", icon: Video },
  { to: "/cameras", label: "Cameras", icon: Camera },
  { to: "/classrooms", label: "Classrooms", icon: Building2 },
  { to: "/teachers", label: "Teachers", icon: Users },
  { to: "/timetable", label: "Timetable", icon: Calendar },
  { to: "/attendance", label: "Attendance", icon: ClipboardCheck },
  { to: "/reports", label: "Punctuality Reports", icon: FileWarning },
  { to: "/evidence", label: "Evidence", icon: ShieldCheck },
  { to: "/settings", label: "Settings", icon: Settings },
  { to: "/users", label: "User Management", icon: UserCog },
];

export default function MainLayout() {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen flex bg-slate-50">
      <aside className="w-64 bg-white border-r border-slate-200 flex flex-col">
        <div className="p-5 border-b border-slate-200">
          <h1 className="text-xl font-bold text-blue-600 tracking-tight">ClassPulse</h1>
          <p className="text-xs text-slate-500 mt-0.5">AI Teacher Presence & Punctuality</p>
        </div>
        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition ${
                  isActive
                    ? "bg-blue-50 text-blue-700"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`
              }
            >
              <Icon className="w-4 h-4" />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="p-4 border-t border-slate-200 flex items-center justify-between">
          <div className="truncate">
            <p className="text-sm font-medium text-slate-800 truncate">{user?.full_name}</p>
            <p className="text-xs text-slate-500 uppercase">{user?.role}</p>
          </div>
          <button
            onClick={logout}
            title="Sign Out"
            className="p-2 text-slate-500 hover:text-rose-600 rounded-lg hover:bg-slate-100"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </aside>

      <main className="flex-1 p-6 overflow-y-auto">
        <Outlet />
      </main>
    </div>
  );
}

import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  FileUp,
  History,
  LayoutDashboard,
  LogOut,
  Scale,
  Settings,
  ShieldCheck,
  Sparkles,
  User as UserIcon,
} from 'lucide-react';
import { getStoredUser, setStoredUser, setToken } from '../lib/api';

const navItems = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/upload', label: 'Upload Reports', icon: FileUp },
  { to: '/results', label: 'Verification Results', icon: ShieldCheck },
  { to: '/compare', label: 'Company Comparison', icon: Scale },
  { to: '/history', label: 'Analysis History', icon: History },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export function Layout({ children }: { children: React.ReactNode }) {
  const navigate = useNavigate();
  const user = getStoredUser();

  const handleLogout = () => {
    setToken(null);
    setStoredUser(null);
    navigate('/');
  };

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Dark Navy Enterprise Sidebar */}
      <aside className="hidden md:flex md:w-64 flex-col bg-navy-900 text-slate-200 shrink-0 border-r border-navy-700">
        <Link to="/" className="flex items-center gap-2.5 px-6 h-16 border-b border-navy-700">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500 to-violet-600 flex items-center justify-center shadow-lg shadow-blue-900/40">
            <BarChart3 className="w-4 h-4 text-white" />
          </div>
          <div>
            <div className="font-bold text-white tracking-tight text-sm leading-none">
              PROMISE<span className="text-blue-400">.AI</span>
            </div>
            <div className="text-[10px] text-slate-400 mt-0.5">Accountability Intel</div>
          </div>
        </Link>

        <nav className="flex-1 px-3 py-5 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-blue-600/20 text-white border border-blue-500/30'
                      : 'text-slate-400 hover:text-white hover:bg-navy-800'
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                {item.label}
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-navy-700">
          <div className="rounded-xl bg-navy-800 border border-navy-700 p-3 mb-3">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-blue-300">
              <Sparkles className="w-3.5 h-3.5" />
              Live Demo Ready
            </div>
            <p className="text-[11px] text-slate-400 mt-1 leading-relaxed">
              NOVA RETAIL GROUP FY2023 vs FY2025 illustrative audit is preloaded.
            </p>
          </div>
          {user ? (
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 min-w-0">
                <div className="w-8 h-8 rounded-full bg-blue-600/30 text-blue-200 flex items-center justify-center text-xs font-bold shrink-0">
                  {user.full_name.slice(0, 1).toUpperCase()}
                </div>
                <div className="min-w-0">
                  <div className="text-xs font-semibold text-white truncate">{user.full_name}</div>
                  <div className="text-[10px] text-slate-400 truncate">{user.email}</div>
                </div>
              </div>
              <button
                onClick={handleLogout}
                title="Sign out"
                className="p-1.5 text-slate-400 hover:text-white rounded-md hover:bg-navy-800"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <Link
              to="/auth"
              className="flex items-center justify-center gap-2 w-full py-2 rounded-lg bg-navy-800 hover:bg-navy-700 text-xs font-medium text-white border border-navy-700 transition-colors"
            >
              <UserIcon className="w-3.5 h-3.5" />
              Sign In / Register
            </Link>
          )}
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 bg-white border-b border-slate-200 flex items-center justify-between px-4 sm:px-8 shrink-0">
          <div className="flex items-center gap-3 md:hidden">
            <Link to="/" className="font-bold text-navy-900 text-sm">
              PROMISE<span className="text-blue-600">.AI</span>
            </Link>
          </div>
          <div className="hidden md:flex items-center gap-2 text-xs text-slate-500">
            <span className="inline-block w-2 h-2 rounded-full bg-emerald-500" />
            Evidence-based corporate accountability platform
          </div>
          <div className="flex items-center gap-2.5">
            <Link
              to="/results"
              className="px-3 py-1.5 rounded-lg text-xs font-medium text-slate-700 hover:bg-slate-100 border border-slate-200 transition-colors"
            >
              Explore Demo
            </Link>
            <Link
              to="/upload"
              className="px-3 py-1.5 rounded-lg text-xs font-semibold text-white bg-blue-600 hover:bg-blue-700 shadow-sm transition-colors"
            >
              + New Audit
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}

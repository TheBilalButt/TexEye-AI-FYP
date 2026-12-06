import { useEffect, useRef, useState, type ReactNode } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  Bell, BarChart3, ChevronDown, ClipboardList, Cpu, FileText, Flag, Gauge, KeyRound, LayoutDashboard, LogOut,
  Menu, Moon, PackagePlus, Rows3, Settings2, Sun, Users, X, type LucideIcon,
} from 'lucide-react';
import { useAuth } from '../lib/auth';
import { useTheme } from '../lib/theme';
import { Logo } from './Logo';

interface NavItem { to: string; label: string; icon: LucideIcon; planned?: boolean; end?: boolean }

/** Navigation per role. "planned" items open an honest next-phase page. */
const NAV: Record<string, NavItem[]> = {
  Administrator: [
    { to: '/admin', label: 'Dashboard', icon: LayoutDashboard, end: true },
    { to: '/admin/users', label: 'User Management', icon: Users },
    { to: '/admin/hardware', label: 'Hardware Set-up', icon: Cpu, planned: true },
  ],
  'Inventory Manager': [
    { to: '/inventory', label: 'Dashboard', icon: LayoutDashboard, end: true },
    { to: '/inventory/rolls', label: 'Fabric Rolls', icon: Rows3 },
    { to: '/inventory/register', label: 'Register Roll', icon: PackagePlus },
  ],
  'Quality Inspector': [
    { to: '/quality', label: 'Dashboard', icon: LayoutDashboard, end: true },
    { to: '/quality/rules', label: 'Quality Rules', icon: Settings2 },
    { to: '/quality/flagged', label: 'Flagged Rolls', icon: Flag, planned: true },
    { to: '/quality/review', label: 'Quality Review', icon: ClipboardList, planned: true },
    { to: '/quality/reports', label: 'Inspection Reports', icon: FileText, planned: true },
  ],
  'Production Manager': [
    { to: '/production', label: 'Dashboard', icon: Gauge, end: true },
    { to: '/production/statistics', label: 'Daily Statistics', icon: BarChart3, planned: true },
    { to: '/production/reports', label: 'Inspection Reports', icon: FileText, planned: true },
    { to: '/production/notifications', label: 'Notifications', icon: Bell, planned: true },
  ],
};

export function Shell() {
  const { me } = useAuth();
  const [open, setOpen] = useState(false);
  const loc = useLocation();
  useEffect(() => setOpen(false), [loc.pathname]);
  if (!me) return null;
  const items = NAV[me.role_name] ?? [];
  return (
    <div className="shell">
      <a href="#main" className="skip-link">Skip to content</a>
      <aside className={`sidebar ${open ? 'open' : ''}`} aria-label="Main navigation">
        <div className="sidebar-top">
          <Logo />
          <button className="icon-btn only-mobile" aria-label="Close menu" onClick={() => setOpen(false)}><X size={20} /></button>
        </div>
        <p className="sidebar-role">{me.role_name}</p>
        <nav>
          {items.map((i) => (
            <NavLink key={i.to} to={i.to} end={i.end} className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
              <i.icon size={18} aria-hidden /><span>{i.label}</span>
              {i.planned && <span className="nav-planned">Next phase</span>}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-foot">TexEye AI · Phase 1</div>
      </aside>
      {open && <div className="scrim only-mobile" onClick={() => setOpen(false)} />}
      <div className="main-col">
        <Topbar onMenu={() => setOpen(true)} />
        <main id="main" className="content" tabIndex={-1}><Outlet /></main>
      </div>
    </div>
  );
}

function Topbar({ onMenu }: { onMenu: () => void }) {
  const { me, signOut } = useAuth();
  const { mode, toggle } = useTheme();
  const [menu, setMenu] = useState(false);
  const [busy, setBusy] = useState(false);
  const nav = useNavigate();
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const close = (e: MouseEvent) => { if (!ref.current?.contains(e.target as Node)) setMenu(false); };
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && setMenu(false);
    document.addEventListener('mousedown', close); document.addEventListener('keydown', esc);
    return () => { document.removeEventListener('mousedown', close); document.removeEventListener('keydown', esc); };
  }, []);
  if (!me) return null;
  const initials = me.name.split(' ').map((p) => p[0]).slice(0, 2).join('').toUpperCase();
  return (
    <header className="topbar">
      <button className="icon-btn only-mobile" aria-label="Open menu" onClick={onMenu}><Menu size={20} /></button>
      <div className="topbar-spacer" />
      <button className="icon-btn" onClick={toggle} aria-label={`Switch to ${mode === 'dark' ? 'light' : 'dark'} mode`}
        title={`Switch to ${mode === 'dark' ? 'light' : 'dark'} mode`}>
        {mode === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
      </button>
      <div className="user-menu" ref={ref}>
        <button className="user-btn" aria-haspopup="menu" aria-expanded={menu} onClick={() => setMenu((m) => !m)}>
          <span className="avatar" aria-hidden>{initials}</span>
          <span className="user-meta"><b>{me.name}</b><small>{me.role_name}</small></span>
          <ChevronDown size={16} aria-hidden />
        </button>
        {menu && (
          <div className="menu" role="menu">
            <MenuItem icon={KeyRound} onClick={() => { setMenu(false); nav('/account/password'); }}>Change Password</MenuItem>
            <MenuItem icon={LogOut} disabled={busy} onClick={async () => { setBusy(true); await signOut(); }}>
              {busy ? 'Signing out…' : 'Sign Out'}
            </MenuItem>
          </div>
        )}
      </div>
    </header>
  );
}

function MenuItem({ icon: Icon, children, onClick, disabled }: { icon: LucideIcon; children: ReactNode; onClick: () => void; disabled?: boolean }) {
  return <button role="menuitem" className="menu-item" onClick={onClick} disabled={disabled}><Icon size={16} aria-hidden />{children}</button>;
}

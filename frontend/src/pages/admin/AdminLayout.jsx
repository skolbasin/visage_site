import { useState, useEffect } from 'react';
import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import {
  LogOut,
  Calendar,
  Image,
  Settings,
  MessageSquare,
  Gift,
  Users,
  Tag,
  FolderOpen,
  Menu,
  X,
  CalendarDays,
  BarChart3,
  Wallet,
  Megaphone,
  ClipboardList,
  ChevronDown,
  ChevronRight,
  Landmark,
} from 'lucide-react';
import api from '../../services/api';

const CLIENTS_NAV_KEY = 'admin_clients_nav_open';
const CLIENT_PATHS = ['/admin/bookings', '/admin/clients', '/admin/certificates', '/admin/questions'];

function readClientsOpen() {
  try {
    const stored = localStorage.getItem(CLIENTS_NAV_KEY);
    if (stored === '0') return false;
    if (stored === '1') return true;
  } catch {
    return true;
  }
  return true;
}

export default function AdminLayout() {
  const navigate = useNavigate();
  const { user, loading, logout } = useAuth();
  const location = useLocation();
  const [counts, setCounts] = useState({ bookings: 0, questions: 0, certificates: 0 });
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [clientsOpen, setClientsOpen] = useState(readClientsOpen);

  useEffect(() => {
    const fetchCounts = async () => {
      try {
        const { data } = await api.get('/admin/counts');
        setCounts(data);
      } catch (err) {
        console.error(err);
      }
    };
    fetchCounts();
    const interval = setInterval(fetchCounts, 30000);
    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return (
      <div className="admin-app min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="w-10 h-10 border-2 border-[#4a7c59] border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-sm text-[#6b6b6b]">Загрузка...</p>
        </div>
      </div>
    );
  }

  if (!user?.is_admin) {
    navigate('/');
    return null;
  }

  const handleLogout = () => {
    logout();
    navigate('/');
    setMobileMenuOpen(false);
  };

  const isActive = (path) => location.pathname === path || location.pathname.startsWith(path + '/');
  const clientsSectionActive = CLIENT_PATHS.some((path) => isActive(path));

  const toggleClients = () => {
    setClientsOpen((open) => {
      const next = !open;
      try {
        localStorage.setItem(CLIENTS_NAV_KEY, next ? '1' : '0');
      } catch {
        // Приватный режим может запретить запись. Меню всё равно переключится.
      }
      return next;
    });
  };

  const navClass = (path) => `admin-nav-link${isActive(path) ? ' is-active' : ''}`;
  const closeMobile = () => setMobileMenuOpen(false);

  const sidebar = (
    <>
      <div className="admin-sidebar-brand">
        <div className="admin-sidebar-kicker">Админка</div>
        <div className="admin-sidebar-title">Панель управления</div>
        <p className="text-sm text-[#6b6b6b] mt-1">Привет, {user?.full_name || 'Админ'}</p>
      </div>

      <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
        <div className="mb-2">
          <button
            type="button"
            onClick={toggleClients}
            aria-expanded={clientsOpen}
            className={`admin-nav-link admin-nav-group ${clientsSectionActive ? 'is-active' : ''}`}
          >
            {clientsOpen ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
            <Users size={18} />
            <span>Клиенты</span>
            {(counts.bookings + counts.questions + counts.certificates) > 0 && (
              <span className="admin-badge">
                {counts.bookings + counts.questions + counts.certificates}
              </span>
            )}
          </button>
          {clientsOpen && (
            <div className="ml-5 mt-1 space-y-1">
              <Link to="/admin/bookings" className={navClass('/admin/bookings')} onClick={closeMobile}>
                <Calendar size={16} />
                <span>Записи</span>
                {counts.bookings > 0 && <span className="admin-badge">{counts.bookings}</span>}
              </Link>
              <Link to="/admin/clients" className={navClass('/admin/clients')} onClick={closeMobile}>
                <Users size={16} />
                <span>База клиентов</span>
              </Link>
              <Link to="/admin/certificates" className={navClass('/admin/certificates')} onClick={closeMobile}>
                <Gift size={16} />
                <span>Сертификаты</span>
                {counts.certificates > 0 && <span className="admin-badge">{counts.certificates}</span>}
              </Link>
              <Link to="/admin/questions" className={navClass('/admin/questions')} onClick={closeMobile}>
                <MessageSquare size={16} />
                <span>Вопросы</span>
                {counts.questions > 0 && <span className="admin-badge">{counts.questions}</span>}
              </Link>
            </div>
          )}
        </div>

        <Link to="/admin/calendar" className={navClass('/admin/calendar')} onClick={closeMobile}>
          <CalendarDays size={18} />
          <span>Календарь</span>
        </Link>
        <Link to="/admin/analytics/overview" className={navClass('/admin/analytics')} onClick={closeMobile}>
          <BarChart3 size={18} />
          <span>Аналитика</span>
        </Link>
        <Link to="/admin/marketing" className={navClass('/admin/marketing')} onClick={closeMobile}>
          <Megaphone size={18} />
          <span>Маркетинг</span>
        </Link>
        <Link to="/admin/expenses" className={navClass('/admin/expenses')} onClick={closeMobile}>
          <Wallet size={18} />
          <span>Расходы</span>
        </Link>
        <Link to="/admin/credit" className={navClass('/admin/credit')} onClick={closeMobile}>
          <Landmark size={18} />
          <span>Кредит</span>
        </Link>
        <Link to="/admin/plans" className={navClass('/admin/plans')} onClick={closeMobile}>
          <ClipboardList size={18} />
          <span>Планы</span>
        </Link>
        <Link to="/admin/promocodes" className={navClass('/admin/promocodes')} onClick={closeMobile}>
          <Tag size={18} />
          <span>Промокоды</span>
        </Link>
        <Link to="/admin/portfolio" className={navClass('/admin/portfolio')} onClick={closeMobile}>
          <FolderOpen size={18} />
          <span>Портфолио</span>
        </Link>
        <Link to="/admin/feed" className={navClass('/admin/feed')} onClick={closeMobile}>
          <Image size={18} />
          <span>Бьюти-лента</span>
        </Link>
        <Link to="/admin/settings" className={navClass('/admin/settings')} onClick={closeMobile}>
          <Settings size={18} />
          <span>Настройки</span>
        </Link>
      </nav>

      <div className="p-3 border-t border-[#e6e0d8] mt-auto">
        <button type="button" onClick={handleLogout} className="admin-nav-link text-[#b42318] hover:bg-[#fef3f2]">
          <LogOut size={18} />
          <span>Выйти</span>
        </button>
      </div>
    </>
  );

  return (
    <div className="admin-app">
      <aside className="admin-sidebar hidden lg:fixed lg:left-0 lg:top-0 lg:h-full lg:w-64 lg:flex lg:flex-col lg:z-10">
        {sidebar}
      </aside>

      <aside
        className={`
          admin-sidebar fixed top-0 left-0 h-full w-64 flex flex-col z-50
          transition-transform duration-300 ease-in-out lg:hidden
          ${mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'}
        `}
      >
        {sidebar}
      </aside>

      <div className="admin-mobile-bar lg:hidden fixed top-0 left-0 right-0 z-30">
        <div className="flex items-center justify-between px-4 py-3">
          <div>
            <div className="admin-sidebar-kicker">Админка</div>
            <h2 className="text-base font-medium text-[#2c2c2c]">Панель управления</h2>
          </div>
          <button
            type="button"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="p-2 rounded-lg text-[#6b6b6b] hover:bg-[#faf8f6] transition"
            aria-label={mobileMenuOpen ? 'Закрыть меню' : 'Открыть меню'}
          >
            {mobileMenuOpen ? <X size={22} /> : <Menu size={22} />}
          </button>
        </div>
      </div>

      {mobileMenuOpen && (
        <div className="fixed inset-0 bg-black/40 z-40 lg:hidden" onClick={() => setMobileMenuOpen(false)} />
      )}

      <main className="admin-main">
        <div className="h-14 lg:hidden" />
        <div className="p-4 sm:p-6 lg:p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}

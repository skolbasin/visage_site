import { NavLink, Outlet } from 'react-router-dom';
import { BarChart3, ChevronLeft, ChevronRight } from 'lucide-react';
import { useAnalyticsPeriod } from '../../hooks/useAnalyticsPeriod';

const TABS = [
  { to: 'overview', label: 'Сводка' },
  { to: 'sources', label: 'Источники' },
  { to: 'funnel', label: 'Воронка' },
  { to: 'outcomes', label: 'Отмены' },
  { to: 'quality', label: 'Качество' },
  { to: 'revenue', label: 'Выручка' },
  { to: 'services', label: 'Услуги' },
  { to: 'groups', label: 'Группы' },
];

function capitalize(value) {
  if (!value) {
    return '';
  }
  return value.charAt(0).toUpperCase() + value.slice(1);
}

function formatMonthTitle(isoDate) {
  const d = new Date(`${isoDate}T00:00:00`);
  const month = capitalize(d.toLocaleDateString('ru-RU', { month: 'long' }));
  return `${month} ${d.getFullYear()}`;
}

function formatDayMonth(isoDate, withYear) {
  const d = new Date(`${isoDate}T00:00:00`);
  const dayMonth = d.toLocaleDateString('ru-RU', {
    day: 'numeric',
    month: 'long',
  });
  return withYear ? `${dayMonth} ${d.getFullYear()}` : dayMonth;
}

function formatPeriodLabel(from, to, isFullMonth) {
  if (isFullMonth) {
    return formatMonthTitle(from);
  }
  if (from === to) {
    return formatDayMonth(from, true);
  }
  return `${formatDayMonth(from, false)} — ${formatDayMonth(to, true)}`;
}

function formatPeriodHint(from, to, isFullMonth) {
  if (isFullMonth) {
    return `${formatDayMonth(from, false)} — ${formatDayMonth(to, true)}`;
  }
  return 'Свой период';
}

export default function AdminAnalyticsLayout() {
  const {
    from,
    to,
    setPeriod,
    shiftMonth,
    goToCurrentMonth,
    isFullMonth,
    isCurrentMonth,
  } = useAnalyticsPeriod();

  const periodLabel = formatPeriodLabel(from, to, isFullMonth);
  const periodHint = formatPeriodHint(from, to, isFullMonth);

  return (
    <div>
      <div className="mb-6">
        <div className="flex items-center gap-2 mb-1">
          <BarChart3 size={22} className="text-[#4a7c59]" />
          <h1 className="text-2xl font-serif text-gray-800">Аналитика</h1>
        </div>
        <p className="text-sm text-gray-500">
          Метрики по записям календаря: трафик, конверсия, выручка
        </p>
      </div>

      <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-4 mb-4 space-y-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-1 min-w-0">
            <button
              type="button"
              onClick={() => shiftMonth(-1)}
              className="p-1.5 rounded-lg bg-gray-50 text-gray-600 hover:bg-gray-100 shrink-0"
              aria-label="Предыдущий месяц"
            >
              <ChevronLeft size={18} />
            </button>
            <div className="px-2 min-w-0">
              <div className="text-sm font-medium text-gray-900 truncate">
                {periodLabel}
              </div>
              <div className="text-xs text-gray-500 truncate">{periodHint}</div>
            </div>
            <button
              type="button"
              onClick={() => shiftMonth(1)}
              className="p-1.5 rounded-lg bg-gray-50 text-gray-600 hover:bg-gray-100 shrink-0"
              aria-label="Следующий месяц"
            >
              <ChevronRight size={18} />
            </button>
          </div>
          {!isCurrentMonth && (
            <button
              type="button"
              onClick={goToCurrentMonth}
              className="self-start sm:self-auto px-3 py-1.5 rounded-lg text-sm bg-gray-100 text-gray-700 hover:bg-gray-200 transition"
            >
              Этот месяц
            </button>
          )}
        </div>

        <div className="flex flex-wrap items-end gap-2 pt-3 border-t border-gray-100">
          <label className="text-sm text-gray-600">
            С
            <input
              type="date"
              value={from}
              onChange={(e) => setPeriod(e.target.value, to)}
              className="mt-1 block border border-gray-300 rounded-lg px-3 py-1.5"
            />
          </label>
          <label className="text-sm text-gray-600">
            По
            <input
              type="date"
              value={to}
              onChange={(e) => setPeriod(from, e.target.value)}
              className="mt-1 block border border-gray-300 rounded-lg px-3 py-1.5"
            />
          </label>
        </div>
      </div>

      <div className="overflow-x-auto mb-6 -mx-1 px-1">
        <nav className="flex gap-1 min-w-max border-b border-gray-200">
          {TABS.map((tab) => (
            <NavLink
              key={tab.to}
              to={`/admin/analytics/${tab.to}?from=${from}&to=${to}`}
              className={({ isActive }) =>
                `px-3 sm:px-4 py-2.5 text-sm whitespace-nowrap border-b-2 transition ${
                  isActive
                    ? 'border-[#4a7c59] text-[#4a7c59] font-medium'
                    : 'border-transparent text-gray-600 hover:text-gray-900'
                }`
              }
            >
              {tab.label}
            </NavLink>
          ))}
        </nav>
      </div>

      <Outlet />
    </div>
  );
}

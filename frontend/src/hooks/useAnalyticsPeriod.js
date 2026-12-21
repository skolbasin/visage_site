import { useEffect, useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';

const CACHE_KEY = 'analytics_period_v2';
const CACHE_TTL_MS = 2 * 60 * 60 * 1000; // 2 hours

function toInputDate(d) {
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function parseInputDate(value) {
  if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value)) {
    return null;
  }
  const [y, m, day] = value.split('-').map(Number);
  const d = new Date(y, m - 1, day);
  if (
    d.getFullYear() !== y ||
    d.getMonth() !== m - 1 ||
    d.getDate() !== day
  ) {
    return null;
  }
  return d;
}

function startOfMonth(date) {
  return new Date(date.getFullYear(), date.getMonth(), 1);
}

function endOfMonth(date) {
  return new Date(date.getFullYear(), date.getMonth() + 1, 0);
}

function addCalendarMonths(date, months) {
  return new Date(date.getFullYear(), date.getMonth() + months, 1);
}

function monthRange(anchor) {
  const start = startOfMonth(anchor);
  return { from: toInputDate(start), to: toInputDate(endOfMonth(start)) };
}

/** Default: first → last day of the current calendar month. */
function defaultRange() {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  return monthRange(today);
}

export function isFullCalendarMonth(from, to) {
  const fromDate = parseInputDate(from);
  if (!fromDate || !parseInputDate(to)) {
    return false;
  }
  const expected = monthRange(fromDate);
  return expected.from === from && expected.to === to;
}

function loadCachedPeriod() {
  try {
    const raw = localStorage.getItem(CACHE_KEY);
    if (!raw) {
      return null;
    }
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed !== 'object') {
      return null;
    }
    const { from, to, savedAt } = parsed;
    if (
      typeof savedAt !== 'number' ||
      Date.now() - savedAt > CACHE_TTL_MS ||
      !parseInputDate(from) ||
      !parseInputDate(to)
    ) {
      return null;
    }
    return { from, to };
  } catch {
    return null;
  }
}

function saveCachedPeriod(from, to) {
  try {
    localStorage.setItem(
      CACHE_KEY,
      JSON.stringify({ from, to, savedAt: Date.now() })
    );
  } catch {
    // ignore quota / private mode
  }
}

function resolvePeriod(urlFrom, urlTo) {
  if (parseInputDate(urlFrom) && parseInputDate(urlTo)) {
    return { from: urlFrom, to: urlTo };
  }
  const cached = loadCachedPeriod();
  if (cached) {
    return cached;
  }
  return defaultRange();
}

export function useAnalyticsPeriod() {
  const [searchParams, setSearchParams] = useSearchParams();
  const urlFrom = searchParams.get('from');
  const urlTo = searchParams.get('to');

  const resolved = useMemo(
    () => resolvePeriod(urlFrom, urlTo),
    [urlFrom, urlTo]
  );
  const { from, to } = resolved;

  const setPeriod = (nextFrom, nextTo) => {
    const fallback = defaultRange();
    let safeFrom = parseInputDate(nextFrom) ? nextFrom : fallback.from;
    let safeTo = parseInputDate(nextTo) ? nextTo : fallback.to;
    if (safeTo < safeFrom) {
      safeTo = safeFrom;
    }
    saveCachedPeriod(safeFrom, safeTo);
    const params = new URLSearchParams(searchParams);
    params.set('from', safeFrom);
    params.set('to', safeTo);
    setSearchParams(params, { replace: true });
  };

  // Keep dates in the URL even after /analytics → /overview navigation.
  useEffect(() => {
    if (parseInputDate(urlFrom) && parseInputDate(urlTo)) {
      return;
    }
    setPeriod(from, to);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [urlFrom, urlTo, from, to]);

  const shiftMonth = (direction) => {
    const fromDate = parseInputDate(from) || new Date();
    const next = monthRange(addCalendarMonths(fromDate, direction));
    setPeriod(next.from, next.to);
  };

  const goToCurrentMonth = () => {
    const range = defaultRange();
    setPeriod(range.from, range.to);
  };

  const currentMonth = defaultRange();
  const isFullMonth = isFullCalendarMonth(from, to);
  const isCurrentMonth = from === currentMonth.from && to === currentMonth.to;

  const apiParams = useMemo(() => {
    const fromDate = new Date(`${from}T00:00:00`);
    const toDate = new Date(`${to}T23:59:59`);
    return {
      from: fromDate.toISOString(),
      to: toDate.toISOString(),
    };
  }, [from, to]);

  return {
    from,
    to,
    setPeriod,
    shiftMonth,
    goToCurrentMonth,
    isFullMonth,
    isCurrentMonth,
    apiParams,
  };
}

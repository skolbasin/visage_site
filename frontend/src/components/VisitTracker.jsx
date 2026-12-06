import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';

const VISITOR_KEY = 'visage_visitor_id';
const SESSION_KEY = 'visage_visit_sent';
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

function visitorId() {
  const existing = localStorage.getItem(VISITOR_KEY);
  if (existing) return existing;
  const created = crypto.randomUUID();
  localStorage.setItem(VISITOR_KEY, created);
  return created;
}

function trackVisit(pathname, search) {
  if (sessionStorage.getItem(SESSION_KEY)) return;
  if (pathname.startsWith('/admin')) return;

  const params = new URLSearchParams(search);
  const body = {
    visitor_id: visitorId(),
    landing_path: pathname || '/',
    referrer: document.referrer || null,
    utm_source: params.get('utm_source'),
    utm_medium: params.get('utm_medium'),
    utm_campaign: params.get('utm_campaign'),
  };

  sessionStorage.setItem(SESSION_KEY, '1');
  fetch(`${API_BASE_URL}/visits`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    keepalive: true,
  })
    .then((response) => {
      if (!response.ok) sessionStorage.removeItem(SESSION_KEY);
    })
    .catch(() => {
      sessionStorage.removeItem(SESSION_KEY);
    });
}

export default function VisitTracker() {
  const location = useLocation();

  useEffect(() => {
    try {
      trackVisit(location.pathname, location.search);
    } catch {
      // Нет доступа к хранилищу браузера — визит пропускаем.
    }
  }, [location.pathname, location.search]);

  return null;
}

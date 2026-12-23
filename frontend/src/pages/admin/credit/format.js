export function formatRub(value) {
  const num = Number(value);
  if (!Number.isFinite(num)) return '—';
  return new Intl.NumberFormat('ru-RU', {
    style: 'currency',
    currency: 'RUB',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num);
}

export function formatDay(iso) {
  if (!iso) return '—';
  const date = new Date(`${iso}T00:00:00`);
  return date.toLocaleDateString('ru-RU', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  });
}

export function kindLabel(kind) {
  const labels = {
    scheduled: 'Платёж по графику',
    early: 'Досрочное погашение',
    adjustment: 'Корректировка остатка',
    open: 'Открытие',
    topup: 'Пополнение',
    withdraw: 'Снятие',
    transfer_out: 'Перевод исходящий',
    transfer_in: 'Перевод входящий',
    rate_change: 'Смена ставки',
    renew: 'Пролонгация',
    close: 'Закрытие',
  };
  return labels[kind] || kind;
}

export function productTypeLabel(value) {
  return value === 'deposit' ? 'Срочный вклад' : 'Накопительный счёт';
}

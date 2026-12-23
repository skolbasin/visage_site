import { useEffect, useState } from 'react';
import AdminButton from '../../../components/admin/ui/AdminButton';
import AdminModal from '../../../components/admin/ui/AdminModal';
import api from '../../../services/api';
import { formatDay, productTypeLabel } from './format';

function formatFetchedAt(iso) {
  if (!iso) return '—';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return formatDay(iso.slice(0, 10));
  return date.toLocaleString('ru-RU', {
    day: 'numeric',
    month: 'long',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export default function CreditRatesModal({ onClose }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');

  const load = async (refresh = false) => {
    if (refresh) setRefreshing(true);
    else setLoading(true);
    setError('');
    try {
      const response = refresh
        ? await api.post('/admin/credit/deposit-rates/refresh')
        : await api.get('/admin/credit/deposit-rates');
      setData(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Не удалось загрузить ставки банков');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    load(false);
  }, []);

  return (
    <AdminModal title="Ставки банков" onClose={onClose} wide>
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div className="text-sm text-[#6b6b6b]">
          Лучшие вклады Сбербанка, ВТБ и Т-Банка. Если ставка действует не всем, условия указаны ниже.
        </div>
        <AdminButton variant="secondary" onClick={() => load(true)} disabled={loading || refreshing}>
          {refreshing ? 'Обновляем...' : 'Обновить'}
        </AdminButton>
      </div>
      {error ? <div className="admin-alert mb-4">{typeof error === 'string' ? error : 'Не удалось загрузить ставки'}</div> : null}
      {loading ? <div className="py-10 text-center text-sm text-[#6b6b6b]">Загрузка...</div> : null}
      {!loading && data ? (
        <div className="space-y-4">
          {(data.banks || []).map((bank) => (
            <section key={bank.code} className="border border-[#e6e0d8] rounded-lg p-4">
              <div className="flex items-baseline justify-between gap-3 mb-3">
                <h3 className="text-base">{bank.name}</h3>
                <a className="text-xs text-[#4a7c59]" href={bank.source_url} target="_blank" rel="noreferrer">
                  Источник
                </a>
              </div>
              <div className="space-y-3">
                {(bank.offers || []).map((offer) => (
                  <div key={`${bank.code}-${offer.product_name}-${offer.rate}`} className="rounded-lg bg-[#faf8f6] p-3">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <div className="font-medium">{offer.product_name}</div>
                        <div className="text-sm text-[#6b6b6b] mt-1">
                          {productTypeLabel(offer.product_type)} · {offer.term}
                        </div>
                      </div>
                      <div className="text-xl font-medium">{offer.rate}%</div>
                    </div>
                    {offer.conditions?.length ? (
                      <ul className="mt-2 space-y-1 text-sm text-[#6b6b6b] list-disc pl-5">
                        {offer.conditions.map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    ) : (
                      <div className="mt-2 text-sm text-[#6b6b6b]">Дополнительных ограничений в источнике нет.</div>
                    )}
                  </div>
                ))}
              </div>
            </section>
          ))}
          <div className="text-xs text-[#6b6b6b]">
            Данные {data.source || 'banki.ru'}, обновлено {formatFetchedAt(data.fetched_at)}
            {data.stale ? '. Показан сохранённый снимок: свежие данные сейчас недоступны.' : '.'}
          </div>
        </div>
      ) : null}
    </AdminModal>
  );
}

import { useMemo, useState } from 'react';
import AdminCard from '../../../components/admin/ui/AdminCard';
import AdminEmpty from '../../../components/admin/ui/AdminEmpty';
import { formatDay, formatRub, kindLabel } from './format';

export default function CreditHistory({ items }) {
  const [filter, setFilter] = useState('all');
  const visible = useMemo(() => {
    if (filter === 'all') return items;
    return items.filter((item) => item.source === filter);
  }, [items, filter]);

  return (
    <AdminCard padded={false}>
      <div className="admin-card-pad flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="admin-page-kicker">История</div>
          <h2 className="text-lg mt-1">Операции</h2>
        </div>
        <div className="flex gap-2">
          {[
            ['all', 'Все'],
            ['mortgage', 'Кредит'],
            ['savings', 'Накопления'],
          ].map(([id, label]) => (
            <button
              key={id}
              type="button"
              className={`admin-chip ${filter === id ? 'is-active' : ''}`}
              onClick={() => setFilter(id)}
            >
              {label}
            </button>
          ))}
        </div>
      </div>
      {visible.length === 0 ? (
        <AdminEmpty>Операций пока нет.</AdminEmpty>
      ) : (
        <>
          <div className="hidden md:block admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Дата</th>
                  <th>Тип</th>
                  <th>Сумма</th>
                  <th>Детали</th>
                </tr>
              </thead>
              <tbody>
                {visible.map((item) => (
                  <tr key={item.id}>
                    <td>{formatDay(item.occurred_on)}</td>
                    <td>{kindLabel(item.kind)}</td>
                    <td>{formatRub(item.amount)}</td>
                    <td className="text-[#6b6b6b]">
                      {item.product_name || item.early_mode || item.comment || '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="md:hidden divide-y divide-[#f0ebe4]">
            {visible.map((item) => (
              <div key={item.id} className="px-4 py-3">
                <div className="flex justify-between gap-3">
                  <div className="font-medium">{kindLabel(item.kind)}</div>
                  <div>{formatRub(item.amount)}</div>
                </div>
                <div className="text-sm text-[#6b6b6b] mt-1">
                  {formatDay(item.occurred_on)}
                  {item.product_name ? ` · ${item.product_name}` : ''}
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </AdminCard>
  );
}

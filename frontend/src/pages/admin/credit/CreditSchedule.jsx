import { useMemo, useState } from 'react';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import AdminCard from '../../../components/admin/ui/AdminCard';
import { formatDay, formatRub } from './format';

export default function CreditSchedule({ original, current }) {
  const [kind, setKind] = useState('current');
  const rows = kind === 'original' ? original : current;
  const chart = useMemo(
    () =>
      (current || [])
        .filter((row) => !row.is_fee)
        .filter((_, index) => index % 6 === 0)
        .map((row) => ({
          date: row.due_on,
          remaining: Number(row.remaining_after),
        })),
    [current],
  );

  return (
    <AdminCard padded={false}>
      <div className="admin-card-pad flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="admin-page-kicker">График</div>
          <h2 className="text-lg mt-1">Платежи и остаток долга</h2>
        </div>
        <div className="flex gap-2">
          <button type="button" className={`admin-chip ${kind === 'current' ? 'is-active' : ''}`} onClick={() => setKind('current')}>
            Актуальный
          </button>
          <button type="button" className={`admin-chip ${kind === 'original' ? 'is-active' : ''}`} onClick={() => setKind('original')}>
            Исходный
          </button>
        </div>
      </div>
      <div className="h-64 px-2 pb-2">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={chart}>
            <CartesianGrid stroke="#efe8df" vertical={false} />
            <XAxis dataKey="date" hide />
            <YAxis tickFormatter={(value) => `${Math.round(value / 1000000)} млн`} width={48} />
            <Tooltip formatter={(value) => formatRub(value)} labelFormatter={(value) => formatDay(value)} />
            <Area type="monotone" dataKey="remaining" stroke="#4a7c59" fill="#8bbd9b" fillOpacity={0.25} />
          </AreaChart>
        </ResponsiveContainer>
      </div>
      <div className="hidden md:block admin-table-wrap max-h-[420px] overflow-y-auto">
        <table className="admin-table">
          <thead>
            <tr>
              <th>№</th>
              <th>Дата</th>
              <th>Платёж</th>
              <th>Тело</th>
              <th>Проценты</th>
              <th>Остаток</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={`${kind}-${row.sequence_no}`}>
                <td>{row.sequence_no}</td>
                <td>{formatDay(row.due_on)}</td>
                <td>{formatRub(row.total_amount)}</td>
                <td>{formatRub(row.principal_amount)}</td>
                <td>{formatRub(row.interest_amount)}</td>
                <td>{formatRub(row.remaining_after)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="md:hidden divide-y divide-[#f0ebe4] max-h-[420px] overflow-y-auto">
        {rows.map((row) => (
          <div key={`${kind}-m-${row.sequence_no}`} className="px-4 py-3">
            <div className="flex justify-between gap-3">
              <div className="font-medium">№ {row.sequence_no}</div>
              <div>{formatRub(row.total_amount)}</div>
            </div>
            <div className="text-sm text-[#6b6b6b] mt-1">
              {formatDay(row.due_on)} · остаток {formatRub(row.remaining_after)}
            </div>
          </div>
        ))}
      </div>
    </AdminCard>
  );
}

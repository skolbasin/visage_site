import { useState } from 'react';
import AdminButton from '../../../components/admin/ui/AdminButton';
import AdminCard from '../../../components/admin/ui/AdminCard';
import { AdminField, AdminInput, AdminSelect, AdminTextarea } from '../../../components/admin/ui/AdminField';
import { formatDay, formatRub } from './format';

export default function CreditLoanPanel({ overview, onSubmit, saving }) {
  const next = overview.next_payment;
  const [form, setForm] = useState({
    occurred_on: new Date().toISOString().slice(0, 10),
    kind: 'scheduled',
    amount: next?.amount || '',
    early_mode: 'reduce_term',
    comment: '',
  });

  const update = (key, value) => setForm((prev) => ({ ...prev, [key]: value }));

  const handleSubmit = (event) => {
    event.preventDefault();
    onSubmit({
      ...form,
      amount: form.amount,
      early_mode: form.kind === 'early' ? form.early_mode : null,
    });
  };

  return (
    <AdminCard>
      <div className="flex items-start justify-between gap-3 mb-4">
        <div>
          <div className="admin-page-kicker">Кредит</div>
          <h2 className="text-lg mt-1">Ипотека ВТБ</h2>
        </div>
        <div className="text-right text-sm text-[#6b6b6b]">
          <div>{overview.loan?.contract_number}</div>
          <div>{overview.loan?.annual_rate}% годовых</div>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-3 mb-5 text-sm">
        <div>
          <div className="text-[#6b6b6b]">Остаток долга</div>
          <div className="font-medium">{formatRub(overview.baseline?.remaining)}</div>
        </div>
        <div>
          <div className="text-[#6b6b6b]">Платёж</div>
          <div className="font-medium">{formatRub(overview.baseline?.monthly_payment)}</div>
        </div>
        <div>
          <div className="text-[#6b6b6b]">Ближайший платёж</div>
          <div className="font-medium">{next ? formatDay(next.due_on) : '—'}</div>
        </div>
        <div>
          <div className="text-[#6b6b6b]">Сумма</div>
          <div className="font-medium">{next ? formatRub(next.amount) : '—'}</div>
        </div>
      </div>
      <form className="space-y-3" onSubmit={handleSubmit}>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <AdminField label="Дата">
            <AdminInput type="date" value={form.occurred_on} onChange={(e) => update('occurred_on', e.target.value)} required />
          </AdminField>
          <AdminField label="Тип">
            <AdminSelect value={form.kind} onChange={(e) => update('kind', e.target.value)}>
              <option value="scheduled">Платёж по графику</option>
              <option value="early">Досрочное погашение</option>
            </AdminSelect>
          </AdminField>
        </div>
        <AdminField label="Сумма">
          <AdminInput type="number" step="0.01" min="0.01" value={form.amount} onChange={(e) => update('amount', e.target.value)} required />
        </AdminField>
        {form.kind === 'early' ? (
          <AdminField label="Что сокращаем">
            <AdminSelect value={form.early_mode} onChange={(e) => update('early_mode', e.target.value)}>
              <option value="reduce_term">Срок</option>
              <option value="reduce_payment">Платёж</option>
            </AdminSelect>
          </AdminField>
        ) : null}
        <AdminField label="Комментарий">
          <AdminTextarea value={form.comment} onChange={(e) => update('comment', e.target.value)} />
        </AdminField>
        <AdminButton type="submit" disabled={saving}>Внести операцию</AdminButton>
      </form>
    </AdminCard>
  );
}

import { useState } from 'react';
import AdminButton from '../../../components/admin/ui/AdminButton';
import { AdminField, AdminInput, AdminSelect } from '../../../components/admin/ui/AdminField';
import AdminModal from '../../../components/admin/ui/AdminModal';
import api from '../../../services/api';
import { formatDay, formatRub } from './format';

export default function CreditCalculatorModal({ onClose }) {
  const [tab, setTab] = useState('mortgage');
  const [mortgage, setMortgage] = useState({
    principal: '7062089',
    annual_rate: '4.6',
    months: '360',
    issued_on: '2026-12-21',
    first_payment_on: '2026-12-25',
    extra_amount: '',
    extra_mode: 'reduce_term',
  });
  const [savings, setSavings] = useState({
    amount: '100000',
    annual_rate: '12',
    months: '12',
    capitalization: 'monthly',
    monthly_topup: '0',
  });
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const run = async () => {
    setLoading(true);
    setError('');
    try {
      if (tab === 'mortgage') {
        const { data } = await api.post('/admin/credit/calculator/mortgage', {
          ...mortgage,
          extra_amount: mortgage.extra_amount || null,
        });
        setResult(data);
      } else {
        const { data } = await api.post('/admin/credit/calculator/savings', savings);
        setResult(data);
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Не удалось выполнить расчёт');
    } finally {
      setLoading(false);
    }
  };

  return (
    <AdminModal title="Калькулятор" onClose={onClose} wide>
      <div className="flex gap-2 mb-4">
        <button type="button" className={`admin-chip ${tab === 'mortgage' ? 'is-active' : ''}`} onClick={() => { setTab('mortgage'); setResult(null); }}>
          Кредит
        </button>
        <button type="button" className={`admin-chip ${tab === 'savings' ? 'is-active' : ''}`} onClick={() => { setTab('savings'); setResult(null); }}>
          Вклад
        </button>
      </div>
      {tab === 'mortgage' ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <AdminField label="Сумма"><AdminInput value={mortgage.principal} onChange={(e) => setMortgage({ ...mortgage, principal: e.target.value })} /></AdminField>
          <AdminField label="Ставка, %"><AdminInput value={mortgage.annual_rate} onChange={(e) => setMortgage({ ...mortgage, annual_rate: e.target.value })} /></AdminField>
          <AdminField label="Срок, месяцев"><AdminInput value={mortgage.months} onChange={(e) => setMortgage({ ...mortgage, months: e.target.value })} /></AdminField>
          <AdminField label="Досрочка"><AdminInput value={mortgage.extra_amount} onChange={(e) => setMortgage({ ...mortgage, extra_amount: e.target.value })} /></AdminField>
          <AdminField label="Режим досрочки">
            <AdminSelect value={mortgage.extra_mode} onChange={(e) => setMortgage({ ...mortgage, extra_mode: e.target.value })}>
              <option value="reduce_term">Сократить срок</option>
              <option value="reduce_payment">Уменьшить платёж</option>
            </AdminSelect>
          </AdminField>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <AdminField label="Сумма"><AdminInput value={savings.amount} onChange={(e) => setSavings({ ...savings, amount: e.target.value })} /></AdminField>
          <AdminField label="Ставка, %"><AdminInput value={savings.annual_rate} onChange={(e) => setSavings({ ...savings, annual_rate: e.target.value })} /></AdminField>
          <AdminField label="Срок, месяцев"><AdminInput value={savings.months} onChange={(e) => setSavings({ ...savings, months: e.target.value })} /></AdminField>
          <AdminField label="Пополнение в месяц"><AdminInput value={savings.monthly_topup} onChange={(e) => setSavings({ ...savings, monthly_topup: e.target.value })} /></AdminField>
          <AdminField label="Капитализация">
            <AdminSelect value={savings.capitalization} onChange={(e) => setSavings({ ...savings, capitalization: e.target.value })}>
              <option value="monthly">Ежемесячно</option>
              <option value="at_maturity">В конце срока</option>
            </AdminSelect>
          </AdminField>
        </div>
      )}
      {error ? <div className="admin-alert mt-4">{typeof error === 'string' ? error : 'Проверьте поля'}</div> : null}
      <div className="mt-4">
        <AdminButton onClick={run} disabled={loading}>{loading ? 'Считаем...' : 'Рассчитать'}</AdminButton>
      </div>
      {result && tab === 'mortgage' ? (
        <div className="mt-4 text-sm space-y-1">
          <div>Платёж: {formatRub(result.monthly_payment)}</div>
          <div>Платежей: {result.payments}</div>
          <div>Закрытие: {formatDay(result.ends_on)}</div>
          <div>Проценты: {formatRub(result.interest_total)}</div>
          {result.after_extra ? (
            <div className="pt-2">
              После досрочки: платёж {formatRub(result.after_extra.monthly_payment)}, платежей {result.after_extra.payments}, закрытие {formatDay(result.after_extra.ends_on)}
            </div>
          ) : null}
        </div>
      ) : null}
      {result && tab === 'savings' ? (
        <div className="mt-4 text-sm">Итог: {formatRub(result.final_balance)}</div>
      ) : null}
    </AdminModal>
  );
}

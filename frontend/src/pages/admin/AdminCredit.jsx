import { useCallback, useEffect, useState } from 'react';
import { Calculator, Percent } from 'lucide-react';
import AdminButton from '../../components/admin/ui/AdminButton';
import { AdminPage, AdminPageHeader } from '../../components/admin/ui/AdminPage';
import api from '../../services/api';
import CreditCalculatorModal from './credit/CreditCalculatorModal';
import CreditHistory from './credit/CreditHistory';
import CreditLoanPanel from './credit/CreditLoanPanel';
import CreditRatesModal from './credit/CreditRatesModal';
import CreditSavingsPanel from './credit/CreditSavingsPanel';
import CreditScenarios from './credit/CreditScenarios';
import CreditSchedule from './credit/CreditSchedule';
import { formatDay, formatRub } from './credit/format';

export default function AdminCredit() {
  const [earlyMode, setEarlyMode] = useState('reduce_term');
  const [overview, setOverview] = useState(null);
  const [history, setHistory] = useState([]);
  const [original, setOriginal] = useState([]);
  const [current, setCurrent] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [calculatorOpen, setCalculatorOpen] = useState(false);
  const [ratesOpen, setRatesOpen] = useState(false);

  const load = useCallback(async (mode = earlyMode) => {
    setLoading(true);
    setError('');
    try {
      const [overviewRes, historyRes, originalRes, currentRes] = await Promise.all([
        api.get('/admin/credit/overview', { params: { early_mode: mode } }),
        api.get('/admin/credit/history'),
        api.get('/admin/credit/schedule', { params: { kind: 'original' } }),
        api.get('/admin/credit/schedule', { params: { kind: 'current' } }),
      ]);
      setOverview(overviewRes.data);
      setHistory(historyRes.data.items || []);
      setOriginal(originalRes.data.items || []);
      setCurrent(currentRes.data.items || []);
    } catch (err) {
      setError(err.response?.data?.detail || 'Не удалось загрузить кредит');
    } finally {
      setLoading(false);
    }
  }, [earlyMode]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      setError('');
      try {
        const [overviewRes, historyRes, originalRes, currentRes] = await Promise.all([
          api.get('/admin/credit/overview', { params: { early_mode: earlyMode } }),
          api.get('/admin/credit/history'),
          api.get('/admin/credit/schedule', { params: { kind: 'original' } }),
          api.get('/admin/credit/schedule', { params: { kind: 'current' } }),
        ]);
        if (cancelled) return;
        setOverview(overviewRes.data);
        setHistory(historyRes.data.items || []);
        setOriginal(originalRes.data.items || []);
        setCurrent(currentRes.data.items || []);
      } catch (err) {
        if (!cancelled) {
          setError(err.response?.data?.detail || 'Не удалось загрузить кредит');
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [earlyMode]);

  const wrapSave = async (fn) => {
    setSaving(true);
    setError('');
    try {
      await fn();
      await load(earlyMode);
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'Не удалось сохранить');
    } finally {
      setSaving(false);
    }
  };

  if (loading && !overview) {
    return <div className="py-20 text-center text-sm text-[#6b6b6b]">Загрузка...</div>;
  }

  return (
    <AdminPage>
      <AdminPageHeader
        kicker="Финансы"
        title="Кредит"
        lead="Ипотека и накопления в одном месте: график, досрочка и дата, когда вклад сможет закрыть долг."
        actions={(
          <div className="flex flex-wrap gap-2">
            <AdminButton variant="secondary" onClick={() => setRatesOpen(true)}>
              <Percent size={16} />
              Ставки банков
            </AdminButton>
            <AdminButton variant="secondary" onClick={() => setCalculatorOpen(true)}>
              <Calculator size={16} />
              Калькулятор
            </AdminButton>
          </div>
        )}
      />
      {error ? <div className="admin-alert">{error}</div> : null}
      {overview ? (
        <>
          <div className="text-sm text-[#6b6b6b]">
            {overview.loan.lender} · ближайший платёж {overview.next_payment ? `${formatDay(overview.next_payment.due_on)}, ${formatRub(overview.next_payment.amount)}` : 'нет'}
          </div>
          <CreditScenarios overview={overview} earlyMode={earlyMode} onEarlyMode={setEarlyMode} />
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
            <CreditLoanPanel
              overview={overview}
              saving={saving}
              onSubmit={(payload) => wrapSave(() => api.post('/admin/credit/payments', payload))}
            />
            <CreditSavingsPanel
              products={overview.products || []}
              saving={saving}
              onCreate={(payload) => wrapSave(() => api.post('/admin/credit/savings', payload))}
              onEvent={(productId, payload) => wrapSave(() => api.post(`/admin/credit/savings/${productId}/events`, payload))}
            />
          </div>
          <CreditHistory items={history} />
          <CreditSchedule original={original} current={current} />
        </>
      ) : null}
      {calculatorOpen ? <CreditCalculatorModal onClose={() => setCalculatorOpen(false)} /> : null}
      {ratesOpen ? <CreditRatesModal onClose={() => setRatesOpen(false)} /> : null}
    </AdminPage>
  );
}

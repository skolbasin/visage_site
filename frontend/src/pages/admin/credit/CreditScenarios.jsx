import { useState } from 'react';
import AdminCard from '../../../components/admin/ui/AdminCard';
import { formatDay, formatRub } from './format';

function InfoHint({ text }) {
  const [open, setOpen] = useState(false);
  return (
    <span className="relative inline-flex">
      <button
        type="button"
        className="admin-info-btn"
        aria-label="Пояснение к расчёту"
        onClick={() => setOpen((value) => !value)}
      >
        i
      </button>
      {open ? (
        <span className="absolute z-10 left-6 top-0 w-64 rounded-lg border border-[#e6e0d8] bg-white p-3 text-xs leading-5 text-[#6b6b6b] shadow-sm">
          {text}
        </span>
      ) : null}
    </span>
  );
}

export default function CreditScenarios({ overview, earlyMode, onEarlyMode }) {
  const baseline = overview.baseline || {};
  const early = overview.early_from_savings || {};
  const save = overview.save_and_close || {};

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
      <AdminCard>
        <div className="admin-kpi">
          <div className="admin-kpi-label">По текущему графику</div>
          <div className="admin-kpi-value">{formatRub(baseline.remaining)}</div>
          <div className="admin-kpi-hint">
            Осталось {baseline.payments_left || 0} платежей, закрытие {formatDay(baseline.ends_on)}
          </div>
          <div className="admin-kpi-hint">Проценты впереди: {formatRub(baseline.interest_left)}</div>
        </div>
      </AdminCard>

      <AdminCard>
        <div className="admin-kpi">
          <div className="flex items-center justify-between gap-2">
            <div className="admin-kpi-label">Досрочка всем накоплением</div>
            <InfoHint text="Считаем, что текущая сумма накоплений уходит в частичное погашение сегодня. Банк, как и в договоре, даёт выбрать: сократить срок или уменьшить платёж." />
          </div>
          <div className="flex gap-2 mt-1">
            <button
              type="button"
              className={`admin-chip ${earlyMode === 'reduce_term' ? 'is-active' : ''}`}
              onClick={() => onEarlyMode('reduce_term')}
            >
              Сократить срок
            </button>
            <button
              type="button"
              className={`admin-chip ${earlyMode === 'reduce_payment' ? 'is-active' : ''}`}
              onClick={() => onEarlyMode('reduce_payment')}
            >
              Уменьшить платёж
            </button>
          </div>
          {early.available ? (
            <>
              <div className="admin-kpi-value mt-2">
                {earlyMode === 'reduce_term'
                  ? `${early.payments_left} платежей`
                  : formatRub(early.monthly_payment)}
              </div>
              <div className="admin-kpi-hint">
                Вносим {formatRub(early.amount)}. Закрытие {formatDay(early.ends_on)} Экономия процентов {formatRub(early.interest_saved)}.
              </div>
            </>
          ) : (
            <div className="admin-kpi-hint mt-3">{early.reason}</div>
          )}
        </div>
      </AdminCard>

      <AdminCard>
        <div className="admin-kpi">
          <div className="flex items-center gap-2">
            <div className="admin-kpi-label">Копить и закрыть целиком</div>
            <InfoHint text={save.assumptions || overview.assumptions} />
          </div>
          {save.available ? (
            <>
              <div className="admin-kpi-value">{formatDay(save.close_on)}</div>
              <div className="admin-kpi-hint">
                Через {save.months_left} мес. накопления догонят долг: {formatRub(save.savings_on_close)} при сумме закрытия {formatRub(save.payoff_amount)}.
              </div>
            </>
          ) : (
            <div className="admin-kpi-hint mt-3">{save.reason}</div>
          )}
        </div>
      </AdminCard>
    </div>
  );
}

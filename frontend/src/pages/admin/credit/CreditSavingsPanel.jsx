import { useState } from 'react';
import AdminButton from '../../../components/admin/ui/AdminButton';
import AdminCard from '../../../components/admin/ui/AdminCard';
import AdminEmpty from '../../../components/admin/ui/AdminEmpty';
import { AdminField, AdminInput, AdminSelect } from '../../../components/admin/ui/AdminField';
import { formatDay, formatRub, productTypeLabel } from './format';

const emptyProduct = {
  name: '',
  product_type: 'savings',
  annual_rate: '',
  capitalization: 'monthly',
  opened_on: new Date().toISOString().slice(0, 10),
  term_months: '12',
  opening_amount: '',
};

export default function CreditSavingsPanel({ products, onCreate, onEvent, saving }) {
  const [form, setForm] = useState(emptyProduct);
  const [eventForm, setEventForm] = useState({
    product_id: '',
    occurred_on: new Date().toISOString().slice(0, 10),
    kind: 'topup',
    amount: '',
    annual_rate: '',
    counterparty_product_id: '',
  });

  const update = (key, value) => setForm((prev) => ({ ...prev, [key]: value }));
  const updateEvent = (key, value) => setEventForm((prev) => ({ ...prev, [key]: value }));

  return (
    <AdminCard>
      <div className="admin-page-kicker">Накопления</div>
      <h2 className="text-lg mt-1 mb-4">Вклады и счета</h2>
      {products.length === 0 ? (
        <AdminEmpty>Пока нет продуктов. Откройте вклад или накопительный счёт.</AdminEmpty>
      ) : (
        <div className="space-y-3 mb-5">
          {products.map((product) => (
            <div key={product.id} className="border border-[#e6e0d8] rounded-lg p-3">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="font-medium">{product.name}</div>
                  <div className="text-sm text-[#6b6b6b]">
                    {productTypeLabel(product.product_type)} · {product.annual_rate}%
                    {product.term_months ? ` · ${product.term_months} мес.` : ' · бессрочно'}
                  </div>
                </div>
                <div className="text-right">
                  <div className="font-medium">{formatRub(product.balance)}</div>
                  <div className="text-xs text-[#6b6b6b]">с {formatDay(product.opened_on)}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      <form
        className="space-y-3 mb-6"
        onSubmit={(event) => {
          event.preventDefault();
          onCreate({
            ...form,
            term_months: form.product_type === 'deposit' ? Number(form.term_months) : null,
          });
        }}
      >
        <div className="text-sm font-medium">Новый продукт</div>
        <AdminField label="Название">
          <AdminInput value={form.name} onChange={(e) => update('name', e.target.value)} required />
        </AdminField>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <AdminField label="Тип">
            <AdminSelect value={form.product_type} onChange={(e) => update('product_type', e.target.value)}>
              <option value="savings">Накопительный</option>
              <option value="deposit">Срочный вклад</option>
            </AdminSelect>
          </AdminField>
          <AdminField label="Ставка, %">
            <AdminInput type="number" step="0.01" min="0" value={form.annual_rate} onChange={(e) => update('annual_rate', e.target.value)} required />
          </AdminField>
        </div>
        {form.product_type === 'deposit' ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <AdminField label="Срок, месяцев">
              <AdminInput type="number" min="1" value={form.term_months} onChange={(e) => update('term_months', e.target.value)} required />
            </AdminField>
            <AdminField label="Капитализация">
              <AdminSelect value={form.capitalization} onChange={(e) => update('capitalization', e.target.value)}>
                <option value="monthly">Ежемесячно</option>
                <option value="at_maturity">В конце срока</option>
              </AdminSelect>
            </AdminField>
          </div>
        ) : null}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <AdminField label="Дата открытия">
            <AdminInput type="date" value={form.opened_on} onChange={(e) => update('opened_on', e.target.value)} required />
          </AdminField>
          <AdminField label="Стартовая сумма">
            <AdminInput type="number" step="0.01" min="0" value={form.opening_amount} onChange={(e) => update('opening_amount', e.target.value)} required />
          </AdminField>
        </div>
        <AdminButton type="submit" disabled={saving}>Открыть продукт</AdminButton>
      </form>

      {products.length > 0 ? (
        <form
          className="space-y-3"
          onSubmit={(event) => {
            event.preventDefault();
            onEvent(eventForm.product_id, {
              occurred_on: eventForm.occurred_on,
              kind: eventForm.kind,
              amount: eventForm.amount || 0,
              annual_rate: eventForm.annual_rate || null,
              counterparty_product_id: eventForm.counterparty_product_id || null,
            });
          }}
        >
          <div className="text-sm font-medium">Движение по продукту</div>
          <AdminField label="Продукт">
            <AdminSelect value={eventForm.product_id} onChange={(e) => updateEvent('product_id', e.target.value)} required>
              <option value="">Выберите</option>
              {products.map((product) => (
                <option key={product.id} value={product.id}>{product.name}</option>
              ))}
            </AdminSelect>
          </AdminField>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <AdminField label="Дата">
              <AdminInput type="date" value={eventForm.occurred_on} onChange={(e) => updateEvent('occurred_on', e.target.value)} required />
            </AdminField>
            <AdminField label="Операция">
              <AdminSelect value={eventForm.kind} onChange={(e) => updateEvent('kind', e.target.value)}>
                <option value="topup">Пополнение</option>
                <option value="withdraw">Снятие</option>
                <option value="transfer_out">Перевод</option>
                <option value="rate_change">Смена ставки</option>
                <option value="renew">Пролонгация</option>
                <option value="close">Закрытие</option>
              </AdminSelect>
            </AdminField>
          </div>
          {['topup', 'withdraw', 'transfer_out'].includes(eventForm.kind) ? (
            <AdminField label="Сумма">
              <AdminInput type="number" step="0.01" min="0.01" value={eventForm.amount} onChange={(e) => updateEvent('amount', e.target.value)} required />
            </AdminField>
          ) : null}
          {eventForm.kind === 'rate_change' ? (
            <AdminField label="Новая ставка, %">
              <AdminInput type="number" step="0.01" min="0" value={eventForm.annual_rate} onChange={(e) => updateEvent('annual_rate', e.target.value)} required />
            </AdminField>
          ) : null}
          {eventForm.kind === 'transfer_out' ? (
            <AdminField label="Куда">
              <AdminSelect value={eventForm.counterparty_product_id} onChange={(e) => updateEvent('counterparty_product_id', e.target.value)} required>
                <option value="">Выберите</option>
                {products.filter((product) => String(product.id) !== String(eventForm.product_id)).map((product) => (
                  <option key={product.id} value={product.id}>{product.name}</option>
                ))}
              </AdminSelect>
            </AdminField>
          ) : null}
          <AdminButton type="submit" variant="secondary" disabled={saving}>Сохранить движение</AdminButton>
        </form>
      ) : null}
    </AdminCard>
  );
}

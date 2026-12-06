import { useEffect, useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';

const VISIT_PERIODS = [
  { id: 'today', label: 'Сегодня' },
  { id: '7d', label: '7 дней' },
  { id: '30d', label: '30 дней' },
  { id: 'all', label: 'Всего' },
];

const MAIL_RECIPIENTS = [
  { name: 'Сергей', email: 'georgio1997@mail.ru' },
  { name: 'Анастасия', email: 'romancha.96@list.ru' },
];

export default function AdminSettings() {
  const { user, updateUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [failed, setFailed] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const nextName = fullName.trim();
    if (!nextName) {
      setFailed(true);
      setMessage('Введите имя');
      return;
    }
    setLoading(true);
    setMessage('');
    setFailed(false);
    try {
      const { data } = await api.patch('/auth/me', { full_name: nextName });
      updateUser(data);
      setFullName(data.full_name || nextName);
      setMessage('Профиль обновлён');
    } catch (err) {
      setFailed(true);
      const detail = err.response?.data?.detail;
      setMessage(typeof detail === 'string' ? detail : 'Не удалось сохранить имя');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h1 className="text-2xl font-serif text-gray-800 mb-6">Настройки профиля</h1>
      <div className="bg-white p-6 rounded-lg shadow">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700">Имя</label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-2"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700">Email</label>
            <input
              type="email"
              value={user?.email || ''}
              disabled
              className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-2 bg-gray-100"
            />
          </div>
          {message && (
            <p className={`text-sm ${failed ? 'text-red-600' : 'text-green-600'}`}>{message}</p>
          )}
          <button type="submit" disabled={loading} className="bg-[#4a7c59] text-white px-4 py-2 rounded hover:bg-[#2d5a3b]">
            Сохранить
          </button>
        </form>
      </div>

      <div className="bg-white p-6 rounded-lg shadow mt-6">
        <h2 className="text-lg font-medium text-gray-800 mb-1">Куда приходят письма</h2>
        <p className="text-sm text-gray-500 mb-4">
          Записи, сертификаты, вопросы и утренний отчёт.
        </p>
        <ul className="space-y-3">
          {MAIL_RECIPIENTS.map((recipient) => (
            <li key={recipient.email} className="flex items-center justify-between gap-4 border border-gray-200 rounded-md px-3 py-2">
              <span className="text-sm font-medium text-gray-800">{recipient.name}</span>
              <span className="text-sm text-gray-600">{recipient.email}</span>
            </li>
          ))}
        </ul>
      </div>

      <VisitStats />
    </div>
  );
}

function VisitStats() {
  const [summaries, setSummaries] = useState(null);
  const [period, setPeriod] = useState('30d');
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    Promise.all(
      VISIT_PERIODS.map((item) => api.get('/admin/visits/summary', { params: { period: item.id } })),
    )
      .then((responses) => {
        if (cancelled) return;
        const next = {};
        VISIT_PERIODS.forEach((item, index) => {
          next[item.id] = responses[index].data;
        });
        setSummaries(next);
      })
      .catch(() => {
        if (!cancelled) setError('Не удалось загрузить посещения');
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const selected = summaries?.[period];

  return (
    <div className="bg-white p-6 rounded-lg shadow mt-6">
      <h2 className="text-lg font-medium text-gray-800 mb-1">Посещения сайта</h2>
      <p className="text-sm text-gray-500 mb-4">
        Люди — уникальные браузеры. Визиты — заходы с паузой больше 30 минут.
      </p>
      {error && <p className="text-sm text-red-600">{error}</p>}
      {!summaries && !error && <p className="text-sm text-gray-500">Загрузка...</p>}
      {summaries && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
            {VISIT_PERIODS.map((item) => (
              <div key={item.id} className="border border-gray-200 rounded-md px-3 py-3">
                <p className="text-xs text-gray-500">{item.label}</p>
                <p className="text-2xl font-medium text-gray-800">{summaries[item.id].people}</p>
                <p className="text-xs text-gray-500">визитов: {summaries[item.id].visits}</p>
              </div>
            ))}
          </div>
          <div className="flex flex-wrap gap-2 mb-4">
            {VISIT_PERIODS.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setPeriod(item.id)}
                className={`px-3 py-1 rounded text-sm ${
                  period === item.id ? 'bg-[#4a7c59] text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>
          {(selected?.sources.length ?? 0) === 0 ? (
            <p className="text-sm text-gray-500">За этот период заходов не было</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-gray-500 border-b">
                    <th className="py-2 pr-3 font-medium">Источник</th>
                    <th className="py-2 pr-3 font-medium">Люди</th>
                    <th className="py-2 font-medium">Визиты</th>
                  </tr>
                </thead>
                <tbody>
                  {selected.sources.map((source) => (
                    <tr key={source.source_key} className="border-b border-gray-100">
                      <td className="py-2 pr-3 text-gray-800">{source.source_label}</td>
                      <td className="py-2 pr-3 text-gray-700">{source.people}</td>
                      <td className="py-2 text-gray-700">{source.visits}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </div>
  );
}


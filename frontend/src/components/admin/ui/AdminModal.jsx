import { X } from 'lucide-react';

export default function AdminModal({ title, onClose, children, wide = false }) {
  return (
    <div className="admin-modal-backdrop" onMouseDown={onClose}>
      <div
        className={`admin-modal ${wide ? 'is-wide' : ''}`}
        onMouseDown={(event) => event.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-label={title}
      >
        <div className="flex items-center justify-between gap-3 px-4 py-3 border-b border-[#e6e0d8] sticky top-0 bg-white">
          <h2 className="text-base font-medium">{title}</h2>
          <button type="button" className="admin-btn admin-btn-ghost px-2" onClick={onClose} aria-label="Закрыть">
            <X size={18} />
          </button>
        </div>
        <div className="p-4 sm:p-5">{children}</div>
      </div>
    </div>
  );
}

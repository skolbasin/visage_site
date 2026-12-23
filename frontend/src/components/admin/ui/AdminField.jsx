export function AdminField({ label, children }) {
  return (
    <label className="admin-field">
      {label ? <span className="admin-label">{label}</span> : null}
      {children}
    </label>
  );
}

export function AdminInput(props) {
  return <input className="admin-input" {...props} />;
}

export function AdminSelect({ children, ...props }) {
  return (
    <select className="admin-select" {...props}>
      {children}
    </select>
  );
}

export function AdminTextarea(props) {
  return <textarea className="admin-textarea" {...props} />;
}

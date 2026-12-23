export default function AdminCard({ children, className = '', padded = true }) {
  return (
    <section className={`admin-card ${padded ? 'admin-card-pad' : ''} ${className}`.trim()}>
      {children}
    </section>
  );
}

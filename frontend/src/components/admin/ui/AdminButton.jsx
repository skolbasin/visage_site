const VARIANTS = {
  primary: 'admin-btn admin-btn-primary',
  secondary: 'admin-btn admin-btn-secondary',
  ghost: 'admin-btn admin-btn-ghost',
  danger: 'admin-btn admin-btn-danger',
};

export default function AdminButton({
  children,
  variant = 'primary',
  type = 'button',
  className = '',
  ...props
}) {
  return (
    <button type={type} className={`${VARIANTS[variant] || VARIANTS.primary} ${className}`.trim()} {...props}>
      {children}
    </button>
  );
}

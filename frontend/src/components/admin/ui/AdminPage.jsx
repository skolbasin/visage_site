export function AdminPage({ children }) {
  return <div className="admin-page">{children}</div>;
}

export function AdminPageHeader({ kicker, title, lead, actions }) {
  return (
    <div className="admin-page-header">
      <div>
        {kicker ? <div className="admin-page-kicker">{kicker}</div> : null}
        <h1 className="admin-page-title">{title}</h1>
        {lead ? <p className="admin-page-lead">{lead}</p> : null}
      </div>
      {actions ? <div className="flex flex-wrap items-center gap-2">{actions}</div> : null}
    </div>
  );
}

import { useEffect } from "react"
import { NavLink, useNavigate, useLocation } from "react-router-dom"
import useAuthStore from "../../store/authStore"

const _ev = {}
export const sidebarEvents = {
  on:   (e, cb) => { if (!_ev[e]) _ev[e] = []; _ev[e].push(cb) },
  off:  (e, cb) => { if (_ev[e]) _ev[e] = _ev[e].filter(f => f !== cb) },
  emit: (e)     => { if (_ev[e]) _ev[e].forEach(cb => cb()) },
}

// Navigation — perm:null = toujours visible
// sub:true = action rapide (caché en mode collapsed)
const SECTIONS = [
  { label: null, items: [
    { to: "/", exact: true, icon: "📊", label: "Dashboard" },
  ]},
  { label: "Clients", perm: "clients", items: [
    { to: "/clients", icon: "👥", label: "Clients" },
    { action: "new-client", path: "/clients", icon: "➕", label: "Nouveau client", sub: true },
  ]},
  { label: "Inventaire", perm: "inventaire", items: [
    { to: "/inventaire", icon: "📦", label: "Stock & Séries" },
    { action: "new-produit",  path: "/inventaire", icon: "➕", label: "Nouveau produit", sub: true },
    { action: "new-lot",      path: "/inventaire", icon: "📋", label: "Lot kit",          sub: true },
    { action: "new-lot-sn",   path: "/inventaire", icon: "🔢", label: "Lot S/N (IMEI)",   sub: true },
  ]},
  { label: "Factures", perm: "factures", items: [
    { to: "/factures", icon: "🧾", label: "Factures & Devis" },
    { action: "new-facture", path: "/factures", icon: "➕", label: "Nouvelle facture", sub: true },
    { action: "new-devis",   path: "/factures", icon: "📄", label: "Nouveau devis",   sub: true },
  ]},
  { label: "Caisse", perm: "ventes", items: [
    { to: "/ventes", icon: "🛒", label: "Ventes / Caisse" },
    { action: "new-vente", path: "/ventes", icon: "➕", label: "Nouvelle vente", sub: true },
  ]},
  { label: "Finance", perm: "finance", items: [
    { to: "/finance", icon: "💳", label: "Finance" },
    { action: "new-op", path: "/finance", icon: "➕", label: "Nouvelle opération", sub: true },
  ]},
  { label: "Support", perm: "tickets", items: [
    { to: "/tickets", icon: "🎫", label: "Tickets" },
    { action: "new-ticket", path: "/tickets", icon: "➕", label: "Nouveau ticket", sub: true },
  ]},
  { label: "Documents", perm: "documents", items: [
    { to: "/documents", icon: "📁", label: "Documents" },
  ]},
  { label: "Historique", perm: "transactions", items: [
    { to: "/transactions", icon: "📋", label: "Transactions" },
  ]},
  { label: "Employés", perm: "employes", items: [
    { to: "/employes", icon: "👔", label: "Employés" },
    { action: "new-employe", path: "/employes", icon: "➕", label: "Nouvel employé", sub: true },
  ]},
  { label: "Ressources", perm: "ressources", items: [
    { to: "/ressources", icon: "🚗", label: "Ressources" },
    { action: "new-ressource", path: "/ressources", icon: "➕", label: "Nouvelle ressource", sub: true },
  ]},
]

const ADMIN_ITEMS = [
  { to: "/settings", icon: "⚙️",  label: "Paramètres" },
  { to: "/admin",    icon: "🛡️", label: "Utilisateurs" },
]

export default function Sidebar({ collapsed, onToggle, onClose }) {
  const { user, logout, hasPerm } = useAuthStore()
  const navigate  = useNavigate()
  const location  = useLocation()

  useEffect(() => {
    localStorage.setItem("sidebar_collapsed", collapsed ? "1" : "0")
  }, [collapsed])

  const go = (action, path) => {
    onClose?.()
    navigate(path)
    setTimeout(() => sidebarEvents.emit(action), 200)
  }

  // Classes d'un item nav
  const ic = (active, sub = false) => {
    const base = "flex items-center rounded-lg transition-colors duration-100 select-none"
    const size = collapsed
      ? "justify-center p-2 w-8 h-8 mx-auto"
      : sub
        ? "gap-2 px-2 py-1.5 ml-5 text-[11px]"
        : "gap-2.5 px-2.5 py-2 text-xs font-medium"
    const color = active
      ? "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-400 font-semibold"
      : sub
        ? "text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800"
        : "text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-gray-100"
    return `${base} ${size} ${color}`
  }

  const bc = (sub = false) =>
    `w-full flex items-center rounded-lg transition-colors duration-100 cursor-pointer ` +
    `text-gray-400 hover:text-gray-600 dark:hover:text-gray-200 hover:bg-gray-100 dark:hover:bg-gray-800 ` +
    (collapsed
      ? "justify-center p-2 w-8 h-8 mx-auto"
      : sub ? "gap-2 px-2 py-1.5 ml-5 text-[11px]" : "gap-2.5 px-2.5 py-2 text-xs font-medium")

  const visible = SECTIONS.filter(s => !s.perm || hasPerm(s.perm))

  return (
    <div className={[
      "flex flex-col h-full bg-white dark:bg-gray-900",
      "border-r border-gray-200 dark:border-gray-800 transition-all duration-200",
      collapsed ? "w-[52px]" : "w-[220px]",
    ].join(" ")}>

      {/* Logo + toggle */}
      <div className="flex-shrink-0 flex items-center h-12 px-2 border-b border-gray-200 dark:border-gray-800">
        {!collapsed && (
          <div className="flex items-center gap-2 flex-1 min-w-0">
            <div className="w-7 h-7 flex-shrink-0 bg-gradient-to-br from-blue-600 to-blue-800 rounded-lg flex items-center justify-center text-white font-bold text-[10px] shadow">ST</div>
            <div className="min-w-0">
              <p className="font-bold text-gray-900 dark:text-white text-xs leading-tight">STCRM</p>
              <p className="text-[9px] text-gray-400">v7.4 Pro</p>
            </div>
          </div>
        )}
        {collapsed && (
          <div className="w-7 h-7 mx-auto flex-shrink-0 bg-gradient-to-br from-blue-600 to-blue-800 rounded-lg flex items-center justify-center text-white font-bold text-[10px] shadow">ST</div>
        )}
        <button
          onClick={onToggle}
          className="flex-shrink-0 ml-auto flex items-center justify-center w-6 h-6 rounded-md text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          title={collapsed ? "Agrandir" : "Réduire"}
        >
          <svg className={`w-3.5 h-3.5 transition-transform duration-200 ${collapsed ? "rotate-180" : ""}`}
            fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M11 19l-7-7 7-7m8 14l-7-7 7-7" />
          </svg>
        </button>
      </div>

      {/* Navigation — scrollable, barre invisible */}
      <nav
        className="flex-1 min-h-0 overflow-y-auto overflow-x-hidden py-1.5 px-1.5"
        style={{ scrollbarWidth: "none", msOverflowStyle: "none" }}
      >
        <style>{`nav::-webkit-scrollbar { display: none; }`}</style>

        <div className="space-y-px">
          {visible.map((sec, si) => (
            <div key={si} className="mb-0.5">
              {sec.label && !collapsed && (
                <p className="px-2 pt-2.5 pb-0.5 text-[9px] font-bold text-gray-400 uppercase tracking-widest select-none">
                  {sec.label}
                </p>
              )}
              {sec.label && collapsed && si > 0 && (
                <div className="border-t border-gray-100 dark:border-gray-800 mx-1 my-1" />
              )}
              <div className="space-y-px">
                {sec.items.map((item, ii) => {
                  if (item.to) {
                    const active = item.exact
                      ? location.pathname === item.to
                      : location.pathname.startsWith(item.to)
                    return (
                      <NavLink
                        key={ii}
                        to={item.to}
                        end={item.exact}
                        onClick={onClose}
                        className={ic(active, item.sub)}
                        title={collapsed || item.sub ? item.label : undefined}
                      >
                        <span className="text-sm flex-shrink-0 leading-none">{item.icon}</span>
                        {!collapsed && <span className="truncate">{item.label}</span>}
                      </NavLink>
                    )
                  }
                  // Bouton action rapide — caché en collapsed
                  if (item.sub && collapsed) return null
                  return (
                    <button
                      key={ii}
                      className={bc(item.sub)}
                      onClick={() => go(item.action, item.path)}
                      title={item.label}
                    >
                      <span className="text-sm flex-shrink-0 leading-none">{item.icon}</span>
                      {!collapsed && <span className="truncate">{item.label}</span>}
                    </button>
                  )
                })}
              </div>
            </div>
          ))}

          {/* Section Admin */}
          {user?.is_admin && (
            <div className="mb-0.5">
              <div className="border-t border-gray-200 dark:border-gray-700 mx-0 my-2" />
              {!collapsed && (
                <p className="px-2 pb-0.5 text-[9px] font-bold text-gray-400 uppercase tracking-widest">
                  Admin
                </p>
              )}
              <div className="space-y-px">
                {ADMIN_ITEMS.map((item, i) => {
                  const active = location.pathname.startsWith(item.to)
                  return (
                    <NavLink
                      key={i}
                      to={item.to}
                      onClick={onClose}
                      title={collapsed ? item.label : undefined}
                      className={ic(active)}
                    >
                      <span className="text-sm flex-shrink-0 leading-none">{item.icon}</span>
                      {!collapsed && <span className="truncate">{item.label}</span>}
                    </NavLink>
                  )
                })}
              </div>
            </div>
          )}
        </div>
      </nav>

      {/* User footer */}
      <div className="flex-shrink-0 border-t border-gray-200 dark:border-gray-800 px-1.5 py-2">
        {collapsed ? (
          <div className="flex flex-col items-center gap-1.5">
            <div className={`w-7 h-7 rounded-lg flex items-center justify-center text-white text-[10px] font-bold ${user?.is_admin ? "bg-purple-600" : "bg-gray-500"}`}>
              {user?.full_name?.charAt(0)?.toUpperCase() || "U"}
            </div>
            <button
              onClick={() => { logout(); onClose?.() }}
              title="Déconnexion"
              className="p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors"
            >
              <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-2">
            <div className={`w-7 h-7 flex-shrink-0 rounded-lg flex items-center justify-center text-white text-[10px] font-bold ${user?.is_admin ? "bg-purple-600" : user?.is_commercial ? "bg-blue-600" : "bg-gray-500"}`}>
              {user?.full_name?.charAt(0)?.toUpperCase() || "U"}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-[11px] font-semibold text-gray-900 dark:text-white truncate">{user?.full_name}</p>
              <p className="text-[9px] text-gray-400">
                {user?.is_admin ? "Admin" : user?.is_commercial ? "Commercial" : "Utilisateur"}
              </p>
            </div>
            <button
              onClick={() => { logout(); onClose?.() }}
              title="Déconnexion"
              className="flex-shrink-0 p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors"
            >
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
            </button>
          </div>
        )}
      </div>
    </div>
  )
}

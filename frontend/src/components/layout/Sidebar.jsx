import { NavLink, useNavigate } from "react-router-dom"
import { useState } from "react"
import useAuthStore from "../../store/authStore"

const nav = [
  {
    to: "/",
    label: "Dashboard",
    icon: <img src="/dashboard.png" alt="dashboard" style={{ width: 20, height: 20 }} />,
  },
  {
    to: "/clients",
    label: "Clients",
    icon: <img src="/clients.png" alt="clients" style={{ width: 20, height: 20 }} />,
    perm: "clients",
    children: [
      { label: "Tous les clients", to: "/clients" },
      { label: "Nouveau client", action: "new-client" },
      { label: "Rechercher", action: "search-client" },
    ],
  },
  {
    to: "/inventaire",
    label: "Inventaire",
    icon: <img src="/stock.png" alt="inventaire" style={{ width: 20, height: 20 }} />,
    perm: "inventaire",
    children: [
      { label: "Produits", to: "/inventaire?tab=produits" },
      { label: "Lots & Series", to: "/inventaire?tab=lots" },
      { label: "Nouveau produit", action: "new-produit" },
      { label: "Nouveau lot", action: "new-lot" },
    ],
  },
  {
    to: "/factures",
    label: "Factures",
    icon: <img src="/invoices.png" alt="factures" style={{ width: 20, height: 20 }} />,
    perm: "factures",
    children: [
      { label: "Toutes les factures", to: "/factures" },
      { label: "Nouvelle facture", action: "new-facture" },
      { label: "Devis", to: "/factures?type=devis" },
      { label: "Paiements", to: "/factures?tab=paiements" },
    ],
  },
  {
    to: "/tickets",
    label: "Tickets",
    icon: <img src="/ticket.png" alt="ticket" style={{ width: 20, height: 20 }} />,
    perm: "tickets",
    children: [
      { label: "Tous les tickets", to: "/tickets" },
      { label: "Nouveau ticket", action: "new-ticket" },
      { label: "Ouverts", to: "/tickets?statut=ouvert" },
      { label: "Urgents", to: "/tickets?priorite=urgente" },
    ],
  },
  {
    to: "/documents",
    label: "Documents",
    icon: <img src="/document.png" alt="document" style={{ width: 20, height: 20 }} />,
    perm: "documents",
    children: [
      { label: "Tous les documents", to: "/documents" },
      { label: "Uploader", action: "new-document" },
    ],
  },
  {
    to: "/transactions",
    label: "Transactions",
    icon: <img src="/transactions.png" alt="transactions" style={{ width: 20, height: 20 }} />,
    perm: "transactions",
    children: [
      { label: "Historique complet", to: "/transactions" },
    ],
  },
]

// Event bus simple pour déclencher les modals depuis le sidebar
export const sidebarEvents = {
  listeners: {},
  on(event, cb) { this.listeners[event] = cb },
  emit(event) { if (this.listeners[event]) this.listeners[event]() },
}

export default function Sidebar({ isOpen, onClose }) {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()
  const [openMenus, setOpenMenus] = useState({})

  const canAccess = (perm) => {
    if (!perm) return true
    if (user?.is_admin) return true
    return user?.permissions?.[perm] === true
  }

  const toggleMenu = (key) => {
    setOpenMenus((prev) => ({ ...prev, [key]: !prev[key] }))
  }

  const handleChild = (child, e) => {
    e.preventDefault()
    e.stopPropagation()
    if (child.to) {
      navigate(child.to)
      onClose()
    } else if (child.action) {
      sidebarEvents.emit(child.action)
      onClose()
    }
  }

  return (
    <>
      {isOpen && <div className="fixed inset-0 bg-black/50 z-20 lg:hidden" onClick={onClose} />}
      <aside className={"fixed top-0 left-0 h-full w-64 bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-800 flex flex-col z-30 transition-transform duration-300 " + (isOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0")}>

        {/* Logo */}
        <div className="p-6 border-b border-gray-200 dark:border-gray-800">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-blue-600 rounded-xl flex items-center justify-center">
              <span className="text-white font-bold text-sm">ST</span>
            </div>
            <div>
              <h1 className="font-bold text-gray-900 dark:text-white text-sm">STCRM</h1>
              <p className="text-xs text-gray-500">V7.4</p>
            </div>
          </div>
        </div>

        {/* Nav */}
        <nav className="flex-1 p-3 space-y-0.5 overflow-y-auto">
          {nav.filter((item) => canAccess(item.perm)).map((item) => {
            const hasChildren = item.children && item.children.length > 0
            const isExpanded = openMenus[item.to]

            return (
              <div key={item.to + (item.perm || "")}>
                {/* Parent item */}
                <div className="flex items-center">
                  <NavLink
                    to={item.to}
                    end={item.to === "/"}
                    onClick={!hasChildren ? onClose : undefined}
                    className={({ isActive }) =>
                      "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors flex-1 " +
                      (isActive
                        ? "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-400"
                        : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-gray-100")
                    }
                  >
                    <span className="w-5 h-5 flex items-center justify-center flex-shrink-0">{item.icon}</span>
                    <span className="flex-1">{item.label}</span>
                  </NavLink>

                  {/* Toggle arrow */}
                  {hasChildren && (
                    <button
                      onClick={() => toggleMenu(item.to)}
                      className="p-2 rounded-lg text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
                    >
                      <svg
                        className={"w-3.5 h-3.5 transition-transform duration-200 " + (isExpanded ? "rotate-180" : "")}
                        fill="none" viewBox="0 0 24 24" stroke="currentColor"
                      >
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M19 9l-7 7-7-7" />
                      </svg>
                    </button>
                  )}
                </div>

                {/* Children */}
                {hasChildren && isExpanded && (
                  <div className="ml-4 mt-0.5 pl-4 border-l-2 border-gray-100 dark:border-gray-800 space-y-0.5 mb-1">
                    {item.children.map((child, i) => (
                      <button
                        key={i}
                        onClick={(e) => handleChild(child, e)}
                        className="w-full text-left flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium text-gray-500 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-800 dark:hover:text-gray-200 transition-colors"
                      >
                        <span className={"w-1.5 h-1.5 rounded-full flex-shrink-0 " + (child.action ? "bg-blue-400" : "bg-gray-300 dark:bg-gray-600")} />
                        {child.label}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )
          })}

          {/* Admin link */}
          {user?.is_admin && (
  <div className="mt-2 pt-2 border-t border-gray-100 dark:border-gray-800 space-y-0.5">
    <NavLink
      to="/settings"
      onClick={onClose}
      className={({ isActive }) =>
        "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors " +
        (isActive
          ? "bg-orange-50 dark:bg-orange-900/20 text-orange-700 dark:text-orange-400"
          : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800")
      }
    >
      <span className="w-5 h-5 flex items-center justify-center">⚙️</span>
      Parametres
    </NavLink>
    <NavLink
      to="/admin"
      onClick={onClose}
      className={({ isActive }) =>
        "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors " +
        (isActive
          ? "bg-purple-50 dark:bg-purple-900/20 text-purple-700 dark:text-purple-400"
          : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800")
      }
    >
      <span className="w-5 h-5 flex items-center justify-center">
        <img src="/admin.png" alt="admin" style={{ width: 20, height: 20 }} />
      </span>
      Administration
    </NavLink>
  </div>
)}
        </nav>

        {/* User footer */}
        <div className="p-4 border-t border-gray-200 dark:border-gray-800">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-blue-700 rounded-full flex items-center justify-center flex-shrink-0">
              <span className="text-xs font-bold text-white">{user?.full_name?.charAt(0).toUpperCase() || "U"}</span>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-gray-900 dark:text-white truncate">{user?.full_name}</p>
              <p className="text-xs text-gray-500">{user?.is_admin ? "Administrateur" : "Utilisateur"}</p>
            </div>
          </div>
          <button onClick={logout} className="w-full btn-secondary text-sm py-1.5 flex items-center justify-center gap-2">
            <img src="/logout.png" alt="logout" style={{ width: 16, height: 16 }} />
            Déconnexion
          </button>
        </div>
      </aside>
    </>
  )
}
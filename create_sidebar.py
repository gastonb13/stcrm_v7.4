import os

content = '''
import { NavLink } from "react-router-dom"
import useAuthStore from "../../store/authStore"

const nav = [
  { to: "/", label: "Dashboard", icon: "D" },
  { to: "/clients", label: "Clients", icon: "C", perm: "clients" },
  { to: "/inventaire", label: "Inventaire", icon: "I", perm: "inventaire" },
  { to: "/factures", label: "Factures", icon: "F", perm: "factures" },
  { to: "/tickets", label: "Tickets", icon: "T", perm: "tickets" },
  { to: "/documents", label: "Documents", icon: "D", perm: "documents" },
  { to: "/transactions", label: "Transactions", icon: "H", perm: "transactions" },
]

export default function Sidebar({ isOpen, onClose }) {
  const { user, logout } = useAuthStore()

  const canAccess = (perm) => {
    if (!perm) return true
    if (user?.is_admin) return true
    return user?.permissions?.[perm] === true
  }

  return (
    <>
      {isOpen && <div className="fixed inset-0 bg-black/50 z-20 lg:hidden" onClick={onClose} />}
      <aside className={"fixed top-0 left-0 h-full w-64 bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-800 flex flex-col z-30 transition-transform duration-300 " + (isOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0")}>
        <div className="p-6 border-b border-gray-200 dark:border-gray-800">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-blue-600 rounded-xl flex items-center justify-center">
              <span className="text-white font-bold text-sm">ST</span>
            </div>
            <div>
              <h1 className="font-bold text-gray-900 dark:text-white text-sm">STCRM</h1>
              <p className="text-xs text-gray-500">v1.0</p>
            </div>
          </div>
        </div>

        <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
          {nav.filter((item) => canAccess(item.perm)).map((item) => (
            <NavLink
              key={item.to + (item.perm || "")}
              to={item.to}
              end={item.to === "/"}
              onClick={onClose}
              className={({ isActive }) =>
                "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors " +
                (isActive
                  ? "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-400"
                  : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800")
              }
            >
              <span className="w-6 h-6 flex items-center justify-center text-xs font-bold">{item.icon}</span>
              {item.label}
            </NavLink>
          ))}

          {user?.is_admin && (
            <NavLink
              to="/admin"
              onClick={onClose}
              className={({ isActive }) =>
                "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors mt-2 " +
                (isActive
                  ? "bg-purple-50 dark:bg-purple-900/20 text-purple-700 dark:text-purple-400"
                  : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800")
              }
            >
              <span className="w-6 h-6 flex items-center justify-center text-xs font-bold">A</span>
              Administration
            </NavLink>
          )}
        </nav>

        <div className="p-4 border-t border-gray-200 dark:border-gray-800">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-8 h-8 bg-gray-200 dark:bg-gray-700 rounded-full flex items-center justify-center">
              <span className="text-xs font-bold">{user?.full_name?.charAt(0).toUpperCase() || "U"}</span>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-gray-900 dark:text-white truncate">{user?.full_name}</p>
              <p className="text-xs text-gray-500">{user?.is_admin ? "Admin" : "Utilisateur"}</p>
            </div>
          </div>
          <button onClick={logout} className="w-full btn-secondary text-sm py-2">Deconnexion</button>
        </div>
      </aside>
    </>
  )
}
'''.strip()

path = "frontend/src/components/layout/Sidebar.jsx"
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, "w", encoding="utf-8") as f:
    f.write(content)
print("Sidebar created successfully")
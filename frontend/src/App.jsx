import { Routes, Route, Navigate } from "react-router-dom"
import useAuthStore from "./store/authStore"
import Layout from "./components/layout/Layout"
import Login from "./pages/Login"
import Dashboard from "./pages/Dashboard"
import ClientsList     from "./pages/clients/ClientsList"
import ClientDetail    from "./pages/clients/ClientDetail"
import InventoryList   from "./pages/inventory/InventoryList"
import InvoicesList    from "./pages/invoices/InvoicesList"
import InvoiceDetail   from "./pages/invoices/InvoiceDetail"
import TicketsList     from "./pages/tickets/TicketsList"
import TicketDetail    from "./pages/tickets/TicketDetail"
import DocumentsList   from "./pages/documents/DocumentsList"
import TransactionsList from "./pages/transactions/TransactionsList"
import AdminUsers      from "./pages/admin/AdminUsers"
import Settings        from "./pages/settings/Settings"
import EmployeesList   from "./pages/employees/EmployeesList"
import EmployeeDetail  from "./pages/employees/EmployeeDetail"
import ResourcesList   from "./pages/resources/ResourcesList"
import FinanceList     from "./pages/finance/FinanceList"
import VentesList      from "./pages/sales/VentesList"

// ── Guards ────────────────────────────────────────────────────────────
function PrivateRoute({ children }) {
  const { token } = useAuthStore()
  return token ? children : <Navigate to="/login" replace />
}

function AdminRoute({ children }) {
  const { user } = useAuthStore()
  if (!user?.is_admin) return <Navigate to="/" replace />
  return children
}

function PermRoute({ module, children }) {
  const hasPerm = useAuthStore(s => s.hasPerm)
  if (!hasPerm(module)) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-4 text-center">
        <span className="text-5xl">🔒</span>
        <p className="text-gray-600 dark:text-gray-300 font-semibold">
          Accès refusé — module <code className="bg-gray-100 dark:bg-gray-800 px-2 py-0.5 rounded">{module}</code>
        </p>
        <p className="text-gray-400 text-sm">Contactez votre administrateur pour obtenir l'accès.</p>
      </div>
    )
  }
  return children
}

// ── Routes app — PAS de BrowserRouter ici (il est dans main.jsx) ──────
export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />

      <Route path="/" element={<PrivateRoute><Layout /></PrivateRoute>}>
        <Route index element={<Dashboard />} />

        <Route path="clients"      element={<PermRoute module="clients"><ClientsList /></PermRoute>} />
        <Route path="clients/:id"  element={<PermRoute module="clients"><ClientDetail /></PermRoute>} />

        <Route path="inventaire"   element={<PermRoute module="inventaire"><InventoryList /></PermRoute>} />

        <Route path="factures"     element={<PermRoute module="factures"><InvoicesList /></PermRoute>} />
        <Route path="factures/:id" element={<PermRoute module="factures"><InvoiceDetail /></PermRoute>} />

        <Route path="tickets"      element={<PermRoute module="tickets"><TicketsList /></PermRoute>} />
        <Route path="tickets/:id"  element={<PermRoute module="tickets"><TicketDetail /></PermRoute>} />

        <Route path="documents"    element={<PermRoute module="documents"><DocumentsList /></PermRoute>} />
        <Route path="transactions" element={<PermRoute module="transactions"><TransactionsList /></PermRoute>} />

        <Route path="finance"      element={<PermRoute module="finance"><FinanceList /></PermRoute>} />

        <Route path="ventes"       element={<PermRoute module="ventes"><VentesList /></PermRoute>} />

        <Route path="employes"     element={<PermRoute module="employes"><EmployeesList /></PermRoute>} />
        <Route path="employes/:id" element={<PermRoute module="employes"><EmployeeDetail /></PermRoute>} />

        <Route path="ressources"   element={<PermRoute module="ressources"><ResourcesList /></PermRoute>} />

        <Route path="settings"     element={<AdminRoute><Settings /></AdminRoute>} />
        <Route path="admin"        element={<AdminRoute><AdminUsers /></AdminRoute>} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

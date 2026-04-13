import { Routes, Route, Navigate } from 'react-router-dom'
import useAuthStore from './store/authStore'
import Layout from './components/layout/Layout'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import ClientsList from './pages/clients/ClientsList'
import ClientDetail from './pages/clients/ClientDetail'
import InventoryList from './pages/inventory/InventoryList'
import InvoicesList from './pages/invoices/InvoicesList'
import InvoiceDetail from './pages/invoices/InvoiceDetail'
import TicketsList from './pages/tickets/TicketsList'
import TicketDetail from './pages/tickets/TicketDetail'
import DocumentsList from './pages/documents/DocumentsList'
import TransactionsList from './pages/transactions/TransactionsList'
import AdminUsers from './pages/admin/AdminUsers'
import Settings from './pages/settings/Settings'

function PrivateRoute({ children }) {
  const token = useAuthStore((s) => s.token)
  return token ? children : <Navigate to="/login" replace />
}

function AdminRoute({ children }) {
  const user = useAuthStore((s) => s.user)
  if (!user) return <Navigate to="/login" replace />
  if (!user.is_admin) return <Navigate to="/" replace />
  return children
}

function PermRoute({ children, perm }) {
  const user = useAuthStore((s) => s.user)
  if (!user) return <Navigate to="/login" replace />
  if (user.is_admin) return children
  if (!user.permissions?.[perm]) return (
    <div className="flex flex-col items-center justify-center h-64 gap-4">
      <div className="text-5xl">🔒</div>
      <h2 className="text-xl font-bold text-gray-700 dark:text-gray-300">Acces non autorise</h2>
      <p className="text-gray-500">Vous n avez pas acces au module {perm}.</p>
    </div>
  )
  return children
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={<PrivateRoute><Layout /></PrivateRoute>}>
        <Route index element={<Dashboard />} />
        <Route path="clients" element={<PermRoute perm="clients"><ClientsList /></PermRoute>} />
        <Route path="clients/:id" element={<PermRoute perm="clients"><ClientDetail /></PermRoute>} />
        <Route path="inventaire" element={<PermRoute perm="inventaire"><InventoryList /></PermRoute>} />
        <Route path="factures" element={<PermRoute perm="factures"><InvoicesList /></PermRoute>} />
        <Route path="factures/:id" element={<PermRoute perm="factures"><InvoiceDetail /></PermRoute>} />
        <Route path="tickets" element={<PermRoute perm="tickets"><TicketsList /></PermRoute>} />
        <Route path="tickets/:id" element={<PermRoute perm="tickets"><TicketDetail /></PermRoute>} />
        <Route path="documents" element={<PermRoute perm="documents"><DocumentsList /></PermRoute>} />
        <Route path="transactions" element={<PermRoute perm="transactions"><TransactionsList /></PermRoute>} />
        <Route path="admin" element={<AdminRoute><AdminUsers /></AdminRoute>} />
        <Route path="settings" element={<AdminRoute><Settings /></AdminRoute>} />
      </Route>
    </Routes>
  )
}
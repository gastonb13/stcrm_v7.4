import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import { formatDateTime, formatMoney, getStatutLabel } from "../../utils/helpers"
export default function TransactionsList() {
  const [transactions, setTransactions] = useState([])
  const [clients, setClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [clientFilter, setClientFilter] = useState("")
  const fetchTransactions = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: 20 }
      if (clientFilter) params.client_id = clientFilter
      const { data } = await API.get("/transactions/", { params })
      setTransactions(data.results); setTotal(data.total)
    } finally { setLoading(false) }
  }, [page, clientFilter])
  useEffect(() => { fetchTransactions() }, [fetchTransactions])
  useEffect(() => { API.get("/clients/", { params: { page_size: 100 } }).then(({ data }) => setClients(data.results)) }, [])
  const clientName = (id) => { const c = clients.find((c) => c.id === id); return c ? (c.type === "pos" ? c.nom_pos : ((c.prenom || "") + " " + (c.nom || "")).trim()) : "#" + id }
  const typeBadge = (type) => { if (type.includes("paiement")) return "success"; if (type.includes("facture")) return "info"; if (type.includes("ticket")) return "warning"; return "gray" }
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div><h1 className="text-2xl font-bold text-gray-900 dark:text-white">Transactions</h1><p className="text-gray-500 mt-1">{total} transaction(s)</p></div>
      </div>
      <select value={clientFilter} onChange={(e) => setClientFilter(e.target.value)} className="input w-auto min-w-[200px]">
        <option value="">Tous les clients</option>
        {clients.map((c) => <option key={c.id} value={c.id}>{c.type === "pos" ? c.nom_pos : ((c.prenom || "") + " " + (c.nom || "")).trim()}</option>)}
      </select>
      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead><tr><th>Type</th><th>Client</th><th>Description</th><th>Montant</th><th>Date</th></tr></thead>
          <tbody>
            {loading ? <tr><td colSpan={5} className="text-center py-8 text-gray-400">Chargement...</td></tr>
              : transactions.length === 0 ? <tr><td colSpan={5} className="text-center py-8 text-gray-400">Aucune transaction</td></tr>
              : transactions.map((t) => (
                <tr key={t.id}>
                  <td><Badge statut={t.type} variant={typeBadge(t.type)} label={getStatutLabel(t.type)} /></td>
                  <td>{clientName(t.client_id)}</td>
                  <td className="text-gray-600 dark:text-gray-400 text-sm max-w-xs truncate">{t.description}</td>
                  <td className={t.montant ? "font-medium text-green-600" : "text-gray-400"}>{t.montant ? formatMoney(t.montant) : "—"}</td>
                  <td className="text-gray-500 text-sm">{formatDateTime(t.created_at)}</td>
                </tr>
              ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800"><Pagination page={page} pageSize={20} total={total} onPageChange={setPage} /></div>
      </div>
    </div>
  )
}
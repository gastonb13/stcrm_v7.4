import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDateTime, formatMoney, getStatutLabel } from "../../utils/helpers"

export default function TransactionsList() {
  const [transactions, setTransactions] = useState([])
  const [clients, setClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [clientFilter, setClientFilter] = useState("")
  const [typeFilter, setTypeFilter] = useState("")
  const [selected, setSelected] = useState(null)

  const fetchTransactions = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: 20 }
      if (clientFilter) params.client_id = clientFilter
      if (typeFilter) params.type = typeFilter
      const { data } = await API.get("/transactions/", { params })
      setTransactions(data.results)
      setTotal(data.total)
    } finally { setLoading(false) }
  }, [page, clientFilter, typeFilter])

  useEffect(() => { fetchTransactions() }, [fetchTransactions])
  useEffect(() => {
    API.get("/clients/", { params: { page_size: 100 } }).then(({ data }) => setClients(data.results))
  }, [])
  useEffect(() => { setPage(1) }, [clientFilter, typeFilter])

  const clientName = (id) => {
    const c = clients.find((c) => c.id === id)
    return c ? (c.type === "pos" ? c.nom_pos : ((c.prenom || "") + " " + (c.nom || "")).trim()) : "#" + id
  }

  const typeBadge = (type) => {
    if (type?.includes("paiement")) return "success"
    if (type?.includes("facture")) return "info"
    if (type?.includes("ticket")) return "warning"
    if (type?.includes("document")) return "gray"
    return "gray"
  }

  const TYPES = [
    "facture_creee", "facture_modifiee", "facture_annulee",
    "paiement_recu", "paiement_supprime",
    "ticket_ouvert", "ticket_resolu", "ticket_ferme",
    "document_ajoute", "document_supprime",
    "serie_transferee", "serie_injectee",
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Transactions</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{total} transaction(s)</p>
        </div>
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <select value={clientFilter} onChange={(e) => setClientFilter(e.target.value)} className="input w-auto min-w-[200px]">
          <option value="">Tous les clients</option>
          {clients.map((c) => <option key={c.id} value={c.id}>{c.type === "pos" ? c.nom_pos : ((c.prenom || "") + " " + (c.nom || "")).trim()}</option>)}
        </select>
        <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="input w-auto min-w-[200px]">
          <option value="">Tous les types</option>
          {TYPES.map((t) => <option key={t} value={t}>{getStatutLabel(t)}</option>)}
        </select>
      </div>

      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead>
            <tr><th>Type</th><th>Client</th><th>Description</th><th>Montant</th><th>Date</th></tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={5} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
            ) : transactions.length === 0 ? (
              <tr><td colSpan={5} className="text-center py-12 text-gray-400">
                <div className="flex flex-col items-center gap-2"><span className="text-3xl">📋</span><p>Aucune transaction</p></div>
              </td></tr>
            ) : transactions.map((t) => (
              <tr key={t.id} onClick={() => setSelected(t)} className="cursor-pointer">
                <td><Badge statut={t.type} variant={typeBadge(t.type)} label={getStatutLabel(t.type)} /></td>
                <td className="text-gray-600 dark:text-gray-400">{clientName(t.client_id)}</td>
                <td className="text-gray-600 dark:text-gray-400 text-sm max-w-xs truncate">{t.description}</td>
                <td className={t.montant ? "font-medium text-green-600" : "text-gray-400"}>{t.montant ? formatMoney(t.montant) : "—"}</td>
                <td className="text-gray-500 text-sm">{formatDateTime(t.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
        </div>
      </div>

      {/* DETAIL MODAL */}
      <Modal isOpen={!!selected} onClose={() => setSelected(null)} title={"Transaction #" + selected?.id} size="sm">
        {selected && (
          <div className="space-y-3">
            <div className="flex justify-center mb-4">
              <Badge statut={selected.type} variant={typeBadge(selected.type)} label={getStatutLabel(selected.type)} />
            </div>
            {[
              { label: "ID", value: "#" + selected.id },
              { label: "Type", value: getStatutLabel(selected.type) },
              { label: "Client", value: clientName(selected.client_id) },
              { label: "Description", value: selected.description },
              { label: "Montant", value: selected.montant ? formatMoney(selected.montant) : null },
              { label: "Reference", value: selected.reference_type ? selected.reference_type + " #" + selected.reference_id : null },
              { label: "Date", value: formatDateTime(selected.created_at) },
            ].filter((i) => i.value).map(({ label, value }) => (
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-gray-900 dark:text-white text-right max-w-xs">{value}</span>
              </div>
            ))}
          </div>
        )}
      </Modal>
    </div>
  )
}
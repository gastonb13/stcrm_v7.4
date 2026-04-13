import { useEffect, useState, useCallback } from "react"
import { useNavigate } from "react-router-dom"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate, getStatutBadge } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"

const emptyForm = {
  client_id: "", titre: "", description: "", priorite: "normale",
  date_ouverture: new Date().toISOString().split("T")[0]
}

export default function TicketsList() {
  const navigate = useNavigate()
  const [tickets, setTickets] = useState([])
  const [clients, setClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const [statutFilter, setStatutFilter] = useState("")
  const [prioriteFilter, setPrioriteFilter] = useState("")
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [saving, setSaving] = useState(false)

  const fetchTickets = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: 20 }
      if (search) params.search = search
      if (statutFilter) params.statut = statutFilter
      if (prioriteFilter) params.priorite = prioriteFilter
      const { data } = await API.get("/tickets/", { params })
      setTickets(data.results)
      setTotal(data.total)
    } finally { setLoading(false) }
  }, [page, search, statutFilter, prioriteFilter])

  useEffect(() => { fetchTickets() }, [fetchTickets])
  useEffect(() => {
    API.get("/clients/", { params: { page_size: 100 } }).then(({ data }) => setClients(data.results))
  }, [])
  useEffect(() => { setPage(1) }, [search, statutFilter, prioriteFilter])

  useEffect(() => {
    sidebarEvents.on("new-ticket", () => { setForm(emptyForm); setModalOpen(true) })
  }, [])

  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const s = params.get("statut")
    const p = params.get("priorite")
    if (s) setStatutFilter(s)
    if (p) setPrioriteFilter(p)
  }, [])

  const handleSave = async () => {
    setSaving(true)
    try {
      await API.post("/tickets/", { ...form, client_id: parseInt(form.client_id) })
      setModalOpen(false)
      setForm(emptyForm)
      fetchTickets()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") }
    finally { setSaving(false) }
  }

  const prioriteBadge = (p) => ({ urgente: "danger", haute: "warning", normale: "info", faible: "gray" }[p] || "gray")
  const clientName = (id) => {
    const c = clients.find((c) => c.id === id)
    return c ? (c.type === "pos" ? c.nom_pos : `${c.prenom || ""} ${c.nom || ""}`.trim()) : `#${id}`
  }

  const prioriteColor = (p) => ({
    urgente: "bg-red-50 dark:bg-red-900/20 border-l-red-500",
    haute: "bg-orange-50 dark:bg-orange-900/20 border-l-orange-500",
    normale: "bg-white dark:bg-gray-900 border-l-blue-400",
    faible: "bg-gray-50 dark:bg-gray-800 border-l-gray-300",
  }[p] || "")

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Tickets</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{total} ticket(s)</p>
        </div>
        <button onClick={() => { setForm(emptyForm); setModalOpen(true) }} className="btn-primary">+ Nouveau Ticket</button>
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Rechercher par titre, numero..." /></div>
        <select value={statutFilter} onChange={(e) => setStatutFilter(e.target.value)} className="input w-auto min-w-[140px]">
          <option value="">Tous statuts</option>
          <option value="ouvert">Ouvert</option>
          <option value="en_cours">En cours</option>
          <option value="resolu">Resolu</option>
          <option value="ferme">Ferme</option>
        </select>
        <select value={prioriteFilter} onChange={(e) => setPrioriteFilter(e.target.value)} className="input w-auto min-w-[140px]">
          <option value="">Toutes priorites</option>
          <option value="urgente">Urgente</option>
          <option value="haute">Haute</option>
          <option value="normale">Normale</option>
          <option value="faible">Faible</option>
        </select>
      </div>

      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead>
            <tr>
              <th>Numero</th>
              <th>Titre</th>
              <th>Client</th>
              <th>Priorite</th>
              <th>Statut</th>
              <th>Date ouverture</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={6} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
            ) : tickets.length === 0 ? (
              <tr><td colSpan={6} className="text-center py-12 text-gray-400">
                <div className="flex flex-col items-center gap-2">
                  <span className="text-3xl">🎫</span>
                  <p>Aucun ticket</p>
                  <button onClick={() => { setForm(emptyForm); setModalOpen(true) }} className="btn-primary text-sm mt-2">Creer le premier ticket</button>
                </div>
              </td></tr>
            ) : tickets.map((t) => (
              <tr key={t.id} onClick={() => navigate(`/tickets/${t.id}`)} className={"cursor-pointer border-l-4 " + prioriteColor(t.priorite)}>
                <td className="font-medium text-blue-600 dark:text-blue-400">{t.numero}</td>
                <td className="font-medium text-gray-900 dark:text-white">{t.titre}</td>
                <td className="text-gray-600 dark:text-gray-400">{clientName(t.client_id)}</td>
                <td><Badge statut={t.priorite} variant={prioriteBadge(t.priorite)} /></td>
                <td><Badge statut={t.statut} variant={getStatutBadge(t.statut)} /></td>
                <td className="text-gray-500">{formatDate(t.date_ouverture)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
        </div>
      </div>

      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)} title="Nouveau ticket" size="lg">
        <div className="space-y-4">
          <div>
            <label className="label">Client *</label>
            <select className="input" value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })}>
              <option value="">Selectionner un client</option>
              {clients.map((c) => (
                <option key={c.id} value={c.id}>{c.type === "pos" ? c.nom_pos : `${c.prenom || ""} ${c.nom || ""}`.trim()}</option>
              ))}
            </select>
          </div>
          <div><label className="label">Titre *</label><input className="input" value={form.titre} onChange={(e) => setForm({ ...form, titre: e.target.value })} placeholder="Sujet du ticket" /></div>
          <div><label className="label">Description</label><textarea className="input" rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Details du probleme..." /></div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Priorite</label>
              <select className="input" value={form.priorite} onChange={(e) => setForm({ ...form, priorite: e.target.value })}>
                <option value="faible">Faible</option>
                <option value="normale">Normale</option>
                <option value="haute">Haute</option>
                <option value="urgente">Urgente</option>
              </select>
            </div>
            <div><label className="label">Date ouverture</label><input className="input" type="date" value={form.date_ouverture} onChange={(e) => setForm({ ...form, date_ouverture: e.target.value })} /></div>
          </div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSave} disabled={saving || !form.client_id || !form.titre} className="btn-primary min-w-[120px]">
              {saving ? "Enregistrement..." : "Creer"}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
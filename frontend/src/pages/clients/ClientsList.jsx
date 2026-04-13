import { useEffect, useState, useCallback } from "react"
import { useNavigate } from "react-router-dom"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate } from "../../utils/helpers"
const emptyForm = { type: "particulier", nom: "", prenom: "", code_pos: "", nom_pos: "", telephone: "", email: "", zone: "", secteur: "", adresse: "", responsable: "", cin_responsable: "", rne: "", matricule_fiscale: "", date_creation: "", date_suspension: "" }
export default function ClientsList() {
  const navigate = useNavigate()
  const [clients, setClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const [typeFilter, setTypeFilter] = useState("")
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [editClient, setEditClient] = useState(null)
  const [form, setForm] = useState(emptyForm)
  const [saving, setSaving] = useState(false)
  const fetchClients = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: 20 }
      if (search) params.search = search
      if (typeFilter) params.type = typeFilter
      const { data } = await API.get("/clients/", { params })
      setClients(data.results); setTotal(data.total)
    } finally { setLoading(false) }
  }, [page, search, typeFilter])
  useEffect(() => { fetchClients() }, [fetchClients])
  useEffect(() => { setPage(1) }, [search, typeFilter])
  const openCreate = () => { setEditClient(null); setForm(emptyForm); setModalOpen(true) }
  const openEdit = (c, e) => {
    e.stopPropagation(); setEditClient(c)
    setForm({ type: c.type, nom: c.nom || "", prenom: c.prenom || "", code_pos: c.code_pos || "", nom_pos: c.nom_pos || "", telephone: c.telephone || "", email: c.email || "", zone: c.zone || "", secteur: c.secteur || "", adresse: c.adresse || "", responsable: c.responsable || "", cin_responsable: c.cin_responsable || "", rne: c.rne || "", matricule_fiscale: c.matricule_fiscale || "", date_creation: c.date_creation || "", date_suspension: c.date_suspension || "" })
    setModalOpen(true)
  }
  const handleSave = async () => {
    setSaving(true)
    try {
      const payload = { ...form }
      if (!payload.date_creation) delete payload.date_creation
      if (!payload.date_suspension) delete payload.date_suspension
      if (editClient) await API.put("/clients/" + editClient.id, payload)
      else await API.post("/clients/", payload)
      setModalOpen(false); fetchClients()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") }
    finally { setSaving(false) }
  }
  const handleDelete = async (id, e) => {
    e.stopPropagation()
    if (!window.confirm("Supprimer ce client ?")) return
    await API.delete("/clients/" + id); fetchClients()
  }
  const clientName = (c) => c.type === "pos" ? (c.nom_pos || "POS") : ((c.prenom || "") + " " + (c.nom || "")).trim() || "—"
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div><h1 className="text-2xl font-bold text-gray-900 dark:text-white">Clients</h1><p className="text-gray-500 mt-1">{total} client(s)</p></div>
        <button onClick={openCreate} className="btn-primary">+ Nouveau Client</button>
      </div>
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Rechercher..." /></div>
        <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="input w-auto min-w-[150px]">
          <option value="">Tous les types</option>
          <option value="particulier">Particulier</option>
          <option value="pos">POS</option>
        </select>
      </div>
      <div className="card p-0 overflow-hidden">
        <div className="table-container">
          <table className="table">
            <thead><tr><th>Client</th><th>Type</th><th>Telephone</th><th>Zone</th><th>Date creation</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={6} className="text-center py-12 text-gray-400">Chargement...</td></tr>
                : clients.length === 0 ? <tr><td colSpan={6} className="text-center py-12 text-gray-400">Aucun client</td></tr>
                : clients.map((c) => (
                  <tr key={c.id} onClick={() => navigate("/clients/" + c.id)} className="cursor-pointer">
                    <td><div className="font-medium text-gray-900 dark:text-white">{clientName(c)}</div>{c.email && <div className="text-xs text-gray-400">{c.email}</div>}</td>
                    <td><Badge statut={c.type} variant={c.type === "pos" ? "info" : "gray"} /></td>
                    <td className="text-gray-600 dark:text-gray-400">{c.telephone || "—"}</td>
                    <td className="text-gray-600 dark:text-gray-400">{[c.zone, c.secteur].filter(Boolean).join(" / ") || "—"}</td>
                    <td className="text-gray-600 dark:text-gray-400">{formatDate(c.date_creation)}</td>
                    <td>
                      <div className="flex gap-2" onClick={(e) => e.stopPropagation()}>
                        <button onClick={(e) => openEdit(c, e)} className="btn-secondary px-3 py-1.5 text-xs">Modifier</button>
                        <button onClick={(e) => handleDelete(c.id, e)} className="btn-danger px-3 py-1.5 text-xs">Supprimer</button>
                      </div>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
        </div>
      </div>
      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)} title={editClient ? "Modifier le client" : "Nouveau client"} size="lg">
        <div className="space-y-4">
          <div><label className="label">Type</label><select className="input" value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}><option value="particulier">Particulier</option><option value="pos">POS</option></select></div>
          {form.type === "pos" ? (
            <div className="grid grid-cols-2 gap-4">
              <div><label className="label">Code POS</label><input className="input" value={form.code_pos} onChange={(e) => setForm({ ...form, code_pos: e.target.value })} /></div>
              <div><label className="label">Nom POS</label><input className="input" value={form.nom_pos} onChange={(e) => setForm({ ...form, nom_pos: e.target.value })} /></div>
            </div>
          ) : (
            <div className="grid grid-cols-2 gap-4">
              <div><label className="label">Prenom</label><input className="input" value={form.prenom} onChange={(e) => setForm({ ...form, prenom: e.target.value })} /></div>
              <div><label className="label">Nom</label><input className="input" value={form.nom} onChange={(e) => setForm({ ...form, nom: e.target.value })} /></div>
            </div>
          )}
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Telephone</label><input className="input" value={form.telephone} onChange={(e) => setForm({ ...form, telephone: e.target.value })} /></div>
            <div><label className="label">Email</label><input className="input" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Zone</label><input className="input" value={form.zone} onChange={(e) => setForm({ ...form, zone: e.target.value })} /></div>
            <div><label className="label">Secteur</label><input className="input" value={form.secteur} onChange={(e) => setForm({ ...form, secteur: e.target.value })} /></div>
          </div>
          <div><label className="label">Adresse</label><input className="input" value={form.adresse} onChange={(e) => setForm({ ...form, adresse: e.target.value })} /></div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Responsable</label><input className="input" value={form.responsable} onChange={(e) => setForm({ ...form, responsable: e.target.value })} /></div>
            <div><label className="label">CIN</label><input className="input" value={form.cin_responsable} onChange={(e) => setForm({ ...form, cin_responsable: e.target.value })} /></div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">RNE</label><input className="input" value={form.rne} onChange={(e) => setForm({ ...form, rne: e.target.value })} /></div>
            <div><label className="label">Matricule Fiscale</label><input className="input" value={form.matricule_fiscale} onChange={(e) => setForm({ ...form, matricule_fiscale: e.target.value })} /></div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Date creation</label><input className="input" type="date" value={form.date_creation} onChange={(e) => setForm({ ...form, date_creation: e.target.value })} /></div>
            <div><label className="label">Date suspension</label><input className="input" type="date" value={form.date_suspension} onChange={(e) => setForm({ ...form, date_suspension: e.target.value })} /></div>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSave} disabled={saving} className="btn-primary">{saving ? "Enregistrement..." : editClient ? "Modifier" : "Creer"}</button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
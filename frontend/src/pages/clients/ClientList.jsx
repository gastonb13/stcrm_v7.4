import { useEffect, useState, useCallback } from "react"
import { useNavigate } from "react-router-dom"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"

const emptyForm = {
  type: "particulier",
  nom: "", prenom: "", code_pos: "", nom_pos: "",
  telephone: "", email: "", zone: "", secteur: "",
  adresse: "", responsable: "", cin_responsable: "",
  rne: "", matricule_fiscale: "",
  date_creation: "", date_suspension: "",
}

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
  const searchRef = { current: null }

  const fetchClients = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: 20 }
      if (search) params.search = search
      if (typeFilter) params.type = typeFilter
      const { data } = await API.get("/clients/", { params })
      setClients(data.results)
      setTotal(data.total)
    } finally {
      setLoading(false)
    }
  }, [page, search, typeFilter])

  useEffect(() => { fetchClients() }, [fetchClients])
  useEffect(() => { setPage(1) }, [search, typeFilter])

  useEffect(() => {
    sidebarEvents.on("new-client", () => openCreate())
    sidebarEvents.on("search-client", () => {
      const input = document.querySelector("input[placeholder*='Rechercher']")
      if (input) input.focus()
    })
  }, [])

  const openCreate = () => {
    setEditClient(null)
    setForm(emptyForm)
    setModalOpen(true)
  }

  const openEdit = (client, e) => {
    e.stopPropagation()
    setEditClient(client)
    setForm({
      type: client.type,
      nom: client.nom || "",
      prenom: client.prenom || "",
      code_pos: client.code_pos || "",
      nom_pos: client.nom_pos || "",
      telephone: client.telephone || "",
      email: client.email || "",
      zone: client.zone || "",
      secteur: client.secteur || "",
      adresse: client.adresse || "",
      responsable: client.responsable || "",
      cin_responsable: client.cin_responsable || "",
      rne: client.rne || "",
      matricule_fiscale: client.matricule_fiscale || "",
      date_creation: client.date_creation || "",
      date_suspension: client.date_suspension || "",
    })
    setModalOpen(true)
  }

  const handleSave = async () => {
    setSaving(true)
    try {
      const payload = { ...form }
      if (!payload.date_creation) delete payload.date_creation
      if (!payload.date_suspension) delete payload.date_suspension
      if (editClient) {
        await API.put(`/clients/${editClient.id}`, payload)
      } else {
        await API.post("/clients/", payload)
      }
      setModalOpen(false)
      fetchClients()
    } catch (err) {
      alert(err.response?.data?.detail || "Erreur lors de la sauvegarde")
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (id, e) => {
    e.stopPropagation()
    if (!window.confirm("Supprimer ce client ?")) return
    await API.delete(`/clients/${id}`)
    fetchClients()
  }

  const clientName = (c) =>
    c.type === "pos"
      ? c.nom_pos || "POS"
      : `${c.prenom || ""} ${c.nom || ""}`.trim() || "—"

  const isPos = form.type === "pos"

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Clients</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{total} client(s) au total</p>
        </div>
        <button onClick={openCreate} className="btn-primary">+ Nouveau Client</button>
      </div>

      {/* Filtres */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1">
          <SearchBar
            value={search}
            onChange={setSearch}
            placeholder="Rechercher par nom, téléphone, code POS..."
          />
        </div>
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="input w-auto min-w-[150px]"
        >
          <option value="">Tous les types</option>
          <option value="particulier">Particulier</option>
          <option value="pos">POS</option>
        </select>
      </div>

      {/* Table */}
      <div className="card p-0 overflow-hidden">
        <div className="table-container">
          <table className="table">
            <thead>
              <tr>
                <th>Client</th>
                <th>Type</th>
                <th>Téléphone</th>
                <th>Zone / Secteur</th>
                <th>Date création</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={6} className="text-center py-12">
                    <div className="flex items-center justify-center">
                      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" />
                    </div>
                  </td>
                </tr>
              ) : clients.length === 0 ? (
                <tr>
                  <td colSpan={6} className="text-center py-12 text-gray-400">
                    <div className="flex flex-col items-center gap-2">
                      <span className="text-3xl">👥</span>
                      <p>Aucun client trouvé</p>
                      <button onClick={openCreate} className="btn-primary text-sm mt-2">
                        Créer le premier client
                      </button>
                    </div>
                  </td>
                </tr>
              ) : (
                clients.map((c) => (
                  <tr
                    key={c.id}
                    onClick={() => navigate(`/clients/${c.id}`)}
                    className="cursor-pointer"
                  >
                    <td>
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-full bg-blue-100 dark:bg-blue-900/30 flex items-center justify-center flex-shrink-0">
                          <span className="text-xs font-bold text-blue-700 dark:text-blue-300">
                            {clientName(c).charAt(0).toUpperCase()}
                          </span>
                        </div>
                        <div>
                          <div className="font-medium text-gray-900 dark:text-white">
                            {clientName(c)}
                          </div>
                          {c.type === "pos" && c.code_pos && (
                            <div className="text-xs text-gray-400">Code: {c.code_pos}</div>
                          )}
                          {c.email && (
                            <div className="text-xs text-gray-400">{c.email}</div>
                          )}
                        </div>
                      </div>
                    </td>
                    <td>
                      <Badge
                        statut={c.type}
                        variant={c.type === "pos" ? "info" : "gray"}
                        label={c.type === "pos" ? "POS" : "Particulier"}
                      />
                    </td>
                    <td className="text-gray-600 dark:text-gray-400">
                      {c.telephone || "—"}
                    </td>
                    <td className="text-gray-600 dark:text-gray-400">
                      {[c.zone, c.secteur].filter(Boolean).join(" / ") || "—"}
                    </td>
                    <td className="text-gray-600 dark:text-gray-400">
                      {formatDate(c.date_creation)}
                    </td>
                    <td>
                      <div className="flex gap-2" onClick={(e) => e.stopPropagation()}>
                        <button
                          onClick={(e) => openEdit(c, e)}
                          className="btn-secondary px-3 py-1.5 text-xs"
                        >
                          Modifier
                        </button>
                        <button
                          onClick={(e) => handleDelete(c.id, e)}
                          className="btn-danger px-3 py-1.5 text-xs"
                        >
                          Supprimer
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
        </div>
      </div>

      {/* Modal */}
      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editClient ? "Modifier le client" : "Nouveau client"}
        size="lg"
      >
        <div className="space-y-4">

          {/* Type */}
          <div>
            <label className="label">Type de client</label>
            <div className="flex gap-3">
              <label className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer flex-1 transition-colors " + (!isPos ? "border-blue-300 dark:border-blue-700 bg-blue-50 dark:bg-blue-900/20" : "border-gray-200 dark:border-gray-700")}>
                <input
                  type="radio"
                  checked={!isPos}
                  onChange={() => setForm({ ...form, type: "particulier" })}
                  className="w-4 h-4 accent-blue-600"
                />
                <div>
                  <p className="text-sm font-medium text-gray-800 dark:text-gray-200">Particulier</p>
                </div>
              </label>
              <label className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer flex-1 transition-colors " + (isPos ? "border-blue-300 dark:border-blue-700 bg-blue-50 dark:bg-blue-900/20" : "border-gray-200 dark:border-gray-700")}>
                <input
                  type="radio"
                  checked={isPos}
                  onChange={() => setForm({ ...form, type: "pos" })}
                  className="w-4 h-4 accent-blue-600"
                />
                <div>
                  <p className="text-sm font-medium text-gray-800 dark:text-gray-200">Point de vente (POS)</p>
                </div>
              </label>
            </div>
          </div>

          {/* Nom */}
          {isPos ? (
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">Code POS</label>
                <input
                  className="input"
                  value={form.code_pos}
                  onChange={(e) => setForm({ ...form, code_pos: e.target.value })}
                  placeholder="EX-001"
                />
              </div>
              <div>
                <label className="label">Nom POS *</label>
                <input
                  className="input"
                  value={form.nom_pos}
                  onChange={(e) => setForm({ ...form, nom_pos: e.target.value })}
                  placeholder="Nom du point de vente"
                />
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">Prénom</label>
                <input
                  className="input"
                  value={form.prenom}
                  onChange={(e) => setForm({ ...form, prenom: e.target.value })}
                />
              </div>
              <div>
                <label className="label">Nom</label>
                <input
                  className="input"
                  value={form.nom}
                  onChange={(e) => setForm({ ...form, nom: e.target.value })}
                />
              </div>
            </div>
          )}

          {/* Contact */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Téléphone</label>
              <input
                className="input"
                value={form.telephone}
                onChange={(e) => setForm({ ...form, telephone: e.target.value })}
                placeholder="+216 XX XXX XXX"
              />
            </div>
            <div>
              <label className="label">Email</label>
              <input
                className="input"
                type="email"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
              />
            </div>
          </div>

          {/* Localisation */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Zone</label>
              <input
                className="input"
                value={form.zone}
                onChange={(e) => setForm({ ...form, zone: e.target.value })}
              />
            </div>
            <div>
              <label className="label">Secteur</label>
              <input
                className="input"
                value={form.secteur}
                onChange={(e) => setForm({ ...form, secteur: e.target.value })}
              />
            </div>
          </div>

          <div>
            <label className="label">Adresse</label>
            <input
              className="input"
              value={form.adresse}
              onChange={(e) => setForm({ ...form, adresse: e.target.value })}
            />
          </div>

          {/* Responsable */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Responsable</label>
              <input
                className="input"
                value={form.responsable}
                onChange={(e) => setForm({ ...form, responsable: e.target.value })}
              />
            </div>
            <div>
              <label className="label">CIN Responsable</label>
              <input
                className="input"
                value={form.cin_responsable}
                onChange={(e) => setForm({ ...form, cin_responsable: e.target.value })}
              />
            </div>
          </div>

          {/* Fiscal */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">RNE</label>
              <input
                className="input"
                value={form.rne}
                onChange={(e) => setForm({ ...form, rne: e.target.value })}
              />
            </div>
            <div>
              <label className="label">Matricule Fiscale</label>
              <input
                className="input"
                value={form.matricule_fiscale}
                onChange={(e) => setForm({ ...form, matricule_fiscale: e.target.value })}
              />
            </div>
          </div>

          {/* Dates */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Date de création</label>
              <input
                className="input"
                type="date"
                value={form.date_creation}
                onChange={(e) => setForm({ ...form, date_creation: e.target.value })}
              />
            </div>
            <div>
              <label className="label">Date de suspension</label>
              <input
                className="input"
                type="date"
                value={form.date_suspension}
                onChange={(e) => setForm({ ...form, date_suspension: e.target.value })}
              />
            </div>
          </div>

          {/* Actions */}
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">
              Annuler
            </button>
            <button
              onClick={handleSave}
              disabled={saving}
              className="btn-primary min-w-[120px]"
            >
              {saving ? "Enregistrement..." : editClient ? "Modifier" : "Créer"}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
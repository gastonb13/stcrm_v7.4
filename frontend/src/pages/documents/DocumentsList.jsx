import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDateTime } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"

export default function DocumentsList() {
  const [documents, setDocuments] = useState([])
  const [clients, setClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [clientFilter, setClientFilter] = useState("")
  const [typeFilter, setTypeFilter] = useState("")
  const [form, setForm] = useState({ client_id: "", nom: "", type: "autre", notes: "" })
  const [fichier, setFichier] = useState(null)
  const [saving, setSaving] = useState(false)

  const fetchDocuments = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: 20 }
      if (clientFilter) params.client_id = clientFilter
      if (typeFilter) params.type = typeFilter
      const { data } = await API.get("/documents/", { params })
      setDocuments(data.results)
      setTotal(data.total)
    } finally { setLoading(false) }
  }, [page, clientFilter, typeFilter])

  useEffect(() => { fetchDocuments() }, [fetchDocuments])
  useEffect(() => {
    API.get("/clients/", { params: { page_size: 100 } }).then(({ data }) => setClients(data.results))
  }, [])

  useEffect(() => {
    sidebarEvents.on("new-document", () => {
      setForm({ client_id: "", nom: "", type: "autre", notes: "" })
      setFichier(null)
      setModalOpen(true)
    })
  }, [])

  const handleUpload = async () => {
    if (!fichier || !form.client_id || !form.nom) return
    setSaving(true)
    try {
      const fd = new FormData()
      fd.append("client_id", form.client_id)
      fd.append("nom", form.nom)
      fd.append("type", form.type)
      fd.append("notes", form.notes || "")
      fd.append("fichier", fichier)
      await API.post("/documents/", fd, { headers: { "Content-Type": "multipart/form-data" } })
      setModalOpen(false)
      setForm({ client_id: "", nom: "", type: "autre", notes: "" })
      setFichier(null)
      fetchDocuments()
    } catch (err) { alert(err.response?.data?.detail || "Erreur upload") }
    finally { setSaving(false) }
  }

  const handleDelete = async (id) => {
    if (!window.confirm("Supprimer ce document ?")) return
    await API.delete(`/documents/${id}`)
    fetchDocuments()
  }

  const clientName = (id) => {
    const c = clients.find((c) => c.id === id)
    return c ? (c.type === "pos" ? c.nom_pos : `${c.prenom || ""} ${c.nom || ""}`.trim()) : `#${id}`
  }

  const fileIcon = (type) => ({ pdf: "PDF", cin: "ID", rne: "RNE", contrat: "CTR", facture: "FAC" }[type] || "DOC")
  const fileColor = (type) => ({ pdf: "bg-red-100 dark:bg-red-900/30 text-red-700", cin: "bg-blue-100 dark:bg-blue-900/30 text-blue-700", rne: "bg-green-100 dark:bg-green-900/30 text-green-700", contrat: "bg-purple-100 dark:bg-purple-900/30 text-purple-700", facture: "bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700" }[type] || "bg-gray-100 dark:bg-gray-800 text-gray-700")

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Documents</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{total} document(s)</p>
        </div>
        <button onClick={() => { setForm({ client_id: "", nom: "", type: "autre", notes: "" }); setFichier(null); setModalOpen(true) }} className="btn-primary">+ Uploader</button>
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <select value={clientFilter} onChange={(e) => setClientFilter(e.target.value)} className="input w-auto min-w-[200px]">
          <option value="">Tous les clients</option>
          {clients.map((c) => <option key={c.id} value={c.id}>{c.type === "pos" ? c.nom_pos : `${c.prenom || ""} ${c.nom || ""}`.trim()}</option>)}
        </select>
        <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="input w-auto min-w-[150px]">
          <option value="">Tous types</option>
          <option value="contrat">Contrat</option>
          <option value="cin">CIN</option>
          <option value="rne">RNE</option>
          <option value="facture">Facture</option>
          <option value="autre">Autre</option>
        </select>
      </div>

      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead>
            <tr>
              <th>Document</th>
              <th>Client</th>
              <th>Type</th>
              <th>Taille</th>
              <th>Date upload</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={6} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
            ) : documents.length === 0 ? (
              <tr><td colSpan={6} className="text-center py-12 text-gray-400">
                <div className="flex flex-col items-center gap-2">
                  <span className="text-3xl">📁</span>
                  <p>Aucun document</p>
                  <button onClick={() => setModalOpen(true)} className="btn-primary text-sm mt-2">Uploader le premier document</button>
                </div>
              </td></tr>
            ) : documents.map((d) => (
              <tr key={d.id}>
                <td>
                  <div className="flex items-center gap-3">
                    <div className={"w-10 h-10 rounded-xl flex items-center justify-center text-xs font-bold flex-shrink-0 " + fileColor(d.type)}>
                      {fileIcon(d.type)}
                    </div>
                    <div>
                      <div className="font-medium text-gray-900 dark:text-white">{d.nom}</div>
                      <div className="text-xs text-gray-400">{d.fichier_nom_original}</div>
                    </div>
                  </div>
                </td>
                <td className="text-gray-600 dark:text-gray-400">{clientName(d.client_id)}</td>
                <td><Badge statut={d.type} variant="info" /></td>
                <td className="text-gray-500 text-sm">{d.fichier_taille ? `${(d.fichier_taille / 1024).toFixed(1)} KB` : "—"}</td>
                <td className="text-gray-500 text-sm">{formatDateTime(d.created_at)}</td>
                <td>
                  <div className="flex gap-2">
                    <a href={`http://127.0.0.1:8800/documents/${d.id}/telecharger`} target="_blank" rel="noreferrer" className="btn-secondary px-3 py-1.5 text-xs">Telecharger</a>
                    <button onClick={() => handleDelete(d.id)} className="btn-danger px-3 py-1.5 text-xs">Supprimer</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
        </div>
      </div>

      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)} title="Uploader un document">
        <div className="space-y-4">
          <div>
            <label className="label">Client *</label>
            <select className="input" value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })}>
              <option value="">Selectionner un client</option>
              {clients.map((c) => <option key={c.id} value={c.id}>{c.type === "pos" ? c.nom_pos : `${c.prenom || ""} ${c.nom || ""}`.trim()}</option>)}
            </select>
          </div>
          <div><label className="label">Nom du document *</label><input className="input" value={form.nom} onChange={(e) => setForm({ ...form, nom: e.target.value })} placeholder="Ex: Contrat 2024" /></div>
          <div>
            <label className="label">Type</label>
            <select className="input" value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}>
              <option value="contrat">Contrat</option>
              <option value="cin">CIN</option>
              <option value="rne">RNE</option>
              <option value="facture">Facture</option>
              <option value="autre">Autre</option>
            </select>
          </div>
          <div>
            <label className="label">Fichier * (PDF, JPG, PNG, DOC, DOCX)</label>
            <input type="file" accept=".pdf,.jpg,.jpeg,.png,.doc,.docx" onChange={(e) => setFichier(e.target.files[0])} className="input py-1.5" />
            {fichier && <p className="text-xs text-green-600 mt-1">Fichier selectionne : {fichier.name}</p>}
          </div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleUpload} disabled={saving || !form.client_id || !form.nom || !fichier} className="btn-primary min-w-[120px]">
              {saving ? "Upload en cours..." : "Uploader"}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
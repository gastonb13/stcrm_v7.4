import os

base = "frontend/src"
files = {}

files["pages/invoices/InvoicesList.jsx"] = '''
import { useEffect, useState, useCallback } from "react"
import { useNavigate } from "react-router-dom"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate, formatMoney, getStatutBadge } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"

const emptyForm = {
  type: "facture", client_id: "", date_emission: new Date().toISOString().split("T")[0],
  date_echeance: "", tva_taux: 19, notes: "",
  lignes: [{ designation: "", quantite: 1, prix_unitaire: 0 }]
}

export default function InvoicesList() {
  const navigate = useNavigate()
  const [invoices, setInvoices] = useState([])
  const [clients, setClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const [statutFilter, setStatutFilter] = useState("")
  const [typeFilter, setTypeFilter] = useState("")
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [saving, setSaving] = useState(false)

  const fetchInvoices = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: 20 }
      if (search) params.search = search
      if (statutFilter) params.statut = statutFilter
      if (typeFilter) params.type = typeFilter
      const { data } = await API.get("/factures/", { params })
      setInvoices(data.results)
      setTotal(data.total)
    } finally { setLoading(false) }
  }, [page, search, statutFilter, typeFilter])

  useEffect(() => { fetchInvoices() }, [fetchInvoices])
  useEffect(() => {
    API.get("/clients/", { params: { page_size: 100 } }).then(({ data }) => setClients(data.results))
  }, [])
  useEffect(() => { setPage(1) }, [search, statutFilter, typeFilter])

  useEffect(() => {
    sidebarEvents.on("new-facture", () => { setForm({ ...emptyForm, type: "facture" }); setModalOpen(true) })
    sidebarEvents.on("new-devis", () => { setForm({ ...emptyForm, type: "devis" }); setModalOpen(true) })
  }, [])

  // Check URL params for tab/type
  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const t = params.get("type")
    if (t) setTypeFilter(t)
  }, [])

  const addLigne = () => setForm({ ...form, lignes: [...form.lignes, { designation: "", quantite: 1, prix_unitaire: 0 }] })
  const removeLigne = (i) => setForm({ ...form, lignes: form.lignes.filter((_, idx) => idx !== i) })
  const updateLigne = (i, key, val) => {
    const lignes = [...form.lignes]
    lignes[i] = { ...lignes[i], [key]: val }
    setForm({ ...form, lignes })
  }

  const sousTotal = form.lignes.reduce((acc, l) => acc + (parseFloat(l.quantite) || 0) * (parseFloat(l.prix_unitaire) || 0), 0)
  const tva = sousTotal * (parseFloat(form.tva_taux) || 0) / 100
  const totalTTC = sousTotal + tva

  const handleSave = async () => {
    setSaving(true)
    try {
      const payload = {
        ...form,
        client_id: parseInt(form.client_id),
        tva_taux: parseFloat(form.tva_taux),
        lignes: form.lignes.map((l) => ({
          designation: l.designation,
          quantite: parseFloat(l.quantite),
          prix_unitaire: parseFloat(l.prix_unitaire),
        }))
      }
      if (!payload.date_echeance) delete payload.date_echeance
      await API.post("/factures/", payload)
      setModalOpen(false)
      setForm(emptyForm)
      fetchInvoices()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") }
    finally { setSaving(false) }
  }

  const clientName = (id) => {
    const c = clients.find((c) => c.id === id)
    return c ? (c.type === "pos" ? c.nom_pos : `${c.prenom || ""} ${c.nom || ""}`.trim()) : `Client #${id}`
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Factures</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{total} facture(s)</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => { setForm({ ...emptyForm, type: "devis" }); setModalOpen(true) }} className="btn-secondary">+ Devis</button>
          <button onClick={() => { setForm({ ...emptyForm, type: "facture" }); setModalOpen(true) }} className="btn-primary">+ Facture</button>
        </div>
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Rechercher par numero..." /></div>
        <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="input w-auto min-w-[130px]">
          <option value="">Tous types</option>
          <option value="facture">Factures</option>
          <option value="devis">Devis</option>
        </select>
        <select value={statutFilter} onChange={(e) => setStatutFilter(e.target.value)} className="input w-auto min-w-[160px]">
          <option value="">Tous les statuts</option>
          <option value="brouillon">Brouillon</option>
          <option value="envoyee">Envoyee</option>
          <option value="payee">Payee</option>
          <option value="partiellement_payee">Partiel</option>
          <option value="annulee">Annulee</option>
        </select>
      </div>

      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead>
            <tr>
              <th>Numero</th>
              <th>Client</th>
              <th>Type</th>
              <th>Statut</th>
              <th>Total TTC</th>
              <th>Solde restant</th>
              <th>Date</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={7} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
            ) : invoices.length === 0 ? (
              <tr><td colSpan={7} className="text-center py-12 text-gray-400">
                <div className="flex flex-col items-center gap-2">
                  <span className="text-3xl">🧾</span>
                  <p>Aucune facture</p>
                  <button onClick={() => { setForm(emptyForm); setModalOpen(true) }} className="btn-primary text-sm mt-2">Creer la premiere facture</button>
                </div>
              </td></tr>
            ) : invoices.map((inv) => (
              <tr key={inv.id} onClick={() => navigate(`/factures/${inv.id}`)} className="cursor-pointer">
                <td className="font-medium text-blue-600 dark:text-blue-400">{inv.numero}</td>
                <td className="font-medium text-gray-900 dark:text-white">{clientName(inv.client_id)}</td>
                <td><Badge statut={inv.type} variant="gray" /></td>
                <td><Badge statut={inv.statut} variant={getStatutBadge(inv.statut)} /></td>
                <td className="font-medium">{formatMoney(inv.total_ttc)}</td>
                <td className={inv.solde_restant > 0 ? "text-yellow-600 font-medium" : "text-green-600 font-medium"}>{formatMoney(inv.solde_restant)}</td>
                <td className="text-gray-500">{formatDate(inv.date_emission)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
        </div>
      </div>

      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)} title={form.type === "devis" ? "Nouveau devis" : "Nouvelle facture"} size="xl">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Type</label>
              <select className="input" value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}>
                <option value="facture">Facture</option>
                <option value="devis">Devis</option>
              </select>
            </div>
            <div>
              <label className="label">Client *</label>
              <select className="input" value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })}>
                <option value="">Selectionner un client</option>
                {clients.map((c) => (
                  <option key={c.id} value={c.id}>{c.type === "pos" ? c.nom_pos : `${c.prenom || ""} ${c.nom || ""}`.trim()}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-4">
            <div><label className="label">Date emission</label><input className="input" type="date" value={form.date_emission} onChange={(e) => setForm({ ...form, date_emission: e.target.value })} /></div>
            <div><label className="label">Date echeance</label><input className="input" type="date" value={form.date_echeance} onChange={(e) => setForm({ ...form, date_echeance: e.target.value })} /></div>
            <div><label className="label">TVA (%)</label><input className="input" type="number" value={form.tva_taux} onChange={(e) => setForm({ ...form, tva_taux: e.target.value })} /></div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="label mb-0">Lignes de facturation</label>
              <button onClick={addLigne} className="btn-secondary text-xs px-3 py-1">+ Ajouter ligne</button>
            </div>
            <div className="space-y-2">
              {form.lignes.map((ligne, i) => (
                <div key={i} className="grid grid-cols-12 gap-2 items-center">
                  <div className="col-span-6"><input className="input text-sm" placeholder="Designation" value={ligne.designation} onChange={(e) => updateLigne(i, "designation", e.target.value)} /></div>
                  <div className="col-span-2"><input className="input text-sm" type="number" placeholder="Qte" value={ligne.quantite} onChange={(e) => updateLigne(i, "quantite", e.target.value)} /></div>
                  <div className="col-span-3"><input className="input text-sm" type="number" placeholder="Prix" value={ligne.prix_unitaire} onChange={(e) => updateLigne(i, "prix_unitaire", e.target.value)} /></div>
                  <div className="col-span-1 flex justify-center">
                    {form.lignes.length > 1 && (
                      <button onClick={() => removeLigne(i)} className="text-red-500 hover:text-red-700 text-xl font-bold leading-none">x</button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-gray-50 dark:bg-gray-800 rounded-xl p-4 space-y-2">
            <div className="flex justify-between text-sm text-gray-600 dark:text-gray-400"><span>Sous-total HT</span><span>{sousTotal.toFixed(3)} TND</span></div>
            <div className="flex justify-between text-sm text-gray-600 dark:text-gray-400"><span>TVA ({form.tva_taux}%)</span><span>{tva.toFixed(3)} TND</span></div>
            <div className="flex justify-between font-bold text-gray-900 dark:text-white border-t border-gray-200 dark:border-gray-700 pt-2"><span>Total TTC</span><span>{totalTTC.toFixed(3)} TND</span></div>
          </div>

          <div><label className="label">Notes</label><textarea className="input" rows={2} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></div>

          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSave} disabled={saving || !form.client_id || form.lignes.some((l) => !l.designation)} className="btn-primary min-w-[140px]">
              {saving ? "Enregistrement..." : form.type === "devis" ? "Creer le devis" : "Creer la facture"}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
'''

files["pages/tickets/TicketsList.jsx"] = '''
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
'''

files["pages/documents/DocumentsList.jsx"] = '''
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
'''

files["pages/inventory/InventoryList.jsx"] = '''
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate, getStatutBadge } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"

export default function InventoryList() {
  const [tab, setTab] = useState("produits")
  const [produits, setProduits] = useState([])
  const [lots, setLots] = useState([])
  const [series, setSeries] = useState([])
  const [categories, setCategories] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [modalType, setModalType] = useState("")
  const [saving, setSaving] = useState(false)
  const [produitForm, setProduitForm] = useState({ nom: "", description: "", reference: "", prix_unitaire: "", categorie_id: "" })
  const [lotForm, setLotForm] = useState({ produit_id: "", kit_debut: "", kit_fin: "", date_lot: "", notes: "" })
  const [categorieForm, setCategorieForm] = useState({ nom: "", description: "" })

  const fetchData = useCallback(async () => {
    setLoading(true)
    try {
      const { data: cats } = await API.get("/inventaire/categories")
      setCategories(cats)
      if (tab === "produits") {
        const params = { page, page_size: 20 }
        if (search) params.search = search
        const { data } = await API.get("/inventaire/produits", { params })
        setProduits(data.results); setTotal(data.total)
      } else if (tab === "lots") {
        const { data } = await API.get("/inventaire/lots")
        setLots(data); setTotal(data.length)
      } else {
        const params = { page, page_size: 50 }
        if (search) params.search = search
        const { data } = await API.get("/inventaire/series", { params })
        setSeries(data.results); setTotal(data.total)
      }
    } finally { setLoading(false) }
  }, [tab, page, search])

  useEffect(() => { fetchData() }, [fetchData])
  useEffect(() => { setPage(1) }, [tab, search])

  useEffect(() => {
    sidebarEvents.on("new-produit", () => { setModalType("produit"); setModalOpen(true) })
    sidebarEvents.on("new-lot", () => { setModalType("lot"); setModalOpen(true) })
    const params = new URLSearchParams(window.location.search)
    const t = params.get("tab")
    if (t) setTab(t)
  }, [])

  const quantite = lotForm.kit_debut && lotForm.kit_fin
    ? Math.max(0, parseInt(lotForm.kit_fin) - parseInt(lotForm.kit_debut) + 1) : 0

  const handleSaveProduit = async () => {
    setSaving(true)
    try {
      const payload = { ...produitForm }
      if (!payload.prix_unitaire) delete payload.prix_unitaire
      if (!payload.categorie_id) delete payload.categorie_id
      await API.post("/inventaire/produits", payload)
      setModalOpen(false)
      setProduitForm({ nom: "", description: "", reference: "", prix_unitaire: "", categorie_id: "" })
      fetchData()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") }
    finally { setSaving(false) }
  }

  const handleSaveLot = async () => {
    setSaving(true)
    try {
      await API.post("/inventaire/lots", { ...lotForm, produit_id: parseInt(lotForm.produit_id) })
      setModalOpen(false)
      setLotForm({ produit_id: "", kit_debut: "", kit_fin: "", date_lot: "", notes: "" })
      fetchData()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") }
    finally { setSaving(false) }
  }

  const handleSaveCategorie = async () => {
    setSaving(true)
    try {
      await API.post("/inventaire/categories", categorieForm)
      setModalOpen(false)
      setCategorieForm({ nom: "", description: "" })
      fetchData()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") }
    finally { setSaving(false) }
  }

  const handleDeleteProduit = async (id) => {
    if (!window.confirm("Supprimer ce produit et tous ses lots/series ?")) return
    await API.delete(`/inventaire/produits/${id}`)
    fetchData()
  }

  const handleDeleteLot = async (id) => {
    if (!window.confirm("Supprimer ce lot et toutes ses series ?")) return
    await API.delete(`/inventaire/lots/${id}`)
    fetchData()
  }

  const tabs = [
    { key: "produits", label: "Produits", icon: "📦" },
    { key: "lots", label: "Lots", icon: "📋" },
    { key: "series", label: "Series", icon: "🔢" },
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Inventaire</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{total} element(s)</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => { setModalType("categorie"); setModalOpen(true) }} className="btn-secondary text-sm">+ Categorie</button>
          <button onClick={() => { setModalType("produit"); setModalOpen(true) }} className="btn-secondary text-sm">+ Produit</button>
          <button onClick={() => { setModalType("lot"); setModalOpen(true) }} className="btn-primary text-sm">+ Lot</button>
        </div>
      </div>

      <div className="flex gap-1 border-b border-gray-200 dark:border-gray-800">
        {tabs.map((t) => (
          <button key={t.key} onClick={() => setTab(t.key)}
            className={"px-4 py-2.5 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 " + (tab === t.key ? "border-blue-600 text-blue-600 dark:text-blue-400" : "border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300")}>
            {t.icon} {t.label}
          </button>
        ))}
      </div>

      {(tab === "produits" || tab === "series") && (
        <SearchBar value={search} onChange={setSearch} placeholder={tab === "produits" ? "Rechercher un produit..." : "Rechercher un numero de serie..."} />
      )}

      {tab === "produits" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Produit</th><th>Reference</th><th>Categorie</th><th>Prix unitaire</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={5} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
                : produits.length === 0 ? <tr><td colSpan={5} className="text-center py-12 text-gray-400">
                  <div className="flex flex-col items-center gap-2"><span className="text-3xl">📦</span><p>Aucun produit</p><button onClick={() => { setModalType("produit"); setModalOpen(true) }} className="btn-primary text-sm mt-2">Creer le premier produit</button></div>
                </td></tr>
                : produits.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <div className="font-medium text-gray-900 dark:text-white">{p.nom}</div>
                      {p.description && <div className="text-xs text-gray-400">{p.description}</div>}
                    </td>
                    <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{p.reference || "—"}</code></td>
                    <td>{categories.find((c) => c.id === p.categorie_id)?.nom || <span className="text-gray-400">—</span>}</td>
                    <td className="font-medium">{p.prix_unitaire ? `${p.prix_unitaire} TND` : <span className="text-gray-400">—</span>}</td>
                    <td><button onClick={() => handleDeleteProduit(p.id)} className="btn-danger px-3 py-1.5 text-xs">Supprimer</button></td>
                  </tr>
                ))}
            </tbody>
          </table>
          <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
            <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
          </div>
        </div>
      )}

      {tab === "lots" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Produit</th><th>Kit debut</th><th>Kit fin</th><th>Quantite</th><th>Disponible</th><th>Transfere</th><th>Injecte</th><th>Date lot</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={9} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
                : lots.length === 0 ? <tr><td colSpan={9} className="text-center py-12 text-gray-400">
                  <div className="flex flex-col items-center gap-2"><span className="text-3xl">📋</span><p>Aucun lot</p><button onClick={() => { setModalType("lot"); setModalOpen(true) }} className="btn-primary text-sm mt-2">Creer le premier lot</button></div>
                </td></tr>
                : lots.map((l) => (
                  <tr key={l.id}>
                    <td className="font-medium">{produits.find((p) => p.id === l.produit_id)?.nom || `Produit #${l.produit_id}`}</td>
                    <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_debut}</code></td>
                    <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_fin}</code></td>
                    <td className="font-bold text-gray-900 dark:text-white">{l.quantite}</td>
                    <td><span className="inline-flex items-center px-2 py-1 rounded-lg text-xs font-medium bg-green-100 dark:bg-green-900/30 text-green-700">{l.total_disponible}</span></td>
                    <td><span className="inline-flex items-center px-2 py-1 rounded-lg text-xs font-medium bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700">{l.total_transfere}</span></td>
                    <td><span className="inline-flex items-center px-2 py-1 rounded-lg text-xs font-medium bg-blue-100 dark:bg-blue-900/30 text-blue-700">{l.total_injecte}</span></td>
                    <td className="text-gray-500">{formatDate(l.date_lot)}</td>
                    <td><button onClick={() => handleDeleteLot(l.id)} className="btn-danger px-3 py-1.5 text-xs">Supprimer</button></td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "series" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Numero</th><th>Statut</th><th>Destination injection</th><th>Date transfert</th><th>Date injection</th><th>Notes</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={6} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
                : series.length === 0 ? <tr><td colSpan={6} className="text-center py-12 text-gray-400">
                  <div className="flex flex-col items-center gap-2"><span className="text-3xl">🔢</span><p>Aucune serie</p></div>
                </td></tr>
                : series.map((s) => (
                  <tr key={s.id}>
                    <td><code className="text-sm font-mono font-bold">{s.numero}</code></td>
                    <td><Badge statut={s.statut} variant={getStatutBadge(s.statut)} /></td>
                    <td className="text-gray-500">{s.destination_injection || "—"}</td>
                    <td>{formatDate(s.date_transfert)}</td>
                    <td>{formatDate(s.date_injection)}</td>
                    <td className="text-gray-400 text-xs">{s.notes || "—"}</td>
                  </tr>
                ))}
            </tbody>
          </table>
          <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
            <Pagination page={page} pageSize={50} total={total} onPageChange={setPage} />
          </div>
        </div>
      )}

      {/* Modal Produit */}
      <Modal isOpen={modalOpen && modalType === "produit"} onClose={() => setModalOpen(false)} title="Nouveau produit">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={produitForm.nom} onChange={(e) => setProduitForm({ ...produitForm, nom: e.target.value })} placeholder="Nom du produit" /></div>
          <div><label className="label">Description</label><textarea className="input" rows={2} value={produitForm.description} onChange={(e) => setProduitForm({ ...produitForm, description: e.target.value })} /></div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Reference</label><input className="input" value={produitForm.reference} onChange={(e) => setProduitForm({ ...produitForm, reference: e.target.value })} /></div>
            <div><label className="label">Prix unitaire (TND)</label><input className="input" type="number" value={produitForm.prix_unitaire} onChange={(e) => setProduitForm({ ...produitForm, prix_unitaire: e.target.value })} /></div>
          </div>
          <div>
            <label className="label">Categorie</label>
            <select className="input" value={produitForm.categorie_id} onChange={(e) => setProduitForm({ ...produitForm, categorie_id: e.target.value })}>
              <option value="">Sans categorie</option>
              {categories.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}
            </select>
          </div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveProduit} disabled={saving || !produitForm.nom} className="btn-primary">{saving ? "Enregistrement..." : "Creer"}</button>
          </div>
        </div>
      </Modal>

      {/* Modal Lot */}
      <Modal isOpen={modalOpen && modalType === "lot"} onClose={() => setModalOpen(false)} title="Nouveau lot">
        <div className="space-y-4">
          <div>
            <label className="label">Produit *</label>
            <select className="input" value={lotForm.produit_id} onChange={(e) => setLotForm({ ...lotForm, produit_id: e.target.value })}>
              <option value="">Selectionner un produit</option>
              {produits.map((p) => <option key={p.id} value={p.id}>{p.nom}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Kit debut *</label><input className="input" type="number" value={lotForm.kit_debut} onChange={(e) => setLotForm({ ...lotForm, kit_debut: e.target.value })} placeholder="001" /></div>
            <div><label className="label">Kit fin *</label><input className="input" type="number" value={lotForm.kit_fin} onChange={(e) => setLotForm({ ...lotForm, kit_fin: e.target.value })} placeholder="100" /></div>
          </div>
          {quantite > 0 && (
            <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-200 dark:border-blue-800">
              <p className="text-sm text-blue-700 dark:text-blue-300 font-medium">
                {quantite} series seront generees automatiquement ({lotForm.kit_debut} → {lotForm.kit_fin})
              </p>
            </div>
          )}
          <div><label className="label">Date du lot</label><input className="input" type="date" value={lotForm.date_lot} onChange={(e) => setLotForm({ ...lotForm, date_lot: e.target.value })} /></div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={lotForm.notes} onChange={(e) => setLotForm({ ...lotForm, notes: e.target.value })} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveLot} disabled={saving || !lotForm.produit_id || !lotForm.kit_debut || !lotForm.kit_fin} className="btn-primary">
              {saving ? "Generation en cours..." : `Creer (${quantite} series)`}
            </button>
          </div>
        </div>
      </Modal>

      {/* Modal Categorie */}
      <Modal isOpen={modalOpen && modalType === "categorie"} onClose={() => setModalOpen(false)} title="Nouvelle categorie">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={categorieForm.nom} onChange={(e) => setCategorieForm({ ...categorieForm, nom: e.target.value })} /></div>
          <div><label className="label">Description</label><textarea className="input" rows={2} value={categorieForm.description} onChange={(e) => setCategorieForm({ ...categorieForm, description: e.target.value })} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveCategorie} disabled={saving || !categorieForm.nom} className="btn-primary">{saving ? "Enregistrement..." : "Creer"}</button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
'''

for path, content in files.items():
    full_path = os.path.join(base, path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"Created: {full_path}")

print("\nDone! All pages updated.")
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
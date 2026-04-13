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
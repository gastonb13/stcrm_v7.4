import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate, formatMoney, getStatutBadge } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"
import useAuthStore from "../../store/authStore"

const emptyProduit = { nom:"", description:"", reference:"", code_barres:"", categorie_id:"", prix_achat:"", prix_vente:"", prix_unitaire:"", unite:"", emplacement:"", fournisseur:"", stock_minimum:0 }

export default function InventoryList() {
  const { user } = useAuthStore()
  const canTransfer = user?.is_admin || user?.is_commercial || user?.permissions?.transferts
  const isAdmin = user?.is_admin

  const [tab, setTab] = useState("produits")
  const [produits, setProduits] = useState([])
  const [lots, setLots] = useState([])
  const [series, setSeries] = useState([])
  const [transferts, setTransferts] = useState([])
  const [depots, setDepots] = useState([])
  const [categories, setCategories] = useState([])
  const [commerciaux, setCommerciaux] = useState([])
  const [posClients, setPosClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [detailModal, setDetailModal] = useState(null)
  const [depotFilter, setDepotFilter] = useState("")
  const [produitFilter, setProduitFilter] = useState("")
  const [pdfLoading, setPdfLoading] = useState(false)
  const [pdfModal, setPdfModal] = useState({ open:false, url:null, title:"" })

  // Forms
  const [modalType, setModalType] = useState("")
  const [modalOpen, setModalOpen] = useState(false)
  const [produitForm, setProduitForm] = useState(emptyProduit)
  const [editProduit, setEditProduit] = useState(null)
  const [lotForm, setLotForm] = useState({ produit_id:"", depot_id:"", kit_debut:"", kit_fin:"", date_lot:"", notes:"" })
  const [catForm, setCatForm] = useState({ nom:"", description:"" })
  const [depotForm, setDepotForm] = useState({ nom:"", adresse:"", responsable:"" })
  const [trfForm, setTrfForm] = useState({
    direction:"entrepot_to_commercial", produit_id:"", lot_id:"", depot_id:"",
    to_user_id:"", to_client_id:"", series_numeros:[],
    date_transfert: new Date().toISOString().split("T")[0], notes:""
  })
  const [serieSearch, setSerieSearch] = useState("")
  const [seriesDispos, setSeriesDispos] = useState([])
  const [seriesSel, setSeriesSel] = useState([])

  // Load base data
  useEffect(() => {
    Promise.all([
      API.get("/inventaire/categories"),
      API.get("/inventaire/depots"),
      API.get("/inventaire/commerciaux"),
      API.get("/clients/", { params: { page_size: 500 } }),
    ]).then(([cats, deps, comms, cls]) => {
      setCategories(cats.data)
      setDepots(deps.data)
      setCommerciaux(comms.data)
      setPosClients((cls.data.results || []).filter(c => c.type === "pos"))
    }).catch(console.error)
  }, [])

  const fetchTab = useCallback(async () => {
    setLoading(true)
    try {
      if (tab === "produits") {
        const p = { page, page_size: 20 }; if (search) p.search = search
        const { data } = await API.get("/inventaire/produits", { params: p })
        setProduits(data.results); setTotal(data.total)
      } else if (tab === "lots") {
        const p = {}
        if (depotFilter) p.depot_id = depotFilter
        if (produitFilter) p.produit_id = produitFilter
        const { data } = await API.get("/inventaire/lots", { params: p })
        setLots(data); setTotal(data.length)
      } else if (tab === "series") {
        const p = { page, page_size: 50 }; if (search) p.search = search; if (depotFilter) p.depot_id = depotFilter
        const { data } = await API.get("/inventaire/series", { params: p })
        setSeries(data.results); setTotal(data.total)
      } else if (tab === "transferts") {
        const { data } = await API.get("/inventaire/transferts", { params: { page, page_size: 20 } })
        setTransferts(data.results); setTotal(data.total)
      } else if (tab === "depots") {
        const { data } = await API.get("/inventaire/depots")
        setDepots(data); setTotal(data.length)
      }
    } finally { setLoading(false) }
  }, [tab, page, search, depotFilter, produitFilter])

  useEffect(() => { fetchTab() }, [fetchTab])
  useEffect(() => { setPage(1) }, [tab, search, depotFilter, produitFilter])

  useEffect(() => {
    sidebarEvents.on("new-produit", () => { setEditProduit(null); setProduitForm(emptyProduit); setModalType("produit"); setModalOpen(true) })
    sidebarEvents.on("new-lot", () => { setLotForm({produit_id:"",depot_id:"",kit_debut:"",kit_fin:"",date_lot:"",notes:""}); setModalType("lot"); setModalOpen(true) })
  }, [])

  const quantite = lotForm.kit_debut && lotForm.kit_fin
    ? Math.max(0, parseInt(lotForm.kit_fin) - parseInt(lotForm.kit_debut) + 1) : 0

  const depotName = (id) => depots.find(d=>d.id===parseInt(id))?.nom || "—"
  const produitName = (id) => produits.find(p=>p.id===parseInt(id))?.nom || "Produit #"+id
  const commName = (id) => commerciaux.find(c=>c.id===parseInt(id))?.full_name || "—"
  const posName = (id) => posClients.find(c=>c.id===parseInt(id))?.nom_pos || "—"
  const catName = (id) => categories.find(c=>c.id===parseInt(id))?.nom || "—"

  const openEditProduit = (p) => {
    setEditProduit(p)
    setProduitForm({ nom:p.nom||"", description:p.description||"", reference:p.reference||"",
      code_barres:p.code_barres||"", categorie_id:p.categorie_id||"",
      prix_achat:p.prix_achat!=null?p.prix_achat:"", prix_vente:p.prix_vente!=null?p.prix_vente:"",
      prix_unitaire:p.prix_unitaire!=null?p.prix_unitaire:"",
      unite:p.unite||"", emplacement:p.emplacement||"", fournisseur:p.fournisseur||"",
      stock_minimum:p.stock_minimum||0 })
    setModalType("produit"); setModalOpen(true)
  }

  const handleSaveProduit = async () => {
    setSaving(true)
    try {
      const payload = { ...produitForm }
      if (payload.prix_achat === "" || payload.prix_achat === null) delete payload.prix_achat
      if (payload.prix_vente === "" || payload.prix_vente === null) delete payload.prix_vente
      if (payload.prix_unitaire === "" || payload.prix_unitaire === null) delete payload.prix_unitaire
      if (!payload.categorie_id) delete payload.categorie_id
      if (payload.prix_achat) payload.prix_achat = parseFloat(payload.prix_achat)
      if (payload.prix_vente) payload.prix_vente = parseFloat(payload.prix_vente)
      if (payload.prix_unitaire) payload.prix_unitaire = parseFloat(payload.prix_unitaire)
      if (editProduit) await API.put("/inventaire/produits/"+editProduit.id, payload)
      else await API.post("/inventaire/produits", payload)
      setModalOpen(false); setEditProduit(null); fetchTab()
    } catch(err) { alert(err.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const handleSaveLot = async () => {
    if (!lotForm.produit_id) { alert("Selectionnez un produit"); return }
    if (!lotForm.kit_debut || !lotForm.kit_fin) { alert("Kit debut et fin requis"); return }
    setSaving(true)
    try {
      const payload = { ...lotForm, produit_id: parseInt(lotForm.produit_id), depot_id: lotForm.depot_id?parseInt(lotForm.depot_id):null }
      if (!payload.date_lot) delete payload.date_lot
      await API.post("/inventaire/lots", payload)
      setModalOpen(false); setLotForm({produit_id:"",depot_id:"",kit_debut:"",kit_fin:"",date_lot:"",notes:""}); fetchTab()
    } catch(err) { alert(err.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const loadSeriesForTrf = async (lotId, direction) => {
    if (!lotId) { setSeriesDispos([]); setSeriesSel([]); return }
    const statut = direction === "entrepot_to_commercial" ? "disponible" : "transfere"
    try {
      const { data } = await API.get("/inventaire/series", { params: { lot_id: lotId, statut, page_size: 1000 } })
      setSeriesDispos(data.results || [])
      setSeriesSel([])
    } catch(err) { console.error("Error loading series:", err); setSeriesDispos([]) }
  }

  const handleLotChange = async (lotId) => {
    const lot = lots.find(l => l.id === parseInt(lotId))
    setTrfForm(p => ({
      ...p, lot_id: lotId,
      depot_id: lot?.depot_id ? String(lot.depot_id) : "",
      produit_id: lot?.produit_id ? String(lot.produit_id) : p.produit_id,
    }))
    await loadSeriesForTrf(lotId, trfForm.direction)
  }

  const handleTrfDirectionChange = async (dir) => {
    setTrfForm(p => ({ ...p, direction: dir, lot_id: "", depot_id: "", to_user_id: "", to_client_id: "" }))
    setSeriesDispos([]); setSeriesSel([])
  }

  const handleSaveTrf = async () => {
    if (!trfForm.produit_id) { alert("Selectionnez un produit"); return }
    if (!trfForm.lot_id) { alert("Selectionnez un lot"); return }
    if (seriesSel.length === 0) { alert("Selectionnez au moins une serie"); return }
    if (trfForm.direction === "entrepot_to_commercial" && !trfForm.to_user_id) { alert("Selectionnez un commercial"); return }
    if (trfForm.direction === "commercial_to_pos" && !trfForm.to_client_id) { alert("Selectionnez un POS"); return }
    setSaving(true)
    try {
      const payload = {
        ...trfForm,
        produit_id: parseInt(trfForm.produit_id),
        lot_id: parseInt(trfForm.lot_id),
        depot_id: trfForm.depot_id ? parseInt(trfForm.depot_id) : null,
        to_user_id: trfForm.to_user_id ? parseInt(trfForm.to_user_id) : null,
        to_client_id: trfForm.to_client_id ? parseInt(trfForm.to_client_id) : null,
        series_numeros: seriesSel,
      }
      await API.post("/inventaire/transferts", payload)
      setModalOpen(false); setSeriesSel([]); setSeriesDispos([]); fetchTab()
      alert(`Transfert cree — ${seriesSel.length} series`)
    } catch(err) { alert(err.response?.data?.detail||"Erreur transfert") }
    finally { setSaving(false) }
  }

  const handleViewBL = async (tid, num) => {
    setPdfLoading(true)
    try {
      const token = localStorage.getItem("token")
      const res = await fetch(`http://127.0.0.1:8800/inventaire/transferts/${tid}/bl`, {
        headers: { Authorization: `Bearer ${token}` }
      })
      if (!res.ok) { const err = await res.text(); throw new Error(err) }
      const blob = await res.blob()
      if (blob.size < 100) throw new Error("PDF vide")
      const url = URL.createObjectURL(blob)
      setPdfModal({ open:true, url, title:`BL — ${num}` })
    } catch(err) { alert("Erreur BL: " + err.message) }
    finally { setPdfLoading(false) }
  }

  const handlePrintBL = async (tid) => {
    setPdfLoading(true)
    try {
      const token = localStorage.getItem("token")
      const res = await fetch(`http://127.0.0.1:8800/inventaire/transferts/${tid}/bl`, { headers: { Authorization: `Bearer ${token}` } })
      if (!res.ok) throw new Error("Erreur PDF")
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const win = window.open(url); if (win) win.onload = () => win.print()
    } catch(err) { alert("Erreur: " + err.message) }
    finally { setPdfLoading(false) }
  }

  const handleDownloadBL = async (tid, num) => {
    setPdfLoading(true)
    try {
      const token = localStorage.getItem("token")
      const res = await fetch(`http://127.0.0.1:8800/inventaire/transferts/${tid}/bl`, { headers: { Authorization: `Bearer ${token}` } })
      if (!res.ok) throw new Error("Erreur PDF")
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement("a"); a.href=url; a.download=`BL_${num}.pdf`; a.click()
    } catch(err) { alert("Erreur: " + err.message) }
    finally { setPdfLoading(false) }
  }

  const filteredSeries = seriesDispos.filter(s => !serieSearch || s.numero.includes(serieSearch))
  const lotsFiltered = lots.filter(l =>
    (!produitFilter || l.produit_id === parseInt(produitFilter)) &&
    (!depotFilter || l.depot_id === parseInt(depotFilter))
  )
  const lotsForTrf = lots.filter(l => !trfForm.produit_id || l.produit_id === parseInt(trfForm.produit_id))

  const tabs = [
    { key:"produits", label:"Produits", icon:"📦" },
    { key:"lots", label:"Lots", icon:"📋" },
    { key:"series", label:"Series", icon:"🔢" },
    ...(canTransfer ? [{ key:"transferts", label:"Transferts / BL", icon:"🔄" }] : []),
    { key:"depots", label:"Depots", icon:"🏭" },
  ]

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Inventaire</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{total} element(s)</p>
        </div>
        <div className="flex gap-2 flex-wrap">
          {isAdmin && <button onClick={()=>{setDepotForm({nom:"",adresse:"",responsable:""});setModalType("depot");setModalOpen(true)}} className="btn-secondary text-sm">🏭 Depot</button>}
          <button onClick={()=>{setCatForm({nom:"",description:""});setModalType("categorie");setModalOpen(true)}} className="btn-secondary text-sm">+ Cat.</button>
          <button onClick={()=>{setEditProduit(null);setProduitForm(emptyProduit);setModalType("produit");setModalOpen(true)}} className="btn-secondary text-sm">+ Produit</button>
          <button onClick={()=>{setLotForm({produit_id:"",depot_id:"",kit_debut:"",kit_fin:"",date_lot:"",notes:""});setModalType("lot");setModalOpen(true)}} className="btn-secondary text-sm">+ Lot</button>
          {canTransfer && <button onClick={()=>{setTrfForm({direction:"entrepot_to_commercial",produit_id:"",lot_id:"",depot_id:"",to_user_id:"",to_client_id:"",series_numeros:[],date_transfert:new Date().toISOString().split("T")[0],notes:""});setSeriesDispos([]);setSeriesSel([]);setModalType("transfert");setModalOpen(true)}} className="btn-primary text-sm">🔄 Transfert</button>}
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 border-b border-gray-200 dark:border-gray-800 overflow-x-auto">
        {tabs.map(t => (
          <button key={t.key} onClick={()=>setTab(t.key)}
            className={"px-4 py-2.5 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 whitespace-nowrap " + (tab===t.key?"border-blue-600 text-blue-600":"border-transparent text-gray-500 hover:text-gray-700")}>
            {t.icon} {t.label}
          </button>
        ))}
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3">
        {(tab==="produits"||tab==="series") && (
          <div className="flex-1 min-w-48"><SearchBar value={search} onChange={setSearch} placeholder="Rechercher..." /></div>
        )}
        {(tab==="lots"||tab==="series") && (
          <select value={depotFilter} onChange={e=>setDepotFilter(e.target.value)} className="input w-auto min-w-[160px]">
            <option value="">Tous les depots</option>
            {depots.map(d=><option key={d.id} value={d.id}>{d.nom}</option>)}
          </select>
        )}
        {tab==="lots" && (
          <select value={produitFilter} onChange={e=>setProduitFilter(e.target.value)} className="input w-auto min-w-[160px]">
            <option value="">Tous les produits</option>
            {produits.map(p=><option key={p.id} value={p.id}>{p.nom}</option>)}
          </select>
        )}
      </div>

      {/* PRODUITS */}
      {tab==="produits" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Produit</th><th>Ref/CB</th><th>Cat.</th><th>Prix achat</th><th>Prix vente</th><th>Empl.</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={7} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
                : produits.length===0 ? <tr><td colSpan={7} className="py-12 text-center text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">📦</span><p>Aucun produit</p></div></td></tr>
                : produits.map(p => (
                  <tr key={p.id} onClick={()=>setDetailModal({type:"produit",data:p})} className="cursor-pointer">
                    <td>
                      <div className="font-medium">{p.nom}</div>
                      {p.fournisseur && <div className="text-xs text-blue-500">{p.fournisseur}</div>}
                    </td>
                    <td>
                      {p.reference && <code className="text-xs bg-gray-100 dark:bg-gray-800 px-1.5 py-0.5 rounded block w-fit">{p.reference}</code>}
                      {p.code_barres && <code className="text-xs bg-yellow-50 text-yellow-700 px-1.5 py-0.5 rounded block w-fit mt-0.5">{p.code_barres}</code>}
                      {!p.reference && !p.code_barres && <span className="text-gray-400">—</span>}
                    </td>
                    <td className="text-sm text-gray-500">{catName(p.categorie_id)}</td>
                    <td className="text-sm">{p.prix_achat!=null?formatMoney(parseFloat(p.prix_achat)):"—"}</td>
                    <td className="font-medium text-green-600">{p.prix_vente!=null?formatMoney(parseFloat(p.prix_vente)):"—"}</td>
                    <td className="text-sm text-gray-500">{p.emplacement||"—"}</td>
                    <td onClick={e=>e.stopPropagation()}>
                      <div className="flex gap-2">
                        <button onClick={()=>openEditProduit(p)} className="btn-secondary px-3 py-1.5 text-xs">Mod.</button>
                        <button onClick={async()=>{if(!window.confirm("Supprimer?"))return;await API.delete("/inventaire/produits/"+p.id);fetchTab()}} className="btn-danger px-3 py-1.5 text-xs">Sup.</button>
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
      )}

      {/* LOTS */}
      {tab==="lots" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Produit</th><th>Depot</th><th>Kit debut</th><th>Kit fin</th><th>Total</th><th className="text-green-600">Dispo</th><th className="text-yellow-600">Trf</th><th className="text-blue-600">Inj</th><th>Date</th><th></th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={10} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
                : lotsFiltered.length===0 ? <tr><td colSpan={10} className="py-12 text-center text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">📋</span><p>Aucun lot</p></div></td></tr>
                : lotsFiltered.map(l => (
                  <tr key={l.id} onClick={()=>setDetailModal({type:"lot",data:l})} className="cursor-pointer">
                    <td className="font-medium">{produitName(l.produit_id)}</td>
                    <td>{l.depot_id ? <span className="text-xs bg-blue-50 text-blue-700 px-2 py-1 rounded-lg">{depotName(l.depot_id)}</span> : <span className="text-gray-400 text-xs">—</span>}</td>
                    <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_debut}</code></td>
                    <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_fin}</code></td>
                    <td className="font-bold">{l.quantite}</td>
                    <td><span className="text-xs bg-green-100 text-green-700 px-2 py-1 rounded-lg font-bold">{l.total_disponible}</span></td>
                    <td><span className="text-xs bg-yellow-100 text-yellow-700 px-2 py-1 rounded-lg font-bold">{l.total_transfere}</span></td>
                    <td><span className="text-xs bg-blue-100 text-blue-700 px-2 py-1 rounded-lg font-bold">{l.total_injecte}</span></td>
                    <td className="text-sm text-gray-500">{formatDate(l.date_lot)}</td>
                    <td onClick={e=>e.stopPropagation()}>
                      <button onClick={async()=>{if(!window.confirm("Supprimer ce lot?"))return;await API.delete("/inventaire/lots/"+l.id);fetchTab()}} className="btn-danger px-3 py-1.5 text-xs">Sup.</button>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}

      {/* SERIES */}
      {tab==="series" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Numero</th><th>Statut</th><th>Depot</th><th>Commercial</th><th>POS</th><th>Date trf</th><th>Date inj</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={7} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
                : series.length===0 ? <tr><td colSpan={7} className="py-12 text-center text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">🔢</span><p>Aucune serie</p></div></td></tr>
                : series.map(s => (
                  <tr key={s.id} onClick={()=>setDetailModal({type:"serie",data:s})} className="cursor-pointer">
                    <td><code className="text-sm font-mono font-bold">{s.numero}</code></td>
                    <td><Badge statut={s.statut} variant={getStatutBadge(s.statut)} /></td>
                    <td className="text-sm text-gray-500">{depotName(s.depot_id)}</td>
                    <td className="text-sm text-gray-500">{commName(s.commercial_id)}</td>
                    <td className="text-sm text-gray-500">{s.destination_injection || posName(s.pos_client_id)}</td>
                    <td className="text-sm">{formatDate(s.date_transfert)}</td>
                    <td className="text-sm">{formatDate(s.date_injection)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
          <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
            <Pagination page={page} pageSize={50} total={total} onPageChange={setPage} />
          </div>
        </div>
      )}

      {/* TRANSFERTS */}
      {tab==="transferts" && canTransfer && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>BL N°</th><th>Direction</th><th>Produit</th><th>Depot</th><th>Qte</th><th>De</th><th>Vers</th><th>Date</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={9} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
                : transferts.length===0 ? <tr><td colSpan={9} className="py-12 text-center text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">🔄</span><p>Aucun transfert</p></div></td></tr>
                : transferts.map(t => {
                  const dir = t.direction || t.sens || ""
                  const isComm = dir.includes("entrepot") || dir.includes("commercial") && !dir.includes("pos")
                  return (
                    <tr key={t.id} className="cursor-pointer">
                      <td className="font-medium text-blue-600 cursor-pointer" onClick={()=>setDetailModal({type:"transfert",data:t})}>{t.numero}</td>
                      <td><span className={"text-xs px-2 py-1 rounded-lg font-medium " + (isComm?"bg-purple-100 text-purple-700":"bg-orange-100 text-orange-700")}>{isComm?"Entrepot→Commercial":"Commercial→POS"}</span></td>
                      <td className="text-sm">{produitName(t.produit_id)}</td>
                      <td className="text-sm text-gray-500">{depotName(t.depot_id)}</td>
                      <td className="font-bold">{t.quantite}</td>
                      <td className="text-sm text-gray-500">{commName(t.from_user_id||t.expediteur_id)}</td>
                      <td className="text-sm text-gray-500">{t.to_user_id?commName(t.to_user_id):posName(t.to_client_id)}</td>
                      <td className="text-sm">{formatDate(t.date_transfert)}</td>
                      <td>
                        <div className="flex gap-1">
                          <button onClick={()=>handleViewBL(t.id,t.numero)} disabled={pdfLoading} className="btn-secondary px-2 py-1 text-xs" title="Voir">👁</button>
                          <button onClick={()=>handlePrintBL(t.id)} disabled={pdfLoading} className="btn-secondary px-2 py-1 text-xs" title="Imprimer">🖨</button>
                          <button onClick={()=>handleDownloadBL(t.id,t.numero)} disabled={pdfLoading} className="btn-secondary px-2 py-1 text-xs" title="Telecharger">⬇</button>
                        </div>
                      </td>
                    </tr>
                  )
                })}
            </tbody>
          </table>
          <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
            <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
          </div>
        </div>
      )}

      {/* DEPOTS */}
      {tab==="depots" && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {loading ? <div className="col-span-3 flex justify-center py-12"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div>
            : depots.length===0 ? <div className="col-span-3 py-12 text-center text-gray-400"><span className="text-3xl">🏭</span><p>Aucun depot</p></div>
            : depots.map(d => {
              const dLots = lots.filter(l=>l.depot_id===d.id)
              return (
                <div key={d.id} className="card">
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-semibold text-gray-900 dark:text-white flex items-center gap-2"><span>🏭</span>{d.nom}</h3>
                      {d.adresse && <p className="text-sm text-gray-500 mt-1">{d.adresse}</p>}
                      {d.responsable && <p className="text-sm text-blue-500 mt-1">👤 {d.responsable}</p>}
                    </div>
                    <span className={"text-xs px-2 py-0.5 rounded-full font-medium " + (d.actif!==false?"bg-green-100 text-green-700":"bg-gray-100 text-gray-500")}>{d.actif!==false?"Actif":"Inactif"}</span>
                  </div>
                  <div className="mt-4 pt-3 border-t border-gray-100 dark:border-gray-800 space-y-1">
                    <div className="flex justify-between text-sm"><span className="text-gray-500">Lots:</span><span className="font-bold">{dLots.length}</span></div>
                    <div className="flex justify-between text-sm"><span className="text-gray-500">Dispo:</span><span className="font-bold text-green-600">{dLots.reduce((a,l)=>a+l.total_disponible,0)}</span></div>
                  </div>
                </div>
              )
            })}
        </div>
      )}

      {/* ──── MODALS ──────────────────────────────────────────── */}

      {/* PRODUIT */}
      <Modal isOpen={modalOpen&&modalType==="produit"} onClose={()=>setModalOpen(false)} title={editProduit?"Modifier produit":"Nouveau produit"} size="lg">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={produitForm.nom} onChange={e=>setProduitForm({...produitForm,nom:e.target.value})} /></div>
          <div><label className="label">Description</label><textarea className="input" rows={2} value={produitForm.description} onChange={e=>setProduitForm({...produitForm,description:e.target.value})} /></div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Reference</label><input className="input" value={produitForm.reference} onChange={e=>setProduitForm({...produitForm,reference:e.target.value})} placeholder="REF-001" /></div>
            <div><label className="label">Code-barres</label><input className="input" value={produitForm.code_barres} onChange={e=>setProduitForm({...produitForm,code_barres:e.target.value})} /></div>
          </div>
          <div className="grid grid-cols-3 gap-4">
            <div><label className="label">Prix achat</label><input className="input" type="number" step="any" value={produitForm.prix_achat} onChange={e=>setProduitForm({...produitForm,prix_achat:e.target.value})} /></div>
            <div><label className="label">Prix vente</label><input className="input" type="number" step="any" value={produitForm.prix_vente} onChange={e=>setProduitForm({...produitForm,prix_vente:e.target.value})} /></div>
            <div><label className="label">Prix unitaire</label><input className="input" type="number" step="any" value={produitForm.prix_unitaire} onChange={e=>setProduitForm({...produitForm,prix_unitaire:e.target.value})} /></div>
          </div>
          <div className="grid grid-cols-3 gap-4">
            <div><label className="label">Unite</label><input className="input" value={produitForm.unite} onChange={e=>setProduitForm({...produitForm,unite:e.target.value})} placeholder="piece, kg..." /></div>
            <div><label className="label">Stock min.</label><input className="input" type="number" value={produitForm.stock_minimum} onChange={e=>setProduitForm({...produitForm,stock_minimum:parseInt(e.target.value)||0})} /></div>
            <div><label className="label">Categorie</label>
              <select className="input" value={produitForm.categorie_id} onChange={e=>setProduitForm({...produitForm,categorie_id:e.target.value})}>
                <option value="">Sans categorie</option>
                {categories.map(c=><option key={c.id} value={c.id}>{c.nom}</option>)}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Emplacement</label><input className="input" value={produitForm.emplacement} onChange={e=>setProduitForm({...produitForm,emplacement:e.target.value})} /></div>
            <div><label className="label">Fournisseur</label><input className="input" value={produitForm.fournisseur} onChange={e=>setProduitForm({...produitForm,fournisseur:e.target.value})} /></div>
          </div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveProduit} disabled={saving||!produitForm.nom} className="btn-primary">{saving?"...":editProduit?"Modifier":"Creer"}</button>
          </div>
        </div>
      </Modal>

      {/* LOT */}
      <Modal isOpen={modalOpen&&modalType==="lot"} onClose={()=>setModalOpen(false)} title="Nouveau lot">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Produit *</label>
              <select className="input" value={lotForm.produit_id} onChange={e=>setLotForm({...lotForm,produit_id:e.target.value})}>
                <option value="">Selectionner un produit</option>
                {produits.map(p=><option key={p.id} value={p.id}>{p.nom}{p.reference?` [${p.reference}]`:""}</option>)}
              </select>
            </div>
            <div><label className="label">Depot de stockage</label>
              <select className="input" value={lotForm.depot_id} onChange={e=>setLotForm({...lotForm,depot_id:e.target.value})}>
                <option value="">Aucun depot specifique</option>
                {depots.map(d=><option key={d.id} value={d.id}>{d.nom}{d.responsable?` (${d.responsable})`:""}</option>)}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Kit debut *</label><input className="input" type="number" value={lotForm.kit_debut} onChange={e=>setLotForm({...lotForm,kit_debut:e.target.value})} placeholder="1001" /></div>
            <div><label className="label">Kit fin *</label><input className="input" type="number" value={lotForm.kit_fin} onChange={e=>setLotForm({...lotForm,kit_fin:e.target.value})} placeholder="2000" /></div>
          </div>
          {quantite>0 && (
            <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-200">
              <p className="text-sm text-blue-700 font-medium">
                {quantite.toLocaleString()} series seront generees ({lotForm.kit_debut} → {lotForm.kit_fin})
                {lotForm.depot_id && <span className="ml-2">• {depotName(parseInt(lotForm.depot_id))}</span>}
              </p>
            </div>
          )}
          <div><label className="label">Date du lot</label><input className="input" type="date" value={lotForm.date_lot} onChange={e=>setLotForm({...lotForm,date_lot:e.target.value})} /></div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={lotForm.notes} onChange={e=>setLotForm({...lotForm,notes:e.target.value})} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveLot} disabled={saving||!lotForm.produit_id||!lotForm.kit_debut||!lotForm.kit_fin||quantite<=0} className="btn-primary">
              {saving?"Generation en cours...":"Creer ("+quantite.toLocaleString()+" series)"}
            </button>
          </div>
        </div>
      </Modal>

      {/* CATEGORIE */}
      <Modal isOpen={modalOpen&&modalType==="categorie"} onClose={()=>setModalOpen(false)} title="Nouvelle categorie">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={catForm.nom} onChange={e=>setCatForm({...catForm,nom:e.target.value})} /></div>
          <div><label className="label">Description</label><textarea className="input" rows={2} value={catForm.description} onChange={e=>setCatForm({...catForm,description:e.target.value})} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={async()=>{setSaving(true);try{await API.post("/inventaire/categories",catForm);setModalOpen(false);fetchTab()}catch(err){alert(err.response?.data?.detail||"Erreur")}finally{setSaving(false)}}} disabled={saving||!catForm.nom} className="btn-primary">{saving?"...":"Creer"}</button>
          </div>
        </div>
      </Modal>

      {/* DEPOT */}
      <Modal isOpen={modalOpen&&modalType==="depot"} onClose={()=>setModalOpen(false)} title="Nouveau depot">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={depotForm.nom} onChange={e=>setDepotForm({...depotForm,nom:e.target.value})} placeholder="Entrepot Principal" /></div>
          <div><label className="label">Adresse</label><textarea className="input" rows={2} value={depotForm.adresse} onChange={e=>setDepotForm({...depotForm,adresse:e.target.value})} /></div>
          <div><label className="label">Responsable</label><input className="input" value={depotForm.responsable} onChange={e=>setDepotForm({...depotForm,responsable:e.target.value})} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={async()=>{setSaving(true);try{await API.post("/inventaire/depots",depotForm);setModalOpen(false);setDepotForm({nom:"",adresse:"",responsable:""});fetchTab()}catch(err){alert(err.response?.data?.detail||"Erreur")}finally{setSaving(false)}}} disabled={saving||!depotForm.nom} className="btn-primary">{saving?"...":"Creer"}</button>
          </div>
        </div>
      </Modal>

      {/* TRANSFERT */}
      <Modal isOpen={modalOpen&&modalType==="transfert"} onClose={()=>setModalOpen(false)} title="Nouveau Transfert — Bon de Livraison" size="xl">
        <div className="space-y-4">
          {/* Direction */}
          <div className="grid grid-cols-2 gap-3">
            <label className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer " + (trfForm.direction==="entrepot_to_commercial"?"border-purple-300 bg-purple-50 dark:bg-purple-900/20":"border-gray-200")}>
              <input type="radio" checked={trfForm.direction==="entrepot_to_commercial"} onChange={()=>handleTrfDirectionChange("entrepot_to_commercial")} className="w-4 h-4 accent-purple-600" />
              <div><p className="text-sm font-medium">🏭 Entrepot → Commercial</p><p className="text-xs text-gray-400">Depuis stock principal</p></div>
            </label>
            <label className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer " + (trfForm.direction==="commercial_to_pos"?"border-orange-300 bg-orange-50 dark:bg-orange-900/20":"border-gray-200")}>
              <input type="radio" checked={trfForm.direction==="commercial_to_pos"} onChange={()=>handleTrfDirectionChange("commercial_to_pos")} className="w-4 h-4 accent-orange-600" />
              <div><p className="text-sm font-medium">👤 Commercial → POS</p><p className="text-xs text-gray-400">Vers point de vente</p></div>
            </label>
          </div>

          {/* Produit + Lot */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Filtrer par produit</label>
              <select className="input" value={trfForm.produit_id} onChange={e=>setTrfForm(p=>({...p,produit_id:e.target.value,lot_id:"",depot_id:""}))}>
                <option value="">Tous les produits</option>
                {produits.map(p=><option key={p.id} value={p.id}>{p.nom}{p.reference?` [${p.reference}]`:""}</option>)}
              </select>
            </div>
            <div>
              <label className="label">
                Lot * <span className="text-xs text-gray-400">({trfForm.direction==="entrepot_to_commercial"?"series disponibles":"series chez commercial"})</span>
              </label>
              {lotsForTrf.length === 0 ? (
                <div className="input text-gray-400 text-sm">Aucun lot disponible{trfForm.produit_id?" pour ce produit":""}</div>
              ) : (
                <select className="input" value={trfForm.lot_id} onChange={e=>handleLotChange(e.target.value)}>
                  <option value="">Selectionner un lot</option>
                  {lotsForTrf.map(l => {
                    const count = trfForm.direction==="entrepot_to_commercial" ? l.total_disponible : l.total_transfere
                    const dep = depots.find(d=>d.id===l.depot_id)
                    return (
                      <option key={l.id} value={l.id}>
                        {l.kit_debut}→{l.kit_fin} | {count} {trfForm.direction==="entrepot_to_commercial"?"dispos":"chez comm."} {dep?`| ${dep.nom}`:""}
                      </option>
                    )
                  })}
                </select>
              )}
            </div>
          </div>

          {/* Depot auto-detecte */}
          {trfForm.depot_id && (
            <div className="flex items-center gap-2 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-200">
              <span>🏭</span>
              <p className="text-sm text-blue-700 font-medium">Depot source: <strong>{depotName(parseInt(trfForm.depot_id))}</strong></p>
            </div>
          )}

          {/* Destinataire */}
          <div className="grid grid-cols-2 gap-4">
            {trfForm.direction==="entrepot_to_commercial" ? (
              <div>
                <label className="label">Commercial destinataire * ({commerciaux.length} disponibles)</label>
                {commerciaux.length === 0 ? (
                  <div className="input text-gray-400 text-sm">Aucun commercial dans le systeme</div>
                ) : (
                  <select className="input" value={trfForm.to_user_id} onChange={e=>setTrfForm(p=>({...p,to_user_id:e.target.value}))}>
                    <option value="">Selectionner un commercial</option>
                    {commerciaux.map(c=><option key={c.id} value={c.id}>{c.full_name} {c.is_admin?"(Admin)":c.is_commercial?"(Commercial)":""}</option>)}
                  </select>
                )}
              </div>
            ) : (
              <div>
                <label className="label">POS destinataire * ({posClients.length} disponibles)</label>
                {posClients.length === 0 ? (
                  <div className="input text-gray-400 text-sm">Aucun client POS dans le systeme</div>
                ) : (
                  <select className="input" value={trfForm.to_client_id} onChange={e=>setTrfForm(p=>({...p,to_client_id:e.target.value}))}>
                    <option value="">Selectionner un POS</option>
                    {posClients.map(c=><option key={c.id} value={c.id}>{c.nom_pos||c.code_pos||`POS #${c.id}`} {c.code_pos?`(${c.code_pos})`:""}</option>)}
                  </select>
                )}
              </div>
            )}
            <div>
              <label className="label">Date transfert *</label>
              <input className="input" type="date" value={trfForm.date_transfert} onChange={e=>setTrfForm(p=>({...p,date_transfert:e.target.value}))} />
            </div>
          </div>

          {/* Series */}
          {seriesDispos.length > 0 && (
            <div>
              <div className="flex items-center justify-between mb-2">
                <label className="label mb-0">
                  {filteredSeries.length} series disponibles —
                  <span className="text-blue-600 font-medium ml-1">{seriesSel.length} selectionnees</span>
                </label>
                <div className="flex gap-2">
                  <button onClick={()=>setSeriesSel(filteredSeries.map(s=>s.numero))} className="text-xs text-blue-600 hover:underline font-medium">Tout selectionner</button>
                  <span className="text-gray-300">|</span>
                  <button onClick={()=>setSeriesSel([])} className="text-xs text-red-500 hover:underline">Effacer</button>
                </div>
              </div>
              <input className="input mb-2 text-sm" placeholder="Filtrer series..." value={serieSearch} onChange={e=>setSerieSearch(e.target.value)} />
              <div className="grid grid-cols-6 sm:grid-cols-10 gap-1 max-h-48 overflow-y-auto p-3 bg-gray-50 dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700">
                {filteredSeries.map(s => (
                  <button key={s.id} onClick={()=>setSeriesSel(prev=>prev.includes(s.numero)?prev.filter(n=>n!==s.numero):[...prev,s.numero])}
                    className={"px-1.5 py-1 rounded text-xs font-mono border transition-all " + (seriesSel.includes(s.numero)?"bg-blue-600 text-white border-blue-600":"bg-white dark:bg-gray-700 text-gray-700 dark:text-gray-300 border-gray-200 hover:border-blue-400")}>
                    {s.numero}
                  </button>
                ))}
              </div>
              {seriesSel.length > 0 && <p className="text-xs text-green-600 mt-1 font-medium">{seriesSel.length} serie(s) prete(s)</p>}
            </div>
          )}

          {trfForm.lot_id && seriesDispos.length === 0 && (
            <div className="p-3 bg-yellow-50 rounded-xl border border-yellow-200">
              <p className="text-sm text-yellow-700 font-medium">
                ⚠️ Aucune serie {trfForm.direction==="entrepot_to_commercial"?"disponible":"chez commercial"} pour ce lot.
              </p>
              <p className="text-xs text-yellow-600 mt-1">
                {trfForm.direction==="entrepot_to_commercial"
                  ? "Les series doivent avoir le statut 'disponible'."
                  : "Effectuez d'abord un transfert Entrepot→Commercial."}
              </p>
            </div>
          )}

          <div><label className="label">Notes BL</label><textarea className="input" rows={2} value={trfForm.notes} onChange={e=>setTrfForm(p=>({...p,notes:e.target.value}))} /></div>

          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveTrf}
              disabled={saving||!trfForm.lot_id||seriesSel.length===0||
                (trfForm.direction==="entrepot_to_commercial"&&!trfForm.to_user_id)||
                (trfForm.direction==="commercial_to_pos"&&!trfForm.to_client_id)}
              className="btn-primary min-w-[220px]">
              {saving?"Transfert en cours...":"Confirmer + Generer BL ("+seriesSel.length+" series)"}
            </button>
          </div>
        </div>
      </Modal>

      {/* DETAIL MODALS */}
      {detailModal?.type==="produit" && (
        <Modal isOpen={true} onClose={()=>setDetailModal(null)} title={detailModal.data.nom} size="md">
          <div className="space-y-1">
            {[
              {label:"Nom",value:detailModal.data.nom},
              {label:"Description",value:detailModal.data.description},
              {label:"Reference",value:detailModal.data.reference},
              {label:"Code-barres",value:detailModal.data.code_barres},
              {label:"Categorie",value:catName(detailModal.data.categorie_id)},
              {label:"Prix achat",value:detailModal.data.prix_achat!=null?formatMoney(parseFloat(detailModal.data.prix_achat)):null},
              {label:"Prix vente",value:detailModal.data.prix_vente!=null?formatMoney(parseFloat(detailModal.data.prix_vente)):null},
              {label:"Prix unitaire",value:detailModal.data.prix_unitaire!=null?formatMoney(parseFloat(detailModal.data.prix_unitaire)):null},
              {label:"Unite",value:detailModal.data.unite},
              {label:"Emplacement",value:detailModal.data.emplacement},
              {label:"Fournisseur",value:detailModal.data.fournisseur},
              {label:"Stock min.",value:detailModal.data.stock_minimum!=null?String(detailModal.data.stock_minimum):null},
            ].filter(i=>i.value!=null&&i.value!=="").map(({label,value})=>(
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-right">{value}</span>
              </div>
            ))}
            <div className="flex justify-end gap-3 pt-3">
              <button onClick={()=>{openEditProduit(detailModal.data);setDetailModal(null)}} className="btn-primary text-sm">Modifier</button>
            </div>
          </div>
        </Modal>
      )}

      {detailModal?.type==="lot" && (
        <Modal isOpen={true} onClose={()=>setDetailModal(null)} title={`Lot ${detailModal.data.kit_debut}→${detailModal.data.kit_fin}`} size="sm">
          <div className="space-y-1">
            {[
              {label:"Produit",value:produitName(detailModal.data.produit_id)},
              {label:"Depot",value:depotName(detailModal.data.depot_id)},
              {label:"Quantite totale",value:String(detailModal.data.quantite)},
              {label:"Disponible",value:String(detailModal.data.total_disponible)},
              {label:"Transfere",value:String(detailModal.data.total_transfere)},
              {label:"Injecte",value:String(detailModal.data.total_injecte)},
              {label:"Date",value:formatDate(detailModal.data.date_lot)},
              {label:"Notes",value:detailModal.data.notes},
            ].filter(i=>i.value&&i.value!=="—").map(({label,value})=>(
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium">{value}</span>
              </div>
            ))}
          </div>
        </Modal>
      )}

      {detailModal?.type==="serie" && (
        <Modal isOpen={true} onClose={()=>setDetailModal(null)} title={`Serie ${detailModal.data.numero}`} size="sm">
          <div className="space-y-1">
            <div className="flex justify-center mb-4"><Badge statut={detailModal.data.statut} variant={getStatutBadge(detailModal.data.statut)} /></div>
            {[
              {label:"Numero",value:detailModal.data.numero},
              {label:"Depot",value:depotName(detailModal.data.depot_id)},
              {label:"Commercial",value:commName(detailModal.data.commercial_id)},
              {label:"Destination",value:detailModal.data.destination_injection||posName(detailModal.data.pos_client_id)},
              {label:"Date trf.",value:formatDate(detailModal.data.date_transfert)},
              {label:"Date inj.",value:formatDate(detailModal.data.date_injection)},
            ].filter(i=>i.value&&i.value!=="—").map(({label,value})=>(
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium">{value}</span>
              </div>
            ))}
          </div>
        </Modal>
      )}

      {detailModal?.type==="transfert" && (
        <Modal isOpen={true} onClose={()=>setDetailModal(null)} title={`BL — ${detailModal.data.numero}`} size="md">
          <div className="space-y-1">
            {[
              {label:"Produit",value:produitName(detailModal.data.produit_id)},
              {label:"Depot",value:depotName(detailModal.data.depot_id)},
              {label:"Quantite",value:`${detailModal.data.quantite} serie(s)`},
              {label:"Expediteur",value:commName(detailModal.data.from_user_id||detailModal.data.expediteur_id)},
              {label:"Vers commercial",value:detailModal.data.to_user_id?commName(detailModal.data.to_user_id):null},
              {label:"Vers POS",value:detailModal.data.to_client_id?posName(detailModal.data.to_client_id):null},
              {label:"Date",value:formatDate(detailModal.data.date_transfert)},
              {label:"Notes",value:detailModal.data.notes},
            ].filter(i=>i.value!=null&&i.value!=="—").map(({label,value})=>(
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium">{value}</span>
              </div>
            ))}
            <div className="flex justify-end gap-2 pt-3">
              <button onClick={()=>{handleViewBL(detailModal.data.id,detailModal.data.numero);setDetailModal(null)}} disabled={pdfLoading} className="btn-secondary text-sm">👁 Voir BL</button>
              <button onClick={()=>{handlePrintBL(detailModal.data.id);setDetailModal(null)}} disabled={pdfLoading} className="btn-secondary text-sm">🖨 Imprimer</button>
              <button onClick={()=>{handleDownloadBL(detailModal.data.id,detailModal.data.numero);setDetailModal(null)}} disabled={pdfLoading} className="btn-primary text-sm">⬇ BL PDF</button>
            </div>
          </div>
        </Modal>
      )}

      {/* PDF VIEWER */}
      {pdfModal.open && pdfModal.url && (
        <div className="fixed inset-0 z-50 flex flex-col bg-black/90">
          <div className="flex items-center justify-between px-6 py-3 bg-gray-900 border-b border-gray-700">
            <span className="text-white font-medium">{pdfModal.title}</span>
            <div className="flex gap-3">
              <button onClick={()=>{const w=window.open(pdfModal.url);if(w)w.onload=()=>w.print()}} className="btn-secondary text-sm">🖨 Imprimer</button>
              <button onClick={()=>{const a=document.createElement("a");a.href=pdfModal.url;a.download=pdfModal.title+".pdf";a.click()}} className="btn-primary text-sm">⬇ Telecharger</button>
              <button onClick={()=>{setPdfModal({open:false,url:null,title:""});URL.revokeObjectURL(pdfModal.url)}} className="text-white hover:text-gray-300 text-xl px-2">✕</button>
            </div>
          </div>
          <iframe src={pdfModal.url} className="flex-1 w-full border-0 bg-white" title="PDF" />
        </div>
      )}
    </div>
  )
}
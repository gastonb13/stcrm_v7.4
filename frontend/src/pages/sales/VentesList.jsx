import { useEffect, useState, useCallback, useRef } from "react"
import API from "../../api"
import Modal from "../../components/ui/Modal"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import { sidebarEvents } from "../../components/layout/Sidebar"

const fmt = v => parseFloat(v||0).toLocaleString("fr-TN",{minimumFractionDigits:3})
const ST_CLS = {ouverte:"bg-yellow-100 text-yellow-700",validee:"bg-green-100 text-green-700",annulee:"bg-red-100 text-red-600"}
const MODES  = {especes:"💵 Espèces",cheque:"🏦 Chèque",virement:"💳 Virement",carte:"💳 Carte",mixte:"🔀 Mixte"}

const EMPTY_LIGNE = {produit_id:null,designation:"",quantite:1,prix_unitaire:0,remise_ligne:0}

export default function VentesList() {
  const [ventes,setVentes]     = useState([])
  const [clients,setClients]   = useState([])
  const [produits,setProduits] = useState([])
  const [stats,setStats]       = useState(null)
  const [total,setTotal]       = useState(0)
  const [page,setPage]         = useState(1)
  const [search,setSearch]     = useState("")
  const [loading,setLoading]   = useState(true)
  const [caisseOpen,setCaisseOpen] = useState(false)
  const [detailOpen,setDetailOpen] = useState(false)
  const [selected,setSelected] = useState(null)
  const [saving,setSaving]     = useState(false)

  // Caisse state
  const [lignes,setLignes]     = useState([{...EMPTY_LIGNE}])
  const [clientId,setClientId] = useState("")
  const [mode,setMode]         = useState("especes")
  const [remise,setRemise]     = useState(0)
  const [tva,setTva]           = useState(19)
  const [notes,setNotes]       = useState("")
  const [mEspeces,setMEspeces] = useState(0)
  const [mCarte,setMCarte]     = useState(0)
  const [mCheque,setMCheque]   = useState(0)
  const [cSearch,setCSearch]   = useState("")
  const searchRef = useRef(null)

  const loadVentes = useCallback(async()=>{
    setLoading(true)
    try {
      const p={page,page_size:20}; if(search) p.search=search
      const {data}=await API.get("/ventes/",{params:p})
      setVentes(data.results||[]); setTotal(data.total||0)
    } finally { setLoading(false) }
  },[page,search])

  const loadStats = async()=>{
    try { const {data}=await API.get("/ventes/stats"); setStats(data) } catch {}
  }

  useEffect(()=>{ loadVentes(); loadStats() },[loadVentes])
  useEffect(()=>{ setPage(1) },[search])

  useEffect(()=>{
    API.get("/clients/liste").then(({data})=>setClients(Array.isArray(data)?data:[])).catch(()=>{})
    API.get("/inventaire/produits",{params:{page_size:500}}).then(({data})=>setProduits(data.results||[])).catch(()=>{})
  },[])

  useEffect(()=>{
    const h=()=>{ openCaisse() }
    sidebarEvents.on("new-vente",h); return ()=>sidebarEvents.off("new-vente",h)
  },[])

  const openCaisse = ()=>{
    setLignes([{...EMPTY_LIGNE}]); setClientId(""); setMode("especes")
    setRemise(0); setTva(19); setNotes(""); setMEspeces(0); setMCarte(0); setMCheque(0); setCSearch("")
    setCaisseOpen(true)
  }

  // Calculs
  const sousTotal = lignes.reduce((s,l)=>s+((parseFloat(l.quantite)||0)*(parseFloat(l.prix_unitaire)||0))-(parseFloat(l.remise_ligne)||0),0)
  const base      = sousTotal - (parseFloat(remise)||0)
  const tvaAmt    = base * (parseFloat(tva)||0) / 100
  const totalTTC  = base + tvaAmt
  const monnaie   = mode==="especes" ? (parseFloat(mEspeces)||0) - totalTTC : 0

  const addLigne  = ()=>setLignes(l=>[...l,{...EMPTY_LIGNE}])
  const delLigne  = i=>setLignes(l=>l.filter((_,idx)=>idx!==i))
  const updLigne  = (i,k,v)=>{ const l=[...lignes]; l[i]={...l[i],[k]:v}; setLignes(l) }

  const selProduit = (i,pid)=>{
    const p=produits.find(p=>p.id===parseInt(pid))
    const l=[...lignes]
    if(!p){ l[i]={...l[i],produit_id:null}; setLignes(l); return }
    const prix=parseFloat(p.prix_vente||p.prix_unitaire||0)
    l[i]={...l[i],produit_id:p.id,designation:p.nom+(p.reference?` [${p.reference}]`:""),prix_unitaire:prix}
    setLignes(l)
  }

  const filtClients = clients.filter(c=>{
    if(!cSearch.trim()) return true
    const q=cSearch.toLowerCase()
    return c.display_name.toLowerCase().includes(q)||(c.telephone||"").includes(q)
  })

  const save = async(validate=false)=>{
    if(!lignes.some(l=>l.designation.trim())) { alert("Ajoutez au moins un article"); return }
    setSaving(true)
    try {
      const {data}=await API.post("/ventes/",{
        client_id: clientId?parseInt(clientId):null,
        mode_paiement: mode,
        montant_especes: parseFloat(mEspeces)||0,
        montant_carte: parseFloat(mCarte)||0,
        montant_cheque: parseFloat(mCheque)||0,
        remise: parseFloat(remise)||0, tva_taux: parseFloat(tva)||19, notes,
        lignes: lignes.filter(l=>l.designation.trim()).map(l=>({
          produit_id:l.produit_id||null, designation:l.designation.trim(),
          quantite:parseFloat(l.quantite)||1,
          prix_unitaire:parseFloat(l.prix_unitaire)||0,
          remise_ligne:parseFloat(l.remise_ligne)||0
        }))
      })
      if(validate) {
        await API.post(`/ventes/${data.id}/valider`)
        // Ouvrir ticket PDF
        const res=await fetch(`http://127.0.0.1:8800/ventes/${data.id}/ticket`,
          {headers:{Authorization:`Bearer ${localStorage.getItem("token")}`}})
        if(res.ok) window.open(URL.createObjectURL(await res.blob()),"_blank")
      }
      setCaisseOpen(false); loadVentes(); loadStats()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const valider = async(vid)=>{
    try {
      await API.post(`/ventes/${vid}/valider`)
      const res=await fetch(`http://127.0.0.1:8800/ventes/${vid}/ticket`,
        {headers:{Authorization:`Bearer ${localStorage.getItem("token")}`}})
      if(res.ok) window.open(URL.createObjectURL(await res.blob()),"_blank")
      loadVentes(); loadStats()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
  }

  const openDetail = async(vid)=>{
    try { const {data}=await API.get(`/ventes/${vid}`); setSelected(data); setDetailOpen(true) }
    catch{}
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Caisse</h1>
          <p className="text-gray-500 text-sm">{total} vente(s)</p>
        </div>
        <button onClick={openCaisse} className="btn-primary text-base px-6 py-2.5">🛒 Nouvelle vente</button>
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div className="card p-4 border-l-4 border-green-400">
            <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">CA Aujourd'hui</p>
            <p className="text-xl font-bold text-green-600">{fmt(stats.ca_jour)}</p>
            <p className="text-xs text-gray-400">{stats.nb_jour} vente(s)</p>
          </div>
          <div className="card p-4 border-l-4 border-blue-400">
            <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">CA ce mois</p>
            <p className="text-xl font-bold text-blue-600">{fmt(stats.ca_mois)}</p>
          </div>
          <div className="card p-4 border-l-4 border-purple-400">
            <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">CA Total</p>
            <p className="text-xl font-bold text-purple-600">{fmt(stats.ca_total)}</p>
          </div>
          <div className="card p-4 border-l-4 border-gray-300">
            <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">Total ventes</p>
            <p className="text-xl font-bold text-gray-700 dark:text-gray-200">{stats.nb_total}</p>
          </div>
        </div>
      )}

      {/* Filters + table */}
      <div className="flex gap-3"><div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="N° vente..."/></div></div>

      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead><tr><th>N°</th><th>Client</th><th>Date</th><th>Mode</th><th>Total TTC</th><th>Statut</th><th></th></tr></thead>
          <tbody>
            {loading && <tr><td colSpan={7} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"/></div></td></tr>}
            {!loading && ventes.length===0 && <tr><td colSpan={7} className="py-12 text-center text-gray-400"><span className="text-4xl block mb-2">🛒</span>Aucune vente</td></tr>}
            {ventes.map(v=>(
              <tr key={v.id} className="cursor-pointer" onClick={()=>openDetail(v.id)}>
                <td className="font-mono font-semibold text-blue-600">{v.numero}</td>
                <td className="text-sm">{v.client_nom||"—"}</td>
                <td className="text-sm text-gray-500">{v.created_at?.slice(0,16)}</td>
                <td className="text-sm">{MODES[v.mode_paiement]||v.mode_paiement}</td>
                <td className="font-bold">{fmt(v.total_ttc)} TND</td>
                <td><span className={`text-xs px-2 py-1 rounded-lg font-medium ${ST_CLS[v.statut]||"bg-gray-100 text-gray-500"}`}>{v.statut}</span></td>
                <td onClick={e=>e.stopPropagation()}>
                  <div className="flex gap-1">
                    {v.statut==="ouverte" && (
                      <button onClick={()=>valider(v.id)} className="btn-primary px-2.5 py-1.5 text-xs">✅ Valider</button>
                    )}
                    {v.statut==="validee" && (
                      <button onClick={async()=>{
                        const res=await fetch(`http://127.0.0.1:8800/ventes/${v.id}/ticket`,{headers:{Authorization:`Bearer ${localStorage.getItem("token")}`}})
                        if(res.ok) window.open(URL.createObjectURL(await res.blob()),"_blank")
                      }} className="btn-secondary px-2.5 py-1.5 text-xs">🖨 Ticket</button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage}/>
        </div>
      </div>

      {/* ── MODAL CAISSE ── */}
      <Modal isOpen={caisseOpen} onClose={()=>setCaisseOpen(false)} title="🛒 Nouvelle vente" size="xl">
        <div className="space-y-4">
          {/* Client */}
          <div>
            <label className="label">Client (optionnel)</label>
            <div className="flex gap-2 mb-1">
              <input className="input flex-1" placeholder="Chercher client..." value={cSearch} onChange={e=>setCSearch(e.target.value)}/>
              {cSearch&&<button onClick={()=>setCSearch("")} className="btn-secondary px-3">✕</button>}
            </div>
            <select className="input" value={clientId} onChange={e=>setClientId(e.target.value)}>
              <option value="">— Sans client —</option>
              {filtClients.map(c=><option key={c.id} value={c.id}>{c.type==="pos"?"🏪":"👤"} {c.display_name}</option>)}
            </select>
          </div>

          {/* Lignes */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="label mb-0 font-semibold">Articles</label>
              <button onClick={addLigne} className="btn-secondary text-xs px-3 py-1.5">+ Ajouter</button>
            </div>
            <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
              {lignes.map((l,i)=>(
                <div key={i} className="grid grid-cols-12 gap-2 items-end p-2.5 bg-gray-50 dark:bg-gray-800/50 rounded-xl border border-gray-100 dark:border-gray-700">
                  <div className="col-span-3">
                    <label className="text-[9px] text-gray-400 uppercase font-medium">Produit</label>
                    <select className="input text-xs py-1.5" value={l.produit_id||""} onChange={e=>selProduit(i,e.target.value)}>
                      <option value="">Libre</option>
                      {produits.map(p=><option key={p.id} value={p.id}>{p.nom}{p.reference?` [${p.reference}]`:""}</option>)}
                    </select>
                  </div>
                  <div className="col-span-4">
                    <label className="text-[9px] text-gray-400 uppercase font-medium">Désignation *</label>
                    <input className="input text-xs py-1.5" value={l.designation} onChange={e=>updLigne(i,"designation",e.target.value)}/>
                  </div>
                  <div className="col-span-1">
                    <label className="text-[9px] text-gray-400 uppercase font-medium">Qté</label>
                    <input className="input text-xs py-1.5 text-center" type="number" min="0.001" step="any" value={l.quantite} onChange={e=>updLigne(i,"quantite",e.target.value)}/>
                  </div>
                  <div className="col-span-2">
                    <label className="text-[9px] text-gray-400 uppercase font-medium">Prix</label>
                    <input className="input text-xs py-1.5" type="number" min="0" step="any" value={l.prix_unitaire} onChange={e=>updLigne(i,"prix_unitaire",e.target.value)}/>
                  </div>
                  <div className="col-span-2 text-right">
                    <label className="text-[9px] text-gray-400 uppercase font-medium block">Total</label>
                    <span className="text-xs font-bold text-blue-600 block mt-1.5">
                      {fmt((parseFloat(l.quantite)||0)*(parseFloat(l.prix_unitaire)||0)-(parseFloat(l.remise_ligne)||0))}
                    </span>
                    {lignes.length>1&&<button onClick={()=>delLigne(i)} className="text-red-400 text-xs">✕</button>}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Options */}
          <div className="grid grid-cols-3 gap-3">
            <div><label className="label">Remise globale</label><input className="input" type="number" min="0" step="any" value={remise} onChange={e=>setRemise(e.target.value)} placeholder="0.000"/></div>
            <div><label className="label">TVA (%)</label><input className="input" type="number" min="0" step="any" value={tva} onChange={e=>setTva(e.target.value)}/></div>
            <div><label className="label">Mode paiement</label>
              <select className="input" value={mode} onChange={e=>setMode(e.target.value)}>
                {Object.entries(MODES).map(([k,v])=><option key={k} value={k}>{v}</option>)}
              </select>
            </div>
          </div>

          {/* Montants si mixte/espèces */}
          {(mode==="especes"||mode==="mixte") && (
            <div className="grid grid-cols-3 gap-3">
              {mode==="mixte"&&<><div><label className="label">Espèces</label><input className="input" type="number" step="0.001" value={mEspeces} onChange={e=>setMEspeces(e.target.value)}/></div>
              <div><label className="label">Carte</label><input className="input" type="number" step="0.001" value={mCarte} onChange={e=>setMCarte(e.target.value)}/></div>
              <div><label className="label">Chèque</label><input className="input" type="number" step="0.001" value={mCheque} onChange={e=>setMCheque(e.target.value)}/></div></>}
              {mode==="especes"&&<div className="col-span-3">
                <label className="label">Montant reçu (espèces)</label>
                <input className="input text-lg font-bold" type="number" step="0.001" value={mEspeces} onChange={e=>setMEspeces(e.target.value)} placeholder={fmt(totalTTC)}/>
                {parseFloat(mEspeces)>0&&<p className={`text-sm mt-1 font-bold ${monnaie>=0?"text-green-600":"text-red-500"}`}>
                  Monnaie à rendre: {fmt(monnaie)} TND
                </p>}
              </div>}
            </div>
          )}

          {/* Total */}
          <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-2xl">
            <div className="flex justify-between text-sm mb-1"><span className="text-gray-500">Sous-total</span><span>{fmt(sousTotal)} TND</span></div>
            {parseFloat(remise)>0&&<div className="flex justify-between text-sm mb-1"><span className="text-gray-500">Remise</span><span className="text-red-500">-{fmt(remise)} TND</span></div>}
            <div className="flex justify-between text-sm mb-1"><span className="text-gray-500">TVA ({tva}%)</span><span>{fmt(tvaAmt)} TND</span></div>
            <div className="flex justify-between text-xl font-bold text-blue-700 border-t border-blue-200 pt-2 mt-1">
              <span>TOTAL</span><span>{fmt(totalTTC)} TND</span>
            </div>
          </div>

          <div><label className="label">Notes</label><textarea className="input" rows={2} value={notes} onChange={e=>setNotes(e.target.value)}/></div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setCaisseOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={()=>save(false)} disabled={saving} className="btn-secondary">
            💾 Sauvegarder
          </button>
          <button onClick={()=>save(true)} disabled={saving} className="btn-primary px-6">
            {saving?"...":"✅ Valider & Imprimer"}
          </button>
        </div>
      </Modal>

      {/* ── MODAL DÉTAIL ── */}
      {selected && (
        <Modal isOpen={detailOpen} onClose={()=>setDetailOpen(false)} title={`Vente ${selected.numero}`} size="lg">
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              {[["Client",selected.client_nom||"—"],["Vendeur",selected.user_nom||"—"],
                ["Mode",MODES[selected.mode_paiement]||selected.mode_paiement],
                ["Statut",selected.statut],["Date",selected.created_at?.slice(0,16)],
                ["Facture",selected.invoice_id?`#${selected.invoice_id}`:"—"]
              ].map(([l,v])=>(
                <div key={l} className="bg-gray-50 dark:bg-gray-800 rounded-xl p-3">
                  <p className="text-[10px] text-gray-400 uppercase font-bold mb-0.5">{l}</p>
                  <p className="font-medium text-sm text-gray-900 dark:text-white">{v}</p>
                </div>
              ))}
            </div>
            <table className="table text-sm">
              <thead><tr><th>Article</th><th>Qté</th><th>Prix</th><th>Total</th></tr></thead>
              <tbody>
                {selected.lignes?.map(l=>(
                  <tr key={l.id}>
                    <td>{l.designation}</td>
                    <td>{l.quantite}</td>
                    <td>{fmt(l.prix_unitaire)}</td>
                    <td className="font-bold">{fmt(l.total)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="flex justify-between items-center p-4 bg-blue-50 dark:bg-blue-900/20 rounded-xl">
              <div className="text-sm space-y-1">
                <p>Sous-total: <strong>{fmt(selected.sous_total)}</strong></p>
                {parseFloat(selected.remise)>0&&<p>Remise: <strong className="text-red-500">-{fmt(selected.remise)}</strong></p>}
                <p>TVA ({selected.tva_taux}%): <strong>{fmt(selected.tva)}</strong></p>
              </div>
              <div className="text-right">
                <p className="text-2xl font-bold text-blue-700">{fmt(selected.total_ttc)} TND</p>
              </div>
            </div>
            <div className="flex justify-end gap-2">
              {selected.statut==="ouverte"&&<button onClick={()=>{valider(selected.id);setDetailOpen(false)}} className="btn-primary">✅ Valider</button>}
              {selected.statut==="validee"&&<button onClick={async()=>{
                const res=await fetch(`http://127.0.0.1:8800/ventes/${selected.id}/ticket`,{headers:{Authorization:`Bearer ${localStorage.getItem("token")}`}})
                if(res.ok)window.open(URL.createObjectURL(await res.blob()),"_blank")
              }} className="btn-secondary">🖨 Ticket</button>}
            </div>
          </div>
        </Modal>
      )}
    </div>
  )
}

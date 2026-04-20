import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Modal from "../../components/ui/Modal"
import { sidebarEvents } from "../../components/layout/Sidebar"

const TABS = ["Vue globale","Factures","Paiements","Salaires","Opérations"]
const TODAY = new Date().toISOString().split("T")[0]
const EMPTY_OP = {type:"recette",categorie:"",montant:"",description:"",date_op:TODAY,reference:"",notes:""}
const CAT_REC = ["Ventes","Prestations","Paiement client","Remboursement","Subvention","Autre recette"]
const CAT_DEP = ["Salaires","Loyer","Charges sociales","Fournisseur","Carburant","Maintenance","Communication","Autre dépense"]
const INV_STATUTS = {payee:{lbl:"Payées",cls:"bg-green-100 text-green-700"},partiellement_payee:{lbl:"Part. payées",cls:"bg-yellow-100 text-yellow-700"},envoyee:{lbl:"Envoyées",cls:"bg-blue-100 text-blue-700"},brouillon:{lbl:"Brouillons",cls:"bg-gray-100 text-gray-500"},annulee:{lbl:"Annulées",cls:"bg-red-100 text-red-600"}}
const MODE_LBL = {especes:"Espèces",cheque:"Chèque",virement:"Virement",carte:"Carte",autre:"Autre"}

const fmt = v => parseFloat(v||0).toLocaleString("fr-TN",{minimumFractionDigits:3})
const fmtDate = v => v ? new Date(v+"T00:00:00").toLocaleDateString("fr-FR") : "—"

export default function FinanceList() {
  const [tab,setTab] = useState("Vue globale")
  const [stats,setStats] = useState(null); const [loading,setLoading] = useState(true)

  // Factures
  const [invoices,setInvoices]=useState([]); const [invTotal,setInvTotal]=useState(0)
  const [invPage,setInvPage]=useState(1); const [invStatF,setInvStatF]=useState(""); const [invSearch,setInvSearch]=useState(""); const [invLoading,setInvLoading]=useState(false)
  const [expandedInv,setExpandedInv]=useState(null)

  // Paiements
  const [payments,setPayments]=useState([]); const [payTotal,setPayTotal]=useState(0)
  const [payPage,setPayPage]=useState(1); const [paySearch,setPaySearch]=useState(""); const [payLoading,setPayLoading]=useState(false)

  // Salaires
  const [salaires,setSalaires]=useState([]); const [salTotal,setSalTotal]=useState(0)
  const [salPage,setSalPage]=useState(1); const [salSearch,setSalSearch]=useState(""); const [salMois,setSalMois]=useState(""); const [salLoading,setSalLoading]=useState(false)

  // Ops manuelles
  const [ops,setOps]=useState([]); const [opsTotal,setOpsTotal]=useState(0)
  const [opsPage,setOpsPage]=useState(1); const [opsSearch,setOpsSearch]=useState(""); const [opsTypeF,setOpsTypeF]=useState(""); const [opsLoading,setOpsLoading]=useState(false)
  const [opOpen,setOpOpen]=useState(false); const [editOp,setEditOp]=useState(null); const [opForm,setOpForm]=useState(EMPTY_OP); const [catInput,setCatInput]=useState("")
  const [saving,setSaving]=useState(false)

  const loadStats = useCallback(async()=>{
    try { const y=new Date().getFullYear(); const {data}=await API.get("/finance/stats",{params:{annee:y}}); setStats(data) }
    catch {} finally { setLoading(false) }
  },[])

  const loadInv = useCallback(async()=>{
    setInvLoading(true)
    try {
      const p={page:invPage,page_size:20}; if(invStatF)p.statut=invStatF; if(invSearch)p.search=invSearch
      const {data}=await API.get("/finance/factures",{params:p}); setInvoices(data.results||[]); setInvTotal(data.total||0)
    } finally { setInvLoading(false) }
  },[invPage,invStatF,invSearch])

  const loadPay = useCallback(async()=>{
    setPayLoading(true)
    try {
      const p={page:payPage,page_size:20}; if(paySearch)p.search=paySearch
      const {data}=await API.get("/finance/paiements",{params:p}); setPayments(data.results||[]); setPayTotal(data.total||0)
    } finally { setPayLoading(false) }
  },[payPage,paySearch])

  const loadSal = useCallback(async()=>{
    setSalLoading(true)
    try {
      const p={page:salPage,page_size:20}; if(salSearch)p.search=salSearch; if(salMois)p.mois=salMois
      const {data}=await API.get("/finance/salaires",{params:p}); setSalaires(data.results||[]); setSalTotal(data.total||0)
    } finally { setSalLoading(false) }
  },[salPage,salSearch,salMois])

  const loadOps = useCallback(async()=>{
    setOpsLoading(true)
    try {
      const p={page:opsPage,page_size:20,source_type:"manual"}; if(opsSearch)p.search=opsSearch; if(opsTypeF)p.type=opsTypeF
      const {data}=await API.get("/finance/",{params:p}); setOps(data.results||[]); setOpsTotal(data.total||0)
    } finally { setOpsLoading(false) }
  },[opsPage,opsSearch,opsTypeF])

  useEffect(()=>{ loadStats() },[loadStats])
  useEffect(()=>{ if(tab==="Factures")    loadInv() },[tab,loadInv])
  useEffect(()=>{ if(tab==="Paiements")   loadPay() },[tab,loadPay])
  useEffect(()=>{ if(tab==="Salaires")    loadSal() },[tab,loadSal])
  useEffect(()=>{ if(tab==="Opérations") loadOps() },[tab,loadOps])
  useEffect(()=>{ setInvPage(1) },[invStatF,invSearch])
  useEffect(()=>{ setPayPage(1) },[paySearch])
  useEffect(()=>{ setSalPage(1) },[salSearch,salMois])
  useEffect(()=>{ setOpsPage(1) },[opsSearch,opsTypeF])
  useEffect(()=>{
    const h=()=>{ setOpForm(EMPTY_OP); setCatInput(""); setEditOp(null); setOpOpen(true) }
    sidebarEvents.on("new-op",h); return ()=>sidebarEvents.off("new-op",h)
  },[])

  const openPaie = async(eid,sid)=>{
    try {
      const res=await fetch(`http://127.0.0.1:8800/employes/${eid}/salaires/${sid}/paie`,
        {headers:{Authorization:`Bearer ${localStorage.getItem("token")}`}})
      if(!res.ok) throw new Error(`HTTP ${res.status}`)
      window.open(URL.createObjectURL(await res.blob()),"_blank")
    } catch(e){ alert("Erreur PDF: "+e.message) }
  }

  const doSync = async()=>{
    try { await API.post("/finance/sync"); loadStats(); alert("Sync terminé") }
    catch(e){ alert(e.response?.data?.detail||"Erreur sync") }
  }

  const saveOp = async()=>{
    const cat=catInput.trim()
    if(!cat||!opForm.montant||parseFloat(opForm.montant)<=0||!opForm.date_op){alert("Catégorie, montant > 0 et date requis");return}
    setSaving(true)
    try {
      const body={type:opForm.type,categorie:cat,montant:parseFloat(opForm.montant),description:opForm.description||null,date_op:opForm.date_op,reference:opForm.reference||null,notes:opForm.notes||null}
      if(editOp) await API.put(`/finance/${editOp.id}`,body)
      else       await API.post("/finance/",body)
      setOpOpen(false); setOpForm(EMPTY_OP); setCatInput(""); setEditOp(null)
      loadOps(); loadStats()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const delOp = async(id)=>{
    if(!confirm("Supprimer ?")) return
    await API.delete(`/finance/${id}`); loadOps(); loadStats()
  }

  const S = stats

  // Widget card
  const Widget = ({title,amount,sub,border,textColor,icon,onClick,active})=>(
    <button onClick={onClick}
      className={["card p-4 text-left border-l-4 transition-all",border,active?"ring-2 ring-offset-2 ring-blue-400 shadow-md":"hover:shadow-md"].join(" ")}>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">{title}</p>
          <p className={`text-xl font-bold ${textColor}`}>{amount}</p>
          {sub && <p className="text-xs text-gray-400 mt-0.5">{sub}</p>}
        </div>
        <span className="text-2xl">{icon}</span>
      </div>
    </button>
  )

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Finance</h1>
          <p className="text-gray-500 text-sm">Factures · Paiements · Salaires · Opérations</p>
        </div>
        <div className="flex gap-2">
          <button onClick={doSync} className="btn-secondary text-xs px-3 py-2">🔄 Sync</button>
          <button onClick={()=>{setOpForm(EMPTY_OP);setCatInput("");setEditOp(null);setOpOpen(true)}} className="btn-primary">+ Opération</button>
        </div>
      </div>

      {/* Widgets cliquables */}
      {S && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <Widget title="Factures payées" amount={`${fmt(S.factures?.total_ttc_payees)} TND`}
            sub={`${S.factures?.nb_payees} facture(s)`} border="border-green-400" textColor="text-green-600"
            icon="✅" onClick={()=>{setTab("Factures");setInvStatF("payee")}} active={tab==="Factures"&&invStatF==="payee"}/>
          <Widget title="Impayé restant" amount={`${fmt(S.factures?.solde_restant)} TND`}
            sub={`${S.factures?.nb_impayees} facture(s) en attente`} border="border-red-400" textColor="text-red-500"
            icon="⏳" onClick={()=>{setTab("Factures");setInvStatF("envoyee")}} active={tab==="Factures"&&invStatF==="envoyee"}/>
          <Widget title="Paiements reçus" amount={`${fmt(S.paiements?.total_encaisse)} TND`}
            sub={`${S.paiements?.nb} paiement(s)`} border="border-blue-400" textColor="text-blue-600"
            icon="💰" onClick={()=>setTab("Paiements")} active={tab==="Paiements"}/>
          <Widget title="Solde net" amount={`${fmt(S.solde)} TND`}
            sub="Recettes - Dépenses (année)" border={S.solde>=0?"border-purple-400":"border-orange-400"}
            textColor={S.solde>=0?"text-purple-600":"text-orange-500"}
            icon="📊" onClick={()=>setTab("Vue globale")} active={tab==="Vue globale"}/>
        </div>
      )}

      {/* Tabs */}
      <div className="card p-0">
        <div className="flex border-b border-gray-200 dark:border-gray-800 overflow-x-auto">
          {TABS.map(t=>(
            <button key={t} onClick={()=>setTab(t)}
              className={["px-5 py-3 text-sm font-medium whitespace-nowrap border-b-2 -mb-px transition-colors",
                tab===t?"border-blue-600 text-blue-600":"border-transparent text-gray-500 hover:text-gray-700"].join(" ")}>
              {t}
            </button>
          ))}
        </div>

        {/* ── VUE GLOBALE ── */}
        {tab==="Vue globale" && (
          <div className="p-5 space-y-6">
            {loading ? <div className="flex justify-center py-10"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div>
            : !S ? <p className="text-gray-400 text-center py-10">Aucune donnée</p>
            : (
              <>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div className="bg-blue-50 dark:bg-blue-900/20 rounded-2xl p-5">
                    <p className="text-xs font-bold text-blue-600 mb-2">🧾 FACTURES</p>
                    <p className="text-2xl font-bold text-gray-900 dark:text-white">{fmt(S.factures?.total_all_ttc)} <span className="text-sm font-normal text-gray-400">TND</span></p>
                    <div className="mt-2 space-y-1 text-xs">
                      <div className="flex justify-between"><span className="text-gray-500">Encaissé</span><span className="font-semibold text-green-600">+{fmt(S.factures?.total_all_paye)} TND</span></div>
                      <div className="flex justify-between"><span className="text-gray-500">Impayé</span><span className="font-semibold text-red-500">-{fmt(S.factures?.solde_restant)} TND</span></div>
                      <div className="flex justify-between"><span className="text-gray-500">Part. payées</span><span className="font-semibold text-yellow-600">{fmt(S.factures?.total_paye_partiel)} TND</span></div>
                    </div>
                    <div className="flex gap-1 mt-2 flex-wrap">
                      <span className="text-[10px] bg-green-100 text-green-700 px-1.5 py-0.5 rounded">{S.factures?.nb_payees} payées</span>
                      <span className="text-[10px] bg-yellow-100 text-yellow-700 px-1.5 py-0.5 rounded">{S.factures?.nb_impayees} impayées</span>
                      <span className="text-[10px] bg-gray-100 text-gray-500 px-1.5 py-0.5 rounded">{S.factures?.nb_brouillons} brouillons</span>
                    </div>
                  </div>
                  <div className="bg-green-50 dark:bg-green-900/20 rounded-2xl p-5">
                    <p className="text-xs font-bold text-green-600 mb-2">💰 PAIEMENTS</p>
                    <p className="text-2xl font-bold text-gray-900 dark:text-white">{fmt(S.paiements?.total_encaisse)} <span className="text-sm font-normal text-gray-400">TND</span></p>
                    <p className="text-xs text-gray-500 mt-2">{S.paiements?.nb} paiement(s) enregistré(s)</p>
                  </div>
                  <div className="bg-orange-50 dark:bg-orange-900/20 rounded-2xl p-5">
                    <p className="text-xs font-bold text-orange-600 mb-2">👔 MASSE SALARIALE</p>
                    <p className="text-2xl font-bold text-gray-900 dark:text-white">{fmt(S.salaires?.masse_salariale)} <span className="text-sm font-normal text-gray-400">TND</span></p>
                    <p className="text-xs text-gray-500 mt-2">{S.salaires?.nb} fiche(s) de salaire</p>
                  </div>
                </div>
                {S.by_categorie?.length>0 && (
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                    {["recette","depense"].map(t=>{
                      const items=S.by_categorie.filter(c=>c.type===t).slice(0,8)
                      if(!items.length) return null
                      const mx=Math.max(...items.map(i=>i.total),1)
                      return (
                        <div key={t}>
                          <h3 className={`font-semibold mb-3 text-sm ${t==="recette"?"text-green-600":"text-red-500"}`}>{t==="recette"?"📈 Recettes par catégorie":"📉 Dépenses par catégorie"}</h3>
                          <div className="space-y-2">
                            {items.map(c=>(
                              <div key={c.categorie}>
                                <div className="flex justify-between text-xs mb-1">
                                  <span className="text-gray-600 dark:text-gray-300">{c.categorie}</span>
                                  <span className={`font-bold ${t==="recette"?"text-green-600":"text-red-500"}`}>{fmt(c.total)} TND</span>
                                </div>
                                <div className="h-1.5 bg-gray-100 dark:bg-gray-800 rounded-full">
                                  <div className={`h-1.5 rounded-full ${t==="recette"?"bg-green-400":"bg-red-400"}`} style={{width:`${Math.min(100,c.total/mx*100)}%`}}/>
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      )
                    })}
                  </div>
                )}
                {S.monthly?.length>0 && (
                  <div>
                    <h3 className="font-semibold text-sm text-gray-700 dark:text-gray-300 mb-3">📅 Historique mensuel</h3>
                    <div className="overflow-x-auto">
                      <table className="table text-xs">
                        <thead><tr><th>Mois</th><th className="text-green-600">Recettes</th><th className="text-red-500">Dépenses</th><th>Solde</th></tr></thead>
                        <tbody>
                          {(()=>{
                            const bm={}; S.monthly.forEach(r=>{ if(!bm[r.mois])bm[r.mois]={rec:0,dep:0}; if(r.type==="recette")bm[r.mois].rec+=r.total; else bm[r.mois].dep+=r.total })
                            return Object.entries(bm).slice(0,12).map(([m,v])=>(
                              <tr key={m}>
                                <td className="font-mono">{m}</td>
                                <td className="text-green-600 font-medium">+{fmt(v.rec)}</td>
                                <td className="text-red-500 font-medium">-{fmt(v.dep)}</td>
                                <td className={`font-bold ${v.rec-v.dep>=0?"text-blue-600":"text-orange-500"}`}>{v.rec-v.dep>=0?"+":""}{fmt(v.rec-v.dep)}</td>
                              </tr>
                            ))
                          })()}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        )}

        {/* ── FACTURES ── */}
        {tab==="Factures" && (
          <div>
            <div className="flex gap-3 p-4 border-b border-gray-100 dark:border-gray-800 flex-wrap items-center">
              <div className="flex-1"><SearchBar value={invSearch} onChange={setInvSearch} placeholder="N° facture..."/></div>
              {/* Filtres rapides */}
              <div className="flex gap-1 flex-wrap">
                {[{v:"",l:"Toutes"},{v:"payee",l:"✅ Payées"},{v:"partiellement_payee",l:"⚡ Part."},{v:"envoyee",l:"📤 Envoyées"},{v:"brouillon",l:"📝 Brouillons"},{v:"annulee",l:"❌ Annulées"}].map(f=>(
                  <button key={f.v} onClick={()=>setInvStatF(f.v)}
                    className={["text-xs px-3 py-1.5 rounded-lg border font-medium transition-colors",invStatF===f.v?"bg-blue-600 border-blue-600 text-white":"border-gray-200 dark:border-gray-700 text-gray-500 hover:border-gray-300"].join(" ")}>
                    {f.l}
                  </button>
                ))}
              </div>
            </div>
            <table className="table">
              <thead><tr><th>N°</th><th>Client</th><th>Date</th><th>Total TTC</th><th>Encaissé</th><th>Reste</th><th>Statut</th><th></th></tr></thead>
              <tbody>
                {invLoading && <tr><td colSpan={8} className="py-10 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"/></div></td></tr>}
                {!invLoading && invoices.length===0 && <tr><td colSpan={8} className="py-10 text-center text-gray-400">Aucune facture</td></tr>}
                {invoices.map(inv=>(
                  <>
                    <tr key={inv.id} className="cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800/30"
                      onClick={()=>setExpandedInv(expandedInv===inv.id?null:inv.id)}>
                      <td className="font-mono font-semibold text-blue-600 text-sm">{inv.numero}</td>
                      <td className="text-sm">{inv.client_nom}</td>
                      <td className="text-sm text-gray-500">{fmtDate(inv.date_emission)}</td>
                      <td className="font-bold">{fmt(inv.total_ttc)}</td>
                      <td className="text-green-600 font-medium">{fmt(inv.total_paye)}</td>
                      <td className={`font-bold ${inv.solde_restant>0?"text-red-500":"text-gray-400"}`}>{fmt(inv.solde_restant)}</td>
                      <td><span className={`text-xs px-2 py-1 rounded-lg font-medium ${INV_STATUTS[inv.statut]?.cls||"bg-gray-100 text-gray-500"}`}>{INV_STATUTS[inv.statut]?.lbl||inv.statut}</span></td>
                      <td className="text-gray-400 text-xs">{expandedInv===inv.id?"▲":"▼"}</td>
                    </tr>
                    {expandedInv===inv.id && (
                      <tr key={`d-${inv.id}`}>
                        <td colSpan={8} className="bg-gray-50 dark:bg-gray-800/40 px-6 py-3">
                          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-3">
                            <div className="text-xs"><span className="text-gray-400">Type</span><p className="font-medium">{inv.type}</p></div>
                            <div className="text-xs"><span className="text-gray-400">Échéance</span><p className="font-medium">{fmtDate(inv.date_echeance)}</p></div>
                            <div className="text-xs"><span className="text-gray-400">Paiements</span><p className="font-medium">{inv.nb_paiements}</p></div>
                            <div className="text-xs"><span className="text-gray-400">Progression</span>
                              <div className="h-2 bg-gray-200 rounded-full mt-1">
                                <div className="h-2 bg-green-400 rounded-full" style={{width:`${Math.min(100,inv.total_ttc>0?inv.total_paye/inv.total_ttc*100:0)}%`}}/>
                              </div>
                            </div>
                          </div>
                          {inv.paiements?.length>0 ? (
                            <div>
                              <p className="text-xs font-bold text-gray-400 mb-1.5">PAIEMENTS</p>
                              <div className="space-y-1">
                                {inv.paiements.map(p=>(
                                  <div key={p.id} className="flex items-center gap-3 text-xs bg-white dark:bg-gray-900 rounded-lg px-3 py-2">
                                    <span className="font-mono text-gray-400">{p.numero}</span>
                                    <span className="font-bold text-green-600">+{fmt(p.montant)} TND</span>
                                    <span className="bg-gray-100 dark:bg-gray-800 px-2 py-0.5 rounded text-gray-500">{MODE_LBL[p.mode]||p.mode}</span>
                                    <span className="text-gray-400">{fmtDate(p.date_paiement)}</span>
                                    {p.reference&&<span className="text-gray-300 font-mono">{p.reference}</span>}
                                  </div>
                                ))}
                              </div>
                            </div>
                          ) : <p className="text-xs text-gray-400">Aucun paiement</p>}
                        </td>
                      </tr>
                    )}
                  </>
                ))}
              </tbody>
            </table>
            <div className="px-4 py-3 border-t border-gray-100 dark:border-gray-800">
              <Pagination page={invPage} pageSize={20} total={invTotal} onPageChange={setInvPage}/>
            </div>
          </div>
        )}

        {/* ── PAIEMENTS ── */}
        {tab==="Paiements" && (
          <div>
            <div className="flex gap-3 p-4 border-b border-gray-100 dark:border-gray-800">
              <div className="flex-1"><SearchBar value={paySearch} onChange={setPaySearch} placeholder="N° paiement, client..."/></div>
            </div>
            {payments.length>0 && (
              <div className="px-4 py-2 bg-green-50 dark:bg-green-900/10 text-sm text-green-700 border-b border-green-100 dark:border-green-900/20 flex gap-4">
                <span className="font-bold">Total page: {fmt(payments.reduce((s,p)=>s+p.montant,0))} TND</span>
                <span>· {payments.length} paiement(s)</span>
              </div>
            )}
            <table className="table">
              <thead><tr><th>N°</th><th>Facture</th><th>Client</th><th>Date</th><th>Mode</th><th>Montant</th><th>Réf.</th></tr></thead>
              <tbody>
                {payLoading && <tr><td colSpan={7} className="py-10 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"/></div></td></tr>}
                {!payLoading && payments.length===0 && <tr><td colSpan={7} className="py-10 text-center text-gray-400">Aucun paiement</td></tr>}
                {payments.map(p=>(
                  <tr key={p.id}>
                    <td className="font-mono text-sm text-blue-600">{p.numero}</td>
                    <td className="font-mono text-xs text-gray-500">{p.invoice_numero||"—"}</td>
                    <td className="text-sm">{p.client_nom}</td>
                    <td className="text-sm text-gray-500">{fmtDate(p.date_paiement)}</td>
                    <td><span className="text-xs bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-300 px-2 py-1 rounded-lg">{MODE_LBL[p.mode]||p.mode}</span></td>
                    <td className="font-bold text-green-600">+{fmt(p.montant)} TND</td>
                    <td className="text-xs text-gray-400 font-mono">{p.reference||"—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="px-4 py-3 border-t border-gray-100 dark:border-gray-800"><Pagination page={payPage} pageSize={20} total={payTotal} onPageChange={setPayPage}/></div>
          </div>
        )}

        {/* ── SALAIRES ── */}
        {tab==="Salaires" && (
          <div>
            <div className="flex gap-3 p-4 border-b border-gray-100 dark:border-gray-800 flex-wrap">
              <div className="flex-1"><SearchBar value={salSearch} onChange={setSalSearch} placeholder="Nom employé..."/></div>
              <input type="month" value={salMois} onChange={e=>setSalMois(e.target.value)} className="input w-auto"/>
              {salMois&&<button onClick={()=>setSalMois("")} className="btn-secondary px-3">✕</button>}
            </div>
            <table className="table">
              <thead><tr><th>Employé</th><th>Poste</th><th>Mois</th><th>Base</th><th>Bonus</th><th>Déductions</th><th>Net</th><th>Fiche</th></tr></thead>
              <tbody>
                {salLoading && <tr><td colSpan={8} className="py-10 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"/></div></td></tr>}
                {!salLoading && salaires.length===0 && <tr><td colSpan={8} className="py-10 text-center text-gray-400">Aucun salaire</td></tr>}
                {salaires.map(s=>(
                  <tr key={s.id}>
                    <td>
                      <p className="font-semibold text-sm text-gray-900 dark:text-white">{s.employee_nom}</p>
                      <p className="text-xs text-gray-400 font-mono">{s.employee_mat}</p>
                    </td>
                    <td className="text-sm text-gray-500">{s.employee_poste||"—"}</td>
                    <td className="font-mono text-sm">{s.mois?.slice(0,7)}</td>
                    <td className="text-sm">{fmt(s.montant_base)}</td>
                    <td className="text-green-600 text-sm">+{fmt(s.bonus)}</td>
                    <td className="text-red-500 text-sm">-{fmt(s.deductions)}</td>
                    <td className="font-bold text-blue-600">{fmt(s.net)} TND</td>
                    <td>
                      <button onClick={()=>openPaie(s.employee_id,s.id)}
                        className={`text-xs px-2.5 py-1.5 rounded-lg font-medium transition-colors ${s.has_pdf?"bg-green-100 text-green-700 hover:bg-green-200":"bg-gray-100 text-gray-500 hover:bg-gray-200"}`}>
                        {s.has_pdf?"📄 Voir":"🖨 Générer"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="px-4 py-3 border-t border-gray-100 dark:border-gray-800"><Pagination page={salPage} pageSize={20} total={salTotal} onPageChange={setSalPage}/></div>
          </div>
        )}

        {/* ── OPÉRATIONS MANUELLES ── */}
        {tab==="Opérations" && (
          <div>
            <div className="flex gap-3 p-4 border-b border-gray-100 dark:border-gray-800 flex-wrap">
              <div className="flex-1"><SearchBar value={opsSearch} onChange={setOpsSearch} placeholder="Description, catégorie, référence..."/></div>
              <select value={opsTypeF} onChange={e=>setOpsTypeF(e.target.value)} className="input w-auto min-w-[160px]">
                <option value="">Tous types</option><option value="recette">Recettes</option><option value="depense">Dépenses</option>
              </select>
              <button onClick={()=>{setOpForm(EMPTY_OP);setCatInput("");setEditOp(null);setOpOpen(true)}} className="btn-primary text-sm">+ Ajouter</button>
            </div>
            <table className="table">
              <thead><tr><th>Date</th><th>Type</th><th>Catégorie</th><th>Description</th><th>Référence</th><th>Montant</th><th></th></tr></thead>
              <tbody>
                {opsLoading && <tr><td colSpan={7} className="py-10 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"/></div></td></tr>}
                {!opsLoading && ops.length===0 && <tr><td colSpan={7} className="py-10 text-center text-gray-400"><span className="text-3xl block mb-2">💳</span>Aucune opération manuelle</td></tr>}
                {ops.map(op=>(
                  <tr key={op.id}>
                    <td className="text-sm text-gray-500 whitespace-nowrap">{fmtDate(op.date_op)}</td>
                    <td><span className={`text-xs px-2 py-1 rounded-lg font-bold ${op.type==="recette"?"bg-green-100 text-green-700":"bg-red-100 text-red-600"}`}>{op.type==="recette"?"↑":"↓"} {op.type}</span></td>
                    <td><span className="text-xs bg-gray-100 dark:bg-gray-800 text-gray-500 px-2 py-0.5 rounded">{op.categorie}</span></td>
                    <td className="text-sm max-w-[180px] truncate text-gray-600 dark:text-gray-300">{op.description||"—"}</td>
                    <td className="font-mono text-xs text-gray-400">{op.reference||"—"}</td>
                    <td className={`font-bold ${op.type==="recette"?"text-green-600":"text-red-500"}`}>{op.type==="recette"?"+":"-"}{fmt(op.montant)} TND</td>
                    <td>
                      <div className="flex gap-1">
                        <button onClick={()=>{setOpForm({type:op.type,categorie:op.categorie,montant:String(op.montant),description:op.description||"",date_op:op.date_op,reference:op.reference||"",notes:op.notes||""});setCatInput(op.categorie);setEditOp(op);setOpOpen(true)}} className="btn-secondary px-2 py-1.5 text-xs">✏️</button>
                        <button onClick={()=>delOp(op.id)} className="text-red-400 hover:text-red-600 p-1.5 rounded hover:bg-red-50 transition-colors text-xs">🗑</button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="px-4 py-3 border-t border-gray-100 dark:border-gray-800"><Pagination page={opsPage} pageSize={20} total={opsTotal} onPageChange={setOpsPage}/></div>
          </div>
        )}
      </div>

      {/* Modal Opération */}
      <Modal isOpen={opOpen} onClose={()=>setOpOpen(false)} title={editOp?"Modifier":"Nouvelle opération"}>
        <div className="space-y-4">
          <div className="flex gap-3">
            {["recette","depense"].map(t=>(
              <button key={t} onClick={()=>{setOpForm({...opForm,type:t});setCatInput("")}}
                className={["flex-1 py-2.5 rounded-xl font-bold text-sm border-2 transition-colors",opForm.type===t?(t==="recette"?"border-green-500 bg-green-50 text-green-700":"border-red-400 bg-red-50 text-red-600"):"border-gray-200 dark:border-gray-700 text-gray-500 hover:border-gray-300"].join(" ")}>
                {t==="recette"?"📈 Recette":"📉 Dépense"}
              </button>
            ))}
          </div>
          <div>
            <label className="label">Catégorie *</label>
            <input className="input mb-2" value={catInput} onChange={e=>setCatInput(e.target.value)} placeholder="Saisir ou choisir..."/>
            <div className="flex flex-wrap gap-1.5">
              {(opForm.type==="recette"?CAT_REC:CAT_DEP).map(c=>(
                <button key={c} type="button" onClick={()=>setCatInput(c)}
                  className={["text-xs px-2.5 py-1.5 rounded-lg border transition-colors",catInput===c?(opForm.type==="recette"?"bg-green-100 border-green-400 text-green-700":"bg-red-100 border-red-400 text-red-600"):"border-gray-200 dark:border-gray-700 text-gray-500 hover:border-gray-300"].join(" ")}>{c}</button>
              ))}
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div><label className="label">Montant (TND) *</label><input className="input" type="number" step="0.001" min="0" value={opForm.montant} onChange={e=>setOpForm({...opForm,montant:e.target.value})} placeholder="0.000"/></div>
            <div><label className="label">Date *</label><input className="input" type="date" value={opForm.date_op} onChange={e=>setOpForm({...opForm,date_op:e.target.value})}/></div>
          </div>
          <div><label className="label">Description</label><input className="input" value={opForm.description} onChange={e=>setOpForm({...opForm,description:e.target.value})} placeholder="Détails..."/></div>
          <div><label className="label">Référence</label><input className="input" value={opForm.reference} onChange={e=>setOpForm({...opForm,reference:e.target.value})} placeholder="N° pièce, reçu..."/></div>
          {opForm.montant&&parseFloat(opForm.montant)>0&&(
            <div className={`p-3 rounded-xl text-center ${opForm.type==="recette"?"bg-green-50":"bg-red-50"}`}>
              <p className={`font-bold text-lg ${opForm.type==="recette"?"text-green-600":"text-red-500"}`}>{opForm.type==="recette"?"+":"-"}{fmt(opForm.montant)} TND</p>
            </div>
          )}
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setOpOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={saveOp} disabled={saving||!catInput.trim()||!opForm.montant||parseFloat(opForm.montant)<=0} className="btn-primary min-w-[140px]">
            {saving?"Enregistrement...":editOp?"Modifier":"Enregistrer"}
          </button>
        </div>
      </Modal>
    </div>
  )
}

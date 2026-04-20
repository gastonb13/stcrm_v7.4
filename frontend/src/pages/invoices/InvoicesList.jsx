import { useEffect, useState, useCallback } from "react"
import { useNavigate } from "react-router-dom"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Modal from "../../components/ui/Modal"
import { formatDate, formatMoney } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"

const TODAY = new Date().toISOString().split("T")[0]
const EMPTY = {client_id:"",type:"facture",date_emission:TODAY,date_echeance:"",tva_taux:19,notes:"",lignes:[{designation:"",quantite:1,prix_unitaire:0,produit_id:null}]}
const ST = {payee:{cls:"bg-green-100 text-green-700",lbl:"Payée"},partiellement_payee:{cls:"bg-yellow-100 text-yellow-700",lbl:"Part. payée"},envoyee:{cls:"bg-blue-100 text-blue-700",lbl:"Envoyée"},brouillon:{cls:"bg-gray-100 text-gray-600",lbl:"Brouillon"},annulee:{cls:"bg-red-100 text-red-700",lbl:"Annulée"}}

export default function InvoicesList() {
  const nav = useNavigate()
  const [invoices,setInvoices]=useState([])
  const [clients,setClients]=useState([])  // depuis /clients/liste — léger
  const [produits,setProduits]=useState([])
  const [total,setTotal]=useState(0); const [page,setPage]=useState(1)
  const [search,setSearch]=useState(""); const [typeF,setTypeF]=useState(""); const [statF,setStatF]=useState("")
  const [loading,setLoading]=useState(true)
  const [open,setOpen]=useState(false); const [saving,setSaving]=useState(false)
  const [form,setForm]=useState(EMPTY); const [cSearch,setCSearch]=useState("")

  const fetchInvoices = useCallback(async()=>{
    setLoading(true)
    try {
      const p={page,page_size:20}; if(search)p.search=search; if(typeF)p.type=typeF; if(statF)p.statut=statF
      const {data}=await API.get("/factures/",{params:p}); setInvoices(data.results||[]); setTotal(data.total||0)
    } finally{ setLoading(false) }
  },[page,search,typeF,statF])

  useEffect(()=>{fetchInvoices()},[fetchInvoices])
  useEffect(()=>{setPage(1)},[search,typeF,statF])

  useEffect(()=>{
    // Endpoint léger — tous les clients sans pagination ni filtre perm
    API.get("/clients/liste").then(({data})=>setClients(Array.isArray(data)?data:[])).catch(()=>setClients([]))
    API.get("/inventaire/produits",{params:{page_size:500}}).then(({data})=>setProduits(data.results||[])).catch(()=>{})
  },[])

  useEffect(()=>{
    const onF=()=>{setForm({...EMPTY,type:"facture"});setCSearch("");setOpen(true)}
    const onD=()=>{setForm({...EMPTY,type:"devis"});setCSearch("");setOpen(true)}
    sidebarEvents.on("new-facture",onF); sidebarEvents.on("new-devis",onD)
    return ()=>{ sidebarEvents.off("new-facture",onF); sidebarEvents.off("new-devis",onD) }
  },[])

  const filtC = clients.filter(c=>{
    if(!cSearch.trim()) return true
    const q=cSearch.toLowerCase()
    return c.display_name.toLowerCase().includes(q)||(c.telephone||"").includes(q)||(c.code_pos||"").toLowerCase().includes(q)
  })

  const addL=()=>setForm(f=>({...f,lignes:[...f.lignes,{designation:"",quantite:1,prix_unitaire:0,produit_id:null}]}))
  const delL=i=>setForm(f=>({...f,lignes:f.lignes.filter((_,idx)=>idx!==i)}))
  const updL=(i,k,v)=>{const l=[...form.lignes];l[i]={...l[i],[k]:v};setForm(f=>({...f,lignes:l}))}
  const selP=(i,pid)=>{
    const p=produits.find(p=>p.id===parseInt(pid))
    const l=[...form.lignes]
    if(!p){l[i]={...l[i],produit_id:null};setForm(f=>({...f,lignes:l}));return}
    const prix=parseFloat(p.prix_vente||p.prix_unitaire||0)
    l[i]={...l[i],produit_id:p.id,designation:p.nom+(p.reference?` (${p.reference})`:""),prix_unitaire:prix}
    setForm(f=>({...f,lignes:l}))
  }

  const st=form.lignes.reduce((s,l)=>s+(parseFloat(l.quantite)||0)*(parseFloat(l.prix_unitaire)||0),0)
  const tva=st*(parseFloat(form.tva_taux)||0)/100; const ttc=st+tva

  const save=async()=>{
    if(!form.client_id){alert("Sélectionnez un client");return}
    if(!form.date_emission){alert("Date requise");return}
    const empty=form.lignes.filter(l=>!l.designation.trim())
    if(empty.length){alert("Toutes les lignes doivent avoir une désignation");return}
    setSaving(true)
    try{
      await API.post("/factures/",{client_id:parseInt(form.client_id),type:form.type,date_emission:form.date_emission,date_echeance:form.date_echeance||null,tva_taux:parseFloat(form.tva_taux)||19,notes:form.notes||"",lignes:form.lignes.map(l=>({designation:l.designation.trim()||"Article",quantite:parseFloat(l.quantite)||1,prix_unitaire:parseFloat(l.prix_unitaire)||0,produit_id:l.produit_id||null}))})
      setOpen(false); setForm(EMPTY); fetchInvoices()
    }catch(e){alert(e.response?.data?.detail||"Erreur")}
    finally{setSaving(false)}
  }

  const openPDF=async(id)=>{
    try{
      const res=await fetch(`http://127.0.0.1:8800/factures/${id}/pdf`,{headers:{Authorization:`Bearer ${localStorage.getItem("token")}`}})
      if(!res.ok)throw new Error(`HTTP ${res.status}`)
      const blob=await res.blob(); if(blob.size<200)throw new Error("PDF vide")
      window.open(URL.createObjectURL(blob),"_blank")
    }catch(e){alert("Erreur PDF: "+e.message)}
  }

  return(
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div><h1 className="text-2xl font-bold text-gray-900 dark:text-white">Factures & Devis</h1><p className="text-gray-500 text-sm mt-0.5">{total} document(s)</p></div>
        <div className="flex gap-2">
          <button onClick={()=>{setForm({...EMPTY,type:"devis"});setCSearch("");setOpen(true)}} className="btn-secondary">+ Devis</button>
          <button onClick={()=>{setForm({...EMPTY,type:"facture"});setCSearch("");setOpen(true)}} className="btn-primary">+ Facture</button>
        </div>
      </div>
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Rechercher..."/></div>
        <select value={typeF} onChange={e=>setTypeF(e.target.value)} className="input w-auto min-w-[140px]">
          <option value="">Tous types</option><option value="facture">Facture</option><option value="devis">Devis</option>
        </select>
        <select value={statF} onChange={e=>setStatF(e.target.value)} className="input w-auto min-w-[160px]">
          <option value="">Tous statuts</option>
          {Object.entries(ST).map(([k,v])=><option key={k} value={k}>{v.lbl}</option>)}
        </select>
      </div>
      <div className="card p-0 overflow-hidden">
        <table className="table"><thead><tr><th>Numéro</th><th>Type</th><th>Client</th><th>Date</th><th>Total TTC</th><th>Statut</th><th></th></tr></thead>
          <tbody>
            {loading?<tr><td colSpan={7} className="py-16 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
            :invoices.length===0?<tr><td colSpan={7} className="py-16 text-center text-gray-400"><span className="text-4xl block mb-2">🧾</span>Aucune facture</td></tr>
            :invoices.map(inv=>{
              const s=ST[inv.statut]||{cls:"bg-gray-100 text-gray-600",lbl:inv.statut}
              const cl=clients.find(c=>c.id===inv.client_id)
              return(
                <tr key={inv.id} onClick={()=>nav("/factures/"+inv.id)} className="cursor-pointer">
                  <td className="font-mono font-semibold text-blue-600">{inv.numero}</td>
                  <td><span className={`text-xs px-2 py-1 rounded-lg font-medium ${inv.type==="devis"?"bg-purple-100 text-purple-700":"bg-blue-100 text-blue-700"}`}>{inv.type}</span></td>
                  <td className="text-gray-700 dark:text-gray-300">{cl?.display_name||`Client #${inv.client_id}`}</td>
                  <td className="text-gray-500 text-sm">{formatDate(inv.date_emission)}</td>
                  <td className="font-bold">{formatMoney(inv.total_ttc)}</td>
                  <td><span className={`text-xs px-2 py-1 rounded-lg font-medium ${s.cls}`}>{s.lbl}</span></td>
                  <td onClick={e=>e.stopPropagation()}>
                    <button onClick={()=>openPDF(inv.id)} className="btn-secondary px-2.5 py-1.5 text-xs">📄 PDF</button>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800"><Pagination page={page} pageSize={20} total={total} onPageChange={setPage}/></div>
      </div>

      <Modal isOpen={open} onClose={()=>setOpen(false)} title={`Nouveau ${form.type==="devis"?"Devis":"Facture"}`} size="xl">
        <div className="space-y-5">
          <div>
            <label className="label">Client * <span className="text-gray-400 font-normal text-xs">({clients.length} disponibles)</span></label>
            <div className="flex gap-2 mb-2">
              <input className="input flex-1" placeholder="Chercher client..." value={cSearch} onChange={e=>setCSearch(e.target.value)} autoComplete="off"/>
              {cSearch&&<button onClick={()=>setCSearch("")} className="btn-secondary px-3">✕</button>}
            </div>
            <select className="input" value={form.client_id} onChange={e=>setForm({...form,client_id:e.target.value})} size={Math.min(7,filtC.length+1)}>
              <option value="">— Sélectionner —</option>
              {filtC.map(c=><option key={c.id} value={c.id}>{c.type==="pos"?"🏪":"👤"} {c.display_name}{c.telephone?` — ${c.telephone}`:""}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div><label className="label">Type</label><select className="input" value={form.type} onChange={e=>setForm({...form,type:e.target.value})}><option value="facture">Facture</option><option value="devis">Devis</option></select></div>
            <div><label className="label">Date *</label><input className="input" type="date" value={form.date_emission} onChange={e=>setForm({...form,date_emission:e.target.value})}/></div>
            <div><label className="label">Échéance</label><input className="input" type="date" value={form.date_echeance} onChange={e=>setForm({...form,date_echeance:e.target.value})}/></div>
            <div><label className="label">TVA (%)</label><input className="input" type="number" min="0" value={form.tva_taux} onChange={e=>setForm({...form,tva_taux:e.target.value})}/></div>
          </div>
          <div>
            <div className="flex items-center justify-between mb-2"><label className="label mb-0 font-semibold">Lignes</label><button onClick={addL} className="btn-secondary text-xs px-3 py-1.5">+ Ajouter</button></div>
            <div className="space-y-2">
              {form.lignes.map((l,i)=>(
                <div key={i} className="grid grid-cols-12 gap-2 items-end p-3 bg-gray-50 dark:bg-gray-800/50 rounded-xl border border-gray-100 dark:border-gray-700">
                  <div className="col-span-3"><label className="text-[10px] text-gray-400 uppercase font-medium">Produit</label>
                    <select className="input text-xs py-1.5" value={l.produit_id||""} onChange={e=>selP(i,e.target.value)}>
                      <option value="">Libre</option>
                      {produits.map(p=><option key={p.id} value={p.id}>{p.nom}{p.reference?` [${p.reference}]`:""}</option>)}
                    </select>
                  </div>
                  <div className="col-span-4"><label className="text-[10px] text-gray-400 uppercase font-medium">Désignation *</label><input className="input text-sm py-1.5" value={l.designation} onChange={e=>updL(i,"designation",e.target.value)}/></div>
                  <div className="col-span-1"><label className="text-[10px] text-gray-400 uppercase font-medium">Qté</label><input className="input text-sm py-1.5 text-center" type="number" min="0.001" step="any" value={l.quantite} onChange={e=>updL(i,"quantite",e.target.value)}/></div>
                  <div className="col-span-2"><label className="text-[10px] text-gray-400 uppercase font-medium">Prix HT</label><input className="input text-sm py-1.5" type="number" min="0" step="any" value={l.prix_unitaire} onChange={e=>updL(i,"prix_unitaire",e.target.value)}/></div>
                  <div className="col-span-2 text-right"><label className="text-[10px] text-gray-400 uppercase font-medium block">Total HT</label>
                    <span className="text-sm font-bold text-blue-600 block mt-1.5">{formatMoney((parseFloat(l.quantite)||0)*(parseFloat(l.prix_unitaire)||0))}</span>
                    {form.lignes.length>1&&<button onClick={()=>delL(i)} className="text-red-400 text-xs mt-0.5">✕</button>}
                  </div>
                </div>
              ))}
            </div>
          </div>
          <div className="flex justify-end">
            <div className="min-w-[220px] p-4 bg-gray-50 dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 space-y-1.5">
              <div className="flex justify-between gap-8 text-sm"><span className="text-gray-500">Sous-total HT</span><span>{formatMoney(st)}</span></div>
              <div className="flex justify-between gap-8 text-sm"><span className="text-gray-500">TVA ({form.tva_taux}%)</span><span>{formatMoney(tva)}</span></div>
              <div className="flex justify-between gap-8 text-base font-bold text-blue-600 border-t border-gray-200 dark:border-gray-700 pt-1.5"><span>Total TTC</span><span>{formatMoney(ttc)}</span></div>
            </div>
          </div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={form.notes} onChange={e=>setForm({...form,notes:e.target.value})}/></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={save} disabled={saving||!form.client_id||!form.date_emission} className="btn-primary min-w-[180px]">
              {saving?"Enregistrement...":form.type==="devis"?"Créer le devis":"Créer la facture"}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  )
}

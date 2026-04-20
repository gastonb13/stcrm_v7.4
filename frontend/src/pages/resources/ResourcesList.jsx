import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Modal from "../../components/ui/Modal"
import { sidebarEvents } from "../../components/layout/Sidebar"
import useAuthStore from "../../store/authStore"

const EMPTY_RES  = {type:"equipement",nom:"",description:"",numero_serie:"",immatriculation:"",marque:"",modele:"",annee:"",notes:""}
const TYPES      = {vehicule:"Véhicule",equipement:"Équipement",autre:"Autre"}
const STATUTS    = {disponible:"Disponible",assigne:"Assigné",maintenance:"Maintenance",hors_service:"Hors service"}
const ST_CLS     = {disponible:"bg-green-100 text-green-700",assigne:"bg-blue-100 text-blue-700",maintenance:"bg-yellow-100 text-yellow-700",hors_service:"bg-red-100 text-red-700"}
const TYPE_ICON  = {vehicule:"🚗",equipement:"🖥️",autre:"📦"}

export default function ResourcesList() {
  const { user }  = useAuthStore()
  const [resources,setResources] = useState([])
  const [employees,setEmployees] = useState([])  // liste simplifiée pour les selects
  const [total,setTotal]         = useState(0)
  const [page,setPage]           = useState(1)
  const [search,setSearch]       = useState("")
  const [typeF,setTypeF]         = useState("")
  const [statF,setStatF]         = useState("")
  const [loading,setLoading]     = useState(true)
  const [open,setOpen]           = useState(false)
  const [assignOpen,setAssignOpen] = useState(false)
  const [detailOpen,setDetailOpen] = useState(false)
  const [saving,setSaving]       = useState(false)
  const [form,setForm]           = useState(EMPTY_RES)
  const [selected,setSelected]   = useState(null)
  const [assignForm,setAssignForm] = useState({employee_id:"",date_debut:new Date().toISOString().split("T")[0],notes:""})

  const load = useCallback(async()=>{
    setLoading(true)
    try {
      const p={page,page_size:20}
      if(search) p.search=search; if(typeF) p.type=typeF; if(statF) p.statut=statF
      const {data}=await API.get("/ressources/",{params:p})
      setResources(data.results||[]); setTotal(data.total||0)
    } finally { setLoading(false) }
  },[page,search,typeF,statF])

  useEffect(()=>{load()},[load])
  useEffect(()=>{setPage(1)},[search,typeF,statF])

  // Charge la liste simplifiée des employés actifs (endpoint dédié)
  useEffect(()=>{
    API.get("/employes/liste")
      .then(({data})=>setEmployees(Array.isArray(data)?data:[]))
      .catch(()=>setEmployees([]))
  },[])

  useEffect(()=>{
    const h=()=>{setForm(EMPTY_RES);setOpen(true)}
    sidebarEvents.on("new-ressource",h); return ()=>sidebarEvents.off("new-ressource",h)
  },[])

  const loadDetail = async(rid)=>{
    try {
      const {data}=await API.get(`/ressources/${rid}`)
      setSelected(data); setDetailOpen(true)
    } catch { /* ignore */ }
  }

  const save = async()=>{
    if(!form.nom.trim()){alert("Nom requis");return}
    setSaving(true)
    try {
      const body={...form}; if(!body.annee) delete body.annee
      await API.post("/ressources/",body); setOpen(false); setForm(EMPTY_RES); load()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const delRes = async(rid,e)=>{
    e.stopPropagation()
    if(!confirm("Supprimer cette ressource ?")) return
    await API.delete(`/ressources/${rid}`); load()
  }

  const assign = async()=>{
    if(!assignForm.employee_id){alert("Sélectionnez un employé");return}
    setSaving(true)
    try {
      await API.post(`/ressources/${selected.id}/affecter`,{
        employee_id:parseInt(assignForm.employee_id),
        date_debut:assignForm.date_debut,
        notes:assignForm.notes||null
      })
      setAssignOpen(false)
      setAssignForm({employee_id:"",date_debut:new Date().toISOString().split("T")[0],notes:""})
      await loadDetail(selected.id); load()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const returnRes = async(aid)=>{
    if(!confirm("Marquer comme retourné ?")) return
    await API.post(`/ressources/assignments/${aid}/retourner`)
    await loadDetail(selected.id); load()
  }

  const FMT = v=>v?new Date(v).toLocaleDateString("fr-FR"):"—"

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Ressources</h1>
          <p className="text-gray-500 text-sm mt-0.5">{total} ressource(s)</p>
        </div>
        {user?.is_admin && (
          <button onClick={()=>{setForm(EMPTY_RES);setOpen(true)}} className="btn-primary">+ Nouvelle ressource</button>
        )}
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Nom, immatriculation, numéro de série..."/></div>
        <select value={typeF} onChange={e=>setTypeF(e.target.value)} className="input w-auto min-w-[150px]">
          <option value="">Tous types</option>
          {Object.entries(TYPES).map(([k,v])=><option key={k} value={k}>{v}</option>)}
        </select>
        <select value={statF} onChange={e=>setStatF(e.target.value)} className="input w-auto min-w-[150px]">
          <option value="">Tous statuts</option>
          {Object.entries(STATUTS).map(([k,v])=><option key={k} value={k}>{v}</option>)}
        </select>
      </div>

      {/* Table */}
      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead>
            <tr><th>Type</th><th>Nom</th><th>Marque / Modèle</th><th>Identifiant</th><th>Statut</th><th>Affecté à</th><th></th></tr>
          </thead>
          <tbody>
            {loading && (
              <tr><td colSpan={7} className="py-16 text-center">
                <div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div>
              </td></tr>
            )}
            {!loading && resources.length===0 && (
              <tr><td colSpan={7} className="py-16 text-center text-gray-400">
                <span className="text-4xl block mb-2">🚗</span>Aucune ressource
              </td></tr>
            )}
            {resources.map(r=>(
              <tr key={r.id} className="cursor-pointer" onClick={()=>loadDetail(r.id)}>
                <td><span className="text-xl" title={TYPES[r.type]}>{TYPE_ICON[r.type]||"📦"}</span></td>
                <td className="font-semibold text-gray-900 dark:text-white">{r.nom}</td>
                <td className="text-gray-500 text-sm">
                  {[r.marque,r.modele].filter(Boolean).join(" ")||"—"}
                  {r.annee&&<span className="text-gray-400 ml-1">({r.annee})</span>}
                </td>
                <td className="font-mono text-xs text-gray-500">{r.immatriculation||r.numero_serie||"—"}</td>
                <td>
                  <span className={`text-xs px-2 py-1 rounded-lg font-medium ${ST_CLS[r.statut]||"bg-gray-100 text-gray-500"}`}>
                    {STATUTS[r.statut]||r.statut}
                  </span>
                </td>
                <td>
                  {r.assigned_to
                    ? <span className="text-sm text-blue-600 font-medium">{r.assigned_to.prenom} {r.assigned_to.nom}</span>
                    : <span className="text-gray-300">—</span>}
                </td>
                <td onClick={e=>e.stopPropagation()}>
                  <div className="flex gap-1">
                    <button onClick={()=>loadDetail(r.id)} className="btn-secondary px-2 py-1.5 text-xs">👁</button>
                    {user?.is_admin && (
                      <button onClick={e=>delRes(r.id,e)} className="text-red-400 hover:text-red-600 p-1.5 rounded-lg hover:bg-red-50 transition-colors">🗑</button>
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

      {/* Modal Création */}
      <Modal isOpen={open} onClose={()=>setOpen(false)} title="Nouvelle ressource" size="lg">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="label">Type</label>
            <select className="input" value={form.type} onChange={e=>setForm({...form,type:e.target.value})}>
              {Object.entries(TYPES).map(([k,v])=><option key={k} value={k}>{TYPE_ICON[k]} {v}</option>)}
            </select>
          </div>
          <div><label className="label">Nom *</label><input className="input" value={form.nom} onChange={e=>setForm({...form,nom:e.target.value})}/></div>
          <div><label className="label">Marque</label><input className="input" value={form.marque} onChange={e=>setForm({...form,marque:e.target.value})}/></div>
          <div><label className="label">Modèle</label><input className="input" value={form.modele} onChange={e=>setForm({...form,modele:e.target.value})}/></div>
          <div><label className="label">Année</label><input className="input" type="number" min="1990" max="2030" value={form.annee} onChange={e=>setForm({...form,annee:e.target.value})}/></div>
          {form.type==="vehicule"
            ? <div><label className="label">Immatriculation</label><input className="input" value={form.immatriculation} onChange={e=>setForm({...form,immatriculation:e.target.value})}/></div>
            : <div><label className="label">Numéro de série</label><input className="input" value={form.numero_serie} onChange={e=>setForm({...form,numero_serie:e.target.value})}/></div>
          }
          <div className="sm:col-span-2"><label className="label">Description</label><input className="input" value={form.description} onChange={e=>setForm({...form,description:e.target.value})}/></div>
          <div className="sm:col-span-2"><label className="label">Notes</label><textarea className="input" rows={2} value={form.notes} onChange={e=>setForm({...form,notes:e.target.value})}/></div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={save} disabled={saving||!form.nom.trim()} className="btn-primary">{saving?"...":"Créer"}</button>
        </div>
      </Modal>

      {/* Modal Détail */}
      {selected && (
        <Modal isOpen={detailOpen} onClose={()=>setDetailOpen(false)} title={`${TYPE_ICON[selected.type]||"📦"} ${selected.nom}`} size="xl">
          <div className="space-y-5">
            {/* Info grid */}
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
              {[
                ["Type",   TYPES[selected.type]||selected.type],
                ["Statut", STATUTS[selected.statut]||selected.statut],
                ["Marque", selected.marque||"—"],
                ["Modèle", selected.modele||"—"],
                ["Année",  selected.annee||"—"],
                ["Immatriculation", selected.immatriculation||"—"],
                ["N° série", selected.numero_serie||"—"],
              ].map(([l,v])=>(
                <div key={l} className="bg-gray-50 dark:bg-gray-800 rounded-xl p-3">
                  <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">{l}</p>
                  <p className="font-medium text-gray-900 dark:text-white text-sm">{String(v)}</p>
                </div>
              ))}
            </div>

            {/* Affectation actuelle */}
            {selected.assigned_to ? (
              <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-xl flex items-center justify-between gap-4 flex-wrap">
                <div>
                  <p className="text-xs font-bold text-blue-500 mb-1">AFFECTÉ À</p>
                  <p className="font-bold text-gray-900 dark:text-white">
                    {selected.assigned_to.prenom} {selected.assigned_to.nom}
                  </p>
                  {selected.assigned_to.poste&&<p className="text-xs text-gray-500">{selected.assigned_to.poste}</p>}
                  <p className="text-xs text-gray-400 mt-1">Depuis : {FMT(selected.assigned_to.date_debut)}</p>
                </div>
                {user?.is_admin && (
                  <button onClick={()=>returnRes(selected.assigned_to.assignment_id)} className="btn-secondary text-sm">
                    ↩ Marquer retourné
                  </button>
                )}
              </div>
            ) : user?.is_admin && (
              <div className="flex justify-center">
                <button
                  onClick={()=>{
                    setAssignForm({employee_id:"",date_debut:new Date().toISOString().split("T")[0],notes:""})
                    setAssignOpen(true)
                  }}
                  className="btn-primary"
                >
                  ➕ Affecter à un employé
                </button>
              </div>
            )}

            {/* Historique */}
            {selected.historique?.length>0 && (
              <div>
                <h4 className="font-semibold text-gray-700 dark:text-gray-300 mb-3">Historique d'affectation</h4>
                <div className="space-y-2">
                  {selected.historique.map(h=>(
                    <div key={h.id} className={`flex items-center justify-between p-3 rounded-xl text-sm ${!h.date_fin?"bg-blue-50 dark:bg-blue-900/20":"bg-gray-50 dark:bg-gray-800"}`}>
                      <div>
                        <span className="font-medium">{h.employee_nom}</span>
                        {h.employee_poste&&<span className="text-gray-400 ml-2 text-xs">{h.employee_poste}</span>}
                      </div>
                      <div className="text-right text-xs text-gray-500">
                        <p>{FMT(h.date_debut)} → {h.date_fin?FMT(h.date_fin):<span className="text-blue-500 font-medium">Actuel</span>}</p>
                        {h.notes&&<p className="text-gray-400 mt-0.5">{h.notes}</p>}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </Modal>
      )}

      {/* Modal Affecter */}
      <Modal isOpen={assignOpen} onClose={()=>setAssignOpen(false)} title={`Affecter : ${selected?.nom||""}`}>
        <div className="space-y-4">
          <div>
            <label className="label">Employé * <span className="text-gray-400 font-normal text-xs">({employees.length} actifs)</span></label>
            <select className="input" value={assignForm.employee_id}
              onChange={e=>setAssignForm({...assignForm,employee_id:e.target.value})}>
              <option value="">— Sélectionner un employé —</option>
              {employees.map(e=>(
                <option key={e.id} value={e.id}>
                  {e.prenom} {e.nom}
                  {e.poste?` — ${e.poste}`:""}
                  {e.departement?` (${e.departement})`:""}
                </option>
              ))}
            </select>
            {employees.length===0 && (
              <p className="text-xs text-orange-500 mt-1">⚠️ Aucun employé actif trouvé. Créez d'abord un employé.</p>
            )}
          </div>
          <div>
            <label className="label">Date d'affectation *</label>
            <input className="input" type="date" value={assignForm.date_debut}
              onChange={e=>setAssignForm({...assignForm,date_debut:e.target.value})}/>
          </div>
          <div>
            <label className="label">Notes</label>
            <textarea className="input" rows={2} value={assignForm.notes}
              onChange={e=>setAssignForm({...assignForm,notes:e.target.value})}/>
          </div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setAssignOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={assign} disabled={saving||!assignForm.employee_id} className="btn-primary">
            {saving?"Affectation...":"Affecter"}
          </button>
        </div>
      </Modal>
    </div>
  )
}

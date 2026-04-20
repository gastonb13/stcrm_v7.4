import { useEffect, useState, useCallback } from "react"
import { useNavigate } from "react-router-dom"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Modal from "../../components/ui/Modal"
import { formatDate } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"
import useAuthStore from "../../store/authStore"

const TODAY = new Date().toISOString().split("T")[0]
const EMPTY = {
  nom:"", prenom:"", user_id:"", matricule:"", date_naissance:"", cin:"", cin_expiry:"",
  poste:"", departement:"", date_embauche:TODAY, type_contrat:"cdi",
  telephone:"", email:"", adresse:"", contact_urgence:"", tel_urgence:"", notes:""
}
const CONTRATS = {cdi:"CDI",cdd:"CDD",stage:"Stage",freelance:"Freelance",autre:"Autre"}
const STATUTS  = {actif:"Actif",inactif:"Inactif",conge:"Congé",suspendu:"Suspendu"}
const ST_CLS   = {actif:"bg-green-100 text-green-700",inactif:"bg-gray-100 text-gray-600",conge:"bg-yellow-100 text-yellow-700",suspendu:"bg-red-100 text-red-700"}

export default function EmployeesList() {
  const nav = useNavigate()
  const { user } = useAuthStore()
  const [employees,setEmployees]=useState([])
  const [users,setUsers]=useState([])
  const [total,setTotal]=useState(0)
  const [page,setPage]=useState(1)
  const [search,setSearch]=useState("")
  const [statF,setStatF]=useState("")
  const [loading,setLoading]=useState(true)
  const [open,setOpen]=useState(false)
  const [saving,setSaving]=useState(false)
  const [form,setForm]=useState(EMPTY)

  const fetchEmployees = useCallback(async()=>{
    setLoading(true)
    try {
      const p={page,page_size:20}
      if(search) p.search=search
      if(statF)  p.statut=statF
      const {data} = await API.get("/employes/",{params:p})
      setEmployees(data.results||[]); setTotal(data.total||0)
    } finally { setLoading(false) }
  },[page,search,statF])

  useEffect(()=>{fetchEmployees()},[fetchEmployees])
  useEffect(()=>{setPage(1)},[search,statF])
  useEffect(()=>{
    API.get("/admin/users").then(({data})=>setUsers(data||[])).catch(()=>{})
  },[])

  useEffect(()=>{
    const handler = ()=>{ setForm(EMPTY); setOpen(true) }
    sidebarEvents.on("new-employe", handler)
    return ()=>sidebarEvents.off("new-employe", handler)
  },[])

  const save = async()=>{
    if(!form.nom.trim()||!form.prenom.trim()){alert("Nom et prénom requis");return}
    setSaving(true)
    try {
      const body={...form}
      if(!body.user_id) delete body.user_id
      if(!body.date_naissance) delete body.date_naissance
      if(!body.cin_expiry) delete body.cin_expiry
      if(!body.date_embauche) delete body.date_embauche
      await API.post("/employes/",body)
      setOpen(false); setForm(EMPTY); fetchEmployees()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const initials = e => `${e.prenom?.charAt(0)||""}${e.nom?.charAt(0)||""}`.toUpperCase() || "?"
  const colors   = ["bg-blue-500","bg-purple-500","bg-green-500","bg-orange-500","bg-pink-500","bg-teal-500"]
  const color    = e => colors[e.id % colors.length]

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Employés</h1>
          <p className="text-gray-500 text-sm mt-0.5">{total} employé(s)</p>
        </div>
        {user?.is_admin && (
          <button onClick={()=>{setForm(EMPTY);setOpen(true)}} className="btn-primary">+ Nouvel employé</button>
        )}
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Nom, prénom, poste, CIN..."/></div>
        <select value={statF} onChange={e=>setStatF(e.target.value)} className="input w-auto min-w-[160px]">
          <option value="">Tous statuts</option>
          {Object.entries(STATUTS).map(([k,v])=><option key={k} value={k}>{v}</option>)}
        </select>
      </div>

      {/* Grid */}
      {loading ? (
        <div className="flex justify-center py-20"><div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600"/></div>
      ) : employees.length===0 ? (
        <div className="card py-20 text-center">
          <span className="text-5xl block mb-3">👔</span>
          <p className="text-gray-500">Aucun employé{search?" pour cette recherche":""}</p>
          {user?.is_admin && <button onClick={()=>setOpen(true)} className="btn-primary mt-4">Ajouter le premier employé</button>}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {employees.map(e=>{
            const st = e.statut||"actif"
            return (
              <div key={e.id} onClick={()=>nav(`/employes/${e.id}`)}
                className="card cursor-pointer hover:shadow-md hover:-translate-y-0.5 transition-all p-5">
                {/* Avatar + statut */}
                <div className="flex items-start justify-between mb-4">
                  <div className="relative">
                    {e.photo_path ? (
                      <img src={`http://127.0.0.1:8800/${e.photo_path}`} alt=""
                        className="w-14 h-14 rounded-2xl object-cover"/>
                    ) : (
                      <div className={`w-14 h-14 rounded-2xl flex items-center justify-center text-white font-bold text-lg ${color(e)}`}>
                        {initials(e)}
                      </div>
                    )}
                  </div>
                  <span className={`text-xs px-2 py-1 rounded-lg font-medium ${ST_CLS[st]||"bg-gray-100 text-gray-600"}`}>
                    {STATUTS[st]||st}
                  </span>
                </div>
                {/* Info */}
                <h3 className="font-bold text-gray-900 dark:text-white text-base leading-tight">
                  {e.prenom} {e.nom}
                </h3>
                <p className="text-blue-600 text-sm font-medium mt-0.5">{e.poste||"—"}</p>
                {e.departement && <p className="text-gray-400 text-xs mt-0.5">{e.departement}</p>}
                {/* Meta */}
                <div className="mt-3 pt-3 border-t border-gray-100 dark:border-gray-800 space-y-1.5">
                  {e.matricule && (
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                      <span>🪪</span><span className="font-mono">{e.matricule}</span>
                    </div>
                  )}
                  {e.telephone && (
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                      <span>📞</span><span>{e.telephone}</span>
                    </div>
                  )}
                  {e.salaire_actuel && (
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                      <span>💰</span>
                      <span className="font-semibold text-green-600">
                        {e.salaire_actuel.net?.toLocaleString("fr-TN",{minimumFractionDigits:3})} TND
                      </span>
                    </div>
                  )}
                  {e.linked_user && (
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                      <span>🔗</span><span className="truncate">{e.linked_user.full_name}</span>
                    </div>
                  )}
                </div>
                {/* Badges bottom */}
                <div className="flex gap-2 mt-3 pt-3 border-t border-gray-100 dark:border-gray-800">
                  <span className="text-xs bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-300 px-2 py-1 rounded-lg">
                    {CONTRATS[e.type_contrat]||e.type_contrat||"CDI"}
                  </span>
                  {e.nb_documents>0 && (
                    <span className="text-xs bg-blue-50 dark:bg-blue-900/20 text-blue-600 px-2 py-1 rounded-lg">
                      📎 {e.nb_documents}
                    </span>
                  )}
                  {e.nb_ressources_actives>0 && (
                    <span className="text-xs bg-orange-50 dark:bg-orange-900/20 text-orange-600 px-2 py-1 rounded-lg">
                      🚗 {e.nb_ressources_actives}
                    </span>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Pagination */}
      {total>20 && (
        <div className="flex justify-center">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage}/>
        </div>
      )}

      {/* Modal Création */}
      <Modal isOpen={open} onClose={()=>setOpen(false)} title="Nouvel employé" size="xl">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {[
            ["Prénom *","prenom","text"],["Nom *","nom","text"],
            ["Poste","poste","text"],["Département","departement","text"],
            ["Date de naissance","date_naissance","date"],["CIN","cin","text"],
            ["Expiry CIN","cin_expiry","date"],["Date d'embauche","date_embauche","date"],
            ["Téléphone","telephone","text"],["Email","email","email"],
          ].map(([label,field,type])=>(
            <div key={field}>
              <label className="label">{label}</label>
              <input className="input" type={type} value={form[field]||""}
                onChange={e=>setForm({...form,[field]:e.target.value})}/>
            </div>
          ))}
          <div>
            <label className="label">Type de contrat</label>
            <select className="input" value={form.type_contrat} onChange={e=>setForm({...form,type_contrat:e.target.value})}>
              {Object.entries(CONTRATS).map(([k,v])=><option key={k} value={k}>{v}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Compte utilisateur lié</label>
            <select className="input" value={form.user_id} onChange={e=>setForm({...form,user_id:e.target.value})}>
              <option value="">— Aucun —</option>
              {users.map(u=><option key={u.id} value={u.id}>{u.full_name} ({u.email})</option>)}
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="label">Adresse</label>
            <input className="input" value={form.adresse||""} onChange={e=>setForm({...form,adresse:e.target.value})}/>
          </div>
          <div>
            <label className="label">Contact urgence</label>
            <input className="input" value={form.contact_urgence||""} onChange={e=>setForm({...form,contact_urgence:e.target.value})}/>
          </div>
          <div>
            <label className="label">Tél urgence</label>
            <input className="input" value={form.tel_urgence||""} onChange={e=>setForm({...form,tel_urgence:e.target.value})}/>
          </div>
          <div className="sm:col-span-2">
            <label className="label">Notes</label>
            <textarea className="input" rows={2} value={form.notes||""} onChange={e=>setForm({...form,notes:e.target.value})}/>
          </div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={save} disabled={saving||!form.nom.trim()||!form.prenom.trim()} className="btn-primary min-w-[160px]">
            {saving?"Enregistrement...":"Créer l'employé"}
          </button>
        </div>
      </Modal>
    </div>
  )
}

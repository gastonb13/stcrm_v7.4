import { useEffect, useState } from "react"
import API from "../../api"
import Modal from "../../components/ui/Modal"

const ALL_PERMS = [
  {key:"clients",      label:"Clients",      icon:"👥"},
  {key:"inventaire",   label:"Inventaire",   icon:"📦"},
  {key:"factures",     label:"Factures",     icon:"🧾"},
  {key:"paiements",    label:"Paiements",    icon:"💰"},
  {key:"tickets",      label:"Tickets",      icon:"🎫"},
  {key:"documents",    label:"Documents",    icon:"📁"},
  {key:"transactions", label:"Transactions", icon:"📋"},
  {key:"finance",      label:"Finance",      icon:"💳"},
  {key:"employes",     label:"Employés",     icon:"👔"},
  {key:"ressources",   label:"Ressources",   icon:"🚗"},
]

const EMPTY_FORM = {
  full_name:"", email:"", password:"", is_admin:false, is_commercial:false,
  permissions: Object.fromEntries(ALL_PERMS.map(p=>[p.key,false]))
}

export default function AdminUsers() {
  const [users,setUsers] = useState([])
  const [open,setOpen]   = useState(false)
  const [editUser,setEditUser] = useState(null)
  const [form,setForm]   = useState(EMPTY_FORM)
  const [saving,setSaving] = useState(false)

  const load = async()=>{
    try { const {data}=await API.get("/admin/users"); setUsers(data||[]) }
    catch {}
  }
  useEffect(()=>{ load() },[])

  const openCreate = ()=>{
    setForm(EMPTY_FORM); setEditUser(null); setOpen(true)
  }
  const openEdit = (u)=>{
    const perms = Object.fromEntries(ALL_PERMS.map(p=>[p.key,Boolean(u.permissions?.[p.key])]))
    setForm({full_name:u.full_name,email:u.email,password:"",
             is_admin:u.is_admin,is_commercial:Boolean(u.is_commercial),permissions:perms})
    setEditUser(u); setOpen(true)
  }

  const togglePerm = (key) => {
    if(form.is_admin) return // admin a tout
    setForm(f=>({...f,permissions:{...f.permissions,[key]:!f.permissions[key]}}))
  }

  const setAllPerms = (val) => {
    if(form.is_admin) return
    setForm(f=>({...f,permissions:Object.fromEntries(ALL_PERMS.map(p=>[p.key,val]))}))
  }

  const save = async()=>{
    if(!form.full_name||!form.email){alert("Nom et email requis");return}
    if(!editUser&&!form.password){alert("Mot de passe requis");return}
    setSaving(true)
    try {
      const body={
        full_name:form.full_name, email:form.email,
        is_admin:form.is_admin, is_commercial:form.is_commercial,
        permissions: form.is_admin
          ? Object.fromEntries(ALL_PERMS.map(p=>[p.key,true]))
          : form.permissions
      }
      if(form.password) body.password=form.password
      if(!editUser) body.password=form.password
      if(editUser) await API.put(`/admin/users/${editUser.id}`,body)
      else         await API.post("/admin/users",body)
      setOpen(false); load()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally{ setSaving(false) }
  }

  const del = async(id)=>{
    if(!confirm("Supprimer cet utilisateur ?")) return
    await API.delete(`/admin/users/${id}`); load()
  }

  const toggle = async(id)=>{
    await API.patch(`/admin/users/${id}/toggle`); load()
  }

  const permsGranted = (u) => {
    if(u.is_admin) return ALL_PERMS.length
    return ALL_PERMS.filter(p=>Boolean(u.permissions?.[p.key])).length
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Utilisateurs</h1>
          <p className="text-gray-500 text-sm">{users.length} utilisateur(s)</p>
        </div>
        <button onClick={openCreate} className="btn-primary">+ Nouvel utilisateur</button>
      </div>

      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead>
            <tr><th>Utilisateur</th><th>Email</th><th>Rôle</th><th>Permissions</th><th>Statut</th><th></th></tr>
          </thead>
          <tbody>
            {users.map(u=>(
              <tr key={u.id}>
                <td>
                  <div className="flex items-center gap-2.5">
                    <div className={`w-8 h-8 rounded-lg flex items-center justify-center text-white text-xs font-bold ${u.is_admin?"bg-purple-600":u.is_commercial?"bg-blue-600":"bg-gray-500"}`}>
                      {u.full_name?.charAt(0)?.toUpperCase()||"U"}
                    </div>
                    <span className="font-medium text-gray-900 dark:text-white">{u.full_name}</span>
                  </div>
                </td>
                <td className="text-gray-500 text-sm">{u.email}</td>
                <td>
                  <div className="flex gap-1 flex-wrap">
                    {u.is_admin && <span className="text-xs bg-purple-100 text-purple-700 px-2 py-0.5 rounded-lg font-medium">Admin</span>}
                    {u.is_commercial && !u.is_admin && <span className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded-lg font-medium">Commercial</span>}
                    {!u.is_admin && !u.is_commercial && <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-lg">Utilisateur</span>}
                  </div>
                </td>
                <td>
                  {u.is_admin ? (
                    <span className="text-xs text-green-600 font-medium">✓ Accès total</span>
                  ) : (
                    <div className="flex flex-wrap gap-1 max-w-[260px]">
                      {ALL_PERMS.map(p=>(
                        <span key={p.key} title={p.label}
                          className={`text-xs px-1.5 py-0.5 rounded font-medium transition-colors ${u.permissions?.[p.key]?"bg-green-100 text-green-700":"bg-gray-100 text-gray-400 line-through"}`}>
                          {p.icon}
                        </span>
                      ))}
                    </div>
                  )}
                </td>
                <td>
                  <button onClick={()=>toggle(u.id)}
                    className={`text-xs px-2.5 py-1 rounded-lg font-medium ${u.is_active?"bg-green-100 text-green-700 hover:bg-green-200":"bg-red-100 text-red-600 hover:bg-red-200"}`}>
                    {u.is_active?"Actif":"Inactif"}
                  </button>
                </td>
                <td>
                  <div className="flex gap-1">
                    <button onClick={()=>openEdit(u)} className="btn-secondary px-2.5 py-1.5 text-xs">✏️</button>
                    <button onClick={()=>del(u.id)} className="text-red-400 hover:text-red-600 p-1.5 rounded-lg hover:bg-red-50 transition-colors">🗑</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Modal */}
      <Modal isOpen={open} onClose={()=>setOpen(false)}
        title={editUser?"Modifier l'utilisateur":"Nouvel utilisateur"} size="lg">
        <div className="space-y-5">
          {/* Infos de base */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div><label className="label">Nom complet *</label>
              <input className="input" value={form.full_name} onChange={e=>setForm({...form,full_name:e.target.value})}/></div>
            <div><label className="label">Email *</label>
              <input className="input" type="email" value={form.email} onChange={e=>setForm({...form,email:e.target.value})}/></div>
            <div><label className="label">{editUser?"Nouveau mot de passe (laisser vide = inchangé)":"Mot de passe *"}</label>
              <input className="input" type="password" value={form.password} onChange={e=>setForm({...form,password:e.target.value})}/></div>
            <div className="flex gap-4 items-center pt-5">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" className="w-4 h-4 rounded accent-purple-600"
                  checked={form.is_admin} onChange={e=>{
                    const v=e.target.checked
                    setForm(f=>({...f,is_admin:v,permissions:Object.fromEntries(ALL_PERMS.map(p=>[p.key,v]))}))
                  }}/>
                <span className="text-sm font-medium text-purple-700">Admin</span>
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" className="w-4 h-4 rounded accent-blue-600"
                  checked={form.is_commercial} onChange={e=>setForm({...form,is_commercial:e.target.checked})}/>
                <span className="text-sm font-medium text-blue-700">Commercial</span>
              </label>
            </div>
          </div>

          {/* Permissions */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <label className="label mb-0 font-semibold">
                Permissions modules {form.is_admin&&<span className="text-green-600 text-xs ml-1">(Admin = accès total)</span>}
              </label>
              {!form.is_admin && (
                <div className="flex gap-2">
                  <button onClick={()=>setAllPerms(true)}  className="text-xs text-green-600 hover:underline">Tout activer</button>
                  <span className="text-gray-300">|</span>
                  <button onClick={()=>setAllPerms(false)} className="text-xs text-red-500 hover:underline">Tout désactiver</button>
                </div>
              )}
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {ALL_PERMS.map(p=>{
                const active = form.is_admin || form.permissions[p.key]
                return (
                  <button key={p.key} type="button" onClick={()=>togglePerm(p.key)}
                    className={["flex items-center gap-2 p-2.5 rounded-xl border-2 text-left transition-all text-sm",
                      active
                        ? "border-blue-400 bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-300"
                        : "border-gray-200 dark:border-gray-700 text-gray-400 hover:border-gray-300",
                      form.is_admin ? "opacity-60 cursor-not-allowed" : "cursor-pointer"
                    ].join(" ")}>
                    <span className="text-base">{p.icon}</span>
                    <div>
                      <p className="font-medium text-xs">{p.label}</p>
                      <p className="text-[9px] text-gray-400">{active?"Autorisé":"Refusé"}</p>
                    </div>
                    <span className={`ml-auto text-xs ${active?"text-green-500":"text-gray-300"}`}>{active?"✓":"✗"}</span>
                  </button>
                )
              })}
            </div>
          </div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={save} disabled={saving} className="btn-primary min-w-[140px]">
            {saving?"Enregistrement...":editUser?"Modifier":"Créer l'utilisateur"}
          </button>
        </div>
      </Modal>
    </div>
  )
}

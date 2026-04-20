import { useEffect, useState, useCallback } from "react"
import { useParams, useNavigate } from "react-router-dom"
import API from "../../api"
import Modal from "../../components/ui/Modal"
import { formatDate, formatDateTime } from "../../utils/helpers"
import useAuthStore from "../../store/authStore"

const TABS = ["Informations","Salaires","Documents","Ressources","Activité"]
const CONTRATS = {cdi:"CDI",cdd:"CDD",stage:"Stage",freelance:"Freelance",autre:"Autre"}
const STATUTS  = {actif:"Actif",inactif:"Inactif",conge:"Congé",suspendu:"Suspendu"}
const ST_CLS   = {actif:"bg-green-100 text-green-700",inactif:"bg-gray-100 text-gray-600",conge:"bg-yellow-100 text-yellow-700",suspendu:"bg-red-100 text-red-700"}
const DOC_TYPES = {cin:"CIN",permis:"Permis",contrat:"Contrat",certificat:"Certificat",diplome:"Diplôme",assurance:"Assurance",autre:"Autre"}

export default function EmployeeDetail() {
  const { id } = useParams()
  const nav = useNavigate()
  const { user: me } = useAuthStore()
  const [emp, setEmp]     = useState(null)
  const [tab, setTab]     = useState("Informations")
  const [loading, setLoading] = useState(true)

  // Sub-data
  const [salaires,  setSalaires]  = useState([])
  const [docs,      setDocs]      = useState([])
  const [resources, setResources] = useState([])
  const [activite,  setActivite]  = useState([])
  const [users,     setUsers]     = useState([])

  // Modals
  const [editOpen,   setEditOpen]   = useState(false)
  const [salOpen,    setSalOpen]    = useState(false)
  const [docOpen,    setDocOpen]    = useState(false)
  const [photoOpen,  setPhotoOpen]  = useState(false)

  // Forms
  const [editForm,  setEditForm]  = useState({})
  const [salForm,   setSalForm]   = useState({montant_base:"",bonus:"0",deductions:"0",mois:new Date().toISOString().slice(0,7)+"-01",notes:""})
  const [docForm,   setDocForm]   = useState({nom:"",type:"autre",date_expiry:"",notes:""})
  const [docFile,   setDocFile]   = useState(null)
  const [photoFile, setPhotoFile] = useState(null)
  const [saving,    setSaving]    = useState(false)

  const loadEmp = useCallback(async()=>{
    setLoading(true)
    try {
      const {data} = await API.get(`/employes/${id}`)
      setEmp(data); setEditForm(data)
    } finally { setLoading(false) }
  },[id])

  useEffect(()=>{ loadEmp() },[loadEmp])

  useEffect(()=>{
    if(tab==="Salaires")   API.get(`/employes/${id}/salaires`).then(r=>setSalaires(r.data||[])).catch(()=>{})
    if(tab==="Documents")  API.get(`/employes/${id}/documents`).then(r=>setDocs(r.data||[])).catch(()=>{})
    if(tab==="Ressources") API.get(`/employes/${id}/ressources`).then(r=>setResources(r.data||[])).catch(()=>{})
    if(tab==="Activité")   API.get(`/employes/${id}/activite`).then(r=>setActivite(r.data?.results||[])).catch(()=>{})
  },[tab,id])

  useEffect(()=>{
    if(editOpen) API.get("/admin/users").then(({data})=>setUsers(data||[])).catch(()=>{})
  },[editOpen])

  const saveEdit = async()=>{
    setSaving(true)
    try {
      const body={...editForm}
      if(!body.user_id) delete body.user_id
      if(!body.date_naissance||!body.date_naissance.trim()) delete body.date_naissance
      if(!body.cin_expiry||!body.cin_expiry.trim()) delete body.cin_expiry
      if(!body.date_embauche||!body.date_embauche.trim()) delete body.date_embauche
      await API.put(`/employes/${id}`, body)
      setEditOpen(false); loadEmp()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const saveSalaire = async()=>{
    if(!salForm.montant_base||!salForm.mois){alert("Montant et mois requis");return}
    setSaving(true)
    try {
      await API.post(`/employes/${id}/salaires`,{
        montant_base:parseFloat(salForm.montant_base),
        bonus:parseFloat(salForm.bonus||0),
        deductions:parseFloat(salForm.deductions||0),
        mois:salForm.mois,notes:salForm.notes
      })
      setSalOpen(false); setSalForm({montant_base:"",bonus:"0",deductions:"0",mois:new Date().toISOString().slice(0,7)+"-01",notes:""})
      API.get(`/employes/${id}/salaires`).then(r=>setSalaires(r.data||[]))
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const delSalaire = async(sid)=>{
    if(!confirm("Supprimer cette fiche de salaire ?")) return
    await API.delete(`/employes/${id}/salaires/${sid}`)
    API.get(`/employes/${id}/salaires`).then(r=>setSalaires(r.data||[]))
  }

  const saveDoc = async()=>{
    if(!docForm.nom||!docFile){alert("Nom et fichier requis");return}
    setSaving(true)
    try {
      const fd = new FormData()
      fd.append("nom",docForm.nom); fd.append("type",docForm.type)
      fd.append("fichier",docFile)
      if(docForm.date_expiry) fd.append("date_expiry",docForm.date_expiry)
      if(docForm.notes)       fd.append("notes",docForm.notes)
      await API.post(`/employes/${id}/documents`,fd,{headers:{"Content-Type":"multipart/form-data"}})
      setDocOpen(false); setDocForm({nom:"",type:"autre",date_expiry:"",notes:""}); setDocFile(null)
      API.get(`/employes/${id}/documents`).then(r=>setDocs(r.data||[]))
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const delDoc = async(did)=>{
    if(!confirm("Supprimer ce document ?")) return
    await API.delete(`/employes/${id}/documents/${did}`)
    API.get(`/employes/${id}/documents`).then(r=>setDocs(r.data||[]))
  }

  const savePhoto = async()=>{
    if(!photoFile) return
    setSaving(true)
    try {
      const fd = new FormData(); fd.append("file",photoFile)
      await API.post(`/employes/${id}/photo`,fd,{headers:{"Content-Type":"multipart/form-data"}})
      setPhotoOpen(false); setPhotoFile(null); loadEmp()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const delEmployee = async()=>{
    if(!confirm(`Supprimer l'employé ${emp?.prenom} ${emp?.nom} ? Cette action est irréversible.`)) return
    try { await API.delete(`/employes/${id}`); nav("/employes") }
    catch(e){ alert(e.response?.data?.detail||"Erreur suppression") }
  }

  if(loading) return <div className="flex justify-center py-20"><div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600"/></div>
  if(!emp) return <div className="card p-10 text-center"><p className="text-gray-500">Employé introuvable</p></div>

  const st  = emp.statut||"actif"
  const NET = s=>((s.montant_base||0)+(s.bonus||0)-(s.deductions||0)).toLocaleString("fr-TN",{minimumFractionDigits:3})
  const FMT = v=>v ? new Date(v).toLocaleDateString("fr-FR") : "—"
  const TRX_CLS={facture_creee:"text-blue-600",facture_annulee:"text-red-500",paiement_recu:"text-green-600",paiement_supprime:"text-orange-500",ticket_ouvert:"text-purple-600",ticket_resolu:"text-green-600",ticket_ferme:"text-gray-500",document_ajoute:"text-blue-500",serie_transferee:"text-indigo-600",serie_injectee:"text-teal-600"}
  const TRX_LBL={facture_creee:"Facture créée",facture_annulee:"Facture annulée",facture_modifiee:"Facture modifiée",paiement_recu:"Paiement reçu",paiement_supprime:"Paiement supprimé",ticket_ouvert:"Ticket ouvert",ticket_resolu:"Ticket résolu",ticket_ferme:"Ticket fermé",document_ajoute:"Document ajouté",document_supprime:"Document supprimé",serie_transferee:"Série transférée",serie_injectee:"Série injectée"}

  const colors=["bg-blue-500","bg-purple-500","bg-green-500","bg-orange-500","bg-pink-500","bg-teal-500"]
  const color=colors[emp.id%colors.length]
  const initials=`${emp.prenom?.charAt(0)||""}${emp.nom?.charAt(0)||""}`.toUpperCase()

  return (
    <div className="space-y-6">
      {/* Header card */}
      <div className="card p-6">
        <div className="flex flex-col sm:flex-row items-start sm:items-center gap-5">
          {/* Avatar / photo */}
          <div className="relative group cursor-pointer" onClick={()=>me?.is_admin&&setPhotoOpen(true)}>
            {emp.photo_path ? (
              <img src={`http://127.0.0.1:8800/${emp.photo_path}`} alt=""
                className="w-20 h-20 rounded-2xl object-cover ring-2 ring-blue-100"/>
            ) : (
              <div className={`w-20 h-20 rounded-2xl flex items-center justify-center text-white font-bold text-2xl ${color}`}>
                {initials}
              </div>
            )}
            {me?.is_admin && <div className="absolute inset-0 bg-black/30 rounded-2xl opacity-0 group-hover:opacity-100 flex items-center justify-center text-white text-xs font-medium transition-opacity">📷</div>}
          </div>

          <div className="flex-1 min-w-0">
            <div className="flex flex-wrap items-start gap-3">
              <div>
                <h1 className="text-2xl font-bold text-gray-900 dark:text-white">{emp.prenom} {emp.nom}</h1>
                <p className="text-blue-600 font-medium">{emp.poste||"—"}{emp.departement&&<span className="text-gray-400 font-normal ml-2">· {emp.departement}</span>}</p>
              </div>
              <span className={`ml-auto text-sm px-3 py-1 rounded-xl font-semibold ${ST_CLS[st]}`}>{STATUTS[st]||st}</span>
            </div>
            <div className="flex flex-wrap gap-4 mt-3">
              {emp.matricule && <span className="text-sm text-gray-500 font-mono bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded-lg">{emp.matricule}</span>}
              {emp.type_contrat && <span className="text-sm text-gray-500">{CONTRATS[emp.type_contrat]||emp.type_contrat}</span>}
              {emp.date_embauche && <span className="text-sm text-gray-500">🗓 Depuis {FMT(emp.date_embauche)}</span>}
              {emp.telephone && <span className="text-sm text-gray-500">📞 {emp.telephone}</span>}
              {emp.linked_user && (
                <span className="text-sm text-purple-600 bg-purple-50 dark:bg-purple-900/20 px-2 py-1 rounded-lg">
                  🔗 {emp.linked_user.full_name}
                </span>
              )}
              {emp.salaire_actuel && (
                <span className="text-sm text-green-600 font-semibold">💰 {NET(emp.salaire_actuel)} TND/mois</span>
              )}
            </div>
          </div>

          {me?.is_admin && (
            <div className="flex gap-2">
              <button onClick={()=>setEditOpen(true)} className="btn-secondary">✏️ Modifier</button>
              <button onClick={delEmployee} className="btn-danger">🗑</button>
            </div>
          )}
        </div>

        {/* Tabs */}
        <div className="flex gap-1 mt-6 border-b border-gray-200 dark:border-gray-700 overflow-x-auto">
          {TABS.map(t=>(
            <button key={t} onClick={()=>setTab(t)}
              className={["px-4 py-2.5 text-sm font-medium whitespace-nowrap border-b-2 -mb-px transition-colors",
                tab===t?"border-blue-600 text-blue-600":"border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300"
              ].join(" ")}>
              {t}
            </button>
          ))}
        </div>
      </div>

      {/* ── TAB: Informations ── */}
      {tab==="Informations" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Identité */}
          <div className="card p-5">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300 mb-4 flex items-center gap-2">👤 Identité</h3>
            <div className="space-y-3">
              {[
                ["Nom complet", `${emp.prenom} ${emp.nom}`],
                ["CIN", emp.cin||"—"],
                ["Expiry CIN", FMT(emp.cin_expiry)],
                ["Date de naissance", FMT(emp.date_naissance)],
              ].map(([l,v])=>(
                <div key={l} className="flex justify-between text-sm">
                  <span className="text-gray-400">{l}</span>
                  <span className="font-medium text-gray-900 dark:text-white">{v}</span>
                </div>
              ))}
            </div>
          </div>
          {/* Poste */}
          <div className="card p-5">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300 mb-4 flex items-center gap-2">💼 Poste</h3>
            <div className="space-y-3">
              {[
                ["Poste",       emp.poste||"—"],
                ["Département", emp.departement||"—"],
                ["Contrat",     CONTRATS[emp.type_contrat]||emp.type_contrat||"—"],
                ["Date embauche", FMT(emp.date_embauche)],
              ].map(([l,v])=>(
                <div key={l} className="flex justify-between text-sm">
                  <span className="text-gray-400">{l}</span>
                  <span className="font-medium text-gray-900 dark:text-white">{v}</span>
                </div>
              ))}
            </div>
          </div>
          {/* Contact */}
          <div className="card p-5">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300 mb-4">📞 Contact</h3>
            <div className="space-y-3">
              {[
                ["Téléphone", emp.telephone||"—"],
                ["Email",     emp.email||"—"],
                ["Adresse",   emp.adresse||"—"],
              ].map(([l,v])=>(
                <div key={l} className="flex justify-between text-sm gap-4">
                  <span className="text-gray-400 flex-shrink-0">{l}</span>
                  <span className="font-medium text-gray-900 dark:text-white text-right">{v}</span>
                </div>
              ))}
            </div>
          </div>
          {/* Urgence + Notes */}
          <div className="card p-5">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300 mb-4">🆘 Urgence & Notes</h3>
            <div className="space-y-3">
              {[
                ["Contact urgence", emp.contact_urgence||"—"],
                ["Tél urgence",     emp.tel_urgence||"—"],
              ].map(([l,v])=>(
                <div key={l} className="flex justify-between text-sm">
                  <span className="text-gray-400">{l}</span>
                  <span className="font-medium text-gray-900 dark:text-white">{v}</span>
                </div>
              ))}
              {emp.notes && <p className="text-sm text-gray-600 dark:text-gray-300 mt-2 bg-gray-50 dark:bg-gray-800 rounded-xl p-3">{emp.notes}</p>}
            </div>
            {emp.linked_user && (
              <div className="mt-4 p-3 bg-purple-50 dark:bg-purple-900/20 rounded-xl">
                <p className="text-xs font-bold text-purple-600 mb-1">COMPTE LIÉ</p>
                <p className="font-semibold text-gray-900 dark:text-white text-sm">{emp.linked_user.full_name}</p>
                <p className="text-xs text-gray-500">{emp.linked_user.email}</p>
                <p className="text-xs text-purple-500 mt-1">{emp.linked_user.is_admin?"Administrateur":emp.linked_user.is_commercial?"Commercial":"Utilisateur"}</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ── TAB: Salaires ── */}
      {tab==="Salaires" && (
        <div className="card p-0 overflow-hidden">
          <div className="flex items-center justify-between p-5 border-b border-gray-100 dark:border-gray-800">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300">Historique des salaires</h3>
            {me?.is_admin && <button onClick={()=>setSalOpen(true)} className="btn-primary text-sm">+ Ajouter</button>}
          </div>
          {salaires.length===0 ? (
            <div className="py-12 text-center text-gray-400">
              <span className="text-4xl block mb-2">💰</span>
              <p>Aucune fiche de salaire</p>
            </div>
          ) : (
            <table className="table">
              <thead><tr><th>Mois</th><th>Base</th><th>Bonus</th><th>Déductions</th><th>Net</th><th>Notes</th><th></th></tr></thead>
              <tbody>
                {salaires.map(s=>(
                  <tr key={s.id}>
                    <td className="font-mono text-sm">{s.mois?.slice(0,7)}</td>
                    <td>{(s.montant_base||0).toLocaleString("fr-TN",{minimumFractionDigits:3})} TND</td>
                    <td className="text-green-600">+{(s.bonus||0).toLocaleString("fr-TN",{minimumFractionDigits:3})}</td>
                    <td className="text-red-500">-{(s.deductions||0).toLocaleString("fr-TN",{minimumFractionDigits:3})}</td>
                    <td className="font-bold text-blue-600">{NET(s)} TND</td>
                    <td className="text-gray-400 text-sm">{s.notes||"—"}</td>
                    <td>
                      {me?.is_admin && (
                        <button onClick={()=>delSalaire(s.id)} className="text-red-400 hover:text-red-600 p-1 rounded">🗑</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* ── TAB: Documents ── */}
      {tab==="Documents" && (
        <div className="card p-0 overflow-hidden">
          <div className="flex items-center justify-between p-5 border-b border-gray-100 dark:border-gray-800">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300">Documents ({docs.length})</h3>
            {me?.is_admin && <button onClick={()=>setDocOpen(true)} className="btn-primary text-sm">+ Ajouter</button>}
          </div>
          {docs.length===0 ? (
            <div className="py-12 text-center text-gray-400"><span className="text-4xl block mb-2">📎</span><p>Aucun document</p></div>
          ) : (
            <div className="divide-y divide-gray-100 dark:divide-gray-800">
              {docs.map(d=>{
                const expired = d.date_expiry && new Date(d.date_expiry)<new Date()
                const expires_soon = d.date_expiry && !expired && new Date(d.date_expiry)<new Date(Date.now()+30*864e5)
                return (
                  <div key={d.id} className="flex items-center justify-between p-4 hover:bg-gray-50 dark:hover:bg-gray-800/50">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 bg-blue-50 dark:bg-blue-900/20 rounded-xl flex items-center justify-center text-xl">
                        {d.fichier_nom?.endsWith(".pdf")?"📄":d.fichier_nom?.match(/\.(jpg|jpeg|png)$/i)?"🖼️":"📎"}
                      </div>
                      <div>
                        <p className="font-medium text-gray-900 dark:text-white text-sm">{d.nom}</p>
                        <div className="flex items-center gap-2 mt-0.5">
                          <span className="text-xs bg-gray-100 dark:bg-gray-800 text-gray-500 px-1.5 py-0.5 rounded">{DOC_TYPES[d.type]||d.type}</span>
                          {d.date_expiry && (
                            <span className={`text-xs px-1.5 py-0.5 rounded font-medium ${expired?"bg-red-100 text-red-600":expires_soon?"bg-yellow-100 text-yellow-600":"bg-green-100 text-green-600"}`}>
                              {expired?"Expiré":expires_soon?"Expire bientôt":"Valide"} · {FMT(d.date_expiry)}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <a href={`http://127.0.0.1:8800/employes/${id}/documents/${d.id}/telecharger`}
                        target="_blank" rel="noreferrer" className="btn-secondary text-xs px-2.5 py-1.5">⬇ Télécharger</a>
                      {me?.is_admin && (
                        <button onClick={()=>delDoc(d.id)} className="text-red-400 hover:text-red-600 p-1.5 rounded-lg hover:bg-red-50 transition-colors">🗑</button>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      )}

      {/* ── TAB: Ressources ── */}
      {tab==="Ressources" && (
        <div className="card p-0 overflow-hidden">
          <div className="flex items-center justify-between p-5 border-b border-gray-100 dark:border-gray-800">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300">Ressources affectées</h3>
            <button onClick={()=>nav("/ressources")} className="btn-secondary text-sm">Gérer les ressources →</button>
          </div>
          {resources.length===0 ? (
            <div className="py-12 text-center text-gray-400"><span className="text-4xl block mb-2">🚗</span><p>Aucune ressource</p></div>
          ) : (
            <table className="table">
              <thead><tr><th>Type</th><th>Nom</th><th>Marque / Modèle</th><th>Immatric.</th><th>N° série</th><th>Début</th><th>Fin</th><th>Statut</th></tr></thead>
              <tbody>
                {resources.map(r=>(
                  <tr key={r.assignment_id}>
                    <td><span className="text-lg">{r.type==="vehicule"?"🚗":r.type==="equipement"?"🖥️":"📦"}</span></td>
                    <td className="font-medium">{r.nom}</td>
                    <td className="text-gray-500 text-sm">{[r.marque,r.modele].filter(Boolean).join(" ")||"—"}</td>
                    <td className="font-mono text-sm">{r.immatriculation||"—"}</td>
                    <td className="font-mono text-xs text-gray-400">{r.numero_serie||"—"}</td>
                    <td className="text-sm">{FMT(r.date_debut)}</td>
                    <td className="text-sm">{r.date_fin?FMT(r.date_fin):"—"}</td>
                    <td>
                      <span className={`text-xs px-2 py-1 rounded-lg font-medium ${r.actif?"bg-green-100 text-green-700":"bg-gray-100 text-gray-500"}`}>
                        {r.actif?"Actif":"Retourné"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* ── TAB: Activité ── */}
      {tab==="Activité" && (
        <div className="card p-0 overflow-hidden">
          <div className="p-5 border-b border-gray-100 dark:border-gray-800">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300">Journal d'activité</h3>
            {!emp.linked_user && <p className="text-sm text-yellow-600 mt-1">⚠️ Aucun compte utilisateur lié — aucune activité tracée</p>}
          </div>
          {activite.length===0 ? (
            <div className="py-12 text-center text-gray-400">
              <span className="text-4xl block mb-2">📋</span>
              <p>{emp.linked_user?"Aucune activité enregistrée":"Liez un compte utilisateur pour tracer l'activité"}</p>
            </div>
          ) : (
            <div className="divide-y divide-gray-100 dark:divide-gray-800">
              {activite.map(a=>(
                <div key={a.id} className="flex items-start gap-3 p-4">
                  <div className="w-2 h-2 rounded-full bg-blue-400 mt-2 flex-shrink-0"/>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className={`text-xs font-bold ${TRX_CLS[a.type]||"text-gray-500"}`}>{TRX_LBL[a.type]||a.type}</span>
                      {a.montant && <span className="text-xs font-semibold text-green-600">{a.montant.toLocaleString("fr-TN",{minimumFractionDigits:3})} TND</span>}
                    </div>
                    <p className="text-sm text-gray-700 dark:text-gray-300 mt-0.5">{a.description}</p>
                    <p className="text-xs text-gray-400 mt-1">{a.created_at?new Date(a.created_at).toLocaleString("fr-FR"):"—"}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* ── MODAL: Edit ── */}
      <Modal isOpen={editOpen} onClose={()=>setEditOpen(false)} title="Modifier l'employé" size="xl">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {[["Prénom","prenom","text"],["Nom","nom","text"],["Poste","poste","text"],["Département","departement","text"],["Date naissance","date_naissance","date"],["CIN","cin","text"],["Expiry CIN","cin_expiry","date"],["Date embauche","date_embauche","date"],["Téléphone","telephone","text"],["Email","email","email"],["Contact urgence","contact_urgence","text"],["Tél urgence","tel_urgence","text"]].map(([l,f,t])=>(
            <div key={f}>
              <label className="label">{l}</label>
              <input className="input" type={t} value={editForm[f]||""}
                onChange={e=>setEditForm({...editForm,[f]:e.target.value})}/>
            </div>
          ))}
          <div>
            <label className="label">Contrat</label>
            <select className="input" value={editForm.type_contrat||"cdi"} onChange={e=>setEditForm({...editForm,type_contrat:e.target.value})}>
              {Object.entries(CONTRATS).map(([k,v])=><option key={k} value={k}>{v}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Statut</label>
            <select className="input" value={editForm.statut||"actif"} onChange={e=>setEditForm({...editForm,statut:e.target.value})}>
              {Object.entries(STATUTS).map(([k,v])=><option key={k} value={k}>{v}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Compte utilisateur lié</label>
            <select className="input" value={editForm.user_id||""} onChange={e=>setEditForm({...editForm,user_id:e.target.value||null})}>
              <option value="">— Aucun —</option>
              {users.map(u=><option key={u.id} value={u.id}>{u.full_name} ({u.email})</option>)}
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="label">Adresse</label>
            <input className="input" value={editForm.adresse||""} onChange={e=>setEditForm({...editForm,adresse:e.target.value})}/>
          </div>
          <div className="sm:col-span-2">
            <label className="label">Notes</label>
            <textarea className="input" rows={2} value={editForm.notes||""} onChange={e=>setEditForm({...editForm,notes:e.target.value})}/>
          </div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setEditOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={saveEdit} disabled={saving} className="btn-primary min-w-[140px]">
            {saving?"Enregistrement...":"Enregistrer"}
          </button>
        </div>
      </Modal>

      {/* ── MODAL: Salaire ── */}
      <Modal isOpen={salOpen} onClose={()=>setSalOpen(false)} title="Nouvelle fiche de salaire">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Mois *</label><input className="input" type="month" value={salForm.mois?.slice(0,7)||""} onChange={e=>setSalForm({...salForm,mois:e.target.value+"-01"})}/></div>
            <div><label className="label">Salaire de base (TND) *</label><input className="input" type="number" step="0.001" value={salForm.montant_base} onChange={e=>setSalForm({...salForm,montant_base:e.target.value})}/></div>
            <div><label className="label">Bonus (TND)</label><input className="input" type="number" step="0.001" value={salForm.bonus} onChange={e=>setSalForm({...salForm,bonus:e.target.value})}/></div>
            <div><label className="label">Déductions (TND)</label><input className="input" type="number" step="0.001" value={salForm.deductions} onChange={e=>setSalForm({...salForm,deductions:e.target.value})}/></div>
          </div>
          {salForm.montant_base && (
            <div className="p-3 bg-green-50 dark:bg-green-900/20 rounded-xl">
              <p className="text-sm font-bold text-green-700 dark:text-green-400">
                Net : {((parseFloat(salForm.montant_base)||0)+(parseFloat(salForm.bonus)||0)-(parseFloat(salForm.deductions)||0)).toLocaleString("fr-TN",{minimumFractionDigits:3})} TND
              </p>
            </div>
          )}
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={salForm.notes} onChange={e=>setSalForm({...salForm,notes:e.target.value})}/></div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setSalOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={saveSalaire} disabled={saving||!salForm.montant_base} className="btn-primary">{saving?"...":"Enregistrer"}</button>
        </div>
      </Modal>

      {/* ── MODAL: Document ── */}
      <Modal isOpen={docOpen} onClose={()=>setDocOpen(false)} title="Ajouter un document">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={docForm.nom} onChange={e=>setDocForm({...docForm,nom:e.target.value})}/></div>
          <div><label className="label">Type</label>
            <select className="input" value={docForm.type} onChange={e=>setDocForm({...docForm,type:e.target.value})}>
              {Object.entries(DOC_TYPES).map(([k,v])=><option key={k} value={k}>{v}</option>)}
            </select>
          </div>
          <div><label className="label">Date d'expiration</label><input className="input" type="date" value={docForm.date_expiry} onChange={e=>setDocForm({...docForm,date_expiry:e.target.value})}/></div>
          <div><label className="label">Fichier *</label><input className="input py-2" type="file" accept=".pdf,.jpg,.jpeg,.png,.doc,.docx" onChange={e=>setDocFile(e.target.files[0])}/></div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={docForm.notes} onChange={e=>setDocForm({...docForm,notes:e.target.value})}/></div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setDocOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={saveDoc} disabled={saving||!docForm.nom||!docFile} className="btn-primary">{saving?"Upload...":"Ajouter"}</button>
        </div>
      </Modal>

      {/* ── MODAL: Photo ── */}
      <Modal isOpen={photoOpen} onClose={()=>setPhotoOpen(false)} title="Photo de profil">
        <div className="space-y-4">
          <input className="input py-2" type="file" accept="image/*" onChange={e=>setPhotoFile(e.target.files[0])}/>
          {photoFile && <p className="text-sm text-gray-500">Fichier : {photoFile.name}</p>}
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setPhotoOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={savePhoto} disabled={saving||!photoFile} className="btn-primary">{saving?"Upload...":"Enregistrer"}</button>
        </div>
      </Modal>
    </div>
  )
}

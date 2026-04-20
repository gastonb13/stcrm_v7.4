import { useEffect, useState } from "react"
import API from "../../api"

const TABS = ["Société","PDF & Layouts","Sauvegarde"]

const COLOR_PRESETS = ["#2563eb","#7c3aed","#1d4ed8","#dc2626","#16a34a","#ea580c","#0891b2","#0f172a"]

export default function Settings() {
  const [tab,setTab] = useState("Société")
  const [form,setForm] = useState(null)
  const [saving,setSaving] = useState(false)
  const [logoFile,setLogoFile] = useState(null)
  const [backups,setBackups] = useState([])
  const [backupLoading,setBackupLoading] = useState(false)
  const [msg,setMsg] = useState("")

  const load = async()=>{
    try { const {data}=await API.get("/settings/"); setForm(data) } catch {}
  }

  const loadBackups = async()=>{
    try { const {data}=await API.get("/settings/backup/list"); setBackups(data||[]) } catch {}
  }

  useEffect(()=>{ load() },[])
  useEffect(()=>{ if(tab==="Sauvegarde") loadBackups() },[tab])

  const save = async()=>{
    if(!form) return; setSaving(true)
    try {
      await API.put("/settings/",form)
      if(logoFile){
        const fd=new FormData(); fd.append("file",logoFile)
        await API.post("/settings/logo",fd,{headers:{"Content-Type":"multipart/form-data"}})
        setLogoFile(null)
      }
      setMsg("Paramètres sauvegardés ✓"); setTimeout(()=>setMsg(""),3000)
      load()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const createBackup = async()=>{
    setBackupLoading(true)
    try {
      const {data}=await API.post("/settings/backup/create")
      setMsg(data.message||"Backup créé"); setTimeout(()=>setMsg(""),4000)
      loadBackups()
    } catch(e){ alert(e.response?.data?.detail||"Erreur backup") }
    finally { setBackupLoading(false) }
  }

  const delBackup = async(name)=>{
    if(!confirm(`Supprimer ${name} ?`)) return
    await API.delete(`/settings/backup/${name}`); loadBackups()
  }

  const fmtSize = b => b>1e6?`${(b/1e6).toFixed(1)} MB`:b>1e3?`${(b/1e3).toFixed(0)} KB`:`${b} B`

  if(!form) return <div className="flex justify-center py-20"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div>

  return (
    <div className="space-y-6 max-w-3xl">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Paramètres</h1>
        {msg && <span className="text-sm text-green-600 bg-green-50 px-3 py-1.5 rounded-lg font-medium">{msg}</span>}
      </div>

      <div className="card p-0">
        <div className="flex border-b border-gray-200 dark:border-gray-800">
          {TABS.map(t=>(
            <button key={t} onClick={()=>setTab(t)}
              className={["px-5 py-3 text-sm font-medium whitespace-nowrap border-b-2 -mb-px transition-colors",
                tab===t?"border-blue-600 text-blue-600":"border-transparent text-gray-500 hover:text-gray-700"].join(" ")}>
              {t}
            </button>
          ))}
        </div>

        {/* ── Société ── */}
        {tab==="Société" && (
          <div className="p-6 space-y-5">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {[["company_name","Nom de la société"],["company_address","Adresse"],
                ["company_phone","Téléphone"],["company_email","Email"],
                ["company_website","Site web"],["tax_number","Matricule fiscal"],
                ["rne","RNE"],["bank_name","Banque"],["bank_rib","RIB"],["bank_iban","IBAN"],
                ["invoice_prefix","Préfixe factures"],["devis_prefix","Préfixe devis"],["currency","Devise"]
              ].map(([k,l])=>(
                <div key={k}>
                  <label className="label">{l}</label>
                  <input className="input" value={form[k]||""} onChange={e=>setForm({...form,[k]:e.target.value})}/>
                </div>
              ))}
            </div>
            <div>
              <label className="label">Footer factures</label>
              <textarea className="input" rows={2} value={form.invoice_footer||""} onChange={e=>setForm({...form,invoice_footer:e.target.value})}/>
            </div>
            <div>
              <label className="label">Footer BL (Bon de livraison)</label>
              <textarea className="input" rows={2} value={form.transfert_footer||""} onChange={e=>setForm({...form,transfert_footer:e.target.value})}/>
            </div>
            <div className="flex gap-6">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" className="w-4 h-4 rounded accent-blue-600"
                  checked={Boolean(form.show_prices_on_bl)} onChange={e=>setForm({...form,show_prices_on_bl:e.target.checked})}/>
                <span className="text-sm">Afficher les prix sur le BL</span>
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" className="w-4 h-4 rounded accent-blue-600"
                  checked={Boolean(form.require_depot_on_lot)} onChange={e=>setForm({...form,require_depot_on_lot:e.target.checked})}/>
                <span className="text-sm">Dépôt obligatoire sur lot</span>
              </label>
            </div>
            {/* Logo */}
            <div>
              <label className="label">Logo</label>
              {form.company_logo_path && (
                <img src={`http://127.0.0.1:8800/${form.company_logo_path}`} alt="Logo" className="h-16 mb-2 rounded-xl"/>
              )}
              <input type="file" className="input py-2" accept="image/*" onChange={e=>setLogoFile(e.target.files[0])}/>
            </div>
          </div>
        )}

        {/* ── PDF & Layouts ── */}
        {tab==="PDF & Layouts" && (
          <div className="p-6 space-y-8">
            {/* Factures */}
            <div>
              <h3 className="font-semibold text-gray-700 dark:text-gray-300 mb-4 flex items-center gap-2">
                🧾 Factures & Devis
              </h3>
              <div className="space-y-4">
                <div>
                  <label className="label">Couleur principale</label>
                  <div className="flex flex-wrap gap-2 mb-2">
                    {COLOR_PRESETS.map(c=>(
                      <button key={c} type="button" onClick={()=>setForm({...form,pdf_facture_couleur:c})}
                        className={["w-8 h-8 rounded-lg border-2 transition-all",form.pdf_facture_couleur===c?"border-gray-900 dark:border-white scale-110":"border-gray-200"].join(" ")}
                        style={{backgroundColor:c}} title={c}/>
                    ))}
                  </div>
                  <div className="flex items-center gap-3">
                    <input type="color" value={form.pdf_facture_couleur||"#2563eb"} onChange={e=>setForm({...form,pdf_facture_couleur:e.target.value})} className="w-10 h-10 rounded-lg cursor-pointer border border-gray-200"/>
                    <input className="input flex-1" value={form.pdf_facture_couleur||""} onChange={e=>setForm({...form,pdf_facture_couleur:e.target.value})} placeholder="#2563eb"/>
                    <div className="w-10 h-10 rounded-lg border border-gray-200" style={{backgroundColor:form.pdf_facture_couleur||"#2563eb"}}/>
                  </div>
                </div>
                <div>
                  <label className="label">Footer personnalisé (factures/devis)</label>
                  <textarea className="input" rows={2} value={form.pdf_facture_footer||""} onChange={e=>setForm({...form,pdf_facture_footer:e.target.value})} placeholder="Merci pour votre confiance..."/>
                </div>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input type="checkbox" className="w-4 h-4 rounded accent-blue-600"
                    checked={Boolean(form.pdf_facture_logo)} onChange={e=>setForm({...form,pdf_facture_logo:e.target.checked})}/>
                  <span className="text-sm">Afficher le logo sur les factures</span>
                </label>
                {/* Aperçu */}
                <div className="rounded-xl border border-gray-200 dark:border-gray-700 overflow-hidden">
                  <div className="p-3 text-white text-sm font-bold" style={{backgroundColor:form.pdf_facture_couleur||"#2563eb"}}>
                    Aperçu header facture — {form.company_name||"Mon Entreprise"}
                  </div>
                  <div className="p-3 text-xs text-gray-500 bg-gray-50 dark:bg-gray-900">{form.pdf_facture_footer||"Footer par défaut"}</div>
                </div>
              </div>
            </div>

            {/* BL */}
            <div>
              <h3 className="font-semibold text-gray-700 dark:text-gray-300 mb-4 flex items-center gap-2">🚚 Bons de Livraison (BL)</h3>
              <div className="space-y-4">
                <div>
                  <label className="label">Couleur principale BL</label>
                  <div className="flex flex-wrap gap-2 mb-2">
                    {COLOR_PRESETS.map(c=>(
                      <button key={c} type="button" onClick={()=>setForm({...form,pdf_bl_couleur:c})}
                        className={["w-8 h-8 rounded-lg border-2 transition-all",form.pdf_bl_couleur===c?"border-gray-900 dark:border-white scale-110":"border-gray-200"].join(" ")}
                        style={{backgroundColor:c}}/>
                    ))}
                  </div>
                  <div className="flex items-center gap-3">
                    <input type="color" value={form.pdf_bl_couleur||"#7c3aed"} onChange={e=>setForm({...form,pdf_bl_couleur:e.target.value})} className="w-10 h-10 rounded-lg cursor-pointer border border-gray-200"/>
                    <input className="input flex-1" value={form.pdf_bl_couleur||""} onChange={e=>setForm({...form,pdf_bl_couleur:e.target.value})}/>
                    <div className="w-10 h-10 rounded-lg border border-gray-200" style={{backgroundColor:form.pdf_bl_couleur||"#7c3aed"}}/>
                  </div>
                </div>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input type="checkbox" className="w-4 h-4 rounded accent-blue-600"
                    checked={Boolean(form.pdf_bl_show_prix)} onChange={e=>setForm({...form,pdf_bl_show_prix:e.target.checked})}/>
                  <span className="text-sm">Afficher les prix sur le BL</span>
                </label>
              </div>
            </div>

            {/* Fiche de paie */}
            <div>
              <h3 className="font-semibold text-gray-700 dark:text-gray-300 mb-4">💰 Fiche de paie</h3>
              <div className="space-y-4">
                <div>
                  <label className="label">Couleur principale fiche de paie</label>
                  <div className="flex flex-wrap gap-2 mb-2">
                    {COLOR_PRESETS.map(c=>(
                      <button key={c} type="button" onClick={()=>setForm({...form,pdf_paie_couleur:c})}
                        className={["w-8 h-8 rounded-lg border-2 transition-all",form.pdf_paie_couleur===c?"border-gray-900 dark:border-white scale-110":"border-gray-200"].join(" ")}
                        style={{backgroundColor:c}}/>
                    ))}
                  </div>
                  <div className="flex items-center gap-3">
                    <input type="color" value={form.pdf_paie_couleur||"#1d4ed8"} onChange={e=>setForm({...form,pdf_paie_couleur:e.target.value})} className="w-10 h-10 rounded-lg cursor-pointer border border-gray-200"/>
                    <input className="input flex-1" value={form.pdf_paie_couleur||""} onChange={e=>setForm({...form,pdf_paie_couleur:e.target.value})}/>
                    <div className="w-10 h-10 rounded-lg border border-gray-200" style={{backgroundColor:form.pdf_paie_couleur||"#1d4ed8"}}/>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ── Sauvegarde ── */}
        {tab==="Sauvegarde" && (
          <div className="p-6 space-y-5">
            <div className="flex items-start justify-between gap-4 flex-wrap">
              <div>
                <h3 className="font-semibold text-gray-700 dark:text-gray-300">Sauvegarde de la base de données</h3>
                <p className="text-sm text-gray-400 mt-1">Génère un fichier SQL complet de toutes vos données.</p>
              </div>
              <button onClick={createBackup} disabled={backupLoading} className="btn-primary flex-shrink-0">
                {backupLoading?"Création...":"💾 Créer un backup"}
              </button>
            </div>

            {backups.length===0 ? (
              <div className="text-center py-10 text-gray-400">
                <span className="text-4xl block mb-2">💾</span>
                <p>Aucun backup disponible</p>
              </div>
            ) : (
              <div className="divide-y divide-gray-100 dark:divide-gray-800">
                {backups.map(b=>(
                  <div key={b.name} className="flex items-center justify-between py-3">
                    <div>
                      <p className="font-mono text-sm text-gray-900 dark:text-white">{b.name}</p>
                      <p className="text-xs text-gray-400">{fmtSize(b.size)} · {b.created?.slice(0,16)}</p>
                    </div>
                    <div className="flex gap-2">
                      <a href={`http://127.0.0.1:8800/settings/backup/download/${b.name}`}
                        download className="btn-secondary text-xs px-3 py-1.5">⬇ Télécharger</a>
                      <button onClick={()=>delBackup(b.name)}
                        className="text-red-400 hover:text-red-600 p-1.5 rounded-lg hover:bg-red-50 transition-colors">🗑</button>
                    </div>
                  </div>
                ))}
              </div>
            )}

            <div className="p-4 bg-yellow-50 dark:bg-yellow-900/10 rounded-xl border border-yellow-200 dark:border-yellow-900/20">
              <p className="text-sm text-yellow-700 dark:text-yellow-300 font-medium">ℹ️ Note</p>
              <p className="text-xs text-yellow-600 dark:text-yellow-400 mt-1">
                Les backups nécessitent que <code className="bg-yellow-100 px-1 rounded">mysqldump</code> soit installé
                et accessible depuis le PATH. Sous Laragon, il est disponible dans le répertoire MySQL/bin.
              </p>
            </div>
          </div>
        )}

        {/* Footer save */}
        {tab!=="Sauvegarde" && (
          <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800 flex justify-end">
            <button onClick={save} disabled={saving} className="btn-primary min-w-[160px]">
              {saving?"Enregistrement...":"Enregistrer"}
            </button>
          </div>
        )}
      </div>
    </div>
  )
}

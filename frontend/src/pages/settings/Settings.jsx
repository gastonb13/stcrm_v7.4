import { useEffect, useState } from "react"
import API from "../../api"

export default function Settings() {
  const [settings, setSettings] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [logoFile, setLogoFile] = useState(null)
  const [uploadingLogo, setUploadingLogo] = useState(false)
  const [activeTab, setActiveTab] = useState("entreprise")

  const [form, setForm] = useState({
    company_name:"", company_address:"", company_phone:"",
    company_email:"", company_website:"",
    tax_number:"", rne:"",
    bank_name:"", bank_rib:"", bank_iban:"",
    invoice_footer:"", transfert_footer:"",
    currency:"TND",
    show_prices_on_bl: false,
    require_depot_on_lot: true,
  })

  useEffect(() => {
    API.get("/settings/").then(({data}) => {
      setSettings(data)
      setForm({
        company_name: data.company_name||"",
        company_address: data.company_address||"",
        company_phone: data.company_phone||"",
        company_email: data.company_email||"",
        company_website: data.company_website||"",
        tax_number: data.tax_number||"",
        rne: data.rne||"",
        bank_name: data.bank_name||"",
        bank_rib: data.bank_rib||"",
        bank_iban: data.bank_iban||"",
        invoice_footer: data.invoice_footer||"",
        transfert_footer: data.transfert_footer||"",
        currency: data.currency||"TND",
        show_prices_on_bl: data.show_prices_on_bl||false,
        require_depot_on_lot: data.require_depot_on_lot!==undefined ? data.require_depot_on_lot : true,
      })
    }).finally(()=>setLoading(false))
  }, [])

  const handleSave = async () => {
    setSaving(true)
    try {
      await API.put("/settings/", form)
      setSaved(true); setTimeout(()=>setSaved(false), 3000)
    } catch(err) { alert(err.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const handleLogoUpload = async () => {
    if (!logoFile) return
    setUploadingLogo(true)
    try {
      const fd = new FormData(); fd.append("file", logoFile)
      await API.post("/settings/logo", fd, { headers: {"Content-Type":"multipart/form-data"} })
      alert("Logo uploade avec succes"); setLogoFile(null)
    } catch(err) { alert(err.response?.data?.detail||"Erreur logo") }
    finally { setUploadingLogo(false) }
  }

  const f = (key) => ({ value: form[key]||"", onChange: (e)=>setForm({...form,[key]:e.target.value}) })
  const fb = (key) => ({ checked: form[key]||false, onChange: (e)=>setForm({...form,[key]:e.target.checked}) })

  const tabs = [
    { key:"entreprise", label:"Entreprise", icon:"🏢" },
    { key:"fiscal", label:"Fiscal & Banque", icon:"🏦" },
    { key:"documents", label:"Documents", icon:"📄" },
    { key:"inventaire", label:"Inventaire", icon:"📦" },
    { key:"logo", label:"Logo", icon:"🖼️" },
  ]

  if (loading) return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600"/></div>

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Parametres</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">Configuration du systeme STCRM</p>
        </div>
        <button onClick={handleSave} disabled={saving} className={"btn-primary min-w-[140px] " + (saved ? "bg-green-600 hover:bg-green-700" : "")}>
          {saving ? "Sauvegarde..." : saved ? "✅ Sauvegarde !" : "Sauvegarder"}
        </button>
      </div>

      <div className="flex gap-1 border-b border-gray-200 dark:border-gray-800 overflow-x-auto">
        {tabs.map(t => (
          <button key={t.key} onClick={()=>setActiveTab(t.key)}
            className={"px-4 py-2.5 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 whitespace-nowrap " + (activeTab===t.key ? "border-blue-600 text-blue-600" : "border-transparent text-gray-500 hover:text-gray-700")}>
            {t.icon} {t.label}
          </button>
        ))}
      </div>

      {activeTab==="entreprise" && (
        <div className="card space-y-4">
          <h2 className="text-base font-semibold text-gray-900 dark:text-white">Informations entreprise</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="md:col-span-2"><label className="label">Nom de l entreprise *</label><input className="input text-base font-medium" {...f("company_name")} placeholder="Nom de votre entreprise" /></div>
            <div className="md:col-span-2"><label className="label">Adresse complete</label><textarea className="input" rows={2} {...f("company_address")} placeholder="Rue, Ville, Code postal, Pays" /></div>
            <div><label className="label">Telephone</label><input className="input" {...f("company_phone")} placeholder="+216 XX XXX XXX" /></div>
            <div><label className="label">Email professionnel</label><input className="input" type="email" {...f("company_email")} placeholder="contact@entreprise.tn" /></div>
            <div><label className="label">Site web</label><input className="input" {...f("company_website")} placeholder="www.entreprise.tn" /></div>
            <div><label className="label">Devise</label>
              <select className="input" value={form.currency} onChange={e=>setForm({...form,currency:e.target.value})}>
                <option value="TND">TND — Dinar Tunisien</option>
                <option value="EUR">EUR — Euro</option>
                <option value="USD">USD — Dollar</option>
                <option value="MAD">MAD — Dirham Marocain</option>
                <option value="DZD">DZD — Dinar Algerien</option>
              </select>
            </div>
          </div>
        </div>
      )}

      {activeTab==="fiscal" && (
        <div className="space-y-4">
          <div className="card space-y-4">
            <h2 className="text-base font-semibold text-gray-900 dark:text-white">Informations fiscales</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div><label className="label">Matricule fiscale</label><input className="input" {...f("tax_number")} placeholder="XXXXXXX/X/XXX/XXX" /></div>
              <div><label className="label">RNE</label><input className="input" {...f("rne")} placeholder="Registre national des entreprises" /></div>
            </div>
          </div>
          <div className="card space-y-4">
            <h2 className="text-base font-semibold text-gray-900 dark:text-white">Informations bancaires</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div><label className="label">Banque</label><input className="input" {...f("bank_name")} placeholder="Nom de la banque" /></div>
              <div><label className="label">RIB</label><input className="input" {...f("bank_rib")} placeholder="XX XXX XXXXXXXXXXXXXXXX XX" /></div>
              <div className="md:col-span-2"><label className="label">IBAN</label><input className="input" {...f("bank_iban")} placeholder="TN59 XXXX XXXX XXXX XXXX XXXX" /></div>
            </div>
          </div>
        </div>
      )}

      {activeTab==="documents" && (
        <div className="space-y-4">
          <div className="card space-y-4">
            <h2 className="text-base font-semibold text-gray-900 dark:text-white">Pied de page — Factures & Devis</h2>
            <div>
              <label className="label">Texte de pied de page</label>
              <textarea className="input" rows={3} {...f("invoice_footer")} placeholder="Ex: Merci pour votre confiance. Paiement a 30 jours. Penalites de retard..." />
              <p className="text-xs text-gray-400 mt-1">Apparait en bas de chaque facture / devis genere en PDF</p>
            </div>
          </div>
          <div className="card space-y-4">
            <h2 className="text-base font-semibold text-gray-900 dark:text-white">Pied de page — Bons de Livraison</h2>
            <div>
              <label className="label">Texte de pied de page BL</label>
              <textarea className="input" rows={3} {...f("transfert_footer")} placeholder="Ex: Document non contractuel. Merci de verifier la marchandise a reception..." />
              <p className="text-xs text-gray-400 mt-1">Apparait en bas de chaque Bon de Livraison genere lors des transferts</p>
            </div>
          </div>
        </div>
      )}

      {activeTab==="inventaire" && (
        <div className="card space-y-5">
          <h2 className="text-base font-semibold text-gray-900 dark:text-white">Parametres inventaire & transferts</h2>

          <div className="flex items-center justify-between p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
            <div>
              <p className="font-medium text-gray-900 dark:text-white">Afficher les prix sur le BL</p>
              <p className="text-sm text-gray-500 mt-0.5">Si actif, les prix unitaires et le total apparaissent sur les Bons de Livraison</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input type="checkbox" className="sr-only peer" {...fb("show_prices_on_bl")} />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[' '] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
            </label>
          </div>

          <div className="flex items-center justify-between p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
            <div>
              <p className="font-medium text-gray-900 dark:text-white">Depot obligatoire pour les lots</p>
              <p className="text-sm text-gray-500 mt-0.5">Exiger qu un depot soit selectionne lors de la creation d un lot</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input type="checkbox" className="sr-only peer" {...fb("require_depot_on_lot")} />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[' '] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
            </label>
          </div>

          <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-200 dark:border-blue-800">
            <p className="text-sm text-blue-700 dark:text-blue-300 font-medium">Flux de transfert</p>
            <div className="flex items-center gap-3 mt-3 text-sm">
              <span className="px-3 py-1.5 bg-blue-600 text-white rounded-lg font-medium">🏭 Entrepot</span>
              <span className="text-gray-400">→</span>
              <span className="px-3 py-1.5 bg-purple-600 text-white rounded-lg font-medium">👤 Commercial</span>
              <span className="text-gray-400">→</span>
              <span className="px-3 py-1.5 bg-orange-600 text-white rounded-lg font-medium">🏪 POS</span>
            </div>
            <p className="text-xs text-blue-600 mt-2">Seuls Admin et Commercial peuvent effectuer des transferts</p>
          </div>
        </div>
      )}

      {activeTab==="logo" && (
        <div className="card space-y-4">
          <h2 className="text-base font-semibold text-gray-900 dark:text-white">Logo de l entreprise</h2>
          <p className="text-sm text-gray-500">Le logo apparait sur les factures, devis et bons de livraison generes en PDF.</p>
          {settings?.company_logo_path && (
            <div className="flex items-center gap-4 p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
              <div className="w-32 h-20 border border-gray-200 dark:border-gray-700 rounded-xl overflow-hidden flex items-center justify-center bg-white">
                <img src={"http://127.0.0.1:8800/uploads/logo/"+settings.company_logo_path.split("/").pop()+"?t="+Date.now()} alt="Logo actuel" className="max-w-full max-h-full object-contain" onError={e=>{e.target.style.display="none"}} />
              </div>
              <div>
                <p className="text-sm font-medium text-gray-700 dark:text-gray-300">Logo actuel</p>
                <p className="text-xs text-gray-400 mt-1">{settings.company_logo_path.split("/").pop()}</p>
              </div>
            </div>
          )}
          <div className="space-y-3">
            <div>
              <label className="label">Nouveau logo (JPG, PNG, SVG)</label>
              <input type="file" accept=".jpg,.jpeg,.png,.svg" onChange={e=>setLogoFile(e.target.files[0])} className="input py-1.5" />
              <p className="text-xs text-gray-400 mt-1">Recommande: 400x200px, fond transparent (PNG)</p>
            </div>
            {logoFile && (
              <button onClick={handleLogoUpload} disabled={uploadingLogo} className="btn-primary">
                {uploadingLogo ? "Upload en cours..." : "Uploader le logo"}
              </button>
            )}
          </div>
        </div>
      )}

      <div className="flex justify-end">
        <button onClick={handleSave} disabled={saving} className={"btn-primary min-w-[200px] py-3 " + (saved ? "bg-green-600 hover:bg-green-700" : "")}>
          {saving ? "Sauvegarde en cours..." : saved ? "✅ Parametres sauvegardes !" : "Sauvegarder les parametres"}
        </button>
      </div>
    </div>
  )
}
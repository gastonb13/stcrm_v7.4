import { useEffect, useState } from "react"
import API from "../../api"

export default function Settings() {
  const [settings, setSettings] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [logoFile, setLogoFile] = useState(null)
  const [uploadingLogo, setUploadingLogo] = useState(false)
  const [form, setForm] = useState({
    company_name: "",
    company_address: "",
    company_phone: "",
    company_email: "",
    company_website: "",
    tax_number: "",
    rne: "",
    bank_name: "",
    bank_rib: "",
    bank_iban: "",
    invoice_footer: "",
    currency: "TND",
  })

  useEffect(() => {
    API.get("/settings/").then(({ data }) => {
      setSettings(data)
      setForm({
        company_name: data.company_name || "",
        company_address: data.company_address || "",
        company_phone: data.company_phone || "",
        company_email: data.company_email || "",
        company_website: data.company_website || "",
        tax_number: data.tax_number || "",
        rne: data.rne || "",
        bank_name: data.bank_name || "",
        bank_rib: data.bank_rib || "",
        bank_iban: data.bank_iban || "",
        invoice_footer: data.invoice_footer || "",
        currency: data.currency || "TND",
      })
    }).finally(() => setLoading(false))
  }, [])

  const handleSave = async () => {
    setSaving(true)
    try {
      await API.put("/settings/", form)
      setSaved(true)
      setTimeout(() => setSaved(false), 3000)
    } catch (err) {
      alert(err.response?.data?.detail || "Erreur sauvegarde")
    } finally {
      setSaving(false)
    }
  }

  const handleLogoUpload = async () => {
    if (!logoFile) return
    setUploadingLogo(true)
    try {
      const fd = new FormData()
      fd.append("file", logoFile)
      await API.post("/settings/logo", fd, { headers: { "Content-Type": "multipart/form-data" } })
      alert("Logo uploade avec succes")
      setLogoFile(null)
    } catch (err) {
      alert(err.response?.data?.detail || "Erreur upload logo")
    } finally {
      setUploadingLogo(false)
    }
  }

  const f = (key) => ({
    value: form[key],
    onChange: (e) => setForm({ ...form, [key]: e.target.value })
  })

  if (loading) return (
    <div className="flex items-center justify-center h-64">
      <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600" />
    </div>
  )

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Parametres</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">Configuration de votre entreprise</p>
        </div>
        <button onClick={handleSave} disabled={saving} className="btn-primary min-w-[140px]">
          {saving ? "Sauvegarde..." : saved ? "Sauvegarde !" : "Sauvegarder"}
        </button>
      </div>

      {saved && (
        <div className="p-4 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-xl">
          <p className="text-green-700 dark:text-green-300 text-sm font-medium">Parametres sauvegardes avec succes</p>
        </div>
      )}

      <div className="card">
        <h2 className="text-base font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <span className="w-7 h-7 bg-blue-100 dark:bg-blue-900/30 rounded-lg flex items-center justify-center text-sm">🏢</span>
          Informations entreprise
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="md:col-span-2">
            <label className="label">Nom de l entreprise *</label>
            <input className="input text-base font-medium" {...f("company_name")} placeholder="Nom de votre entreprise" />
          </div>
          <div className="md:col-span-2">
            <label className="label">Adresse</label>
            <textarea className="input" rows={2} {...f("company_address")} placeholder="Adresse complete" />
          </div>
          <div>
            <label className="label">Telephone</label>
            <input className="input" {...f("company_phone")} placeholder="+216 XX XXX XXX" />
          </div>
          <div>
            <label className="label">Email</label>
            <input className="input" type="email" {...f("company_email")} placeholder="contact@entreprise.tn" />
          </div>
          <div>
            <label className="label">Site web</label>
            <input className="input" {...f("company_website")} placeholder="www.entreprise.tn" />
          </div>
          <div>
            <label className="label">Devise</label>
            <select className="input" {...f("currency")}>
              <option value="TND">TND — Dinar Tunisien</option>
              <option value="EUR">EUR — Euro</option>
              <option value="USD">USD — Dollar</option>
              <option value="MAD">MAD — Dirham</option>
            </select>
          </div>
        </div>
      </div>

      <div className="card">
        <h2 className="text-base font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <span className="w-7 h-7 bg-purple-100 dark:bg-purple-900/30 rounded-lg flex items-center justify-center text-sm">📋</span>
          Informations fiscales
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="label">Matricule fiscale</label>
            <input className="input" {...f("tax_number")} placeholder="XXXXXXX/X/XXX/XXX" />
          </div>
          <div>
            <label className="label">RNE</label>
            <input className="input" {...f("rne")} placeholder="Registre national des entreprises" />
          </div>
        </div>
      </div>

      <div className="card">
        <h2 className="text-base font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <span className="w-7 h-7 bg-green-100 dark:bg-green-900/30 rounded-lg flex items-center justify-center text-sm">🏦</span>
          Informations bancaires
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="label">Banque</label>
            <input className="input" {...f("bank_name")} placeholder="Nom de la banque" />
          </div>
          <div>
            <label className="label">RIB</label>
            <input className="input" {...f("bank_rib")} placeholder="XX XXX XXXXXXXXXXXXXXXX XX" />
          </div>
          <div className="md:col-span-2">
            <label className="label">IBAN</label>
            <input className="input" {...f("bank_iban")} placeholder="TN59 XXXX XXXX XXXX XXXX XXXX" />
          </div>
        </div>
      </div>

      <div className="card">
        <h2 className="text-base font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <span className="w-7 h-7 bg-yellow-100 dark:bg-yellow-900/30 rounded-lg flex items-center justify-center text-sm">🖼️</span>
          Logo entreprise
        </h2>
        <div className="flex items-center gap-4">
          {settings?.company_logo_path && (
            <div className="w-24 h-16 border border-gray-200 dark:border-gray-700 rounded-xl overflow-hidden flex items-center justify-center bg-gray-50 dark:bg-gray-800">
              <img src={"http://127.0.0.1:8800/uploads/logo/" + settings.company_logo_path.split("/").pop()} alt="Logo" className="max-w-full max-h-full object-contain" />
            </div>
          )}
          <div className="flex-1">
            <input type="file" accept=".jpg,.jpeg,.png,.svg" onChange={(e) => setLogoFile(e.target.files[0])} className="input py-1.5 mb-2" />
            {logoFile && (
              <button onClick={handleLogoUpload} disabled={uploadingLogo} className="btn-primary text-sm">
                {uploadingLogo ? "Upload..." : "Uploader le logo"}
              </button>
            )}
            <p className="text-xs text-gray-400 mt-1">JPG, PNG ou SVG. Recommande: 300x150px</p>
          </div>
        </div>
      </div>

      <div className="card">
        <h2 className="text-base font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <span className="w-7 h-7 bg-orange-100 dark:bg-orange-900/30 rounded-lg flex items-center justify-center text-sm">🧾</span>
          Parametres factures
        </h2>
        <div>
          <label className="label">Pied de page des factures</label>
          <textarea className="input" rows={3} {...f("invoice_footer")} placeholder="Ex: Merci pour votre confiance. Paiement a 30 jours." />
          <p className="text-xs text-gray-400 mt-1">Ce texte apparait en bas de chaque facture/devis genere</p>
        </div>
      </div>

      <div className="flex justify-end">
        <button onClick={handleSave} disabled={saving} className="btn-primary min-w-[160px] py-3">
          {saving ? "Sauvegarde en cours..." : saved ? "Sauvegarde !" : "Sauvegarder les parametres"}
        </button>
      </div>
    </div>
  )
}
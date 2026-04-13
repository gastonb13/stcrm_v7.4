import os

base = "frontend/src"

files = {}

files["pages/admin/AdminUsers.jsx"] = '''
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import Modal from "../../components/ui/Modal"
import Badge from "../../components/ui/Badge"
import { formatDateTime } from "../../utils/helpers"

const MODULES = [
  { key: "clients", label: "Clients" },
  { key: "inventaire", label: "Inventaire" },
  { key: "factures", label: "Factures" },
  { key: "paiements", label: "Paiements" },
  { key: "tickets", label: "Tickets" },
  { key: "documents", label: "Documents" },
  { key: "transactions", label: "Transactions" },
]

const emptyForm = {
  full_name: "",
  email: "",
  password: "",
  is_admin: false,
  permissions: {
    clients: false,
    inventaire: false,
    factures: false,
    paiements: false,
    tickets: false,
    documents: false,
    transactions: false,
  },
}

export default function AdminUsers() {
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [editUser, setEditUser] = useState(null)
  const [form, setForm] = useState(emptyForm)
  const [saving, setSaving] = useState(false)

  const fetchUsers = useCallback(async () => {
    setLoading(true)
    try {
      const { data } = await API.get("/admin/users")
      setUsers(data)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { fetchUsers() }, [fetchUsers])

  const openCreate = () => {
    setEditUser(null)
    setForm(emptyForm)
    setModalOpen(true)
  }

  const openEdit = (user) => {
    setEditUser(user)
    setForm({
      full_name: user.full_name,
      email: user.email,
      password: "",
      is_admin: user.is_admin,
      permissions: {
        clients: user.permissions?.clients || false,
        inventaire: user.permissions?.inventaire || false,
        factures: user.permissions?.factures || false,
        paiements: user.permissions?.paiements || false,
        tickets: user.permissions?.tickets || false,
        documents: user.permissions?.documents || false,
        transactions: user.permissions?.transactions || false,
      },
    })
    setModalOpen(true)
  }

  const handleSave = async () => {
    setSaving(true)
    try {
      const payload = {
        full_name: form.full_name,
        email: form.email,
        is_admin: form.is_admin,
        permissions: form.permissions,
      }
      if (form.password) payload.password = form.password
      if (editUser) {
        await API.put("/admin/users/" + editUser.id, payload)
      } else {
        if (!form.password) { alert("Le mot de passe est requis"); setSaving(false); return }
        await API.post("/admin/users", { ...payload, password: form.password })
      }
      setModalOpen(false)
      fetchUsers()
    } catch (err) {
      alert(err.response?.data?.detail || "Erreur")
    } finally {
      setSaving(false)
    }
  }

  const handleToggle = async (user) => {
    await API.patch("/admin/users/" + user.id + "/toggle")
    fetchUsers()
  }

  const handleDelete = async (user) => {
    if (!window.confirm("Supprimer " + user.full_name + " ?")) return
    await API.delete("/admin/users/" + user.id)
    fetchUsers()
  }

  const togglePerm = (key) => {
    setForm({
      ...form,
      permissions: { ...form.permissions, [key]: !form.permissions[key] },
    })
  }

  const toggleAll = (val) => {
    const perms = {}
    MODULES.forEach((m) => { perms[m.key] = val })
    setForm({ ...form, permissions: perms })
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Administration</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">Gestion des utilisateurs et permissions</p>
        </div>
        <button onClick={openCreate} className="btn-primary">+ Nouvel Utilisateur</button>
      </div>

      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead>
            <tr>
              <th>Utilisateur</th>
              <th>Role</th>
              <th>Modules autorises</th>
              <th>Statut</th>
              <th>Cree le</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={6} className="text-center py-12 text-gray-400">Chargement...</td></tr>
            ) : users.length === 0 ? (
              <tr><td colSpan={6} className="text-center py-12 text-gray-400">Aucun utilisateur</td></tr>
            ) : users.map((u) => (
              <tr key={u.id}>
                <td>
                  <div className="font-medium text-gray-900 dark:text-white">{u.full_name}</div>
                  <div className="text-xs text-gray-400">{u.email}</div>
                </td>
                <td>
                  {u.is_admin ? (
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-purple-100 dark:bg-purple-900/30 text-purple-800 dark:text-purple-300">
                      Admin
                    </span>
                  ) : (
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300">
                      Utilisateur
                    </span>
                  )}
                </td>
                <td>
                  {u.is_admin ? (
                    <span className="text-xs text-purple-600 dark:text-purple-400 font-medium">Tous les modules</span>
                  ) : (
                    <div className="flex flex-wrap gap-1">
                      {MODULES.filter((m) => u.permissions?.[m.key]).map((m) => (
                        <span key={m.key} className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300">
                          {m.label}
                        </span>
                      ))}
                      {MODULES.filter((m) => u.permissions?.[m.key]).length === 0 && (
                        <span className="text-xs text-gray-400">Aucun acces</span>
                      )}
                    </div>
                  )}
                </td>
                <td>
                  <span className={"inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium " + (u.is_active ? "bg-green-100 dark:bg-green-900/30 text-green-800 dark:text-green-300" : "bg-red-100 dark:bg-red-900/30 text-red-800 dark:text-red-300")}>
                    {u.is_active ? "Actif" : "Inactif"}
                  </span>
                </td>
                <td className="text-gray-500 text-sm">{formatDateTime(u.created_at)}</td>
                <td>
                  <div className="flex gap-2">
                    <button onClick={() => openEdit(u)} className="btn-secondary px-3 py-1.5 text-xs">Modifier</button>
                    <button onClick={() => handleToggle(u)} className={"px-3 py-1.5 text-xs rounded-lg font-medium transition-colors " + (u.is_active ? "bg-yellow-100 dark:bg-yellow-900/20 text-yellow-700 dark:text-yellow-300 hover:bg-yellow-200" : "bg-green-100 dark:bg-green-900/20 text-green-700 dark:text-green-300 hover:bg-green-200")}>
                      {u.is_active ? "Desactiver" : "Activer"}
                    </button>
                    <button onClick={() => handleDelete(u)} className="btn-danger px-3 py-1.5 text-xs">Supprimer</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)} title={editUser ? "Modifier utilisateur" : "Nouvel utilisateur"} size="lg">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Nom complet *</label>
              <input className="input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
            </div>
            <div>
              <label className="label">Email *</label>
              <input className="input" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            </div>
          </div>

          <div>
            <label className="label">{editUser ? "Nouveau mot de passe (laisser vide = inchange)" : "Mot de passe *"}</label>
            <input className="input" type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder={editUser ? "Laisser vide pour ne pas changer" : "Mot de passe"} />
          </div>

          <div>
            <label className="label">Role</label>
            <div className="flex gap-3">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="radio" checked={!form.is_admin} onChange={() => setForm({ ...form, is_admin: false })} className="w-4 h-4" />
                <span className="text-sm text-gray-700 dark:text-gray-300">Utilisateur</span>
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="radio" checked={form.is_admin} onChange={() => setForm({ ...form, is_admin: true })} className="w-4 h-4" />
                <span className="text-sm text-gray-700 dark:text-gray-300">Administrateur (acces total)</span>
              </label>
            </div>
          </div>

          {!form.is_admin && (
            <div>
              <div className="flex items-center justify-between mb-3">
                <label className="label mb-0">Permissions par module</label>
                <div className="flex gap-2">
                  <button onClick={() => toggleAll(true)} className="text-xs text-blue-600 hover:underline">Tout autoriser</button>
                  <span className="text-gray-300">|</span>
                  <button onClick={() => toggleAll(false)} className="text-xs text-red-500 hover:underline">Tout refuser</button>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                {MODULES.map((m) => (
                  <label key={m.key} className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition-colors " + (form.permissions[m.key] ? "border-blue-300 dark:border-blue-700 bg-blue-50 dark:bg-blue-900/20" : "border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800")}>
                    <div className={"w-5 h-5 rounded flex items-center justify-center flex-shrink-0 " + (form.permissions[m.key] ? "bg-blue-600" : "bg-gray-200 dark:bg-gray-700")}>
                      {form.permissions[m.key] && (
                        <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                        </svg>
                      )}
                    </div>
                    <input type="checkbox" checked={form.permissions[m.key]} onChange={() => togglePerm(m.key)} className="hidden" />
                    <span className="text-sm font-medium text-gray-700 dark:text-gray-300">{m.label}</span>
                  </label>
                ))}
              </div>
            </div>
          )}

          <div className="flex justify-end gap-3 pt-2">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSave} disabled={saving || !form.full_name || !form.email} className="btn-primary">
              {saving ? "Enregistrement..." : editUser ? "Modifier" : "Creer"}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
'''

for path, content in files.items():
    full_path = os.path.join(base, path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"Created: {full_path}")

print("\nDone!")
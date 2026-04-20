import { useState } from "react"
import { useNavigate } from "react-router-dom"
import API from "../api"
import useAuthStore from "../store/authStore"
export default function Login() {
  const navigate = useNavigate()
  const setAuth = useAuthStore((s) => s.setAuth)
  //const login = useAuthStore((s) => s.login)
  const [form, setForm] = useState({ email: "", password: "" })
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)
  const handleSubmit = async (e) => {
    e.preventDefault(); setLoading(true); setError("")
    try {
      const params = new URLSearchParams()
      params.append("username", form.email)
      params.append("password", form.password)
      const { data } = await API.post("/auth/login", params, { headers: { "Content-Type": "application/x-www-form-urlencoded" } })
      login(data.access_token, data.user)
      navigate("/")
    } catch { setError("Email ou mot de passe incorrect") }
    finally { setLoading(false) }
  }
  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="w-14 h-14 bg-blue-600 rounded-2xl flex items-center justify-center mx-auto mb-4">
            <span className="text-white font-bold text-xl">ST</span>
          </div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">STCRM</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">Connectez-vous a votre espace</p>
        </div>
        <div className="card">
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && <div className="p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 rounded-lg"><p className="text-sm text-red-600">{error}</p></div>}
            <div>
              <label className="label">Email</label>
              <input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="votre@email.com" className="input" />
            </div>
            <div>
              <label className="label">Mot de passe</label>
              <input type="password" required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="..." className="input" />
            </div>
            <button type="submit" disabled={loading} className="btn-primary w-full py-2.5">{loading ? "Connexion..." : "Se connecter"}</button>
          </form>
        </div>
      </div>
    </div>
  )
}
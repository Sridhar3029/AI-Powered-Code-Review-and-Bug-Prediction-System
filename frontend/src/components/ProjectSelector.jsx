import { useEffect, useState } from 'react'
import { FolderOpen } from 'lucide-react'
import api from '../api/axios'

export default function ProjectSelector({ value, onChange, allowAll = true, className = '' }) {
  const [projects, setProjects] = useState([])

  useEffect(() => {
    api.get('/projects/').then((r) => setProjects(r.data)).catch(() => {})
  }, [])

  return (
    <div className={`flex items-center gap-2 ${className}`}>
      <FolderOpen size={16} className="text-slate-400 shrink-0" />
      <select
        value={value ?? ''}
        onChange={(e) => onChange(e.target.value ? parseInt(e.target.value) : null)}
        className="input-field py-1.5 text-sm min-w-[160px]"
      >
        {allowAll && <option value="">All Projects</option>}
        {projects.map((p) => (
          <option key={p.id} value={p.id}>{p.name}</option>
        ))}
      </select>
    </div>
  )
}

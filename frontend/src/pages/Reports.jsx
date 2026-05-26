import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  FileText, Search, Trash2, Download, Eye,
  ChevronDown, Loader2,
} from 'lucide-react'
import toast from 'react-hot-toast'
import api from '../api/axios'
import ProjectSelector from '../components/ProjectSelector'

function RiskBadge({ risk }) {
  const cls = { Low: 'badge-low', Medium: 'badge-medium', High: 'badge-high' }
  return <span className={cls[risk] || 'badge-low'}>{risk}</span>
}

export default function Reports() {
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [filterProject, setFilterProject] = useState(null)
  const [filterRisk, setFilterRisk] = useState('')
  const [search, setSearch] = useState('')
  const [downloading, setDownloading] = useState(null)

  const load = () => {
    setLoading(true)
    const params = filterProject ? `?project_id=${filterProject}` : ''
    api.get(`/reports/${params}`)
      .then((r) => setReports(r.data))
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [filterProject])

  const handleDelete = async (id) => {
    if (!confirm('Delete this report?')) return
    try {
      await api.delete(`/reports/${id}`)
      toast.success('Report deleted')
      load()
    } catch {
      toast.error('Failed to delete report')
    }
  }

  const handleDownload = async (id, filename) => {
    setDownloading(id)
    try {
      const response = await api.get(`/reports/${id}/download`, { responseType: 'blob' })
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const a = document.createElement('a')
      a.href = url
      a.download = `report_${filename}_${id}.pdf`
      a.click()
      window.URL.revokeObjectURL(url)
      toast.success('PDF downloaded!')
    } catch {
      toast.error('Failed to download report')
    } finally {
      setDownloading(null)
    }
  }

  const filtered = reports.filter((r) => {
    const matchSearch = r.filename.toLowerCase().includes(search.toLowerCase())
    const matchRisk = filterRisk ? r.bug_risk === filterRisk : true
    return matchSearch && matchRisk
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Reports</h1>
          <p className="text-slate-500 text-sm mt-1">{filterProject ? 'Filtered by project' : 'All code analysis reports'}</p>
        </div>
        <span className="text-sm text-slate-500 bg-slate-100 px-3 py-1 rounded-full">{filtered.length} reports</span>
      </div>

      <div className="card p-4 flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-48">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            className="input-field pl-9"
            placeholder="Search by filename..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <ProjectSelector value={filterProject} onChange={setFilterProject} allowAll={true} />
        <div className="relative">
          <select
            className="input-field appearance-none pr-8 min-w-36"
            value={filterRisk}
            onChange={(e) => setFilterRisk(e.target.value)}
          >
            <option value="">All Risks</option>
            <option value="Low">Low</option>
            <option value="Medium">Medium</option>
            <option value="High">High</option>
          </select>
          <ChevronDown size={14} className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none" />
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-48">
          <div className="w-8 h-8 border-4 border-violet-600 border-t-transparent rounded-full animate-spin" />
        </div>
      ) : filtered.length === 0 ? (
        <div className="card p-12 text-center">
          <FileText size={48} className="mx-auto text-slate-300 mb-4" />
          <h3 className="text-lg font-semibold text-slate-700 mb-2">No reports found</h3>
          <p className="text-slate-500 text-sm">Open a project and click "Analyze All" to generate reports.</p>
        </div>
      ) : (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200">
              <tr>
                <th className="text-left px-5 py-3 font-semibold text-slate-600">File</th>
                <th className="text-left px-4 py-3 font-semibold text-slate-600">Risk</th>
                <th className="text-left px-4 py-3 font-semibold text-slate-600">Pylint</th>
                <th className="text-left px-4 py-3 font-semibold text-slate-600">Security</th>
                <th className="text-left px-4 py-3 font-semibold text-slate-600">LOC</th>
                <th className="text-left px-4 py-3 font-semibold text-slate-600">Date</th>
                <th className="text-right px-5 py-3 font-semibold text-slate-600">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.map((r) => (
                <tr key={r.id} className="hover:bg-slate-50 transition-colors">
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-2">
                      <FileText size={15} className="text-slate-400 shrink-0" />
                      <span className="font-medium text-slate-700">{r.filename}</span>
                    </div>
                  </td>
                  <td className="px-4 py-3"><RiskBadge risk={r.bug_risk} /></td>
                  <td className="px-4 py-3">
                    <span className={`font-medium ${r.pylint_score >= 7 ? 'text-green-600' : r.pylint_score >= 4 ? 'text-amber-600' : 'text-red-600'}`}>
                      {r.pylint_score}/10
                    </span>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{r.security_issues_count} issues</td>
                  <td className="px-4 py-3 text-slate-600">{r.lines_of_code}</td>
                  <td className="px-4 py-3 text-slate-400">{new Date(r.created_at).toLocaleDateString()}</td>
                  <td className="px-5 py-3">
                    <div className="flex items-center justify-end gap-1">
                      <Link
                        to={`/reports/${r.id}`}
                        className="p-1.5 text-slate-400 hover:text-violet-600 hover:bg-violet-50 rounded-lg"
                        title="View"
                      >
                        <Eye size={15} />
                      </Link>
                      <button
                        onClick={() => handleDownload(r.id, r.filename)}
                        disabled={downloading === r.id}
                        className="p-1.5 text-slate-400 hover:text-emerald-600 hover:bg-emerald-50 rounded-lg"
                        title="Download PDF"
                      >
                        {downloading === r.id ? <Loader2 size={15} className="animate-spin" /> : <Download size={15} />}
                      </button>
                      <button
                        onClick={() => handleDelete(r.id)}
                        className="p-1.5 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg"
                        title="Delete"
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

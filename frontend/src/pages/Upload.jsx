import { useEffect, useState, useRef } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import {
  Upload as UploadIcon, FileCode2, X, CheckCircle,
  AlertCircle, Loader2, ChevronDown,
} from 'lucide-react'
import toast from 'react-hot-toast'
import api from '../api/axios'

export default function Upload() {
  const [projects, setProjects] = useState([])
  const [selectedProject, setSelectedProject] = useState('')
  const [file, setFile] = useState(null)
  const [dragging, setDragging] = useState(false)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const fileRef = useRef()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()

  useEffect(() => {
    api.get('/projects/').then((r) => {
      setProjects(r.data)
      const pid = searchParams.get('project')
      if (pid) setSelectedProject(pid)
      else if (r.data.length > 0) setSelectedProject(String(r.data[0].id))
    })
  }, [])

  const ALLOWED_EXTS = new Set([
    'py', 'js', 'jsx', 'ts', 'tsx', 'mjs', 'cjs',
    'java', 'c', 'h', 'cpp', 'cc', 'cxx', 'hpp', 'hxx',
    'html', 'htm', 'css', 'scss', 'sass',
  ])

  const isAllowed = (filename) => {
    const ext = filename.split('.').pop()?.toLowerCase()
    return ALLOWED_EXTS.has(ext)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    const dropped = e.dataTransfer.files[0]
    if (dropped && isAllowed(dropped.name)) {
      setFile(dropped)
      setResult(null)
    } else {
      toast.error('Unsupported file type. Use .py, .js, .jsx, .ts, .java, .c, .cpp, .html, .css etc.')
    }
  }

  const handleFileChange = (e) => {
    const f = e.target.files[0]
    if (f && isAllowed(f.name)) {
      setFile(f)
      setResult(null)
    } else {
      toast.error('Unsupported file type. Use .py, .js, .jsx, .ts, .java, .c, .cpp, .html, .css etc.')
    }
  }

  const handleSubmit = async () => {
    if (!file) return toast.error('Please select a file')
    if (!selectedProject) return toast.error('Please select a project')

    const formData = new FormData()
    formData.append('file', file)
    setLoading(true)
    setResult(null)
    try {
      const { data } = await api.post(`/analysis/upload/${selectedProject}`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setResult(data)
      toast.success('Analysis complete!')
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Analysis failed')
    } finally {
      setLoading(false)
    }
  }

  const riskColor = { Low: 'text-green-600 bg-green-50', Medium: 'text-yellow-600 bg-amber-50', High: 'text-red-600 bg-red-50' }

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-slate-800">Analyze Code</h1>
        <p className="text-slate-500 text-sm mt-1">Upload a source file for AI-powered bug detection and code review.</p>
      </div>

      <div className="card p-6 space-y-5">
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1.5">Select Project *</label>
          <div className="relative">
            <select
              className="input-field appearance-none pr-9"
              value={selectedProject}
              onChange={(e) => setSelectedProject(e.target.value)}
            >
              <option value="">-- Select a project --</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
            <ChevronDown size={16} className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none" />
          </div>
          {projects.length === 0 && (
            <p className="text-xs text-amber-600 mt-1">
              No projects found.{' '}
              <button onClick={() => navigate('/projects')} className="underline">Create one first.</button>
            </p>
          )}
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1.5">Upload Source File *</label>
          <div
            onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onClick={() => fileRef.current?.click()}
            className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-colors ${
              dragging ? 'border-blue-400 bg-blue-50' : file ? 'border-green-400 bg-green-50' : 'border-slate-200 hover:border-blue-300 hover:bg-slate-50'
            }`}
          >
            <input ref={fileRef} type="file" accept=".py,.js,.jsx,.ts,.tsx,.mjs,.java,.c,.h,.cpp,.cc,.cxx,.hpp,.html,.htm,.css,.scss,.sass" className="hidden" onChange={handleFileChange} />
            {file ? (
              <div className="flex flex-col items-center gap-2">
                <FileCode2 size={36} className="text-green-600" />
                <p className="font-medium text-slate-700">{file.name}</p>
                <p className="text-xs text-slate-400">{(file.size / 1024).toFixed(1)} KB</p>
                <button
                  onClick={(e) => { e.stopPropagation(); setFile(null); setResult(null) }}
                  className="text-xs text-red-500 hover:underline mt-1 flex items-center gap-1"
                >
                  <X size={12} /> Remove
                </button>
              </div>
            ) : (
              <div className="flex flex-col items-center gap-2 text-slate-400">
                <UploadIcon size={36} />
                <p className="font-medium">Drop a source file here or click to browse</p>
                <p className="text-xs">.py · .js · .jsx · .ts · .java · .c · .cpp · .html · .css</p>
              </div>
            )}
          </div>
        </div>

        <button
          onClick={handleSubmit}
          disabled={!file || !selectedProject || loading}
          className="btn-primary w-full flex items-center justify-center gap-2 py-3"
        >
          {loading ? (
            <>
              <Loader2 size={18} className="animate-spin" />
              Running Analysis (Pylint + Bandit + Radon + ML + AI)...
            </>
          ) : (
            <>
              <UploadIcon size={18} />
              Run Full Analysis
            </>
          )}
        </button>
      </div>

      {result && (
        <div className="card p-6 space-y-5">
          <div className="flex items-center gap-3">
            <CheckCircle size={22} className="text-green-600" />
            <h2 className="text-lg font-semibold text-slate-800">Analysis Complete</h2>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
            {[
              { label: 'Bug Risk', value: result.bug_risk, highlight: true },
              { label: 'Bug Probability', value: `${(result.bug_probability * 100).toFixed(1)}%` },
              { label: 'Pylint Score', value: `${result.pylint_score}/10` },
              { label: 'Security Score', value: `${result.bandit_score}/10` },
              { label: 'Maintainability', value: `${result.maintainability_index}` },
              { label: 'Complexity', value: `${result.cyclomatic_complexity}` },
              { label: 'Lines of Code', value: result.lines_of_code },
              { label: 'Functions', value: result.num_functions },
              { label: 'Security Issues', value: result.security_issues_count },
            ].map(({ label, value, highlight }) => (
              <div key={label} className="bg-slate-50 rounded-lg p-3">
                <p className="text-xs text-slate-500">{label}</p>
                <p className={`font-bold mt-0.5 ${highlight ? riskColor[value] + ' px-2 py-0.5 rounded-full text-sm inline-block' : 'text-slate-800'}`}>
                  {value}
                </p>
              </div>
            ))}
          </div>

          {result.ai_suggestions?.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-slate-700 mb-3">AI Suggestions</h3>
              <ul className="space-y-2">
                {result.ai_suggestions.map((s, i) => (
                  <li key={i} className="flex gap-2 text-sm text-slate-600 bg-blue-50 rounded-lg p-3">
                    <span className="text-blue-500 font-bold shrink-0">{i + 1}.</span>
                    {s}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex gap-3 pt-2">
            <button onClick={() => navigate(`/reports/${result.id}`)} className="btn-primary flex-1">
              View Full Report
            </button>
            <button onClick={() => { setFile(null); setResult(null) }} className="btn-secondary flex-1">
              Analyze Another File
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

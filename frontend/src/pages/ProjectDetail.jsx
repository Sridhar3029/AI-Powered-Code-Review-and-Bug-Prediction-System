import { useEffect, useRef, useState } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import {
  ArrowLeft, Upload, Plus, Trash2, Save, Play, Loader2,
  File, FileCode2, FolderOpen, FolderClosed, ChevronRight,
  ChevronDown, ShieldCheck, RefreshCw, AlertCircle, CheckCircle2,
  X,
} from 'lucide-react'
import toast from 'react-hot-toast'
import api from '../api/axios'

const DEFAULT_IGNORE = `# .codereviewignore — AI Code Review System
# Works like .gitignore — add patterns to exclude files/folders

# Environment & secrets
.env
.env.*
.env.local
*.pem
*.key

# Dependencies
node_modules/
venv/
.venv/
env/
__pycache__/
*.pyc
*.pyo

# Build outputs
dist/
build/
*.egg-info/
.eggs/

# Version control
.git/

# IDE / Editor
.idea/
.vscode/
.DS_Store

# Lock files
package-lock.json
yarn.lock
Pipfile.lock
*.lock
*.db
*.sqlite
`

function parseIgnorePatterns(content) {
  return content
    .split('\n')
    .map((l) => l.trim())
    .filter((l) => l && !l.startsWith('#'))
}

function isIgnored(relPath, patterns) {
  const normalized = relPath.replace(/\\/g, '/')
  const parts = normalized.split('/')
  for (const pattern of patterns) {
    const isDir = pattern.endsWith('/')
    const p = isDir ? pattern.slice(0, -1) : pattern
    if (isDir) {
      if (parts.some((seg) => seg === p)) return true
      continue
    }
    if (p.includes('*')) {
      const regexStr = p.replace(/\./g, '\\.').replace(/\*\*/g, '@@').replace(/\*/g, '[^/]*').replace(/@@/g, '.*')
      const re = new RegExp(regexStr)
      if (re.test(normalized) || re.test(parts[parts.length - 1])) return true
    } else {
      if (parts[parts.length - 1] === p || normalized === p) return true
    }
  }
  return false
}

function buildTree(files) {
  const root = { name: '', type: 'dir', children: {}, files: [] }
  files.forEach((f) => {
    const segments = f.relative_path.split('/')
    let node = root
    for (let i = 0; i < segments.length - 1; i++) {
      if (!node.children[segments[i]]) {
        node.children[segments[i]] = { name: segments[i], type: 'dir', children: {}, files: [] }
      }
      node = node.children[segments[i]]
    }
    node.files.push(f)
  })
  return root
}

const FILE_TYPE_COLORS = {
  python:     'text-violet-400',
  javascript: 'text-yellow-400',
  java:       'text-orange-400',
  c:          'text-sky-400',
  cpp:        'text-blue-400',
  html:       'text-rose-400',
  css:        'text-indigo-400',
}
const LANG_LABELS = {
  python: 'PY', javascript: 'JS', java: 'Java',
  c: 'C', cpp: 'C++', html: 'HTML', css: 'CSS',
}
const ANALYZABLE_TYPES = new Set(['python','javascript','java','c','cpp','html','css'])

function fileIcon(filename, fileType) {
  if (filename === '.codereviewignore') return <ShieldCheck size={14} className="text-amber-400 shrink-0" />
  const color = FILE_TYPE_COLORS[fileType] || 'text-slate-400'
  return <FileCode2 size={14} className={`${color} shrink-0`} />
}

function LangBadge({ fileType }) {
  const label = LANG_LABELS[fileType]
  if (!label) return null
  const color = FILE_TYPE_COLORS[fileType] || 'text-slate-400'
  return (
    <span className={`text-[9px] font-bold px-1 rounded border shrink-0 ${color} border-current opacity-70`}>
      {label}
    </span>
  )
}

function TreeNode({ node, depth, selectedId, onSelect, onDelete, expandedDirs, toggleDir }) {
  const dirs = Object.values(node.children).sort((a, b) => a.name.localeCompare(b.name))
  const files = [...node.files].sort((a, b) => a.filename.localeCompare(b.filename))
  const pad = depth * 12

  return (
    <>
      {dirs.map((dir) => {
        const open = expandedDirs.has(dir.name + depth)
        return (
          <div key={dir.name}>
            <button
              className="flex items-center gap-1.5 w-full text-left px-2 py-1 text-sm text-slate-300 hover:bg-slate-700 rounded transition-colors"
              style={{ paddingLeft: 8 + pad }}
              onClick={() => toggleDir(dir.name + depth)}
            >
              {open ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
              {open ? <FolderOpen size={14} className="text-amber-400 shrink-0" /> : <FolderClosed size={14} className="text-amber-400 shrink-0" />}
              <span className="truncate">{dir.name}</span>
            </button>
            {open && (
              <TreeNode
                node={dir}
                depth={depth + 1}
                selectedId={selectedId}
                onSelect={onSelect}
                onDelete={onDelete}
                expandedDirs={expandedDirs}
                toggleDir={toggleDir}
              />
            )}
          </div>
        )
      })}
      {files.map((f) => (
        <div
          key={f.id}
          className={`group flex items-center gap-1.5 px-2 py-1 text-sm rounded cursor-pointer transition-colors ${
            selectedId === f.id ? 'bg-violet-600 text-white' : 'text-slate-300 hover:bg-slate-800'
          }`}
          style={{ paddingLeft: 8 + pad + (dirs.length > 0 ? 0 : 0) }}
          onClick={() => onSelect(f)}
        >
          {fileIcon(f.filename, f.file_type)}
          <LangBadge fileType={f.file_type} />
          <span className="truncate flex-1">{f.filename}</span>
          <button
            onClick={(e) => { e.stopPropagation(); onDelete(f) }}
            className="opacity-0 group-hover:opacity-100 p-0.5 hover:text-red-400 transition-opacity ml-1"
          >
            <Trash2 size={12} />
          </button>
        </div>
      ))}
    </>
  )
}

function NewFileModal({ projectId, onClose, onCreated }) {
  const [name, setName] = useState('')
  const [folder, setFolder] = useState('')
  const [content, setContent] = useState('')
  const [saving, setSaving] = useState(false)

  const handleCreate = async () => {
    if (!name.trim()) return toast.error('File name is required')
    const relPath = folder.trim() ? `${folder.trim().replace(/^\/|\/$/g, '')}/${name.trim()}` : name.trim()
    setSaving(true)
    try {
      const { data } = await api.post(`/projects/${projectId}/files`, {
        filename: name.trim(),
        relative_path: relPath,
        content,
        file_type: (() => {
            const ext = name.trim().split('.').pop()?.toLowerCase()
            const map = { py:'python', js:'javascript', jsx:'javascript', ts:'javascript', tsx:'javascript', mjs:'javascript', cjs:'javascript', java:'java', c:'c', h:'c', cpp:'cpp', cc:'cpp', cxx:'cpp', hpp:'cpp', hxx:'cpp', html:'html', htm:'html', css:'css', scss:'css', sass:'css' }
            return map[ext] || 'text'
          })(),
      })
      toast.success(`Created ${name}`)
      onCreated(data)
      onClose()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to create file')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl shadow-xl w-full max-w-lg p-6">
        <div className="flex items-center justify-between mb-5">
          <h2 className="text-lg font-semibold text-slate-800">New File</h2>
          <button onClick={onClose}><X size={20} className="text-slate-400" /></button>
        </div>
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Folder (optional)</label>
            <input className="input-field" placeholder="e.g. src/utils" value={folder} onChange={(e) => setFolder(e.target.value)} />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">File Name *</label>
            <input className="input-field" placeholder="e.g. helper.py" value={name} onChange={(e) => setName(e.target.value)} autoFocus />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Initial Content</label>
            <textarea
              className="input-field font-mono text-xs resize-none"
              rows={6}
              placeholder="# Start coding..."
              value={content}
              onChange={(e) => setContent(e.target.value)}
            />
          </div>
        </div>
        <div className="flex gap-3 mt-5">
          <button onClick={onClose} className="btn-secondary flex-1">Cancel</button>
          <button onClick={handleCreate} disabled={saving} className="btn-primary flex-1 flex items-center justify-center gap-2">
            {saving && <Loader2 size={14} className="animate-spin" />}
            Create File
          </button>
        </div>
      </div>
    </div>
  )
}

export default function ProjectDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const folderInputRef = useRef()

  const [project, setProject] = useState(null)
  const [files, setFiles] = useState([])
  const [selected, setSelected] = useState(null)
  const [editContent, setEditContent] = useState('')
  const [hasChanges, setHasChanges] = useState(false)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState('')
  const [analyzeProgress, setAnalyzeProgress] = useState([]) // [{id,filename,status:'pending'|'analyzing'|'done'|'error',risk,pylint}]
  const [analyzeVisible, setAnalyzeVisible] = useState(false)
  const [analyzing, setAnalyzing] = useState(false)
  const [analysisDone, setAnalysisDone] = useState(false)
  const [showNewFile, setShowNewFile] = useState(false)
  const [expandedDirs, setExpandedDirs] = useState(new Set())

  const loadProject = () => api.get(`/projects/${id}`).then((r) => setProject(r.data)).catch(() => navigate('/projects'))
  const loadFiles = () => api.get(`/projects/${id}/files`).then((r) => setFiles(r.data)).catch(() => {})

  useEffect(() => {
    Promise.all([loadProject(), loadFiles()]).finally(() => setLoading(false))
  }, [id])

  const toggleDir = (key) => {
    setExpandedDirs((prev) => {
      const next = new Set(prev)
      next.has(key) ? next.delete(key) : next.add(key)
      return next
    })
  }

  const handleSelectFile = (f) => {
    if (hasChanges && selected) {
      if (!confirm('You have unsaved changes. Discard them?')) return
    }
    setSelected(f)
    setEditContent(f.content || '')
    setHasChanges(false)
  }

  const handleSave = async () => {
    if (!selected) return
    setSaving(true)
    try {
      const { data } = await api.put(`/projects/${id}/files/${selected.id}`, { content: editContent })
      setFiles((prev) => prev.map((f) => (f.id === data.id ? data : f)))
      setSelected(data)
      setHasChanges(false)
      toast.success('Saved')
    } catch {
      toast.error('Failed to save')
    } finally {
      setSaving(false)
    }
  }

  const handleDeleteFile = async (f) => {
    if (!confirm(`Delete ${f.filename}?`)) return
    try {
      await api.delete(`/projects/${id}/files/${f.id}`)
      setFiles((prev) => prev.filter((x) => x.id !== f.id))
      if (selected?.id === f.id) { setSelected(null); setEditContent(''); setHasChanges(false) }
      toast.success('File deleted')
    } catch {
      toast.error('Failed to delete file')
    }
  }

  const handleFolderUpload = async (e) => {
    const allFiles = Array.from(e.target.files)
    if (!allFiles.length) return

    const ignoreFile = allFiles.find((f) => f.webkitRelativePath.endsWith('.codereviewignore'))
    let patterns = parseIgnorePatterns(DEFAULT_IGNORE)
    if (ignoreFile) {
      const text = await ignoreFile.text()
      patterns = parseIgnorePatterns(text)
      toast('Found .codereviewignore — applying filters', { icon: '🔍' })
    }

    const filtered = allFiles.filter((f) => {
      const segments = f.webkitRelativePath.split('/')
      const relPath = segments.slice(1).join('/')
      if (!relPath) return false
      const ext = relPath.split('.').pop()?.toLowerCase()
      const allowed = [
        'py',
        'js', 'jsx', 'ts', 'tsx', 'mjs', 'cjs',
        'java',
        'c', 'h', 'cpp', 'cc', 'cxx', 'hpp', 'hxx',
        'html', 'htm',
        'css', 'scss', 'sass',
        'md', 'txt', 'cfg', 'ini', 'toml', 'yaml', 'yml', 'json', 'sh', 'bat', 'csv', 'rst',
      ]
      if (!allowed.includes(ext) && f.name !== '.codereviewignore') return false
      return !isIgnored(relPath, patterns)
    })

    if (!filtered.length) {
      toast.error('No valid files found after applying ignore rules')
      e.target.value = ''
      return
    }

    setUploading(true)
    setUploadProgress(`Uploading ${filtered.length} files...`)

    try {
      const formData = new FormData()
      const paths = []
      for (const f of filtered) {
        const segments = f.webkitRelativePath.split('/')
        const relPath = segments.slice(1).join('/')
        formData.append('files', f, f.name)
        paths.push(relPath)
      }
      formData.append('paths', JSON.stringify(paths))

      const { data } = await api.post(`/projects/${id}/upload-folder`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      await loadFiles()
      toast.success(`Uploaded ${data.length} files`)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Upload failed')
    } finally {
      setUploading(false)
      setUploadProgress('')
      e.target.value = ''
    }
  }

  const handleCreateIgnore = async () => {
    try {
      const { data } = await api.post(`/projects/${id}/default-ignore`)
      setFiles((prev) => [...prev, data])
      setSelected(data)
      setEditContent(data.content || '')
      setHasChanges(false)
      toast.success('.codereviewignore created!')
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to create ignore file')
    }
  }

  const CONCURRENCY = 6

  const handleAnalyzeAll = async () => {
    const pyFiles = files.filter((f) => ANALYZABLE_TYPES.has(f.file_type))
    if (!pyFiles.length) return

    const initial = pyFiles.map((f) => ({ id: f.id, filename: f.filename, file_type: f.file_type, status: 'pending', risk: null, pylint: null }))
    setAnalyzeProgress(initial)
    setAnalyzeVisible(true)
    setAnalyzing(true)
    setAnalysisDone(false)

    let done = 0
    let errors = 0

    const analyzeFile = async (f) => {
      setAnalyzeProgress((prev) => prev.map((p) => p.id === f.id ? { ...p, status: 'analyzing' } : p))
      try {
        const { data } = await api.post(`/projects/${id}/analyze-file/${f.id}`)
        setAnalyzeProgress((prev) => prev.map((p) =>
          p.id === f.id ? { ...p, status: 'done', risk: data.bug_risk, pylint: data.pylint_score } : p
        ))
        done++
      } catch {
        setAnalyzeProgress((prev) => prev.map((p) => p.id === f.id ? { ...p, status: 'error' } : p))
        errors++
      }
    }

    for (let i = 0; i < pyFiles.length; i += CONCURRENCY) {
      const batch = pyFiles.slice(i, i + CONCURRENCY)
      await Promise.all(batch.map(analyzeFile))
    }

    setAnalyzing(false)
    setAnalysisDone(true)
    toast.success(`Analysis complete — ${done} files done${errors ? `, ${errors} failed` : ''}`)
  }

  const tree = buildTree(files)
  const hasIgnoreFile = files.some((f) => f.filename === '.codereviewignore')
  const pyCount = files.filter((f) => ANALYZABLE_TYPES.has(f.file_type)).length

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="w-8 h-8 border-4 border-violet-600 border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-4 h-full">
      <div className="flex items-center gap-3 flex-wrap">
        <button onClick={() => navigate('/projects')} className="p-2 hover:bg-slate-200 rounded-lg">
          <ArrowLeft size={18} />
        </button>
        <div className="flex-1 min-w-0">
          <h1 className="text-xl font-bold text-slate-800 truncate">{project?.name}</h1>
          <p className="text-xs text-slate-400">{files.length} files · {pyCount} analyzable</p>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          {!hasIgnoreFile && (
            <button onClick={handleCreateIgnore} className="btn-secondary flex items-center gap-2 text-sm">
              <ShieldCheck size={15} /> Create .codereviewignore
            </button>
          )}
          <button
            onClick={() => folderInputRef.current?.click()}
            disabled={uploading}
            className="btn-secondary flex items-center gap-2 text-sm"
          >
            {uploading ? <Loader2 size={15} className="animate-spin" /> : <Upload size={15} />}
            {uploading ? uploadProgress : 'Upload Folder'}
          </button>
          <input
            ref={folderInputRef}
            type="file"
            webkitdirectory=""
            directory=""
            multiple
            className="hidden"
            onChange={handleFolderUpload}
          />
          <button
            onClick={() => setShowNewFile(true)}
            className="btn-secondary flex items-center gap-2 text-sm"
          >
            <Plus size={15} /> New File
          </button>
          <button
            onClick={handleAnalyzeAll}
            disabled={analyzing || pyCount === 0}
            className="btn-primary flex items-center gap-2 text-sm"
          >
            {analyzing ? <Loader2 size={15} className="animate-spin" /> : <Play size={15} />}
            {analyzing ? 'Analyzing...' : `Analyze All (${pyCount} files)`}
          </button>
        </div>
      </div>


      <div className="card flex overflow-hidden" style={{ minHeight: '520px', maxHeight: 'calc(100vh - 160px)' }}>
        <div className="w-56 bg-slate-900 flex flex-col shrink-0 overflow-y-auto">
          <div className="px-3 py-2 border-b border-slate-700 flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Files</span>
            <button onClick={() => setShowNewFile(true)} className="p-1 hover:bg-slate-700 rounded text-slate-400 hover:text-white">
              <Plus size={13} />
            </button>
          </div>
          <div className="flex-1 py-1">
            {files.length === 0 ? (
              <div className="px-3 py-6 text-center">
                <p className="text-xs text-slate-500">No files yet</p>
                <p className="text-xs text-slate-600 mt-1">Upload a folder or add a file</p>
              </div>
            ) : (
              <TreeNode
                node={tree}
                depth={0}
                selectedId={selected?.id}
                onSelect={handleSelectFile}
                onDelete={handleDeleteFile}
                expandedDirs={expandedDirs}
                toggleDir={toggleDir}
              />
            )}
          </div>
        </div>

        <div className="flex-1 flex flex-col overflow-hidden min-w-0">
          {selected ? (
            <>
              <div className="flex items-center justify-between px-4 py-2 border-b border-slate-200 bg-white shrink-0">
                <div className="flex items-center gap-2 min-w-0">
                  {fileIcon(selected.filename)}
                  <span className="text-sm font-medium text-slate-700 truncate">{selected.relative_path}</span>
                  {hasChanges && <span className="w-2 h-2 bg-amber-500 rounded-full shrink-0" title="Unsaved changes" />}
                </div>
                <button
                  onClick={handleSave}
                  disabled={!hasChanges || saving}
                  className="btn-primary text-xs py-1 px-3 flex items-center gap-1 shrink-0 ml-2"
                >
                  {saving ? <Loader2 size={12} className="animate-spin" /> : <Save size={12} />}
                  Save
                </button>
              </div>
              <textarea
                className="flex-1 p-4 font-mono text-sm bg-slate-50 border-none outline-none resize-none w-full"
                value={editContent}
                onChange={(e) => { setEditContent(e.target.value); setHasChanges(true) }}
                spellCheck={false}
              />
              <div className="px-4 py-1 bg-white border-t border-slate-100 text-xs text-slate-400 flex gap-4 shrink-0">
                <span>{editContent.split('\n').length} lines</span>
                <span>{editContent.length} chars</span>
                <span>{selected.file_type}</span>
              </div>
            </>
          ) : (
            <div className="flex-1 flex flex-col items-center justify-center text-slate-400 gap-3">
              <FolderOpen size={40} className="text-slate-300" />
              <p className="text-sm font-medium">Select a file to view or edit</p>
              <p className="text-xs text-slate-400">Or upload a folder to get started</p>
              <div className="flex gap-3 mt-2">
                <button onClick={() => folderInputRef.current?.click()} className="btn-secondary text-xs flex items-center gap-2">
                  <Upload size={13} /> Upload Folder
                </button>
                <button onClick={() => setShowNewFile(true)} className="btn-secondary text-xs flex items-center gap-2">
                  <Plus size={13} /> New File
                </button>
              </div>
            </div>
          )}
        </div>

        {analyzeVisible && (
          <div className="w-64 border-l border-slate-200 bg-white flex flex-col shrink-0 overflow-hidden">
            <div className="px-3 py-2 border-b border-slate-100 flex items-center justify-between shrink-0">
              <div className="flex items-center gap-2">
                {analyzing
                  ? <Loader2 size={13} className="animate-spin text-violet-500" />
                  : <CheckCircle2 size={13} className="text-green-500" />}
                <span className="text-xs font-semibold text-slate-700">
                  {analyzing ? 'Analyzing…' : 'Analysis Complete'}
                </span>
              </div>
              {!analyzing && (
                <button onClick={() => { setAnalyzeVisible(false); setAnalyzeProgress([]); setAnalysisDone(false) }} className="p-0.5 hover:bg-slate-100 rounded">
                  <X size={13} className="text-slate-400" />
                </button>
              )}
            </div>

            <div className="flex-1 overflow-y-auto py-1">
              {analyzeProgress.map((f) => (
                <div key={f.id} className="flex items-center gap-2 px-3 py-1.5 hover:bg-slate-50">
                  <div className="shrink-0">
                    {f.status === 'pending' && <div className="w-4 h-4 rounded-full border-2 border-slate-200" />}
                    {f.status === 'analyzing' && <Loader2 size={15} className="animate-spin text-violet-500" />}
                    {f.status === 'done' && <CheckCircle2 size={15} className="text-green-500" />}
                    {f.status === 'error' && <AlertCircle size={15} className="text-red-400" />}
                  </div>
                  <LangBadge fileType={f.file_type} />
                  <span className="text-xs text-slate-600 truncate flex-1" title={f.filename}>{f.filename}</span>
                  {f.risk && (
                    <span className={`text-xs font-semibold shrink-0 ${
                      f.risk === 'High' ? 'text-red-500' : f.risk === 'Medium' ? 'text-amber-500' : 'text-green-500'
                    }`}>{f.risk}</span>
                  )}
                </div>
              ))}
            </div>

            {analysisDone && (
              <div className="p-3 border-t border-slate-100 space-y-2 shrink-0">
                <div className="text-xs text-slate-500 text-center">
                  {analyzeProgress.filter((f) => f.status === 'done').length} analyzed ·{' '}
                  {analyzeProgress.filter((f) => f.risk === 'High').length} High ·{' '}
                  {analyzeProgress.filter((f) => f.risk === 'Medium').length} Medium
                </div>
                <Link to="/reports" className="btn-primary w-full text-xs py-1.5 flex items-center justify-center gap-1.5">
                  <Play size={12} /> View Reports
                </Link>
              </div>
            )}
          </div>
        )}
      </div>

      {showNewFile && (
        <NewFileModal
          projectId={id}
          onClose={() => setShowNewFile(false)}
          onCreated={(f) => {
            setFiles((prev) => [...prev, f])
            setSelected(f)
            setEditContent(f.content || '')
            setHasChanges(false)
          }}
        />
      )}
    </div>
  )
}

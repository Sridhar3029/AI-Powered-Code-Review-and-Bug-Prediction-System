import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  ArrowLeft, Download, ShieldAlert, Code2, Zap,
  Activity, Lightbulb, FileCode2, Loader2,
  Bug, ChevronDown, ChevronUp, Wrench, AlertTriangle,
} from 'lucide-react'
import toast from 'react-hot-toast'
import api from '../api/axios'

function Section({ title, icon: Icon, color, children }) {
  return (
    <div className="card overflow-hidden">
      <div className={`flex items-center gap-3 px-6 py-4 border-b border-slate-100 ${color}`}>
        <Icon size={18} />
        <h2 className="font-semibold text-sm">{title}</h2>
      </div>
      <div className="p-6">{children}</div>
    </div>
  )
}

function MetricGrid({ items }) {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
      {items.map(({ label, value, sub, color }) => (
        <div key={label} className="bg-slate-50 rounded-xl p-4">
          <p className="text-xs text-slate-500 mb-1">{label}</p>
          <p className={`text-xl font-bold ${color || 'text-slate-800'}`}>{value}</p>
          {sub && <p className="text-xs text-slate-400 mt-0.5">{sub}</p>}
        </div>
      ))}
    </div>
  )
}

function FindingCard({ issue, severityField = 'severity', textField = 'message', showReason = true }) {
  const [open, setOpen] = useState(false)
  const sev = (issue[severityField] || issue.type || 'info').toUpperCase()
  const sevStyle = sev === 'HIGH' || sev === 'ERROR'
    ? 'bg-rose-100 text-rose-700 border-rose-200'
    : sev === 'MEDIUM' || sev === 'WARNING'
    ? 'bg-amber-100 text-amber-700 border-amber-200'
    : 'bg-slate-100 text-slate-600 border-slate-200'
  const hasDetails = issue.reason || issue.fix
  return (
    <div className="border border-slate-200 rounded-lg overflow-hidden">
      <div
        className={`flex items-start gap-3 px-4 py-2.5 ${hasDetails ? 'cursor-pointer hover:bg-slate-50' : ''}`}
        onClick={() => hasDetails && setOpen(o => !o)}
      >
        <span className={`shrink-0 text-xs font-semibold px-2 py-0.5 rounded border mt-0.5 ${sevStyle}`}>
          {issue[severityField] || issue.type || 'info'}
        </span>
        <span className="text-slate-500 shrink-0 text-xs mt-0.5">L{issue.line}</span>
        <span className="text-slate-700 text-sm flex-1">{issue[textField]}</span>
        {hasDetails && (
          open ? <ChevronUp size={14} className="text-slate-400 shrink-0 mt-1" />
               : <ChevronDown size={14} className="text-slate-400 shrink-0 mt-1" />
        )}
      </div>
      {open && hasDetails && (
        <div className="px-4 pb-3 pt-1 bg-violet-50 border-t border-violet-100 space-y-2">
          {issue.reason && (
            <div className="flex gap-2">
              <AlertTriangle size={13} className="text-amber-500 shrink-0 mt-0.5" />
              <div>
                <p className="text-xs font-semibold text-slate-600 mb-0.5">Why this is a problem</p>
                <p className="text-xs text-slate-600 leading-relaxed">{issue.reason}</p>
              </div>
            </div>
          )}
          {issue.fix && (
            <div className="flex gap-2">
              <Wrench size={13} className="text-violet-500 shrink-0 mt-0.5" />
              <div>
                <p className="text-xs font-semibold text-slate-600 mb-0.5">How to fix</p>
                <pre className="text-xs text-slate-700 whitespace-pre-wrap font-mono bg-white border border-violet-100 rounded p-2">{issue.fix}</pre>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export default function ReportDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)
  const [downloading, setDownloading] = useState(false)

  useEffect(() => {
    api.get(`/reports/${id}`)
      .then((r) => setReport(r.data))
      .catch(() => { toast.error('Report not found'); navigate('/reports') })
      .finally(() => setLoading(false))
  }, [id])

  const handleDownload = async () => {
    setDownloading(true)
    try {
      const response = await api.get(`/reports/${id}/download`, { responseType: 'blob' })
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const a = document.createElement('a')
      a.href = url
      a.download = `report_${report.filename}_${id}.pdf`
      a.click()
      window.URL.revokeObjectURL(url)
      toast.success('PDF downloaded!')
    } catch {
      toast.error('Failed to download report')
    } finally {
      setDownloading(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="w-8 h-8 border-4 border-violet-600 border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  if (!report) return null

  const riskStyle = {
    Low: 'bg-green-100 text-green-800 border-green-200',
    Medium: 'bg-amber-100 text-amber-800 border-amber-200',
    High: 'bg-red-100 text-red-800 border-red-200',
  }

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <button onClick={() => navigate(-1)} className="p-2 hover:bg-slate-200 rounded-lg transition-colors">
            <ArrowLeft size={18} />
          </button>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-xl font-bold text-slate-800">{report.filename}</h1>
              <span className={`text-xs font-semibold px-3 py-1 rounded-full border ${riskStyle[report.bug_risk]}`}>
                {report.bug_risk} Risk
              </span>
            </div>
            <p className="text-slate-400 text-xs mt-0.5">
              Analyzed on {new Date(report.created_at).toLocaleString()}
            </p>
          </div>
        </div>
        <button
          onClick={handleDownload}
          disabled={downloading}
          className="btn-primary flex items-center gap-2"
        >
          {downloading ? <Loader2 size={16} className="animate-spin" /> : <Download size={16} />}
          Download PDF
        </button>
      </div>

      <Section title="Overview Metrics" icon={Activity} color="text-violet-700 bg-violet-50">
        <MetricGrid items={[
          { label: 'Bug Risk', value: report.bug_risk, color: report.bug_risk === 'High' ? 'text-red-600' : report.bug_risk === 'Medium' ? 'text-amber-600' : 'text-green-600' },
          { label: 'Bug Probability', value: `${(report.bug_probability * 100).toFixed(1)}%`, color: 'text-slate-800' },
          { label: 'Pylint Score', value: `${report.pylint_score}/10`, color: report.pylint_score >= 7 ? 'text-green-600' : 'text-amber-600' },
          { label: 'Security Score', value: `${report.bandit_score}/10`, color: report.bandit_score >= 8 ? 'text-green-600' : 'text-red-600' },
          { label: 'Maintainability', value: report.maintainability_index, sub: 'Index', color: report.maintainability_index > 50 ? 'text-green-600' : 'text-amber-600' },
          { label: 'Complexity', value: report.cyclomatic_complexity, sub: 'Avg cyclomatic' },
          { label: 'Lines of Code', value: report.lines_of_code },
          { label: 'Functions', value: report.num_functions },
          { label: 'Classes', value: report.num_classes },
          { label: 'Nesting Depth', value: report.nesting_depth },
          { label: 'Security Issues', value: report.security_issues_count, color: report.security_issues_count > 0 ? 'text-red-600' : 'text-green-600' },
          { label: 'Pylint Issues', value: report.pylint_issues?.length || 0 },
        ]} />
      </Section>

      {report.ast_bugs?.length > 0 && (
        <Section
          title={`Detected Bugs & Vulnerabilities (${report.ast_bugs.length} found)`}
          icon={Bug}
          color="text-rose-700 bg-rose-50"
        >
          <p className="text-xs text-slate-500 mb-3">
            Click any finding to expand the <strong>reason</strong> (why it is a bug) and <strong>fix</strong> (how to resolve it).
          </p>
          <div className="space-y-2 max-h-96 overflow-y-auto">
            {report.ast_bugs
              .sort((a, b) => ({'High':0,'Medium':1,'Low':2}[a.severity]||1) - ({'High':0,'Medium':1,'Low':2}[b.severity]||1))
              .map((bug, i) => (
                <FindingCard
                  key={i}
                  issue={{ ...bug, message: bug.title, severity: bug.severity }}
                  severityField="severity"
                  textField="message"
                />
              ))}
          </div>
        </Section>
      )}

      <Section title="Code Quality Issues" icon={Code2} color="text-violet-700 bg-violet-50">
        {report.pylint_issues?.length > 0 ? (
          <div className="space-y-2 max-h-72 overflow-y-auto">
            {report.pylint_issues.map((issue, i) => (
              <FindingCard
                key={i}
                issue={{ ...issue, message: `[${issue.symbol || issue.type}] ${issue.message}` }}
                severityField="type"
                textField="message"
              />
            ))}
          </div>
        ) : (
          <p className="text-green-600 text-sm font-medium">No issues found — excellent code quality!</p>
        )}
      </Section>

      <Section title="Security Vulnerabilities" icon={ShieldAlert} color="text-red-700 bg-red-50">
        {report.security_issues?.length > 0 ? (
          <div className="space-y-2 max-h-72 overflow-y-auto">
            {report.security_issues.map((issue, i) => (
              <FindingCard
                key={i}
                issue={{ ...issue, message: `[${issue.test_id}] ${issue.issue_text}` }}
                severityField="severity"
                textField="message"
              />
            ))}
          </div>
        ) : (
          <p className="text-green-600 text-sm font-medium">No security vulnerabilities detected.</p>
        )}
      </Section>

      <Section title="Radon — Complexity Analysis" icon={Zap} color="text-amber-700 bg-amber-50">
        {Object.keys(report.complexity_details || {}).length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-200">
                  <th className="text-left py-2 pr-4 font-semibold text-slate-600">Function / Method</th>
                  <th className="text-left py-2 pr-4 font-semibold text-slate-600">Complexity</th>
                  <th className="text-left py-2 font-semibold text-slate-600">Grade</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {Object.entries(report.complexity_details).map(([name, detail]) => (
                  <tr key={name}>
                    <td className="py-2 pr-4 font-mono text-xs text-slate-700">{name}</td>
                    <td className="py-2 pr-4 text-slate-600">{detail.complexity}</td>
                    <td className="py-2">
                      <span className={`text-xs font-bold px-2 py-0.5 rounded ${
                        ['A', 'B'].includes(detail.rank) ? 'bg-green-100 text-green-700' :
                        ['C', 'D'].includes(detail.rank) ? 'bg-amber-100 text-amber-700' :
                        'bg-red-100 text-red-700'
                      }`}>
                        {detail.rank}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-slate-500 text-sm">No complexity data available.</p>
        )}
      </Section>

      <Section title="CodeBERT — Semantic Analysis" icon={FileCode2} color="text-emerald-700 bg-emerald-50">
        {report.semantic_summary ? (
          <p className="text-slate-700 text-sm leading-relaxed">{report.semantic_summary}</p>
        ) : (
          <p className="text-slate-500 text-sm">No semantic analysis available.</p>
        )}
      </Section>

      <Section title="AI Suggestions (CodeT5)" icon={Lightbulb} color="text-violet-700 bg-violet-50">
        {report.ai_suggestions?.length > 0 ? (
          <ol className="space-y-3">
            {report.ai_suggestions.map((s, i) => (
              <li key={i} className="flex gap-3 text-sm">
                <span className="bg-violet-600 text-white w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold shrink-0 mt-0.5">
                  {i + 1}
                </span>
                <p className="text-slate-700 leading-relaxed">{s}</p>
              </li>
            ))}
          </ol>
        ) : (
          <p className="text-slate-500 text-sm">No suggestions generated.</p>
        )}
      </Section>
    </div>
  )
}

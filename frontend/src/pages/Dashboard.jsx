import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  FolderOpen, FileText, ShieldAlert, TrendingUp, Clock,
} from 'lucide-react'
import {
  PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
} from 'recharts'
import api from '../api/axios'
import { useAuth } from '../context/AuthContext'
import ProjectSelector from '../components/ProjectSelector'

const RISK_COLORS = { Low: '#22c55e', Medium: '#f59e0b', High: '#ef4444' }

function StatCard({ icon: Icon, label, value, color, sub }) {
  return (
    <div className="card p-6">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-slate-500 font-medium">{label}</p>
          <p className="text-3xl font-bold mt-1 text-slate-800">{value}</p>
          {sub && <p className="text-xs text-slate-400 mt-1">{sub}</p>}
        </div>
        <div className={`p-3 rounded-xl ${color}`}>
          <Icon size={22} className="text-white" />
        </div>
      </div>
    </div>
  )
}

function RiskBadge({ risk }) {
  const cls = { Low: 'badge-low', Medium: 'badge-medium', High: 'badge-high' }
  return <span className={cls[risk] || 'badge-low'}>{risk}</span>
}

export default function Dashboard() {
  const { user } = useAuth()
  const [summary, setSummary] = useState(null)
  const [loading, setLoading] = useState(true)
  const [selectedProject, setSelectedProject] = useState(null)

  useEffect(() => {
    setLoading(true)
    const params = selectedProject ? `?project_id=${selectedProject}` : ''
    api.get(`/reports/analytics/summary${params}`)
      .then((r) => setSummary(r.data))
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [selectedProject])

  const riskPieData = summary
    ? Object.entries(summary.risk_distribution)
        .filter(([, value]) => value > 0)
        .map(([name, value]) => ({ name, value }))
    : []

  const RADIAN = Math.PI / 180
  const renderPieLabel = ({ name, value, percent, cx, cy, midAngle, outerRadius }) => {
    if (!value) return null
    const radius = outerRadius + 28
    const x = cx + radius * Math.cos(-midAngle * RADIAN)
    const y = cy + radius * Math.sin(-midAngle * RADIAN)
    return (
      <text x={x} y={y} textAnchor={x > cx ? 'start' : 'end'} dominantBaseline="central" style={{ fontSize: 11, fill: '#475569', fontWeight: 500 }}>
        {`${name}: ${value}`}
      </text>
    )
  }

  const recentBarData = summary?.recent_reports?.map((r) => ({
    name: r.filename.replace('.py', ''),
    pylint: r.pylint_score,
  })) || []

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="w-8 h-8 border-4 border-violet-600 border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  return (
    <div className="space-y-8">
      <div className="flex items-start justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">
            Welcome back, <span className="text-violet-600">{user?.username}</span>
          </h1>
          <p className="text-slate-500 text-sm mt-1">Here's an overview of your code analysis activity.</p>
        </div>
        <ProjectSelector value={selectedProject} onChange={setSelectedProject} allowAll={true} />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <StatCard icon={FolderOpen} label="Total Projects" value={summary?.total_projects ?? 0} color="bg-violet-600" sub="Active projects" />
        <StatCard icon={FileText} label="Analysis Reports" value={summary?.total_reports ?? 0} color="bg-violet-600" sub="Files analyzed" />
        <StatCard icon={TrendingUp} label="Avg Pylint Score" value={`${summary?.avg_pylint_score ?? 0}/10`} color="bg-emerald-600" sub="Code quality" />
        <StatCard icon={ShieldAlert} label="Avg Bug Probability" value={`${((summary?.avg_bug_probability ?? 0) * 100).toFixed(1)}%`} color="bg-amber-500" sub="Prediction score" />
      </div>

      {summary?.total_reports === 0 ? (
        <div className="card p-12 text-center">
          <FolderOpen size={48} className="mx-auto text-slate-300 mb-4" />
          <h3 className="text-lg font-semibold text-slate-700 mb-2">No analyses yet</h3>
          <p className="text-slate-500 text-sm mb-6">Open a project and use "Analyze All" to run your first code analysis.</p>
          <Link to="/projects" className="btn-primary inline-flex items-center gap-2">
            <FolderOpen size={16} />
            Go to Projects
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="card p-6">
            <h2 className="text-base font-semibold text-slate-700 mb-4">Risk Distribution</h2>
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={riskPieData} cx="50%" cy="50%" outerRadius={75} dataKey="value" label={renderPieLabel} labelLine={{ stroke: '#cbd5e1', strokeWidth: 1 }}>
                  {riskPieData.map((entry) => (
                    <Cell key={entry.name} fill={RISK_COLORS[entry.name] || '#94a3b8'} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="card p-6">
            <h2 className="text-base font-semibold text-slate-700 mb-4">Recent Pylint Scores</h2>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={recentBarData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 10]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="pylint" name="Pylint Score" fill="#7c3aed" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {summary?.recent_reports?.length > 0 && (
        <div className="card">
          <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-700">Recent Reports</h2>
            <Link to="/reports" className="text-sm text-violet-600 hover:underline">View all</Link>
          </div>
          <div className="divide-y divide-slate-100">
            {summary.recent_reports.map((r) => (
              <div key={r.id} className="px-6 py-3 flex items-center justify-between hover:bg-slate-50">
                <div className="flex items-center gap-3">
                  <FileText size={16} className="text-slate-400" />
                  <div>
                    <p className="text-sm font-medium text-slate-700">{r.filename}</p>
                    <p className="text-xs text-slate-400 flex items-center gap-1">
                      <Clock size={11} />
                      {new Date(r.created_at).toLocaleDateString()}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-xs text-slate-500">Pylint: <b>{r.pylint_score}/10</b></span>
                  <RiskBadge risk={r.bug_risk} />
                  <Link to={`/reports/${r.id}`} className="text-violet-600 text-xs hover:underline">View</Link>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

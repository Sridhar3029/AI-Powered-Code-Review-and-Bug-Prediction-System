import { useEffect, useState } from 'react'
import {
  PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend,
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  LineChart, Line, AreaChart, Area,
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
} from 'recharts'
import { BarChart2, TrendingUp, ShieldAlert, Zap } from 'lucide-react'
import api from '../api/axios'
import ProjectSelector from '../components/ProjectSelector'

const RISK_COLORS = { Low: '#22c55e', Medium: '#f59e0b', High: '#ef4444' }

function ChartCard({ title, children }) {
  return (
    <div className="card p-6">
      <h3 className="text-sm font-semibold text-slate-700 mb-4">{title}</h3>
      {children}
    </div>
  )
}

export default function Analytics() {
  const [summary, setSummary] = useState(null)
  const [allReports, setAllReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedProject, setSelectedProject] = useState(null)

  useEffect(() => {
    setLoading(true)
    const params = selectedProject ? `?project_id=${selectedProject}` : ''
    Promise.all([
      api.get(`/reports/analytics/summary${params}`),
      api.get(`/reports/${params}`),
    ])
      .then(([s, r]) => {
        setSummary(s.data)
        setAllReports(r.data)
      })
      .finally(() => setLoading(false))
  }, [selectedProject])

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="w-8 h-8 border-4 border-violet-600 border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  const riskPieData = summary
    ? Object.entries(summary.risk_distribution)
        .filter(([, v]) => v > 0)
        .map(([name, value]) => ({ name, value }))
    : []

  const sortedReports = [...allReports].sort((a, b) => new Date(a.created_at) - new Date(b.created_at))

  const trendData = sortedReports.map((r, i) => ({
    name: `#${i + 1}`,
    file: r.filename.replace('.py', ''),
    pylint: r.pylint_score,
    security: r.bandit_score,
    bugProb: parseFloat((r.bug_probability * 100).toFixed(1)),
  }))

  const complexityData = sortedReports.slice(-10).map((r) => ({
    name: r.filename.replace('.py', '').slice(0, 12),
    complexity: r.cyclomatic_complexity,
    maintainability: r.maintainability_index,
    loc: r.lines_of_code,
  }))

  const radarData = [
    { subject: 'Code Quality', value: summary?.avg_pylint_score * 10 || 0 },
    { subject: 'Security', value: allReports.length ? (allReports.reduce((s, r) => s + r.bandit_score, 0) / allReports.length) * 10 : 0 },
    { subject: 'Maintainability', value: allReports.length ? (allReports.reduce((s, r) => s + r.maintainability_index, 0) / allReports.length) : 0 },
    { subject: 'Low Complexity', value: allReports.length ? Math.max(0, 100 - (allReports.reduce((s, r) => s + r.cyclomatic_complexity, 0) / allReports.length) * 5) : 0 },
    { subject: 'Low Bug Risk', value: 100 - (summary?.avg_bug_probability || 0) * 100 },
  ]

  const issueDistData = [
    { name: 'Pylint Issues', value: allReports.reduce((s, r) => s + (r.pylint_issues?.length || 0), 0) },
    { name: 'Security Issues', value: allReports.reduce((s, r) => s + r.security_issues_count, 0) },
  ]

  const CHART_COLORS = ['#7c3aed', '#ef4444', '#f59e0b', '#22c55e', '#8b5cf6']

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Analytics</h1>
          <p className="text-slate-500 text-sm mt-1">
            {selectedProject ? 'Showing data for selected project' : 'Visual insights across all your code analyses'}
          </p>
        </div>
        <ProjectSelector value={selectedProject} onChange={setSelectedProject} allowAll={true} />
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'Total Reports', value: summary?.total_reports || 0, icon: BarChart2, color: 'text-blue-600' },
          { label: 'Avg Pylint', value: `${summary?.avg_pylint_score || 0}/10`, icon: TrendingUp, color: 'text-emerald-600' },
          { label: 'High Risk Files', value: summary?.risk_distribution?.High || 0, icon: ShieldAlert, color: 'text-red-600' },
          { label: 'Avg Bug Prob', value: `${((summary?.avg_bug_probability || 0) * 100).toFixed(1)}%`, icon: Zap, color: 'text-amber-600' },
        ].map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="card p-4 flex items-center gap-4">
            <Icon size={28} className={color} />
            <div>
              <p className="text-xs text-slate-500">{label}</p>
              <p className="text-xl font-bold text-slate-800">{value}</p>
            </div>
          </div>
        ))}
      </div>

      {allReports.length === 0 ? (
        <div className="card p-12 text-center">
          <BarChart2 size={48} className="mx-auto text-slate-300 mb-3" />
          <p className="text-slate-500">No data yet. Analyze some code to see charts.</p>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <ChartCard title="Bug Risk Distribution">
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie data={riskPieData} cx="50%" cy="50%" outerRadius={90} innerRadius={40} dataKey="value" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}>
                    {riskPieData.map((entry) => (
                      <Cell key={entry.name} fill={RISK_COLORS[entry.name]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Code Health Radar">
              <ResponsiveContainer width="100%" height={250}>
                <RadarChart data={radarData}>
                  <PolarGrid stroke="#e2e8f0" />
                  <PolarAngleAxis dataKey="subject" tick={{ fontSize: 11 }} />
                  <PolarRadiusAxis angle={90} domain={[0, 100]} tick={{ fontSize: 9 }} />
                  <Radar name="Score" dataKey="value" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.3} />
                  <Tooltip />
                </RadarChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          <ChartCard title="Pylint Score & Bug Probability Trend">
            <ResponsiveContainer width="100%" height={240}>
              <AreaChart data={trendData}>
                <defs>
                  <linearGradient id="pylint" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="bugProb" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Area type="monotone" dataKey="pylint" name="Pylint Score" stroke="#3b82f6" fill="url(#pylint)" strokeWidth={2} />
                <Area type="monotone" dataKey="bugProb" name="Bug Probability %" stroke="#ef4444" fill="url(#bugProb)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </ChartCard>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <ChartCard title="Complexity vs Maintainability (Last 10 Files)">
              <ResponsiveContainer width="100%" height={240}>
                <BarChart data={complexityData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                  <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="complexity" name="Avg Complexity" fill="#f59e0b" radius={[3, 3, 0, 0]} />
                  <Bar dataKey="maintainability" name="Maintainability" fill="#22c55e" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Issue Distribution (All Files)">
              <ResponsiveContainer width="100%" height={240}>
                <BarChart data={issueDistData} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                  <XAxis type="number" tick={{ fontSize: 11 }} />
                  <YAxis dataKey="name" type="category" tick={{ fontSize: 11 }} width={100} />
                  <Tooltip />
                  <Bar dataKey="value" name="Count" radius={[0, 4, 4, 0]}>
                    {issueDistData.map((_, i) => (
                      <Cell key={i} fill={CHART_COLORS[i]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          <ChartCard title="Lines of Code Per File">
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={complexityData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="loc" name="Lines of Code" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>
        </div>
      )}
    </div>
  )
}

import React, { useState, useEffect } from 'react'
import { Sprout, Bug, AlertTriangle, Activity } from 'lucide-react'

export default function Dashboard() {
  const [metrics, setMetrics] = useState(null)
  const [fields, setFields] = useState([])
  const [alerts, setAlerts] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchData()
    const interval = setInterval(fetchData, 30000)
    return () => clearInterval(interval)
  }, [])

  const fetchData = async () => {
    try {
      const [metricsRes, fieldsRes, alertsRes] = await Promise.all([
        fetch('http://localhost:5000/api/v1/metrics'),
        fetch('http://localhost:5000/api/v1/fields'),
        fetch('http://localhost:5000/api/v1/alerts/active')
      ])

      const metricsData = await metricsRes.json()
      const fieldsData = await fieldsRes.json()
      const alertsData = await alertsRes.json()

      setMetrics(metricsData)
      setFields(fieldsData.fields || [])
      setAlerts(alertsData.alerts || [])
      setLoading(false)
    } catch (error) {
      console.error('Failed to fetch data:', error)
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-green-600"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
        <p className="mt-1 text-sm text-gray-500">
          Real-time agricultural monitoring and analysis
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Total Fields"
          value={metrics?.overview?.total_fields || 0}
          icon={<Sprout className="h-6 w-6 text-green-600" />}
          color="green"
        />
        <StatCard
          title="Total Analyses"
          value={metrics?.overview?.total_analyses || 0}
          icon={<Activity className="h-6 w-6 text-blue-600" />}
          color="blue"
        />
        <StatCard
          title="Pests Detected"
          value={metrics?.pest_detection?.total_pests_detected || 0}
          icon={<Bug className="h-6 w-6 text-red-600" />}
          color="red"
        />
        <StatCard
          title="Active Alerts"
          value={metrics?.overview?.active_alerts || 0}
          icon={<AlertTriangle className="h-6 w-6 text-yellow-600" />}
          color="yellow"
        />
      </div>

      {/* NDVI Health */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">
          Vegetation Health (NDVI)
        </h2>
        <div className="flex items-center space-x-4">
          <div className="flex-1">
            <div className="relative pt-1">
              <div className="flex mb-2 items-center justify-between">
                <span className="text-xs font-semibold text-green-600">
                  Average NDVI
                </span>
                <span className="text-xs font-semibold text-green-600">
                  {(metrics?.vegetation_health?.average_ndvi || 0).toFixed(2)}
                </span>
              </div>
              <div className="overflow-hidden h-4 rounded bg-gray-200">
                <div
                  style={{ width: `${(metrics?.vegetation_health?.average_ndvi || 0) * 100}%` }}
                  className="h-full bg-green-500"
                ></div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Fields Overview */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">
          Fields Overview ({fields.length})
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {fields.map(field => (
            <div key={field.id} className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
              <h3 className="font-semibold text-gray-900">{field.name}</h3>
              <div className="mt-2 space-y-1 text-sm text-gray-600">
                <p>Crop: <span className="font-medium text-gray-900">{field.crop_type}</span></p>
                <p>Area: <span className="font-medium text-gray-900">{field.area_hectares} ha</span></p>
                <p>Owner: <span className="font-medium text-gray-900">{field.owner}</span></p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Active Alerts */}
      {alerts.length > 0 && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">
            Active Alerts ({alerts.length})
          </h2>
          <div className="space-y-3">
            {alerts.map(alert => (
              <div key={alert.id} className="border-l-4 border-yellow-400 bg-yellow-50 p-4">
                <div className="flex items-start">
                  <AlertTriangle className="h-5 w-5 text-yellow-600 mt-0.5" />
                  <div className="ml-3">
                    <p className="text-sm font-medium text-gray-900">{alert.message}</p>
                    <p className="mt-1 text-xs text-gray-500">{alert.severity}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function StatCard({ title, value, icon, color }) {
  const colorClasses = {
    green: 'bg-green-50 border-green-200',
    blue: 'bg-blue-50 border-blue-200',
    red: 'bg-red-50 border-red-200',
    yellow: 'bg-yellow-50 border-yellow-200'
  }

  return (
    <div className={`${colorClasses[color]} rounded-lg border p-5`}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-gray-600">{title}</p>
          <p className="mt-2 text-3xl font-bold text-gray-900">{value}</p>
        </div>
        <div className="flex-shrink-0">{icon}</div>
      </div>
    </div>
  )
}

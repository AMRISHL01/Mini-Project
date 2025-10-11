import React, { useState, useEffect } from 'react'
import { AlertTriangle, CheckCircle, Clock } from 'lucide-react'

export default function Alerts() {
  const [alerts, setAlerts] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetch('http://localhost:5000/api/v1/alerts')
      .then(res => res.json())
      .then(data => {
        setAlerts(data.alerts || [])
        setLoading(false)
      })
      .catch(err => {
        console.error('Failed to fetch alerts:', err)
        setLoading(false)
      })
  }, [])

  if (loading) {
    return <div className="text-center py-12">Loading...</div>
  }

  const activeAlerts = alerts.filter(a => a.status === 'active')
  const resolvedAlerts = alerts.filter(a => a.status === 'resolved')

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold text-gray-900">Alerts</h1>

      {/* Active Alerts */}
      <div>
        <h2 className="text-xl font-semibold text-gray-900 mb-4">
          Active Alerts ({activeAlerts.length})
        </h2>
        {activeAlerts.length === 0 ? (
          <div className="bg-green-50 border border-green-200 rounded-lg p-8 text-center">
            <CheckCircle className="h-12 w-12 text-green-600 mx-auto mb-3" />
            <p className="text-green-800 font-medium">No active alerts</p>
            <p className="text-green-600 text-sm mt-1">All systems operating normally</p>
          </div>
        ) : (
          <div className="space-y-4">
            {activeAlerts.map(alert => (
              <AlertCard key={alert.id} alert={alert} />
            ))}
          </div>
        )}
      </div>

      {/* Resolved Alerts */}
      {resolvedAlerts.length > 0 && (
        <div>
          <h2 className="text-xl font-semibold text-gray-900 mb-4">
            Resolved Alerts ({resolvedAlerts.length})
          </h2>
          <div className="space-y-4">
            {resolvedAlerts.slice(0, 10).map(alert => (
              <AlertCard key={alert.id} alert={alert} />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function AlertCard({ alert }) {
  const severityConfig = {
    low: { bg: 'bg-blue-50', border: 'border-blue-300', text: 'text-blue-800', icon: 'text-blue-600' },
    moderate: { bg: 'bg-yellow-50', border: 'border-yellow-300', text: 'text-yellow-800', icon: 'text-yellow-600' },
    high: { bg: 'bg-orange-50', border: 'border-orange-300', text: 'text-orange-800', icon: 'text-orange-600' },
    critical: { bg: 'bg-red-50', border: 'border-red-300', text: 'text-red-800', icon: 'text-red-600' }
  }

  const config = severityConfig[alert.severity] || severityConfig.moderate
  const isActive = alert.status === 'active'

  return (
    <div className={`${config.bg} border ${config.border} rounded-lg p-6 ${!isActive && 'opacity-60'}`}>
      <div className="flex items-start justify-between">
        <div className="flex items-start space-x-3 flex-1">
          <AlertTriangle className={`h-6 w-6 ${config.icon} flex-shrink-0 mt-1`} />
          <div className="flex-1">
            <div className="flex items-center space-x-2">
              <h3 className={`text-lg font-semibold ${config.text}`}>
                {alert.type?.replace('_', ' ').toUpperCase()}
              </h3>
              <span className={`px-2 py-1 rounded text-xs font-medium ${config.bg} ${config.text}`}>
                {alert.severity}
              </span>
            </div>
            <p className="mt-2 text-gray-700">{alert.message}</p>
            <div className="mt-3 flex items-center space-x-4 text-sm text-gray-500">
              <span className="flex items-center">
                <Clock className="h-4 w-4 mr-1" />
                {alert.created_at ? new Date(alert.created_at).toLocaleString() : 'N/A'}
              </span>
              <span className={`px-2 py-1 rounded text-xs font-medium ${
                isActive ? 'bg-red-100 text-red-700' : 'bg-green-100 text-green-700'
              }`}>
                {alert.status}
              </span>
            </div>
          </div>
        </div>
        {isActive && (
          <button className="ml-4 px-4 py-2 bg-white border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50">
            Resolve
          </button>
        )}
      </div>
    </div>
  )
}

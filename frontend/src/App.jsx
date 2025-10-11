import React, { useState, useEffect } from 'react'
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import Fields from './pages/Fields'
import Analyses from './pages/Analyses'
import Alerts from './pages/Alerts'
import Upload from './pages/Upload'
import { Sprout, Map, BarChart3, AlertTriangle, Upload as UploadIcon } from 'lucide-react'

function App() {
  const [health, setHealth] = useState(null)

  useEffect(() => {
    fetch('http://localhost:5000/health')
      .then(res => res.json())
      .then(data => setHealth(data))
      .catch(err => console.error('Health check failed:', err))
  }, [])

  return (
    <Router>
      <div className="min-h-screen bg-gray-50">
        {/* Navigation */}
        <nav className="bg-white shadow-sm border-b border-gray-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex justify-between h-16">
              <div className="flex">
                <div className="flex-shrink-0 flex items-center">
                  <Sprout className="h-8 w-8 text-green-600" />
                  <span className="ml-2 text-xl font-bold text-gray-900">
                    Smart Crop Detection
                  </span>
                </div>
                <div className="hidden sm:ml-6 sm:flex sm:space-x-8">
                  <NavLink to="/" icon={<BarChart3 className="w-4 h-4" />}>
                    Dashboard
                  </NavLink>
                  <NavLink to="/fields" icon={<Map className="w-4 h-4" />}>
                    Fields
                  </NavLink>
                  <NavLink to="/analyses" icon={<BarChart3 className="w-4 h-4" />}>
                    Analyses
                  </NavLink>
                  <NavLink to="/alerts" icon={<AlertTriangle className="w-4 h-4" />}>
                    Alerts
                  </NavLink>
                  <NavLink to="/upload" icon={<UploadIcon className="w-4 h-4" />}>
                    Upload
                  </NavLink>
                </div>
              </div>
              <div className="flex items-center">
                <StatusIndicator status={health?.status} />
              </div>
            </div>
          </div>
        </nav>

        {/* Main Content */}
        <main className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/fields" element={<Fields />} />
            <Route path="/analyses" element={<Analyses />} />
            <Route path="/alerts" element={<Alerts />} />
            <Route path="/upload" element={<Upload />} />
          </Routes>
        </main>
      </div>
    </Router>
  )
}

function NavLink({ to, icon, children }) {
  return (
    <Link
      to={to}
      className="inline-flex items-center px-1 pt-1 border-b-2 border-transparent text-sm font-medium text-gray-500 hover:text-gray-700 hover:border-gray-300 transition-colors"
    >
      {icon && <span className="mr-2">{icon}</span>}
      {children}
    </Link>
  )
}

function StatusIndicator({ status }) {
  const isHealthy = status === 'healthy'
  
  return (
    <div className="flex items-center space-x-2">
      <div className={`h-2 w-2 rounded-full ${isHealthy ? 'bg-green-500' : 'bg-red-500'} animate-pulse`} />
      <span className="text-sm text-gray-600">
        {isHealthy ? 'Online' : 'Offline'}
      </span>
    </div>
  )
}

export default App

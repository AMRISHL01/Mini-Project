import React, { useState, useEffect } from 'react'
import { MapPin, Crop } from 'lucide-react'

export default function Fields() {
  const [fields, setFields] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetch('http://localhost:5000/api/v1/fields')
      .then(res => res.json())
      .then(data => {
        setFields(data.fields || [])
        setLoading(false)
      })
      .catch(err => {
        console.error('Failed to fetch fields:', err)
        setLoading(false)
      })
  }, [])

  if (loading) {
    return <div className="text-center py-12">Loading...</div>
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h1 className="text-3xl font-bold text-gray-900">Fields</h1>
        <button className="bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700 transition-colors">
          Add New Field
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {fields.map(field => (
          <div key={field.id} className="bg-white rounded-lg shadow-md p-6 hover:shadow-lg transition-shadow">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-xl font-semibold text-gray-900">{field.name}</h3>
                <p className="text-sm text-gray-500 mt-1">ID: {field.id}</p>
              </div>
              <Crop className="h-8 w-8 text-green-600" />
            </div>

            <div className="mt-4 space-y-2">
              <div className="flex items-center text-sm">
                <MapPin className="h-4 w-4 text-gray-400 mr-2" />
                <span className="text-gray-600">
                  {field.location?.lat?.toFixed(4)}, {field.location?.lon?.toFixed(4)}
                </span>
              </div>
              
              <div className="grid grid-cols-2 gap-4 mt-4">
                <div>
                  <p className="text-xs text-gray-500">Crop Type</p>
                  <p className="font-medium text-gray-900 capitalize">{field.crop_type}</p>
                </div>
                <div>
                  <p className="text-xs text-gray-500">Area</p>
                  <p className="font-medium text-gray-900">{field.area_hectares} ha</p>
                </div>
              </div>

              <div className="mt-4 pt-4 border-t border-gray-200">
                <p className="text-xs text-gray-500">Owner</p>
                <p className="font-medium text-gray-900">{field.owner}</p>
              </div>
            </div>

            <button className="mt-4 w-full bg-green-50 text-green-700 py-2 rounded-lg hover:bg-green-100 transition-colors text-sm font-medium">
              View Details
            </button>
          </div>
        ))}
      </div>
    </div>
  )
}

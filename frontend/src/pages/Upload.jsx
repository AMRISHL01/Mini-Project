import React, { useState, useEffect } from 'react'
import { Upload as UploadIcon, Image, CheckCircle, XCircle } from 'lucide-react'

export default function Upload() {
  const [fields, setFields] = useState([])
  const [selectedField, setSelectedField] = useState('')
  const [selectedFile, setSelectedFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [result, setResult] = useState(null)

  useEffect(() => {
    fetch('http://localhost:5000/api/v1/fields')
      .then(res => res.json())
      .then(data => setFields(data.fields || []))
      .catch(err => console.error('Failed to fetch fields:', err))
  }, [])

  const handleFileChange = (e) => {
    const file = e.target.files[0]
    if (file) {
      setSelectedFile(file)
      setResult(null)
    }
  }

  const handleUpload = async () => {
    if (!selectedFile || !selectedField) {
      alert('Please select both a file and a field')
      return
    }

    setUploading(true)
    setResult(null)

    const formData = new FormData()
    formData.append('file', selectedFile)
    formData.append('field_id', selectedField)

    try {
      const response = await fetch('http://localhost:5000/api/v1/upload', {
        method: 'POST',
        body: formData
      })

      const data = await response.json()
      
      if (response.ok) {
        setResult({ success: true, data })
        setSelectedFile(null)
      } else {
        setResult({ success: false, error: data.error })
      }
    } catch (error) {
      setResult({ success: false, error: error.message })
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <h1 className="text-3xl font-bold text-gray-900">Upload Field Image</h1>

      <div className="bg-white rounded-lg shadow p-6 space-y-6">
        {/* Field Selection */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Select Field
          </label>
          <select
            value={selectedField}
            onChange={(e) => setSelectedField(e.target.value)}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent"
          >
            <option value="">Choose a field...</option>
            {fields.map(field => (
              <option key={field.id} value={field.id}>
                {field.name} ({field.crop_type}, {field.area_hectares} ha)
              </option>
            ))}
          </select>
        </div>

        {/* File Upload */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Upload Image
          </label>
          <div className="mt-1 flex justify-center px-6 pt-5 pb-6 border-2 border-gray-300 border-dashed rounded-lg hover:border-green-400 transition-colors">
            <div className="space-y-1 text-center">
              {selectedFile ? (
                <div className="flex flex-col items-center">
                  <Image className="h-12 w-12 text-green-600 mb-3" />
                  <p className="text-sm text-gray-900 font-medium">{selectedFile.name}</p>
                  <p className="text-xs text-gray-500">{(selectedFile.size / 1024 / 1024).toFixed(2)} MB</p>
                </div>
              ) : (
                <>
                  <UploadIcon className="mx-auto h-12 w-12 text-gray-400" />
                  <div className="flex text-sm text-gray-600">
                    <label className="relative cursor-pointer bg-white rounded-md font-medium text-green-600 hover:text-green-500">
                      <span>Upload a file</span>
                      <input
                        type="file"
                        className="sr-only"
                        accept="image/*"
                        onChange={handleFileChange}
                      />
                    </label>
                    <p className="pl-1">or drag and drop</p>
                  </div>
                  <p className="text-xs text-gray-500">PNG, JPG, TIFF up to 100MB</p>
                </>
              )}
            </div>
          </div>
          {selectedFile && (
            <button
              onClick={() => setSelectedFile(null)}
              className="mt-2 text-sm text-red-600 hover:text-red-700"
            >
              Remove file
            </button>
          )}
        </div>

        {/* Upload Button */}
        <button
          onClick={handleUpload}
          disabled={!selectedFile || !selectedField || uploading}
          className="w-full bg-green-600 text-white py-3 rounded-lg font-medium hover:bg-green-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
        >
          {uploading ? 'Processing...' : 'Upload and Analyze'}
        </button>

        {/* Result */}
        {result && (
          <div className={`rounded-lg p-4 ${result.success ? 'bg-green-50 border border-green-200' : 'bg-red-50 border border-red-200'}`}>
            <div className="flex items-start">
              {result.success ? (
                <CheckCircle className="h-5 w-5 text-green-600 mt-0.5" />
              ) : (
                <XCircle className="h-5 w-5 text-red-600 mt-0.5" />
              )}
              <div className="ml-3 flex-1">
                <h3 className={`text-sm font-medium ${result.success ? 'text-green-800' : 'text-red-800'}`}>
                  {result.success ? 'Image processed successfully!' : 'Upload failed'}
                </h3>
                {result.success && result.data?.analysis && (
                  <div className="mt-2 text-sm text-green-700 space-y-1">
                    <p>• Pests detected: {result.data.analysis.pest_count || 0}</p>
                    <p>• Crop: {result.data.analysis.dominant_crop || 'N/A'}</p>
                    <p>• Processing time: {result.data.analysis.processing_time?.toFixed(2)}s</p>
                  </div>
                )}
                {!result.success && (
                  <p className="mt-1 text-sm text-red-700">{result.error}</p>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

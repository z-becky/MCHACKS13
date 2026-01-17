import React, { useState, useCallback } from 'react'
import Header from './components/Header'
import Footer from './components/Footer'

function CloudUploadIcon({ className = 'w-12 h-12 text-gray-400' }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor" xmlns="http://www.w3.org/2000/svg">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M7 16a4 4 0 010-8 5 5 0 019.9.9A3.5 3.5 0 0119.5 12H18" />
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 12v6m0 0l-3-3m3 3l3-3" />
    </svg>
  )
}

export default function App() {
  const [videoSrc, setVideoSrc] = useState('')
  const [dragOver, setDragOver] = useState(false)

  const onDrop = useCallback((e) => {
    e.preventDefault()
    setDragOver(false)
    const dt = e.dataTransfer
    if (!dt || !dt.files || dt.files.length === 0) return
    const file = dt.files[0]
    if (!file.type.startsWith('video/')) {
      // Optionally: show a toast or alert
      return
    }
    const url = URL.createObjectURL(file)
    setVideoSrc(url)
  }, [])

  const onFileChange = (e) => {
    const file = e.target.files && e.target.files[0]
    if (!file) return
    if (!file.type.startsWith('video/')) return
    const url = URL.createObjectURL(file)
    setVideoSrc(url)
  }

  return (
    <div className="h-screen w-screen flex flex-col">
      <Header />

      <main className="flex-1 w-full flex overflow-hidden">
        {/* Left: Upload Zone */}
        <div className="w-1/2 h-full flex items-center justify-center">
          <div
            className={`w-11/12 max-w-xl h-3/4 rounded-lg flex flex-col items-center justify-center border-2 border-dashed p-6 transition-colors ${dragOver ? 'border-blue-400 bg-blue-50' : 'border-gray-300 bg-white'}`}
            onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
            onDragLeave={() => setDragOver(false)}
            onDrop={onDrop}
          >
            <CloudUploadIcon className={dragOver ? 'w-16 h-16 text-blue-500' : 'w-16 h-16 text-gray-400'} />
            <p className="mt-4 text-gray-700">Drag & drop an MP4 or MOV file here</p>
            <p className="mt-1 text-sm text-gray-400">or</p>
            <label className="mt-3 cursor-pointer inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-md">
              <input type="file" accept="video/mp4,video/quicktime,video/*" onChange={onFileChange} className="hidden" />
              Choose a file
            </label>

            <button
              className="mt-6 px-5 py-2 bg-green-600 text-white rounded-md hover:bg-green-700"
              onClick={() => {
                // Placeholder processing action
                if (!videoSrc) {
                  // use placeholder video
                  setVideoSrc('https://www.w3schools.com/html/mov_bbb.mp4')
                } else {
                  // Simulate processing: could call API here
                  alert('Processing started for the selected video')
                }
              }}
            >
              Process Video
            </button>

            <div className="mt-4 text-xs text-gray-400">Accepted: MP4, MOV — Max size: depends on backend</div>
          </div>
        </div>

        {/* Right: Output Zone */}
        <div className="w-1/2 h-full flex items-center justify-center bg-gray-50">
          <div className="w-11/12 max-w-3xl h-3/4 bg-white rounded-lg shadow-md flex items-center justify-center p-4">
            {videoSrc ? (
              <video
                key={videoSrc}
                src={videoSrc}
                controls
                className="w-full h-full object-contain rounded"
              />
            ) : (
              <div className="text-center text-gray-400">
                <p className="text-lg">No video selected</p>
                <p className="text-sm mt-2">Drop a file on the left or click "Choose a file"</p>
              </div>
            )}
          </div>
        </div>
      </main>

      <Footer />
    </div>
  )
}

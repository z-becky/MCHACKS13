import React, { useCallback, useEffect, useRef, useState } from 'react'
import Header from './components/Header'
import Footer from './components/Footer'

function CloudUploadIcon({ className = 'w-12 h-12 text-blue-800' }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor" xmlns="http://www.w3.org/2000/svg">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M7 16a4 4 0 010-8 5 5 0 019.9.9A3.5 3.5 0 0119.5 12H18" />
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 12v6m0 0l-3-3m3 3l3-3" />
    </svg>
  )
}

export default function App() {
  const [videoSrc, setVideoSrc] = useState('')
  const [videoFile, setVideoFile] = useState(null)
  const [dragOver, setDragOver] = useState(false)
  const [isProcessing, setIsProcessing] = useState(false)
  const [outputVideoSrc, setOutputVideoSrc] = useState('')
  const [isDrawing, setIsDrawing] = useState(false)
  const [lastPoint, setLastPoint] = useState(null)
  const [playbackSpeed, setPlaybackSpeed] = useState(1)
  // Added state to store coordinates
  const [annotationPoints, setAnnotationPoints] = useState([])

  const videoRef = useRef(null)
  const overlayCanvasRef = useRef(null)
  const outputVideoRef = useRef(null)

  const onDrop = useCallback((e) => {
    e.preventDefault()
    setDragOver(false)
    const dt = e.dataTransfer
    if (!dt || !dt.files || dt.files.length === 0) return
    const file = dt.files[0]
    if (!file.type.startsWith('video/mp4')) {
      console.log('Unsupported file type')
      return
    }
    const url = URL.createObjectURL(file)
    setVideoSrc(url)
    setVideoFile(file)
    setOutputVideoSrc('')
    setAnnotationPoints([]) // Clear points on new upload
  }, [])

  const onFileChange = (e) => {
    const file = e.target.files && e.target.files[0]
    if (!file) return
    if (!file.type.startsWith('video/mp4')) return
    const url = URL.createObjectURL(file)
    setVideoSrc(url)
    setVideoFile(file)
    setOutputVideoSrc('')
    setAnnotationPoints([]) // Clear points on new upload
  }

  useEffect(() => {
    const videoEl = videoRef.current
    const canvasEl = overlayCanvasRef.current
    if (!videoEl || !canvasEl) return
    const handleLoaded = () => {
      canvasEl.width = videoEl.videoWidth
      canvasEl.height = videoEl.videoHeight
      const ctx = canvasEl.getContext('2d')
      ctx?.clearRect(0, 0, canvasEl.width, canvasEl.height)
    }
    videoEl.addEventListener('loadedmetadata', handleLoaded)
    return () => videoEl.removeEventListener('loadedmetadata', handleLoaded)
  }, [videoSrc])

  const handleSpeedChange = (e) => {
    const speed = parseFloat(e.target.value)
    setPlaybackSpeed(speed)
    if (outputVideoRef.current) {
      outputVideoRef.current.playbackRate = speed
    }
  }

  const clearOverlay = () => {
    const canvas = overlayCanvasRef.current
    if (canvas) {
      const ctx = canvas.getContext('2d')
      ctx?.clearRect(0, 0, canvas.width, canvas.height)
    }
    setAnnotationPoints([]) // Clear the coordinate data
  }

  const handleProcess = async () => {
    if (!videoFile) {
      alert('Please upload an MP4 first')
      return
    }

    setIsProcessing(true)
    try {
      const formData = new FormData()
      formData.append('video', videoFile, videoFile.name || 'input.mp4')

      // Added: Append coordinates as a JSON string to the request
      formData.append('annotations', JSON.stringify({
        filename: videoFile.name,
        points: annotationPoints
      }))

      const canvas = overlayCanvasRef.current
      if (!canvas) throw new Error('Overlay canvas missing')
      const overlayBlob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/png'))
      if (!overlayBlob) throw new Error('Failed to create overlay blob')
      formData.append('overlay', overlayBlob, 'overlay.png')

      const response = await fetch('http://localhost:5001/track-video', {
        method: 'POST',
        body: formData,
      })

      if (!response.ok) {
        const maybeJson = await response.json().catch(() => null)
        const msg = maybeJson?.error || response.statusText
        throw new Error(msg)
      }

      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      setOutputVideoSrc(url)
    } catch (err) {
      console.error('Tracking failed:', err)
      alert('Tracking failed: ' + err.message)
    } finally {
      setIsProcessing(false)
    }
  }

  const pointerPosToVideoCoords = (evt) => {
    const videoEl = videoRef.current
    const canvasEl = overlayCanvasRef.current
    if (!videoEl || !canvasEl) return null
    const rect = canvasEl.getBoundingClientRect()
    const x = evt.clientX - rect.left
    const y = evt.clientY - rect.top
    const scaleX = videoEl.videoWidth / rect.width
    const scaleY = videoEl.videoHeight / rect.height
    return { x: x * scaleX, y: y * scaleY }
  }

  const handlePointerDown = (evt) => {
    const pos = pointerPosToVideoCoords(evt)
    if (!pos) return
    setIsDrawing(true)
    setLastPoint(pos)
    // Save start point
    setAnnotationPoints(prev => [...prev, { x: pos.x, y: pos.y }])
  }

  const handlePointerMove = (evt) => {
    if (!isDrawing) return
    const pos = pointerPosToVideoCoords(evt)
    if (!pos || !lastPoint) return
    const ctx = overlayCanvasRef.current?.getContext('2d')
    if (!ctx) return
    ctx.strokeStyle = '#f2ab68'
    ctx.lineWidth = 4
    ctx.lineCap = 'round'
    ctx.beginPath()
    ctx.moveTo(lastPoint.x, lastPoint.y)
    ctx.lineTo(pos.x, pos.y)
    ctx.stroke()

    // Added: Save moving points to the dictionary
    setAnnotationPoints(prev => [...prev, { x: pos.x, y: pos.y }])
    setLastPoint(pos)
  }

  const handlePointerUp = () => {
    setIsDrawing(false)
    setLastPoint(null)
  }

  return (
    <div className="h-screen w-screen flex flex-col bg-custom">
      <Header />

      <main className="flex-1 w-full flex overflow-hidden bg-blue-300/30 bg-blend-soft-light">
        <div className="w-1/2 h-full flex items-center justify-center transition duration-500 ease-in-out">
        <div className="w-full h-full flex items-center justify-center">
          <div
            className={`w-11/12 h-3/4 rounded-lg flex flex-col items-center justify-center border-2 border-line p-6 transition-colors ${dragOver ? 'border-orange-400 bg-orange-50' : 'border-blue-300 bg-white/80'}`}
            onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
            onDragLeave={() => setDragOver(false)}
            onDrop={onDrop}
          >
            {videoSrc ? (
              <div
                className="relative w-full h-[90%]"
                onPointerDown={handlePointerDown}
                onPointerMove={handlePointerMove}
                onPointerUp={handlePointerUp}
                onPointerLeave={handlePointerUp}
              >
                <video
                  ref={videoRef}
                  key={videoSrc}
                  src={videoSrc}
                  controls
                  className="w-full h-[90%] object-contain rounded"
                />
                <canvas
                  ref={overlayCanvasRef}
                  className="absolute inset-0"
                  style={{ width: '100%', height: '100%', cursor: 'crosshair' }}
                />
              </div>
            ) : (
              <div className="flex flex-col items-center">
            <CloudUploadIcon className={dragOver ? 'w-16 h-16 text-orange-500' : 'w-16 h-16 text-blue-800'} />
            <p className="mt-4 text-blue-800">Drag & drop an MP4 file here</p>
            <p className="mt-1 text-sm text-blue-300">or</p>
            <label className="mt-3 cursor-pointer inline-flex items-center px-4 py-2 bg-orange-500 text-white rounded-md hover:bg-orange-600 transform transition-transform duration-150 hover:scale-95">
              <input type="file" accept="video/mp4" onChange={onFileChange} className="hidden" />
              Upload a video
            </label>
            <div className="mt-4 text-xs text-blue-800">Accepted: MP4 — Max size: 500MB</div>
            </div>
)}
            {videoSrc && (
              <div className="mt-4 flex flex-col gap-2">
                <div className="flex gap-3">
                  <button
                    onClick={() => { setVideoSrc(''); setVideoFile(null); setOutputVideoSrc(''); clearOverlay() }}
                    className="px-4 py-2 text-sm font-semibold text-blue-500 hover:text-red-500"
                  >
                    Remove
                  </button>
                  <button
                    onClick={handleProcess}
                    disabled={isProcessing}
                    className={`px-5 py-2 rounded-md text-white font-semibold ${isProcessing ? 'bg-blue-400' : 'bg-orange-500 hover:bg-orange-600'}`}
                  >
                    {isProcessing ? 'PROCESSING...' : 'RUN TRACKING'}
                  </button>
                  <button
                    onClick={clearOverlay}
                    className="px-4 py-2 text-sm font-semibold text-blue-600 hover:text-orange-600"
                  >
                    Clear Drawing
                  </button>
                </div>
                <p className="px-5 text-m text-red-800 center">Draw on the first frame before running tracking...</p>
              </div>
            )}
          </div>
        </div>
        </div>

        <div className="w-1/2 h-full flex items-center justify-center">
          <div className={`w-full max-w-50rem h-3/4 rounded-lg flex flex-col items-center justify-center p-3 ${outputVideoSrc ? 'border-2 border-blue-300 bg-white/80' : 'bg-white-0'}`}>
            {outputVideoSrc ? (
              <>
                <video
                  ref={outputVideoRef}
                  key={outputVideoSrc}
                  src={outputVideoSrc}
                  controls
                  className="w-full h-[90%] object-contain rounded"
                />
                <div className="mt-2 w-full flex flex-col items-center gap-1 px-3 py-1">
                  <label className="text-blue-700 text-xs font-semibold">Speed: {playbackSpeed.toFixed(1)}x</label>
                  <input
                    type="range"
                    min="0.25"
                    max="2"
                    step="0.25"
                    value={playbackSpeed}
                    onChange={handleSpeedChange}
                    className="w-full h-1.5 bg-orange-300 rounded-lg appearance-none cursor-pointer accent-orange-500"
                  />
                  <div className="text-blue-600 text-xs flex justify-between w-full text-center">
                    <span>0.25x</span>
                    <span>0.5x</span>
                    <span>1x</span>
                    <span>1.5x</span>
                    <span>2x</span>
                  </div>
                </div>
              </>
            ) : (
            <div className="text-left text-blue-700 drop-shadow-lg">
              <p className="text-3xl text-white font-semibold leading-tight">
                Motion Tracked Annotation
              </p>
              <p className="text-lg mt-3 text-white leading-relaxed drop-shadow-md">
                Upload a video, then hit RUN TRACKING to receive the processed MP4.
              </p>
              <div className="mt-8">
                <a href="https://holoray.com/index.html" className="text-lg text-blue-800 hover:font-bold">About HoloRay</a>
              </div>
            </div>

            )}
          </div>
        </div>
      </main>

      <Footer />
    </div>
  )
}

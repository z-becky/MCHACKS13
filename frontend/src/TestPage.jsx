import React, { useState, useCallback, useRef, useEffect } from 'react'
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

export default function TestPage() {
  const [videoSrc, setVideoSrc] = useState('')
  const [dragOver, setDragOver] = useState(false)
  const [points, setPoints] = useState([]) // Stores {uiX, uiY, videoX, videoY}
  const [isDrawing, setIsDrawing] = useState(false)
  const [isProcessing, setIsProcessing] = useState(false)
  const [trackedPaths, setTrackedPaths] = useState([])

  const canvasRef = useRef(null)
  const videoRef = useRef(null)
  const outputCanvasRef = useRef(null)
  const outputVideoRef = useRef(null)

  // --- ANNOTATION LOGIC ---
  const handleMouseDown = (e) => {
    setIsDrawing(true)
    addPoint(e)
  }

  const handleMouseMove = (e) => {
    if (isDrawing) addPoint(e)
  }

  const addPoint = (e) => {
    const rect = canvasRef.current.getBoundingClientRect()
    const video = videoRef.current

    // 1. Coordinates relative to what you see on screen (UI Space)
    const uiX = e.clientX - rect.left
    const uiY = e.clientY - rect.top

    // 2. Coordinates relative to the actual video file pixels (Video Space)
    // This handles videos of any resolution (480p, 1080p, etc.)
    const scaleX = video.videoWidth / rect.width
    const scaleY = video.videoHeight / rect.height
    const videoX = uiX * scaleX
    const videoY = uiY * scaleY

    setPoints(prev => [...prev, { uiX, uiY, videoX, videoY }])
  }

  // Draw on the input canvas using UI coordinates
  useEffect(() => {
    const ctx = canvasRef.current?.getContext('2d')
    if (!ctx || points.length < 1) return

    ctx.clearRect(0, 0, canvasRef.current.width, canvasRef.current.height)
    ctx.strokeStyle = '#9333EA'
    ctx.lineWidth = 3
    ctx.lineJoin = 'round'
    ctx.beginPath()
    ctx.moveTo(points[0].uiX, points[0].uiY)
    points.forEach(p => ctx.lineTo(p.uiX, p.uiY))
    ctx.stroke()
  }, [points])

  // --- PLAYBACK SYNC LOGIC ---
  const handleOutputPlay = () => {
    const playLoop = () => {
      if (!outputVideoRef.current || outputVideoRef.current.paused) return

      const video = outputVideoRef.current
      const canvas = outputCanvasRef.current
      const ctx = canvas?.getContext('2d')

      if (ctx && trackedPaths.length > 0) {
        // Sync canvas resolution to the displayed video size
        canvas.width = video.clientWidth
        canvas.height = video.clientHeight

        const currentTime = video.currentTime
        const frameIdx = Math.floor(currentTime * 30) // Assuming 30fps

        if (trackedPaths[frameIdx]) {
          ctx.clearRect(0, 0, canvas.width, canvas.height)
          ctx.strokeStyle = '#9333EA'
          ctx.lineWidth = 4

          // Scale backend coordinates BACK to UI space for display
          const scaleBackX = canvas.width / video.videoWidth
          const scaleBackY = canvas.height / video.videoHeight

          ctx.beginPath()
          const framePoints = trackedPaths[frameIdx]
          ctx.moveTo(framePoints[0][0] * scaleBackX, framePoints[0][1] * scaleBackY)
          framePoints.forEach(p => ctx.lineTo(p[0] * scaleBackX, p[1] * scaleBackY))
          ctx.stroke()
        }
      }
      requestAnimationFrame(playLoop)
    }
    playLoop()
  }

  // --- BACKEND CONNECTION ---
  const handleProcess = async () => {
    if (!videoSrc || points.length === 0) {
      alert("Please upload a video and draw an annotation first.")
      return
    }

    setIsProcessing(true)
    const formData = new FormData()

    try {
      const videoBlob = await fetch(videoSrc).then(r => r.blob())
      formData.append('video', videoBlob, 'medical_video.mp4')

      // Send ONLY the high-res video coordinates to the backend
      const backendPoints = points.map(p => ({ x: p.videoX, y: p.videoY }))
      formData.append('points', JSON.stringify(backendPoints))

      const response = await fetch('http://localhost:8000/process-tracking', {
        method: 'POST',
        body: formData,
      })

      if (response.ok) {
        const result = await response.json()
        setTrackedPaths(result.tracked_paths)
        alert("Object tracking complete!")
      } else {
        alert("Pipeline error: " + response.statusText)
      }
    } catch (error) {
      console.error("Connection failed:", error)
    } finally {
      setIsProcessing(false)
    }
  }

  const onFileChange = (e) => {
    const file = e.target.files?.[0]
    if (file?.type.startsWith('video/')) {
      const url = URL.createObjectURL(file)
      setVideoSrc(url)
      setPoints([])
      setTrackedPaths([])
    }
  }

  return (
    <div className="h-screen w-screen flex flex-col bg-purple-50 font-sans">
      <Header />
      <div className="w-full bg-purple-600 text-white py-2 px-6 text-center font-bold text-sm">
        🧪 TEST ENVIRONMENT - Experimental Features
      </div>
      <main className="flex-1 w-full flex overflow-hidden">
        <div className="w-1/2 h-full flex flex-col items-center justify-center p-8 border-r bg-white shadow-inner">
          {!videoSrc ? (
            <div className="w-full h-full rounded-3xl flex flex-col items-center justify-center border-2 border-dashed border-gray-300">
              <CloudUploadIcon className="w-20 h-20 text-slate-300 mb-4" />
              <label className="mt-4 cursor-pointer px-6 py-2 bg-[#00004B] text-white rounded-full">
                <input type="file" accept="video/*" onChange={onFileChange} className="hidden" />
                Select Medical Video
              </label>
            </div>
          ) : (
            <div className="flex flex-col items-center w-full">
              <div className="relative inline-block cursor-crosshair rounded-xl overflow-hidden border-4 border-purple-600">
                <video ref={videoRef} src={videoSrc} className="max-h-[55vh]" />
                <canvas
                  ref={canvasRef}
                  width={800} height={600}
                  className="absolute top-0 left-0 w-full h-full z-20"
                  onMouseDown={handleMouseDown}
                  onMouseMove={handleMouseMove}
                  onMouseUp={() => setIsDrawing(false)}
                />
              </div>
              <div className="mt-6 flex gap-4">
                <button onClick={() => setPoints([])} className="px-6 py-2 text-sm font-bold text-gray-400 hover:text-red-500">Clear</button>
                <button
                  onClick={handleProcess}
                  disabled={isProcessing}
                  className={`px-10 py-3 rounded-full font-bold text-white shadow-xl ${isProcessing ? 'bg-gray-400' : 'bg-purple-600 hover:bg-purple-700 active:scale-95'}`}
                >
                  {isProcessing ? 'TRACKING...' : 'RUN PIPELINE'}
                </button>
              </div>
            </div>
          )}
        </div>

        <div className="w-1/2 h-full flex flex-col items-center justify-center bg-purple-100 p-8">
          <div className="w-full h-full bg-purple-900 rounded-3xl shadow-2xl flex items-center justify-center relative overflow-hidden border-8 border-purple-200">
            {videoSrc && trackedPaths.length > 0 ? (
              <div className="relative w-full h-full flex items-center justify-center">
                <video ref={outputVideoRef} src={videoSrc} controls className="max-h-full" onPlay={handleOutputPlay} />
                <canvas ref={outputCanvasRef} className="absolute pointer-events-none" style={{width: '100%', height: '100%'}} />
              </div>
            ) : (
              <div className="text-center text-white/40">
                <div className="mb-4 text-4xl">🔬</div>
                <p className="font-mono text-sm uppercase">Waiting for pipeline propagation...</p>
              </div>
            )}
          </div>
        </div>
      </main>
      <Footer />
    </div>
  )
}

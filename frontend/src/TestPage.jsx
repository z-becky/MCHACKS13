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
  const [isProcessing, setIsProcessing] = useState(false)
  const [processedResults, setProcessedResults] = useState(null)
  const [playbackSpeed, setPlaybackSpeed] = useState(1)

  const videoRef = useRef(null)
  const outputVideoRef = useRef(null)
  const canvasRef = useRef(null)

  // --- PLAYBACK SYNC LOGIC ---
  const handleOutputPlay = () => {
    const playLoop = () => {
      if (!outputVideoRef.current || outputVideoRef.current.paused) return

      const video = outputVideoRef.current
      const canvas = canvasRef.current
      const ctx = canvas?.getContext('2d')

      if (ctx && processedResults?.results) {
        // Sync canvas resolution to the displayed video size
        canvas.width = video.clientWidth
        canvas.height = video.clientHeight

        const currentTime = video.currentTime
        const frameIdx = Math.floor(currentTime * 30) // Assuming 30fps

        if (processedResults.results[frameIdx]) {
          ctx.clearRect(0, 0, canvas.width, canvas.height)
          ctx.strokeStyle = '#9333EA'
          ctx.lineWidth = 4
          ctx.fillStyle = 'rgba(147, 51, 234, 0.2)'

          // Draw detections from YOLO
          const frameData = processedResults.results[frameIdx]
          const scaleX = canvas.width / video.videoWidth
          const scaleY = canvas.height / video.videoHeight

          frameData.detections.forEach(detection => {
            const [x1, y1, x2, y2] = detection.bbox
            const scaledX1 = x1 * scaleX
            const scaledY1 = y1 * scaleY
            const scaledX2 = x2 * scaleX
            const scaledY2 = y2 * scaleY

            ctx.strokeRect(scaledX1, scaledY1, scaledX2 - scaledX1, scaledY2 - scaledY1)
            ctx.fillRect(scaledX1, scaledY1, scaledX2 - scaledX1, scaledY2 - scaledY1)

            // Draw label
            const label = `${detection.class_name} (${(detection.confidence * 100).toFixed(1)}%)`
            ctx.fillStyle = '#9333EA'
            ctx.font = 'bold 12px sans-serif'
            ctx.fillText(label, scaledX1 + 5, scaledY1 - 5)
          })
        }
      }
      requestAnimationFrame(playLoop)
    }
    playLoop()
  }

  // --- BACKEND CONNECTION ---
  const handleProcess = async () => {
    if (!videoSrc) {
      alert("Please upload a video first.")
      return
    }

    setIsProcessing(true)
    const formData = new FormData()

    try {
      const videoBlob = await fetch(videoSrc).then(r => r.blob())
      formData.append('video', videoBlob, 'medical_video.mp4')
      formData.append('model', 'echo')
      formData.append('return_video', 'true')

      const response = await fetch('http://localhost:5000/api/process-video', {
        method: 'POST',
        body: formData,
      })

      if (response.ok) {
        // Response should be a video file
        const videoBlob = await response.blob()
        const videoUrl = URL.createObjectURL(videoBlob)
        
        // Store the video URL for output display
        setProcessedResults({ video: videoUrl })
        alert("Echo detection complete! Playing annotated video...")
      } else {
        const errorData = await response.json()
        alert("Pipeline error: " + (errorData.error || response.statusText))
      }
    } catch (error) {
      console.error("Connection failed:", error)
      alert("Failed to connect to server. Make sure backend is running on port 5000")
    } finally {
      setIsProcessing(false)
    }
  }

  const onFileChange = (e) => {
    const file = e.target.files?.[0]
    if (file?.type.startsWith('video/')) {
      const url = URL.createObjectURL(file)
      setVideoSrc(url)
      setProcessedResults(null)
      setPlaybackSpeed(1)
    }
  }

  const handleDragOver = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragOver(true)
  }

  const handleDragLeave = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragOver(false)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragOver(false)
    const file = e.dataTransfer.files?.[0]
    if (file?.type.startsWith('video/')) {
      const url = URL.createObjectURL(file)
      setVideoSrc(url)
      setProcessedResults(null)
      setPlaybackSpeed(1)
    }
  }

  const handleSpeedChange = (e) => {
    const speed = parseFloat(e.target.value)
    setPlaybackSpeed(speed)
    if (outputVideoRef.current) {
      outputVideoRef.current.playbackRate = speed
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
            <div 
              className={`w-full h-full rounded-3xl flex flex-col items-center justify-center border-2 border-dashed transition-all ${dragOver ? 'border-purple-600 bg-purple-50' : 'border-gray-300 bg-white'}`}
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
            >
              <CloudUploadIcon className={`w-20 h-20 mb-4 transition-colors ${dragOver ? 'text-purple-600' : 'text-slate-300'}`} />
              <p className={`mb-4 text-sm font-semibold ${dragOver ? 'text-purple-600' : 'text-gray-500'}`}>
                {dragOver ? 'Drop your video here' : 'Drag and drop your echo video here'}
              </p>
              <label className="cursor-pointer px-6 py-2 bg-[#00004B] text-white rounded-full hover:bg-purple-900 transition-colors">
                <input type="file" accept="video/*" onChange={onFileChange} className="hidden" />
                or Select Video
              </label>
            </div>
          ) : (
            <div className="flex flex-col items-center w-full h-full justify-center">
              <div className="relative inline-block rounded-xl overflow-hidden border-4 border-purple-600">
                <video ref={videoRef} src={videoSrc} className="max-h-[60vh]" controls />
              </div>
              <div className="mt-6 flex gap-4">
                <button onClick={() => setVideoSrc('')} className="px-6 py-2 text-sm font-bold text-gray-400 hover:text-red-500">Change Video</button>
                <button
                  onClick={handleProcess}
                  disabled={isProcessing}
                  className={`px-10 py-3 rounded-full font-bold text-white shadow-xl ${isProcessing ? 'bg-gray-400' : 'bg-purple-600 hover:bg-purple-700 active:scale-95'}`}
                >
                  {isProcessing ? 'PROCESSING...' : 'RUN ECHO DETECTION'}
                </button>
              </div>
            </div>
          )}
        </div>

        <div className="w-1/2 h-full flex flex-col items-center justify-center bg-purple-100 p-8">
          <div className="w-full h-full bg-purple-900 rounded-3xl shadow-2xl flex flex-col items-center justify-center relative overflow-hidden border-8 border-purple-200">
            {videoSrc && processedResults?.video ? (
              <div className="relative w-full h-full flex flex-col items-center justify-center">
                <div className="relative w-full flex-1 flex items-center justify-center min-h-0">
                  <video ref={outputVideoRef} src={processedResults.video} controls className="max-h-full max-w-full" />
                </div>
                <div className="mt-4 w-4/5 flex flex-col items-center gap-2 pb-4">
                  <label className="text-white text-sm font-semibold">Playback Speed: {playbackSpeed.toFixed(1)}x</label>
                  <input
                    type="range"
                    min="0.25"
                    max="2"
                    step="0.25"
                    value={playbackSpeed}
                    onChange={handleSpeedChange}
                    className="w-full h-2 bg-purple-700 rounded-lg appearance-none cursor-pointer accent-purple-400"
                  />
                  <div className="text-white text-xs flex justify-between w-full text-center">
                    <span>0.25x</span>
                    <span>0.5x</span>
                    <span>1x</span>
                    <span>1.5x</span>
                    <span>2x</span>
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-center text-white/40">
                <div className="mb-4 text-4xl">🔬</div>
                <p className="font-mono text-sm uppercase">Upload a video and click RUN ECHO DETECTION</p>
              </div>
            )}
          </div>
        </div>
      </main>
      <Footer />
    </div>
  )
}

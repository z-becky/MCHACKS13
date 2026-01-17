import React from 'react'

export default function Header() {
  return (
    <header className="w-full bg-white border-b border-gray-200 h-14 flex items-center px-6 shadow-sm">
      <div className="flex items-center gap-3">
        <div className="w-8 h-8 bg-gradient-to-r from-blue-500 to-purple-600 rounded-flex items-center flex justify-center text-white font-bold">VP</div>
        <h1 className="text-lg font-semibold text-gray-800">Video Processor</h1>
      </div>
      <div className="ml-auto text-sm text-gray-500">Ready</div>
    </header>
  )
}


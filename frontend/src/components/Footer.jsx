import React from 'react'

export default function Footer() {
  return (
    <footer className="w-full bg-white border-t border-gray-200 h-12 flex items-center justify-center text-sm text-gray-500">
      <div>© {new Date().getFullYear()} Video Processor — Built with React & Tailwind</div>
    </footer>
  )
}


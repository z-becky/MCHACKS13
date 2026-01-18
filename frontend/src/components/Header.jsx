import React from 'react'
import { Link } from 'react-router-dom'

export default function Header() {
    return (
        <header className="w-full bg-white/80 backdrop-blur-sm border-b border-gray-200 h-30 flex items-center px-6 shadow-sm sticky top-0 z-50">
            <div className="flex items-center gap-3">
                {/* Replace 'logo.png' with your actual filename */}
                <img src="/images/logo.png" alt="MTASolulu Logo" className="h-20 w-auto object-contain" />
            </div>
            <div className="ml-auto flex items-center gap-4">
    <div className="ml-auto flex items-center gap-4">
    <Link
        to="/"
        className="relative px-5 py-2 text-sm font-medium text-blue-800
           transition-colors duration-200
           after:content-[''] after:absolute after:left-0 after:bottom-[-4px]
           after:w-0 after:h-[2px] after:bg-gray-500
           after:transition-all after:duration-300
           hover:after:w-full"


    >
        Motion Tracked Annotation
    </Link>

    <Link
        to="/test"
        className="relative px-5 py-2 text-sm font-medium text-blue-800
            transition-colors duration-200
            after:content-[''] after:absolute after:left-0 after:bottom-[-4px]
            after:w-0 after:h-[2px] after:bg-gray-500
            after:transition-all after:duration-300
            hover:after:w-full"

    >
        Echo Detection
    </Link>

</div>

    <span className="text-xs font-medium px-3 py-1 bg-green-100 text-green-700 rounded-full">
        System Ready
    </span>
</div>
        </header>
    )
}

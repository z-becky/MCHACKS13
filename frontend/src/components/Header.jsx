import React from 'react'
import { Link } from 'react-router-dom'

export default function Header() {
    return (
        <header className="w-full h-30 bg-white/80 backdrop-blur-sm border-b border-gray-200 h-16 flex items-center px-6 shadow-sm sticky top-0 z-50">
            <div className="flex items-center gap-3">
                <img src="/images/logo.png" alt="MTASolulu Logo" className="h-20 w-auto object-contain" />
            </div>
            <div className="ml-auto flex items-center gap-4">
    <div className="ml-auto flex items-center gap-4">
    <Link
        to="/"
        className="px-5 py-2 text-sm font-medium text-gray-500
                   bg-blue-100 rounded-full
                   hover:bg-orange-500 hover:text-white
                   transition-colors duration-200"
    >
        Main
    </Link>

    <Link
        to="/test"
        className="px-5 py-2 text-sm font-medium text-gray-500
                   bg-blue-100 rounded-full
                   hover:bg-orange-500 hover:text-white
                   transition-colors duration-200"
    >
        Test Page
    </Link>

</div>

    <span className="text-xs font-medium px-3 py-1 bg-green-100 text-green-700 rounded-full">
        System Ready
    </span>
</div>
        </header>
    )
}

import React from 'react'
import ReactDOM from 'react-dom/client'
import { Toaster } from 'react-hot-toast'
import App from './App'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
    <Toaster
      position="bottom-right"
      toastOptions={{
        duration: 5000,
        style: { background: '#1f2937', color: '#f3f4f6', border: '1px solid #374151' },
        error: { style: { borderColor: '#ef4444' } },
      }}
    />
  </React.StrictMode>
)

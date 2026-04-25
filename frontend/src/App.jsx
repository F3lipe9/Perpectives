import { Routes, Route } from 'react-router-dom'
import Home from './pages/Home'
import Story from './pages/Story'
import { ToastProvider } from './components/Toast'

function App() {
  return (
    <ToastProvider>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/stories/:storyId" element={<Story />} />
      </Routes>
    </ToastProvider>
  )
}

export default App

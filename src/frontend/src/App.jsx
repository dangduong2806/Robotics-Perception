import { useState, useRef, useEffect } from 'react'
import './index.css'

function App() {
  const [messages, setMessages] = useState([
    { role: 'bot', text: 'Xin chào, tôi là AI Assistant. Bạn muốn tôi điều hướng tới đâu?', time: '10:00 AM' }
  ])
  const [inputText, setInputText] = useState('')
  const [loading, setLoading] = useState(false)
  const [robotStatus, setRobotStatus] = useState({
    speed: 0.0,
    battery: 89,
    status: 'EXPLORE'
  })
  const messagesEndRef = useRef(null)

  // Auto scroll chat
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }
  useEffect(() => {
    scrollToBottom()
  }, [messages])

  // Lấy trạng thái robot định kỳ từ Backend
  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const response = await fetch('http://localhost:8000/api/status')
        if (response.ok) {
          const data = await response.json()
          setRobotStatus({
            speed: data.speed,
            battery: data.battery,
            status: data.status
          })
        }
      } catch (err) {
        console.error('Lỗi khi lấy trạng thái robot:', err)
      }
    }
    
    // Gọi ngay lập tức và thiết lập vòng lặp 500ms
    fetchStatus()
    const interval = setInterval(fetchStatus, 500)
    return () => clearInterval(interval)
  }, [])

  const handleSend = async () => {
    if (!inputText.trim() || loading) return
    
    const userMsg = inputText.trim()
    const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    
    setMessages(prev => [...prev, { role: 'user', text: userMsg, time: now }])
    setInputText('')
    setLoading(true)

    try {
      // Gọi API sang Backend Gateway (port 8000)
      const response = await fetch('http://localhost:8000/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: userMsg })
      })
      const data = await response.json()
      
      const botTime = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      setMessages(prev => [...prev, { role: 'bot', text: data.response, time: botTime }])
    } catch (error) {
      const errorTime = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      setMessages(prev => [...prev, { role: 'bot', text: 'Lỗi kết nối tới Backend Gateway.', time: errorTime }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <>
      <img 
        src="http://localhost:8000/stream/front" 
        className="main-camera" 
        alt="Main Camera Stream" 
        onError={(e) => { e.target.style.display = 'none' }}
      />
      
      <div className="overlay-container">
        
        <div className="top-left glass-panel">
          <div className="status-item">
            <i className="fa-solid fa-robot"></i> SMB-ARL
            <div className="status-dot pulsing"></div>
          </div>
          <div className="status-item" style={{color: '#aaa', fontSize: '12px'}}>
            ROS2 Framework
          </div>
        </div>

        <div className="top-right glass-panel">
          <div className="status-item">
            <i className="fa-solid fa-clock"></i> 
            {new Date().toLocaleTimeString()}
          </div>
          <div className="status-item" style={{color: '#4CAF50'}}>
            <i className="fa-solid fa-wifi"></i> Connected
          </div>
        </div>

        <div className="bottom-left glass-panel">
          <div className="minimap-header">
            <i className="fa-solid fa-layer-group"></i> Minimap (Global)
          </div>
          <img 
            src="http://localhost:8000/stream/top" 
            className="minimap-img" 
            alt="Global View" 
            onError={(e) => { e.target.style.display = 'none' }}
          />
        </div>

        <div className="bottom-center glass-panel">
          <div className="dash-column">
            <span className="dash-label">SPEED</span>
            <span className="dash-value">{Number(robotStatus.speed).toFixed(2)} <span className="dash-unit">m/s</span></span>
          </div>
          <div className="dash-divider"></div>
          <div className="dash-column">
            <span className="dash-label">BATTERY</span>
            <span className="dash-value" style={{color: '#4CAF50'}}>{robotStatus.battery} <span className="dash-unit">%</span></span>
          </div>
          <div className="dash-divider"></div>
          <div className="dash-column">
            <span className="dash-label">STATE</span>
            <span className="dash-value" style={{color: robotStatus.status === 'STOP' ? '#ff4d4d' : '#4C84FF'}}>{robotStatus.status}</span>
          </div>
        </div>

        <div className="bottom-right">
          <div className="action-btn">
            <div className="btn-circle glass-panel active">
              <i className="fa-solid fa-gamepad"></i>
            </div>
            <span>Auto</span>
          </div>
          <div className="action-btn">
            <div className="btn-circle glass-panel">
              <i className="fa-solid fa-hand"></i>
            </div>
            <span>Manual</span>
          </div>
        </div>

        <div className="center-right glass-panel">
          <div className="chat-header">
            <h3><i className="fa-solid fa-brain"></i> Qwen2.5-VL Agent</h3>
          </div>
          <div className="chat-messages">
            {messages.map((msg, idx) => (
              <div key={idx} className={`message ${msg.role === 'user' ? 'user-message' : 'bot-message'}`}>
                {msg.role === 'bot' && (
                  <div className="bot-avatar"><i className="fa-solid fa-robot"></i></div>
                )}
                <div style={{display: 'flex', flexDirection: 'column'}}>
                  <div className="msg-content">{msg.text}</div>
                  <div className="msg-time">{msg.time}</div>
                </div>
              </div>
            ))}
            {loading && (
              <div className="message bot-message">
                <div className="bot-avatar"><i className="fa-solid fa-robot"></i></div>
                <div className="msg-content">
                  <i className="fa-solid fa-ellipsis fa-fade"></i> Suy nghĩ...
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
          <div className="chat-input-area">
            <input 
              type="text" 
              placeholder="Nhập lệnh điều khiển..." 
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSend()}
              disabled={loading}
            />
            <button onClick={handleSend} disabled={loading}>
              <i className="fa-solid fa-paper-plane"></i>
            </button>
          </div>
        </div>

      </div>
    </>
  )
}

export default App

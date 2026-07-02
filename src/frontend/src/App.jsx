import { useState, useRef, useEffect } from 'react'
import './index.css'

const getApiBase = () => {
  if (import.meta.env.VITE_API_URL) {
    return import.meta.env.VITE_API_URL;
  }
  if (window.location.hostname.includes('vlmcanxihospital.com')) {
    return 'https://c2-app-139-api.vlmcanxihospital.com';
  }
  return 'http://localhost:8000';
};

const API_BASE = getApiBase();

function App() {
  const [token, setToken] = useState(localStorage.getItem('token') || '')
  const [username, setUsername] = useState(localStorage.getItem('username') || '')

  // Auth Form State
  const [authMode, setAuthMode] = useState('login')
  const [authUsername, setAuthUsername] = useState('')
  const [authPassword, setAuthPassword] = useState('')
  const [authError, setAuthError] = useState('')

  // App States
  const [isSpawned, setIsSpawned] = useState(false)
  const [spawning, setSpawning] = useState(false)
  const [messages, setMessages] = useState([
    { role: 'bot', text: 'Xin chào, tôi là AI Assistant. Bạn muốn tôi điều hướng tới đâu?', time: '10:00 AM' }
  ])
  const [inputText, setInputText] = useState('')
  const [loading, setLoading] = useState(false)
  const [showCommandMenu, setShowCommandMenu] = useState(false)
  const [cmdStatus, setCmdStatus] = useState('')
  const [robotStatus, setRobotStatus] = useState({
    speed: 0.0,
    battery: 89,
    status: 'STOP',
    perception: {
      detection_count: 0,
      danger_count: 0,
      safety_status: 'waiting',
      blocked_ahead: false,
      object_blocked_ahead: false,
      pointcloud_blocked_ahead: false,
      road_available: false,
      road_status: 'waiting',
      free_space_confidence: null,
      safe_line_x: null,
      steering_error: null
    },
    planner: {
      mode: '-',
      reason: '-'
    },
    command: {
      linear_x: 0.0,
      angular_z: 0.0,
      discrete_action: '-'
    }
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
    if (!token) return

    const fetchStatus = async () => {
      try {
        const response = await fetch(`${API_BASE}/api/status`, {
          headers: { 'Authorization': `Bearer ${token}` }
        })
        if (response.status === 401) {
          handleLogout()
          return
        }
        if (response.ok) {
          const data = await response.json()
          setRobotStatus({
            speed: data.speed,
            battery: data.battery,
            status: data.status,
            perception: data.perception || {
              detection_count: 0,
              danger_count: 0,
              safety_status: 'waiting',
              blocked_ahead: false,
              object_blocked_ahead: false,
              pointcloud_blocked_ahead: false,
              road_available: false,
              road_status: 'waiting',
              free_space_confidence: null,
              safe_line_x: null,
              steering_error: null
            },
            planner: data.planner || { mode: '-', reason: '-' },
            command: data.command || { linear_x: 0.0, angular_z: 0.0, discrete_action: '-' }
          })
          setIsSpawned(data.spawned)
        }
      } catch (err) {
        console.error('Lỗi khi lấy trạng thái robot:', err)
      }
    }

    fetchStatus()
    const interval = setInterval(fetchStatus, 500)
    return () => clearInterval(interval)
  }, [token])

  const handleAuth = async () => {
    if (!authUsername.trim() || !authPassword.trim()) {
      setAuthError('Vui lòng điền đầy đủ thông tin.')
      return
    }
    setLoading(true)
    setAuthError('')

    try {
      const endpoint = authMode === 'login' ? 'login' : 'register'
      const response = await fetch(`${API_BASE}/api/auth/${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: authUsername, password: authPassword })
      })
      const data = await response.json()

      if (!response.ok) {
        setAuthError(data.detail || 'Có lỗi xảy ra.')
        setLoading(false)
        return
      }

      if (authMode === 'login') {
        localStorage.setItem('token', data.token)
        localStorage.setItem('username', data.username)
        setToken(data.token)
        setUsername(data.username)
        setAuthUsername('')
        setAuthPassword('')
      } else {
        setAuthMode('login')
        setAuthError('Đăng ký thành công! Vui lòng đăng nhập.')
        setAuthUsername('')
        setAuthPassword('')
      }
    } catch (err) {
      setAuthError('Không thể kết nối đến máy chủ.')
    } finally {
      setLoading(false)
    }
  }

  const handleSpawn = async () => {
    setSpawning(true)
    setAuthError('')
    try {
      const response = await fetch(`${API_BASE}/api/robot/spawn`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        }
      })
      const data = await response.json()
      if (!response.ok) {
        setAuthError(data.detail || 'Không thể kích hoạt robot.')
      } else {
        setIsSpawned(true)
      }
    } catch (err) {
      setAuthError('Lỗi kết nối khi gửi lệnh kích hoạt.')
    } finally {
      setSpawning(false)
    }
  }

  const handleLogout = () => {
    localStorage.removeItem('token')
    localStorage.removeItem('username')
    setToken('')
    setUsername('')
    setIsSpawned(false)
    setAuthError('')
  }

  const handleCommandRoom = async (room) => {
    setShowCommandMenu(false)
    setCmdStatus(`Sending: ${room}...`)
    try {
      const response = await fetch(`${API_BASE}/api/robot/command_room`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ room })
      })
      const data = await response.json()
      if (!response.ok) {
        setCmdStatus(`Error: ${data.detail || 'Failed'}`)
      } else {
        setCmdStatus(`Success: Navigating to ${room}`)
      }
    } catch (err) {
      setCmdStatus('Error: Network connection')
    }
    setTimeout(() => setCmdStatus(''), 4000)
  }

  const handleSend = async () => {
    if (!inputText.trim() || loading) return

    const userMsg = inputText.trim()
    const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })

    setMessages(prev => [...prev, { role: 'user', text: userMsg, time: now }])
    setInputText('')
    setLoading(true)

    try {
      const response = await fetch(`${API_BASE}/api/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ message: userMsg })
      })

      if (response.status === 401) {
        handleLogout()
        return
      }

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

  // --- Rendering States ---

  // 1. Màn hình Auth (Đăng nhập / Đăng ký)
  if (!token) {
    return (
      <div style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        width: '100%',
        height: '100vh',
        background: 'linear-gradient(135deg, #111115 0%, #1a1a2e 100%)',
        color: '#fff'
      }}>
        <div className="glass-panel" style={{width: '400px', padding: '40px', display: 'flex', flexDirection: 'column', gap: '20px'}}>
          <div style={{textAlign: 'center', marginBottom: '10px'}}>
            <h2 style={{fontSize: '24px', fontWeight: 'bold', marginBottom: '8px'}}>
              <i className="fa-solid fa-hospital-user" style={{marginRight: '10px', color: '#4C84FF'}}></i>
              VLM Canxi Hospital
            </h2>
            <p style={{color: '#888', fontSize: '13px'}}>Hệ thống Autopilot UGV Đa năng</p>
          </div>

          {authError && (
            <div style={{
              color: authError.includes('thành công') ? '#4CAF50' : '#ff4d4d',
              background: authError.includes('thành công') ? 'rgba(76, 175, 80, 0.1)' : 'rgba(255, 77, 77, 0.1)',
              padding: '12px 16px',
              borderRadius: '8px',
              fontSize: '13px'
            }}>
              <i className={authError.includes('thành công') ? "fa-solid fa-circle-check" : "fa-solid fa-circle-exclamation"} style={{marginRight: '8px'}}></i>
              {authError}
            </div>
          )}

          <div style={{display: 'flex', flexDirection: 'column', gap: '8px'}}>
            <label style={{fontSize: '12px', color: '#aaa'}}>TÊN ĐĂNG NHẬP</label>
            <input
              type="text"
              style={{
                background: 'rgba(0,0,0,0.3)',
                border: '1px solid rgba(255,255,255,0.1)',
                borderRadius: '8px',
                padding: '12px 16px',
                color: '#fff',
                outline: 'none',
                fontSize: '14px'
              }}
              value={authUsername}
              onChange={(e) => setAuthUsername(e.target.value)}
              placeholder="Nhập tên đăng nhập..."
            />
          </div>

          <div style={{display: 'flex', flexDirection: 'column', gap: '8px'}}>
            <label style={{fontSize: '12px', color: '#aaa'}}>MẬT KHẨU</label>
            <input
              type="password"
              style={{
                background: 'rgba(0,0,0,0.3)',
                border: '1px solid rgba(255,255,255,0.1)',
                borderRadius: '8px',
                padding: '12px 16px',
                color: '#fff',
                outline: 'none',
                fontSize: '14px'
              }}
              value={authPassword}
              onChange={(e) => setAuthPassword(e.target.value)}
              placeholder="Nhập mật khẩu..."
              onKeyDown={(e) => e.key === 'Enter' && handleAuth()}
            />
          </div>

          <button
            onClick={handleAuth}
            disabled={loading}
            style={{
              background: '#4C84FF',
              color: '#fff',
              border: 'none',
              borderRadius: '8px',
              padding: '14px',
              fontWeight: 'bold',
              cursor: 'pointer',
              fontSize: '15px',
              marginTop: '10px',
              transition: '0.2s',
              display: 'flex',
              justifyContent: 'center',
              alignItems: 'center',
              gap: '8px'
            }}
          >
            {loading ? (
              <><i className="fa-solid fa-spinner fa-spin"></i> Đang xử lý...</>
            ) : (
              authMode === 'login' ? 'Đăng nhập' : 'Đăng ký tài khoản'
            )}
          </button>

          <div style={{textAlign: 'center', fontSize: '13px', color: '#aaa', marginTop: '10px'}}>
            {authMode === 'login' ? (
              <span>Chưa có tài khoản? <a href="#" onClick={(e) => { e.preventDefault(); setAuthMode('register'); setAuthError(''); }} style={{color: '#4C84FF', textDecoration: 'none'}}>Đăng ký ngay</a></span>
            ) : (
              <span>Đã có tài khoản? <a href="#" onClick={(e) => { e.preventDefault(); setAuthMode('login'); setAuthError(''); }} style={{color: '#4C84FF', textDecoration: 'none'}}>Đăng nhập ngay</a></span>
            )}
          </div>
        </div>
      </div>
    )
  }

  // 2. Màn hình Spawn Robot (Nếu chưa spawn trong Gazebo)
  if (!isSpawned) {
    return (
      <div style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        width: '100%',
        height: '100vh',
        background: 'linear-gradient(135deg, #111115 0%, #1a1a2e 100%)',
        color: '#fff'
      }}>
        <div className="glass-panel" style={{width: '500px', padding: '40px', display: 'flex', flexDirection: 'column', gap: '24px', textAlign: 'center'}}>
          <div>
            <h2 style={{fontSize: '26px', fontWeight: 'bold', marginBottom: '8px'}}>
              <i className="fa-solid fa-rocket" style={{marginRight: '12px', color: '#4CAF50'}}></i>
              Khởi tạo Robot UGV
            </h2>
            <p style={{color: '#aaa', fontSize: '14px'}}>Xin chào, <strong>{username}</strong>! Trạm điều khiển đã sẵn sàng.</p>
          </div>

          <div style={{
            background: 'rgba(255,255,255,0.03)',
            padding: '20px',
            borderRadius: '12px',
            fontSize: '14px',
            color: '#ccc',
            textAlign: 'left',
            display: 'flex',
            flexDirection: 'column',
            gap: '12px',
            border: '1px solid rgba(255,255,255,0.05)'
          }}>
            <div><i className="fa-solid fa-circle-info" style={{color: '#4C84FF', marginRight: '8px'}}></i> <strong>Bản đồ nạp sẵn:</strong> Hospital World</div>
            <div><i className="fa-solid fa-circle-info" style={{color: '#4C84FF', marginRight: '8px'}}></i> <strong>Tên thiết bị:</strong> smb_arl (1 Robot tối đa)</div>
            <div><i className="fa-solid fa-circle-info" style={{color: '#4C84FF', marginRight: '8px'}}></i> <strong>Hệ điều hành:</strong> ROS 2 Humble + Gazebo Sim</div>
          </div>

          {authError && (
            <div style={{color: '#ff4d4d', background: 'rgba(255, 77, 77, 0.1)', padding: '10px 15px', borderRadius: '8px', fontSize: '13px', textAlign: 'left'}}>
              {authError}
            </div>
          )}

          <button
            onClick={handleSpawn}
            disabled={spawning}
            style={{
              background: '#4CAF50',
              color: '#fff',
              border: 'none',
              borderRadius: '12px',
              padding: '16px',
              fontWeight: 'bold',
              cursor: 'pointer',
              fontSize: '16px',
              transition: '0.2s',
              display: 'flex',
              justifyContent: 'center',
              alignItems: 'center',
              gap: '10px',
              boxShadow: '0 0 20px rgba(76, 175, 80, 0.2)'
            }}
          >
            {spawning ? (
              <><i className="fa-solid fa-spinner fa-spin"></i> Đang nạp mô phỏng Gazebo...</>
            ) : (
              <><i className="fa-solid fa-plug"></i> Kích hoạt Robot & Bắt đầu vận hành</>
            )}
          </button>

          <div style={{marginTop: '10px'}}>
            <a href="#" onClick={(e) => { e.preventDefault(); handleLogout(); }} style={{color: '#aaa', fontSize: '13px', textDecoration: 'none'}}>
              <i className="fa-solid fa-right-from-bracket" style={{marginRight: '6px'}}></i> Đăng xuất
            </a>
          </div>
        </div>
      </div>
    )
  }

  // 3. Giao diện điều khiển chính Dashboard
  const perceptionStatus = robotStatus.perception || {}
  const plannerStatus = robotStatus.planner || {}
  const commandStatus = robotStatus.command || {}
  const safetyStatus = perceptionStatus.safety_status || 'clear'
  const safetyLabel = safetyStatus === 'blocked_ahead'
    ? 'Blocked ahead'
    : safetyStatus.charAt(0).toUpperCase() + safetyStatus.slice(1)
  const roadStatus = perceptionStatus.road_status || safetyStatus
  const freeSpaceLabel = perceptionStatus.free_space_confidence == null
    ? '-'
    : `${Math.round(Number(perceptionStatus.free_space_confidence) * 100)}%`
  const safeLineLabel = perceptionStatus.safe_line_x == null
    ? '-'
    : `${Number(perceptionStatus.safe_line_x).toFixed(0)} px`
  const steerLabel = perceptionStatus.steering_error == null
    ? '-'
    : Number(perceptionStatus.steering_error).toFixed(3)
  const cmdVelLabel = `${Number(commandStatus.linear_x || 0).toFixed(2)}, ${Number(commandStatus.angular_z || 0).toFixed(2)}`
  const blockedLabel = perceptionStatus.blocked_ahead
    ? 'road'
    : perceptionStatus.object_blocked_ahead
      ? 'object'
      : perceptionStatus.pointcloud_blocked_ahead
        ? 'pointcloud'
        : 'no'

  return (
    <>
      <img
        src={`${API_BASE}/stream/front?token=${encodeURIComponent(token)}`}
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
          <div
            className="status-item"
            style={{
              color: perceptionStatus.blocked_ahead ? '#ff4d4d' : '#4CAF50',
              fontSize: '12px'
            }}
          >
            <i className={perceptionStatus.blocked_ahead ? 'fa-solid fa-triangle-exclamation' : 'fa-solid fa-shield-halved'}></i>
            {safetyLabel} / {perceptionStatus.danger_count || 0} danger
          </div>
        </div>

        <div className="debug-panel glass-panel">
          <div className="debug-title">
            <i className="fa-solid fa-route"></i>
            Perception Debug
          </div>
          <div className="debug-row">
            <span>Detections</span>
            <strong>{perceptionStatus.detection_count || 0}</strong>
          </div>
          <div className="debug-row">
            <span>Danger</span>
            <strong>{perceptionStatus.danger_count || 0}</strong>
          </div>
          <div className="debug-row">
            <span>Free space</span>
            <strong>{freeSpaceLabel}</strong>
          </div>
          <div className="debug-row">
            <span>Safe line</span>
            <strong>{safeLineLabel}</strong>
          </div>
          <div className="debug-row">
            <span>Steer err</span>
            <strong>{steerLabel}</strong>
          </div>
          <div className="debug-row">
            <span>Blocked</span>
            <strong>{blockedLabel}</strong>
          </div>
          <div className="debug-row">
            <span>Road</span>
            <strong>{roadStatus}</strong>
          </div>
          <div className="debug-row">
            <span>Planner</span>
            <strong>{plannerStatus.reason || '-'}</strong>
          </div>
          <div className="debug-row">
            <span>cmd_vel</span>
            <strong>{cmdVelLabel}</strong>
          </div>
        </div>

        <div className="top-right glass-panel">
          <div className="status-item" style={{fontWeight: 'bold', color: '#4C84FF'}}>
            <i className="fa-solid fa-user"></i> {username}
          </div>
          <div className="status-item" style={{color: '#aaa', fontSize: '12px', cursor: 'pointer'}} onClick={handleLogout}>
            <i className="fa-solid fa-right-from-bracket"></i> Đăng xuất
          </div>
        </div>

        <div className="bottom-left glass-panel">
          <div className="minimap-header">
            <i className="fa-solid fa-layer-group"></i> Minimap (Global)
          </div>
          <img
            src={`${API_BASE}/stream/top?token=${encodeURIComponent(token)}`}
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
          {cmdStatus && (
            <div style={{ position: 'absolute', top: '-40px', right: '0', background: 'rgba(0,0,0,0.7)', padding: '5px 10px', borderRadius: '5px', color: '#fff', fontSize: '12px', whiteSpace: 'nowrap' }}>
              {cmdStatus}
            </div>
          )}
          <div className="action-btn" onClick={() => setShowCommandMenu(!showCommandMenu)}>
            <div className={`btn-circle glass-panel ${showCommandMenu ? 'active' : ''}`}>
              <i className="fa-solid fa-location-arrow"></i>
            </div>
            <span>Command</span>
          </div>

          {showCommandMenu && (
            <div className="glass-panel" style={{
              position: 'absolute',
              bottom: '80px',
              right: '0',
              width: '180px',
              padding: '10px',
              display: 'flex',
              flexDirection: 'column',
              gap: '8px',
              zIndex: 100
            }}>
              <div style={{fontSize: '12px', color: '#aaa', fontWeight: 'bold', paddingBottom: '5px', borderBottom: '1px solid rgba(255,255,255,0.1)'}}>
                SELECT ROOM
              </div>
              {['Reception', 'Ward A', 'Ward B', 'ICU', 'Pharmacy'].map(room => (
                <div
                  key={room}
                  onClick={() => handleCommandRoom(room)}
                  style={{
                    padding: '8px',
                    cursor: 'pointer',
                    borderRadius: '6px',
                    background: 'rgba(255,255,255,0.05)',
                    fontSize: '14px',
                    transition: '0.2s'
                  }}
                  onMouseEnter={(e) => e.target.style.background = 'rgba(76, 132, 255, 0.3)'}
                  onMouseLeave={(e) => e.target.style.background = 'rgba(255,255,255,0.05)'}
                >
                  <i className="fa-solid fa-door-open" style={{marginRight: '8px', color: '#4C84FF'}}></i>
                  {room}
                </div>
              ))}
            </div>
          )}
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

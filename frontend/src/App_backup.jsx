import { useEffect, useMemo, useState } from 'react'
import {
  Activity,
  ArrowUp,
  BookOpen,
  Bot,
  Check,
  Code2,
  Copy,
  LogOut,
  Menu,
  MessageSquare,
  Plus,
  Search,
  Settings,
  Shield,
  Sparkles,
  X,
  Zap,
  RefreshCw,
  Pencil,
  Trash2
} from 'lucide-react'

const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api'

function App() {
  const [token, setToken] = useState(localStorage.getItem('nexora_token') || '')
  const [user, setUser] = useState(null)

  const [authMode, setAuthMode] = useState('login')
  const [authForm, setAuthForm] = useState({
    username: '',
    email: '',
    password: '',
    first_name: ''
  })

  const [authError, setAuthError] = useState('')
  const [busy, setBusy] = useState(false)

  const [message, setMessage] = useState('')
  const [messages, setMessages] = useState([])
  const [conversationId, setConversationId] = useState(null)

  const [conversations, setConversations] = useState([])
  const [searchQuery, setSearchQuery] = useState('')

  const [usage, setUsage] = useState(null)
  const [plans, setPlans] = useState([])

  const [showPlans, setShowPlans] = useState(false)
  const [planBusy, setPlanBusy] = useState(false)

  const [mobileOpen, setMobileOpen] = useState(false)
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [notice, setNotice] = useState('')

  const [copiedId, setCopiedId] = useState(null)
  const [regenerating, setRegenerating] = useState(false)

  const [managingChat, setManagingChat] = useState(null)

  const headers = useMemo(() => ({
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Token ${token}` } : {})
  }), [token])

  const filteredConversations = useMemo(() => {
    const query = searchQuery.trim().toLowerCase()

    if (!query) return conversations

    return conversations.filter(chat =>
      chat.title.toLowerCase().includes(query)
    )
  }, [conversations, searchQuery])

  async function api(path, options = {}) {
    const response = await fetch(`${API}${path}`, {
      ...options,
      headers: {
        ...headers,
        ...(options.headers || {})
      }
    })

    const data = await response.json().catch(() => ({}))

    if (!response.ok) {
      const errorMessage =
        data.detail ||
        (typeof data === 'object'
          ? Object.values(data).flat().join(' ')
          : 'Something went wrong.')

      throw new Error(errorMessage || 'Something went wrong.')
    }

    return data
  }

  async function refreshConversations() {
    const chats = await api('/conversations/')
    setConversations(chats)
    return chats
  }

  async function loadWorkspace() {
    try {
      const [me, chats, use, planList] = await Promise.all([
        api('/auth/me/'),
        api('/conversations/'),
        api('/usage/'),
        api('/plans/')
      ])

      setUser(me)
      setConversations(chats)
      setUsage(use)
      setPlans(planList)
    } catch {
      localStorage.removeItem('nexora_token')
      setToken('')
      setUser(null)
    }
  }

  useEffect(() => {
    if (token) {
      loadWorkspace()
    }
  }, [token])

  async function submitAuth(e) {
    e.preventDefault()

    setBusy(true)
    setAuthError('')

    try {
      const path =
        authMode === 'register'
          ? '/auth/register/'
          : '/auth/login/'

      const body =
        authMode === 'register'
          ? authForm
          : {
            username: authForm.username || authForm.email,
            password: authForm.password
          }

      const response = await fetch(`${API}${path}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(body)
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          data.detail ||
          (typeof data === 'object'
            ? Object.values(data).flat().join(' ')
            : 'Authentication failed.')
        )
      }

      localStorage.setItem('nexora_token', data.token)

      setToken(data.token)
      setUser(data.user)

    } catch (err) {
      setAuthError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function copyMessage(content, id) {
    try {
      await navigator.clipboard.writeText(content)

      setCopiedId(id)

      setTimeout(() => {
        setCopiedId(null)
      }, 2000)

    } catch {
      setNotice('Could not copy this message.')
    }
  }

  async function sendMessage(e) {
    e?.preventDefault()

    const content = message.trim()

    if (!content || busy || regenerating) return

    setMessage('')
    setBusy(true)
    setNotice('')

    setMessages(prev => [
      ...prev,
      {
        role: 'user',
        content
      }
    ])

    try {
      const data = await api('/chat/', {
        method: 'POST',
        body: JSON.stringify({
          message: content,
          conversation_id: conversationId
        })
      })

      setConversationId(data.conversation_id)

      setMessages(prev => [
        ...prev,
        data.assistant_message
      ])

      if (data.usage) {
        setUsage({
          ...data.usage,
          plan: usage?.plan
        })
      }

      await refreshConversations()

    } catch (err) {
      setNotice(err.message)

      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: `I couldn't complete that request. ${err.message}`
        }
      ])

      try {
        setUsage(await api('/usage/'))
      } catch { }
    } finally {
      setBusy(false)
    }
  }

  async function regenerateResponse() {
    if (!conversationId || busy || regenerating) return

    setRegenerating(true)
    setNotice('')

    try {
      const data = await api('/chat/regenerate/', {
        method: 'POST',
        body: JSON.stringify({
          conversation_id: conversationId
        })
      })

      if (!data.assistant_message) {
        throw new Error(
          'The server did not return a regenerated response.'
        )
      }

      setMessages(prev =>
        prev.map(m =>
          m.id === data.assistant_message.id
            ? data.assistant_message
            : m
        )
      )

      if (data.usage) {
        setUsage({
          ...data.usage,
          plan: usage?.plan
        })
      }

      await refreshConversations()

      setNotice('Response regenerated successfully.')

    } catch (err) {
      setNotice(err.message)
    } finally {
      setRegenerating(false)
    }
  }

  async function openConversation(id) {
    try {
      const chat = await api(`/conversations/${id}/`)

      setConversationId(chat.id)
      setMessages(chat.messages || [])
      setNotice('')
      setMobileOpen(false)

    } catch (err) {
      setNotice(err.message)
    }
  }

  function newChat() {
    setConversationId(null)
    setMessages([])
    setNotice('')
    setMobileOpen(false)
  }

  async function renameConversation(chat) {
    const newTitle = window.prompt(
      'Enter a new conversation title:',
      chat.title
    )

    if (newTitle === null) return

    const trimmedTitle = newTitle.trim()

    if (!trimmedTitle) {
      setNotice('Conversation title cannot be empty.')
      return
    }

    if (trimmedTitle.length > 160) {
      setNotice('Conversation title cannot exceed 160 characters.')
      return
    }

    if (trimmedTitle === chat.title) return

    setManagingChat(chat.id)
    setNotice('')

    try {
      await api(`/conversations/${chat.id}/`, {
        method: 'PATCH',
        body: JSON.stringify({
          title: trimmedTitle
        })
      })

      await refreshConversations()

      setNotice('Conversation renamed successfully.')

    } catch (err) {
      setNotice(err.message)
    } finally {
      setManagingChat(null)
    }
  }

  async function deleteConversation(chat) {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${chat.title}"?\n\nThis will permanently delete the conversation and all its messages.`
    )

    if (!confirmed) return

    setManagingChat(chat.id)
    setNotice('')

    try {
      await api(`/conversations/${chat.id}/`, {
        method: 'DELETE'
      })

      if (conversationId === chat.id) {
        setConversationId(null)
        setMessages([])
      }

      await refreshConversations()

      setNotice('Conversation deleted successfully.')

    } catch (err) {
      setNotice(err.message)
    } finally {
      setManagingChat(null)
    }
  }

  async function upgradePlan(planCode) {
    setPlanBusy(true)
    setNotice('')

    try {
      const result = await api('/auth/upgrade-plan/', {
        method: 'POST',
        body: JSON.stringify({
          plan_code: planCode
        })
      })

      const updatedUsage = await api('/usage/')

      setUsage(updatedUsage)
      setShowPlans(false)
      setNotice(result.detail)

    } catch (err) {
      setNotice(err.message)
    } finally {
      setPlanBusy(false)
    }
  }

  async function logout() {
    try {
      await api('/auth/logout/', {
        method: 'POST'
      })
    } catch { }

    localStorage.removeItem('nexora_token')

    setToken('')
    setUser(null)
    setConversations([])
    setUsage(null)

    newChat()
  }

  if (!token || !user) {
    return (
      <div className="auth-shell">
        <div className="auth-glow" />

        <div className="auth-card">
          <Brand />

          <div className="eyebrow">
            YOUR INTELLIGENCE WORKSPACE
          </div>

          <h1>
            {authMode === 'login'
              ? 'Welcome back.'
              : 'Create your account.'}
          </h1>

          <p className="muted">
            {authMode === 'login'
              ? 'Sign in to continue to NEXORA AI.'
              : 'Start exploring your AI workspace.'}
          </p>

          <form onSubmit={submitAuth} className="auth-form">
            {authMode === 'register' && (
              <>
                <label>
                  Username
                  <input
                    required
                    value={authForm.username}
                    onChange={e => setAuthForm({
                      ...authForm,
                      username: e.target.value
                    })}
                  />
                </label>

                <label>
                  First name
                  <input
                    value={authForm.first_name}
                    onChange={e => setAuthForm({
                      ...authForm,
                      first_name: e.target.value
                    })}
                  />
                </label>

                <label>
                  Email
                  <input
                    type="email"
                    required
                    value={authForm.email}
                    onChange={e => setAuthForm({
                      ...authForm,
                      email: e.target.value
                    })}
                  />
                </label>
              </>
            )}

            {authMode === 'login' && (
              <label>
                Username or email
                <input
                  required
                  value={authForm.username}
                  onChange={e => setAuthForm({
                    ...authForm,
                    username: e.target.value
                  })}
                />
              </label>
            )}

            <label>
              Password
              <input
                type="password"
                minLength="8"
                required
                value={authForm.password}
                onChange={e => setAuthForm({
                  ...authForm,
                  password: e.target.value
                })}
              />
            </label>

            {authError && (
              <div className="error">
                {authError}
              </div>
            )}

            <button className="primary full" disabled={busy}>
              {busy
                ? 'Please wait…'
                : authMode === 'login'
                  ? 'Sign in'
                  : 'Create account'}
            </button>
          </form>

          <div className="auth-switch">
            {authMode === 'login'
              ? 'New to NEXORA?'
              : 'Already have an account?'}

            <button onClick={() => {
              setAuthMode(
                authMode === 'login'
                  ? 'register'
                  : 'login'
              )

              setAuthError('')
            }}>
              {authMode === 'login'
                ? 'Create account'
                : 'Sign in'}
            </button>
          </div>

          <p className="tiny muted">
            Local development build · Google sign-in and password recovery
            are planned for a later phase.
          </p>
        </div>
      </div>
    )
  }

  return (
    <div className={`app-shell ${sidebarCollapsed ? 'sidebar-collapsed' : ''}`}>
      <aside className={`sidebar ${mobileOpen ? 'open' : ''} ${sidebarCollapsed ? 'collapsed' : ''}`}>
        <div className="side-top">
          <Brand />

          <button
            className="icon-btn desktop-collapse"
            onClick={() => setSidebarCollapsed(prev => !prev)}
            title={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            <Menu size={18} />
          </button>

          <button
            className="icon-btn mobile-close"
            onClick={() => setMobileOpen(false)}
          >
            <X size={18} />
          </button>
        </div>

        <button
          className="new-chat"
          onClick={newChat}
          title="New conversation"
        >
          <Plus size={17} />
          New conversation
        </button>

        <div className="side-label">
          YOUR WORKSPACE
        </div>

        <nav className="nav-list">
          <button
            className="nav-item active"
            onClick={newChat}
            title="AI Chat"
          >
            <MessageSquare size={17} />
            AI Chat
          </button>
        </nav>

        <div className="side-label history-label">
          RECENT CONVERSATIONS
        </div>

        <div className="history-search">
          <Search size={15} />

          <input
            type="text"
            placeholder="Search conversations..."
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
          />

          {searchQuery && (
            <button
              className="search-clear"
              onClick={() => setSearchQuery('')}
              title="Clear search"
            >
              <X size={14} />
            </button>
          )}
        </div>

        <div className="history-list">
          {filteredConversations.map(chat => (
            <div
              key={chat.id}
              className={`history-item-wrap ${conversationId === chat.id ? 'selected' : ''
                }`}
            >
              <button
                className={`history-item ${conversationId === chat.id ? 'selected' : ''
                  }`}
                onClick={() => openConversation(chat.id)}
                title={chat.title}
              >
                <MessageSquare size={14} />

                <span>{chat.title}</span>
              </button>

              <div className="history-actions">
                <button
                  className="history-action-btn"
                  title="Rename conversation"
                  disabled={managingChat === chat.id}
                  onClick={() => renameConversation(chat)}
                >
                  <Pencil size={13} />
                </button>

                <button
                  className="history-action-btn delete-action"
                  title="Delete conversation"
                  disabled={managingChat === chat.id}
                  onClick={() => deleteConversation(chat)}
                >
                  <Trash2 size={13} />
                </button>
              </div>
            </div>
          ))}

          {filteredConversations.length === 0 && (
            <p className="tiny muted history-empty">
              {searchQuery
                ? 'No matching conversations found.'
                : 'Your conversations will appear here.'}
            </p>
          )}
        </div>

        <div className="side-bottom">
          {user.is_staff && (
            <a
              className="nav-item admin-link"
              title="Admin console"
              href={`${API.replace('/api', '')}/admin/`}
              target="_blank"
              rel="noreferrer"
            >
              <Shield size={17} />
              Admin console
            </a>
          )}

          <div className="profile-row">
            <div className="avatar">
              {(user.first_name || user.username || 'N')
                .slice(0, 1)
                .toUpperCase()}
            </div>

            <div className="profile-meta">
              <strong>
                {user.first_name || user.username}
              </strong>

              <span>{user.email}</span>
            </div>

            <button
              className="icon-btn"
              title="Sign out"
              onClick={logout}
            >
              <LogOut size={16} />
            </button>
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <button
            className="icon-btn mobile-menu"
            onClick={() => setMobileOpen(true)}
          >
            <Menu size={19} />
          </button>

          <div className="breadcrumb">
            Workspace <span>/</span> <strong>AI Chat</strong>
          </div>

          <div className="top-actions">
            <div className="usage-pill">
              <Zap size={14} />

              <span>
                {usage
                  ? `${usage.remaining} / ${usage.limit} messages left today`
                  : 'Loading usage…'}
              </span>
            </div>

            <button
              className="upgrade-btn"
              onClick={() => setShowPlans(true)}
            >
              Upgrade plan <Sparkles size={14} />
            </button>
          </div>
        </header>

        {showPlans && (
          <div style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0,0,0,0.8)',
            zIndex: 1000,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '20px',
            overflowY: 'auto'
          }}>
            <div style={{
              background: '#171827',
              border: '1px solid #343653',
              borderRadius: '18px',
              padding: '28px',
              width: '100%',
              maxWidth: '950px',
              color: 'white',
              maxHeight: '90vh',
              overflowY: 'auto'
            }}>
              <div style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center'
              }}>
                <div>
                  <h2>Choose your NEXORA plan</h2>

                  <p style={{ color: '#a5a6bd' }}>
                    Select the plan that suits your needs.
                  </p>
                </div>

                <button
                  onClick={() => setShowPlans(false)}
                  style={{
                    background: 'transparent',
                    color: 'white',
                    border: 'none',
                    fontSize: '25px',
                    cursor: 'pointer'
                  }}
                >
                  ×
                </button>
              </div>

              <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
                gap: '16px',
                marginTop: '24px'
              }}>
                {plans.map(plan => {
                  const currentPlan = usage?.plan === plan.name

                  return (
                    <div
                      key={plan.id}
                      style={{
                        background: '#202239',
                        border: currentPlan
                          ? '2px solid #8174ff'
                          : '1px solid #383b59',
                        borderRadius: '14px',
                        padding: '20px'
                      }}
                    >
                      <h3>{plan.name}</h3>

                      <h2 style={{ color: '#a99cff' }}>
                        KSh {Number(plan.price_kes).toLocaleString()}

                        <span style={{
                          fontSize: '12px',
                          color: '#aaa'
                        }}>
                          /month
                        </span>
                      </h2>

                      <p>
                        {plan.daily_message_limit} messages per day
                      </p>

                      <p style={{
                        color: '#aaa',
                        fontSize: '13px'
                      }}>
                        {plan.description}
                      </p>

                      <button
                        disabled={currentPlan || planBusy}
                        onClick={() => upgradePlan(plan.code)}
                        style={{
                          width: '100%',
                          padding: '11px',
                          borderRadius: '8px',
                          border: 'none',
                          background: currentPlan
                            ? '#41435b'
                            : '#7162ed',
                          color: 'white',
                          cursor: currentPlan || planBusy
                            ? 'not-allowed'
                            : 'pointer',
                          marginTop: '12px'
                        }}
                      >
                        {currentPlan
                          ? 'Current plan'
                          : planBusy
                            ? 'Please wait...'
                            : 'Select plan'}
                      </button>
                    </div>
                  )
                })}
              </div>

              <p style={{
                color: '#aaa',
                fontSize: '12px',
                marginTop: '20px'
              }}>
                Development mode: plan changes are simulated.
                No payment will be collected.
              </p>
            </div>
          </div>
        )}

        <section className="chat-area">
          {messages.length === 0 ? (
            <div className="welcome">
              <div className="orb">
                <div className="orb-core">
                  <Bot size={34} />
                </div>
              </div>

              <div className="eyebrow">
                NEXORA INTELLIGENCE
              </div>

              <h1>
                What can I help you <span>explore?</span>
              </h1>

              <p className="muted">
                Ask questions, develop ideas, understand complex topics
                or get help with your work.
              </p>

              <div className="prompt-grid">
                {[
                  [
                    'Explain a concept',
                    'Explain a difficult topic in simple, clear steps.'
                  ],
                  [
                    'Write some code',
                    'Help me build a clean React component.'
                  ],
                  [
                    'Research a topic',
                    'Help me understand an important technology trend.'
                  ],
                  [
                    'Study with me',
                    'Create revision questions for my next assessment.'
                  ]
                ].map(([title, text], i) => (
                  <button
                    className="prompt-card"
                    key={title}
                    onClick={() => setMessage(text)}
                  >
                    <span className="prompt-icon">
                      {[
                        <BookOpen key="book" />,
                        <Code2 key="code" />,
                        <Search key="search" />,
                        <Sparkles key="sparkles" />
                      ][i]}
                    </span>

                    <strong>{title}</strong>

                    <span>{text}</span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="message-list">
              {messages.map((m, i) => (
                <div
                  className={`message-row ${m.role}`}
                  key={m.id || i}
                >
                  <div className={`message-avatar ${m.role}`}>
                    {m.role === 'assistant'
                      ? <Bot size={17} />
                      : (user.first_name || user.username)
                        .slice(0, 1)
                        .toUpperCase()}
                  </div>

                  <div className="message-content">
                    <div className="message-author">
                      {m.role === 'assistant'
                        ? 'NEXORA AI'
                        : 'You'}
                    </div>

                    <div className="message-text">
                      {m.content}
                    </div>

                    {m.role === 'assistant' && (
                      <div style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '10px',
                        flexWrap: 'wrap',
                        marginTop: '10px'
                      }}>
                        <button
                          className="message-action"
                          onClick={() => copyMessage(
                            m.content,
                            m.id || i
                          )}
                          title="Copy response"
                        >
                          {copiedId === (m.id || i)
                            ? <><Check size={14} /> Copied</>
                            : <><Copy size={14} /> Copy</>}
                        </button>

                        {i === messages.length - 1 && (
                          <button
                            className="message-action"
                            onClick={regenerateResponse}
                            disabled={
                              busy ||
                              regenerating ||
                              !conversationId
                            }
                            title="Generate a different response"
                          >
                            <RefreshCw size={14} />

                            {regenerating
                              ? 'Regenerating…'
                              : 'Regenerate'}
                          </button>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              ))}

              {busy && (
                <div className="typing">
                  <span />
                  <span />
                  <span />
                  NEXORA is thinking…
                </div>
              )}
            </div>
          )}
        </section>

        <div className="composer-wrap">
          {notice && (
            <div className="notice">
              {notice}

              <button onClick={() => setNotice('')}>
                <X size={14} />
              </button>
            </div>
          )}

          {usage && usage.remaining <= 3 && (
            <div className="limit-note">
              You have {usage.remaining} messages remaining today on
              {' '}{usage.plan || 'your current plan'}.
            </div>
          )}

          <form
            className="composer"
            onSubmit={sendMessage}
          >
            <textarea
              value={message}
              onChange={e => setMessage(e.target.value)}
              placeholder="Message NEXORA AI…"
              rows="1"
              onKeyDown={e => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  sendMessage(e)
                }
              }}
            />

            <button
              className="send-btn"
              disabled={!message.trim() || busy || regenerating}
            >
              <ArrowUp size={19} />
            </button>
          </form>

          <div className="composer-foot">
            <span>
              <Activity size={12} /> Local AI workspace
            </span>

            <span>
              AI can make mistakes. Verify important information.
            </span>
          </div>
        </div>
      </main>
    </div>
  )
}

function Brand() {
  return (
    <div className="brand">
      <div className="brand-mark">N</div>

      <div>
        <strong>NEXORA</strong>
        <span>AI</span>
      </div>
    </div>
  )
}

export default App
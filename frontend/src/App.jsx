import { useState, useEffect, useRef } from 'react';
import {
  Play, Settings, Code, Terminal, Zap, CheckCircle, XCircle,
  Clock, Brain, Loader, ChevronRight, AlertCircle, ChevronDown,
  FileText, Eye, Copy, Check
} from 'lucide-react';
import './App.css';

function App() {
  const [mode, setMode] = useState('ui');
  const [request, setRequest] = useState('');
  const [provider, setProvider] = useState('mock');
  const [apiKey, setApiKey] = useState('');
  const [model, setModel] = useState('');
  const [executing, setExecuting] = useState(false);
  const [messages, setMessages] = useState([]);
  const [plan, setPlan] = useState([]);
  const [progress, setProgress] = useState({ completed: 0, total: 0 });
  const [providers, setProviders] = useState([]);
  const [showSettings, setShowSettings] = useState(false);
  const [expandedMessages, setExpandedMessages] = useState(new Set());
  const [copiedIndex, setCopiedIndex] = useState(null);
  const [conversationContext, setConversationContext] = useState(null);
  const wsRef = useRef(null);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    fetch('/api/providers')
      .then(res => res.json())
      .then(data => setProviders(data.providers))
      .catch(err => console.error('Error loading providers:', err));
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const addMessage = (type, data) => {
    setMessages(prev => [...prev, { type, data, timestamp: new Date() }]);
  };

  const toggleExpanded = (index) => {
    setExpandedMessages(prev => {
      const newSet = new Set(prev);
      if (newSet.has(index)) {
        newSet.delete(index);
      } else {
        newSet.add(index);
      }
      return newSet;
    });
  };

  const copyToClipboard = async (text, index) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedIndex(index);
      setTimeout(() => setCopiedIndex(null), 2000);
    } catch (err) {
      console.error('Failed to copy:', err);
    }
  };

  const executeRequest = () => {
    if (!request.trim() || executing) return;

    setExecuting(true);
    setMessages([]);
    setPlan([]);
    setProgress({ completed: 0, total: 0 });
    setExpandedMessages(new Set());

    const ws = new WebSocket(`ws://localhost:3001/ws/execute`);
    wsRef.current = ws;

    ws.onopen = () => {
      ws.send(JSON.stringify({
        request: request,
        provider: provider,
        api_key: apiKey || undefined,
        model: model || undefined,
        workspace: '/tmp/claude_code_workspace',
        max_iterations: 20
      }));

      addMessage('info', 'Connected to Claude Code...');
    };

    ws.onmessage = (event) => {
      const message = JSON.parse(event.data);

      switch (message.type) {
        case 'context':
          setConversationContext(message.data);
          addMessage('context', message.data);
          break;

        case 'start':
          addMessage('start', `Executing: ${message.data.request}`);
          break;

        case 'skills_detected':
          addMessage('skills', `Active skills: ${message.data.skills.join(', ')}`);
          break;

        case 'planning':
          addMessage('planning', 'Creating execution plan...');
          break;

        case 'plan_created':
          setPlan(message.data.steps);
          setProgress({ completed: 0, total: message.data.steps.length });
          addMessage('plan', {
            message: `Plan created with ${message.data.steps.length} steps`,
            steps: message.data.steps
          });
          break;

        case 'step_start':
          addMessage('step_start', message.data);
          break;

        case 'step_complete':
          addMessage('step_complete', message.data);
          setPlan(prev => prev.map(step =>
            step.id === message.data.id
              ? { ...step, completed: true, success: message.data.success }
              : step
          ));
          break;

        case 'plan_updated':
          addMessage('plan_update', `Added ${message.data.added_steps} steps to plan`);
          setPlan(prev => [...prev, ...message.data.new_steps]);
          setProgress(p => ({ ...p, total: p.total + message.data.added_steps }));
          break;

        case 'progress':
          setProgress({
            completed: message.data.completed,
            total: message.data.total
          });
          break;

        case 'complete':
          addMessage('complete', message.data);
          setExecuting(false);
          break;

        case 'error':
          addMessage('error', message.data);
          setExecuting(false);
          break;
      }
    };

    ws.onerror = () => {
      addMessage('error', { error: 'WebSocket error occurred' });
      setExecuting(false);
    };

    ws.onclose = () => setExecuting(false);
  };

  const stopExecution = () => {
    if (wsRef.current) wsRef.current.close();
    setExecuting(false);
    addMessage('info', 'Execution stopped');
  };

  const renderMessage = (msg, index) => {
    const { type, data } = msg;
    const isExpanded = expandedMessages.has(index);

    switch (type) {
      case 'context':
        return (
          <div key={index} className="message message-context">
            <Brain size={16} />
            <div>
              <div className="context-header">💾 Conversation Context</div>
              <div className="context-info">
                Turn {data.turn} • {data.messages} messages • ~{data.tokens} tokens
                {data.working_files && data.working_files.length > 0 && (
                  <div className="context-files">
                    Files: {data.working_files.slice(0, 3).join(', ')}
                    {data.working_files.length > 3 && ` +${data.working_files.length - 3} more`}
                  </div>
                )}
              </div>
            </div>
          </div>
        );

      case 'start':
        return (
          <div key={index} className="message message-start">
            <Zap size={16} />
            <span>{data}</span>
          </div>
        );

      case 'skills':
        return (
          <div key={index} className="message message-skills">
            <Brain size={16} />
            <span>{data}</span>
          </div>
        );

      case 'planning':
        return (
          <div key={index} className="message message-plan">
            <Code size={16} />
            <span>{data}</span>
          </div>
        );

      case 'plan':
        return (
          <div
            key={index}
            className={`message message-plan expandable ${isExpanded ? 'expanded' : ''}`}
            onClick={() => toggleExpanded(index)}
          >
            <Code size={16} />
            <div className="message-content">
              <div className="message-header">
                <span>{typeof data === 'string' ? data : data.message}</span>
                {isExpanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
              </div>
              {isExpanded && data.steps && (
                <div className="message-details" onClick={(e) => e.stopPropagation()}>
                  <div className="plan-details">
                    {data.steps.map(step => (
                      <div key={step.id} className="plan-detail-item">
                        <div className="plan-detail-header">
                          <span className="step-number">Step {step.id}</span>
                          <span className="step-tool">{step.tool}</span>
                        </div>
                        <div className="plan-detail-desc">{step.description}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        );

      case 'step_start':
        return (
          <div key={index} className="message message-step-start">
            <ChevronRight size={16} />
            <div>
              <div className="step-header">Step {data.id}: {data.description}</div>
              <div className="step-tool">Tool: {data.tool}</div>
            </div>
          </div>
        );

      case 'step_complete':
        const hasOutput = data.output && data.output.trim();
        const hasError = data.error;
        const hasFile = data.file && data.file.content;
        const canExpand = hasOutput || hasError || hasFile;

        return (
          <div
            key={index}
            className={`message message-step-complete ${data.success ? 'success' : 'error'} ${canExpand ? 'expandable' : ''} ${isExpanded ? 'expanded' : ''}`}
            onClick={() => canExpand && toggleExpanded(index)}
          >
            {data.success ? <CheckCircle size={16} /> : <XCircle size={16} />}
            <div className="message-content">
              <div className="message-header">
                <div className="step-status">
                  Step {data.id} {data.success ? 'completed' : 'failed'}
                </div>
                {canExpand && (
                  <div className="expand-icon">
                    {isExpanded ? <ChevronDown size={16} /> : <Eye size={16} />}
                  </div>
                )}
              </div>

              {/* Show file info as preview */}
              {!isExpanded && hasFile && (
                <div className="step-preview">
                  Created {data.file.path} ({data.file.size} bytes)
                </div>
              )}

              {/* Show output preview if no file */}
              {!isExpanded && !hasFile && hasOutput && (
                <div className="step-preview">
                  {data.output.substring(0, 80)}...
                </div>
              )}

              {isExpanded && (
                <div className="message-details" onClick={(e) => e.stopPropagation()}>
                  {/* Show file content first (most important) */}
                  {hasFile && (
                    <div className="file-container">
                      <div className="file-header">
                        <FileText size={14} />
                        <span>{data.file.path}</span>
                        <span className="file-size">({data.file.size} bytes)</span>
                        <button
                          className="copy-btn"
                          onClick={() => copyToClipboard(data.file.content, `file-${index}`)}
                        >
                          {copiedIndex === `file-${index}` ? <Check size={14} /> : <Copy size={14} />}
                        </button>
                      </div>
                      <pre className="code-block"><code>{data.file.content}</code></pre>
                    </div>
                  )}

                  {/* Show output only if there's additional info and no file */}
                  {hasOutput && !hasFile && (
                    <div className="output-container">
                      <div className="output-header">
                        <FileText size={14} />
                        <span>Output</span>
                        <button
                          className="copy-btn"
                          onClick={() => copyToClipboard(data.output, `output-${index}`)}
                        >
                          {copiedIndex === `output-${index}` ? <Check size={14} /> : <Copy size={14} />}
                        </button>
                      </div>
                      <pre className="step-output">{data.output}</pre>
                    </div>
                  )}

                  {hasError && (
                    <div className="error-container">
                      <div className="error-header">
                        <AlertCircle size={14} />
                        <span>Error</span>
                      </div>
                      <div className="step-error">{data.error}</div>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        );

      case 'plan_update':
        return (
          <div key={index} className="message message-update">
            <AlertCircle size={16} />
            <span>{data}</span>
          </div>
        );

      case 'complete':
        const hasFiles = data.files_created && data.files_created.length > 0;

        return (
          <div key={index} className={`message message-complete ${data.success ? 'success' : 'error'}`}>
            {data.success ? <CheckCircle size={16} /> : <XCircle size={16} />}
            <div className="completion-content">
              <div className="completion-header">
                <strong>{data.message}</strong>
                {data.total_steps && (
                  <span className="completion-stats">
                    ({data.completed_steps}/{data.total_steps} steps)
                  </span>
                )}
              </div>

              {hasFiles && (
                <div className="files-summary">
                  <div className="files-summary-header">
                    📁 Files Created ({data.files_created.length})
                  </div>
                  {data.files_created.map((file, fileIdx) => (
                    <div key={fileIdx} className="file-summary-item">
                      <div className="file-summary-header">
                        <FileText size={14} />
                        <span className="file-path">{file.path}</span>
                        <span className="file-size">({file.size} bytes)</span>
                        <button
                          className="copy-btn"
                          onClick={() => copyToClipboard(file.content, `final-${fileIdx}`)}
                        >
                          {copiedIndex === `final-${fileIdx}` ? <Check size={14} /> : <Copy size={14} />}
                        </button>
                      </div>
                      <pre className="code-block"><code>{file.content}</code></pre>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        );

      case 'error':
        return (
          <div key={index} className="message message-error">
            <XCircle size={16} />
            <span>Error: {data.error}</span>
          </div>
        );

      case 'info':
        return (
          <div key={index} className="message message-info">
            <Clock size={16} />
            <span>{data}</span>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="header-left">
          <Terminal className="logo" size={28} />
          <h1>Claude Code</h1>
          <span className="subtitle">AI Coding Assistant</span>
        </div>

        <div className="header-right">
          <div className="mode-toggle">
            <button
              className={mode === 'ui' ? 'active' : ''}
              onClick={() => setMode('ui')}
            >
              <Code size={16} />
              UI Mode
            </button>
            <button
              className={mode === 'terminal' ? 'active' : ''}
              onClick={() => setMode('terminal')}
            >
              <Terminal size={16} />
              Terminal Mode
            </button>
          </div>

          <button
            className="settings-btn"
            onClick={() => setShowSettings(!showSettings)}
          >
            <Settings size={20} />
          </button>
        </div>
      </header>

      {/* Settings Panel */}
      {showSettings && (
        <div className="settings-panel">
          <h3>Configuration</h3>

          <div className="form-group">
            <label>LLM Provider</label>
            <select value={provider} onChange={(e) => setProvider(e.target.value)}>
              {providers.map(p => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          </div>

          {provider !== 'mock' && (
            <>
              <div className="form-group">
                <label>API Key</label>
                <input
                  type="password"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  placeholder="Enter API key..."
                />
              </div>

              <div className="form-group">
                <label>Model (optional)</label>
                <input
                  type="text"
                  value={model}
                  onChange={(e) => setModel(e.target.value)}
                  placeholder="Leave blank for default"
                />
              </div>
            </>
          )}

          <div className="settings-info">
            <AlertCircle size={16} />
            <span>Provider: <strong>{provider}</strong></span>
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="main-content">
        {/* Left Sidebar - Plan */}
        <div className="sidebar">
          <div className="sidebar-header">
            <h3>Execution Plan</h3>
            {progress.total > 0 && (
              <span className="progress-badge">
                {progress.completed}/{progress.total}
              </span>
            )}
          </div>

          <div className="plan-list">
            {plan.length === 0 ? (
              <div className="empty-state">
                <Code size={32} />
                <p>No plan yet</p>
              </div>
            ) : (
              plan.map(step => (
                <div
                  key={step.id}
                  className={`plan-step ${step.completed ? 'completed' : ''} ${step.success === false ? 'failed' : ''}`}
                >
                  <div className="plan-step-icon">
                    {step.completed ? (
                      step.success ? <CheckCircle size={16} /> : <XCircle size={16} />
                    ) : (
                      <div className="step-number">{step.id}</div>
                    )}
                  </div>
                  <div className="plan-step-content">
                    <div className="plan-step-desc">{step.description}</div>
                    <div className="plan-step-tool">{step.tool}</div>
                  </div>
                </div>
              ))
            )}
          </div>

          {progress.total > 0 && (
            <div className="progress-bar-container">
              <div
                className="progress-bar"
                style={{ width: `${(progress.completed / progress.total) * 100}%` }}
              />
            </div>
          )}
        </div>

        {/* Main Area - Messages/Output */}
        <div className="main-area">
          <div className="output-container">
            {messages.length === 0 ? (
              <div className="welcome-state">
                <Terminal size={64} />
                <h2>Welcome to Claude Code</h2>
                <p>Enter a coding request below to get started</p>
                <div className="example-requests">
                  <button onClick={() => setRequest('create a fibonacci calculator')}>
                    Create fibonacci calculator
                  </button>
                  <button onClick={() => setRequest('build a web scraper')}>
                    Build web scraper
                  </button>
                  <button onClick={() => setRequest('generate unit tests')}>
                    Generate unit tests
                  </button>
                </div>
              </div>
            ) : (
              <div className="messages">
                {messages.map((msg, i) => renderMessage(msg, i))}
                <div ref={messagesEndRef} />
              </div>
            )}
          </div>

          {/* Input Area */}
          <div className="input-area">
            <textarea
              value={request}
              onChange={(e) => setRequest(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && e.ctrlKey && !executing) {
                  executeRequest();
                }
              }}
              placeholder="Describe what you want to build... (Ctrl+Enter to execute)"
              disabled={executing}
              rows={3}
            />

            <div className="input-actions">
              <div className="input-hint">
                Press Ctrl+Enter to execute • Click messages to expand
              </div>
              <button
                className={`execute-btn ${executing ? 'executing' : ''}`}
                onClick={executing ? stopExecution : executeRequest}
                disabled={!request.trim()}
              >
                {executing ? (
                  <>
                    <Loader className="spinning" size={20} />
                    Stop
                  </>
                ) : (
                  <>
                    <Play size={20} />
                    Execute
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
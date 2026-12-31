import React, { useState, useEffect, useRef } from 'react';
import {
  Sparkles,
  Send,
  Plus,
  Trash2,
  Bot,
  User,
  Wrench,
  AlertCircle,
  Loader2,
  ChevronRight,
  BookOpen,
  MessageSquare,
  Menu,
  Cpu,
} from 'lucide-react';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { ConfirmationDialog } from '../components/ui/Modal';
import BotanicalImage from '../components/ui/BotanicalImage';
import HerbDrawer from '../components/herbs/HerbDrawer';
import {
  getChatStatus,
  getChatSessions,
  createChatSession,
  getChatSessionById,
  deleteChatSession,
  sendMessageToSession,
} from '../services/chat';
import { searchHerbsFast } from '../services/herbs';

const SUGGESTED_QUESTIONS = [
  'Explain the difference between the 40 AI-identifiable plants and the 60 catalog species.',
  'How should I care for Tulsi and prevent fungal leaf spot in humid weather?',
  'What are the botanical characteristics and growing precautions for Ashwagandha?',
  'Compare Aloe Vera and Amla botanical attributes side by side.',
];

export default function AssistantPage() {
  const [sessions, setSessions] = useState([]);
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [initialLoading, setInitialLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const [aiStatus, setAiStatus] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(
    typeof window !== 'undefined' ? window.innerWidth >= 1024 : true
  );
  const [selectedProvider, setSelectedProvider] = useState('auto');

  // Confirmation dialog states
  const [sessionToDelete, setSessionToDelete] = useState(null);
  const [confirmClearOpen, setConfirmClearOpen] = useState(false);

  // Herb detail drawer
  const [drawerHerb, setDrawerHerb] = useState(null);
  const [drawerOpen, setDrawerOpen] = useState(false);

  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, sending]);

  useEffect(() => {
    const init = async () => {
      try {
        const [statusData, sessionsData] = await Promise.all([
          getChatStatus().catch(() => null),
          getChatSessions(),
        ]);
        setAiStatus(statusData);
        setSessions(sessionsData.items || []);

        if (sessionsData.items && sessionsData.items.length > 0) {
          await loadSession(sessionsData.items[0].id);
        } else {
          const newSession = await createChatSession('New Botanical Consultation');
          setSessions([newSession]);
          setCurrentSessionId(newSession.id);
          setMessages([]);
        }
      } catch (err) {
        console.error('Failed to initialize assistant:', err);
        setError('Could not connect to the botanical assistant service.');
      } finally {
        setInitialLoading(false);
      }
    };
    init();
  }, []);

  const loadSession = async (sessionId) => {
    setLoading(true);
    setCurrentSessionId(sessionId);
    setError('');
    if (typeof window !== 'undefined' && window.innerWidth < 1024) {
      setSidebarOpen(false);
    }
    try {
      const sessionData = await getChatSessionById(sessionId);
      setMessages(sessionData.messages || []);
    } catch (err) {
      console.error('Failed to load session:', err);
      setError('Failed to load conversation history.');
    } finally {
      setLoading(false);
    }
  };

  const handleNewSession = async () => {
    setError('');
    try {
      const newSession = await createChatSession('New Botanical Consultation');
      setSessions((prev) => [newSession, ...prev]);
      setCurrentSessionId(newSession.id);
      setMessages([]);
    } catch {
      setError('Failed to start a new consultation session.');
    }
  };

  const handleConfirmDeleteSession = async () => {
    if (!sessionToDelete) return;
    const sessionId = sessionToDelete;
    setSessionToDelete(null);

    try {
      await deleteChatSession(sessionId);
      const remaining = sessions.filter((s) => s.id !== sessionId);
      setSessions(remaining);

      if (currentSessionId === sessionId) {
        if (remaining.length > 0) {
          loadSession(remaining[0].id);
        } else {
          handleNewSession();
        }
      }
    } catch {
      setError('Failed to delete consultation session.');
    }
  };

  const handleConfirmClearSession = async () => {
    if (!currentSessionId) return;
    setConfirmClearOpen(false);
    try {
      await deleteChatSession(currentSessionId);
      const remaining = sessions.filter((s) => s.id !== currentSessionId);
      const newSession = await createChatSession('New Botanical Consultation');
      setSessions([newSession, ...remaining]);
      setCurrentSessionId(newSession.id);
      setMessages([]);
    } catch {
      setError('Failed to clear conversation.');
    }
  };

  const handleSendMessage = async (contentToSend) => {
    const text = (contentToSend || inputMessage).trim();
    if (!text || sending || !currentSessionId) return;

    setInputMessage('');
    setSending(true);
    setError('');

    const tempUserMsg = {
      id: `temp-${Date.now()}`,
      sender: 'user',
      content: text,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMsg]);

    try {
      const assistantReply = await sendMessageToSession(
        currentSessionId,
        text,
        selectedProvider !== 'auto' ? selectedProvider : null
      );
      setMessages((prev) => [...prev.filter((m) => m.id !== tempUserMsg.id), tempUserMsg, assistantReply]);

      setSessions((prev) =>
        prev.map((s) => {
          if (s.id === currentSessionId && s.title === 'New Botanical Consultation') {
            return { ...s, title: text.slice(0, 36) + (text.length > 36 ? '...' : '') };
          }
          return s;
        })
      );
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to receive assistant response. Please try again.');
      setMessages((prev) => prev.filter((m) => m.id !== tempUserMsg.id));
      setInputMessage(text);
    } finally {
      setSending(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleOpenHerbSearch = async (herbName) => {
    try {
      const clean = herbName.replace(/[*_#:]/g, '').trim();
      const results = await searchHerbsFast(clean, 1);
      if (results && results.length > 0) {
        setDrawerHerb(results[0]);
        setDrawerOpen(true);
      }
    } catch (err) {
      console.error('Failed to open herb drawer:', err);
    }
  };

  const formatMessageText = (text) => {
    const lines = text.split('\n');
    return lines.map((line, idx) => {
      if (line.startsWith('### ')) {
        const titleText = line.replace('### ', '');
        const herbMatch = line.match(/\*\*([^*]+)\*\*/);
        const herbName = herbMatch ? herbMatch[1] : null;

        return (
          <div
            key={idx}
            className="flex flex-wrap items-center justify-between gap-2 mt-2 mb-1.5 pb-1.5 border-b border-[#174C35]/10 dark:border-botanical-700"
          >
            <h4 className="font-serif font-bold text-base text-[#174C35] dark:text-white">
              {titleText.replace(/\*\*/g, '')}
            </h4>
            {herbName && !herbName.toLowerCase().includes('comparison') && (
              <button
                type="button"
                onClick={() => handleOpenHerbSearch(herbName)}
                className="inline-flex items-center gap-1 text-[11px] font-sans font-semibold text-[#174C35] bg-[#EDF5EF] hover:bg-[#DCECE0] px-2.5 py-0.5 rounded-full border border-[#A8CDB4]/60 transition cursor-pointer"
                title={`Open complete botanical profile for ${herbName}`}
              >
                <BookOpen className="w-3 h-3 text-[#27834A]" />
                <span>View {herbName} Profile</span>
              </button>
            )}
          </div>
        );
      }
      if (line.startsWith('> ')) {
        return (
          <blockquote
            key={idx}
            className="border-l-2 border-[#27834A] pl-3 py-1.5 my-1.5 text-xs text-[#193529]/85 dark:text-sage-200 bg-[#EDF5EF]/70 dark:bg-botanical-900/50 rounded-r-xl italic"
          >
            {line.replace('> ', '')}
          </blockquote>
        );
      }
      if (line.startsWith('- ')) {
        const rawContent = line.replace('- ', '');
        const boldMatch = rawContent.match(/^\*\*([^*]+)\*\*:?(.*)$/);
        const label = boldMatch ? boldMatch[1].replace(/:$/, '') : '';
        return (
          <li key={idx} className="text-xs text-[#193529]/90 dark:text-sage-200 ml-4 list-disc my-1 leading-relaxed">
            {boldMatch ? (
              <>
                <strong className="text-[#174C35] dark:text-white font-semibold">{label}: </strong>
                <span>{boldMatch[2].trim()}</span>
              </>
            ) : (
              rawContent
            )}
          </li>
        );
      }
      if (line.startsWith('*Educational Advisory:') || line.includes('Educational Advisory:')) {
        return (
          <div
            key={idx}
            className="mt-3 p-3 bg-amber-50/90 dark:bg-amber-950/40 border border-amber-200/80 dark:border-amber-800/50 rounded-xl text-[11px] text-amber-950 dark:text-amber-100 leading-relaxed"
          >
            {line}
          </div>
        );
      }
      if (line.trim() === '---') {
        return <hr key={idx} className="my-2 border-[#174C35]/10 dark:border-botanical-800" />;
      }
      return line.trim() ? (
        <p key={idx} className="text-xs text-[#193529]/90 dark:text-sage-100 leading-relaxed mb-1.5">
          {line}
        </p>
      ) : (
        <div key={idx} className="h-1" />
      );
    });
  };

  return (
    <div className="min-h-[540px] h-[calc(100vh-175px)] flex flex-col space-y-3">
      {/* Top Banner & Provider Selection */}
      <Card className="flex flex-wrap items-center justify-between gap-3 px-4 sm:px-5 py-3">
        <div className="flex items-center gap-3 min-w-0">
          <button
            onClick={() => setSidebarOpen((v) => !v)}
            className="p-2 rounded-xl hover:bg-[#EDF5EF] dark:hover:bg-botanical-900 text-[#174C35] dark:text-white lg:hidden"
            title="Toggle Consultations"
            aria-label="Toggle Consultations"
          >
            <Menu className="w-5 h-5" />
          </button>
          <div className="flex items-center gap-2.5 min-w-0">
            <span className="p-2.5 bg-gradient-to-br from-[#174C35] to-[#27834A] text-white rounded-xl shadow-sm flex-shrink-0">
              <Bot className="w-5 h-5 text-[#A8CDB4]" />
            </span>
            <div className="min-w-0">
              <h2 className="font-serif font-bold text-base text-[#174C35] dark:text-white truncate">
                Botanical Knowledge Assistant
              </h2>
              <p className="text-[11px] text-[#718477] dark:text-sage-300 truncate">
                Plant care, health troubleshooting, cultivation & verified catalog intelligence
              </p>
            </div>
          </div>
        </div>

        {/* Provider Selector and Actions */}
        <div className="flex items-center gap-2 flex-wrap">
          <div className="flex items-center gap-1.5 bg-[#EDF5EF]/85 dark:bg-botanical-900/70 border border-[#A8CDB4]/60 dark:border-botanical-700 rounded-xl px-3 py-1.5 text-xs text-[#193529] dark:text-sage-200">
            <Cpu className="w-3.5 h-3.5 text-[#27834A]" />
            <span className="font-medium hidden sm:inline">Engine:</span>
              <select
                value={selectedProvider}
                onChange={(e) => setSelectedProvider(e.target.value)}
                aria-label="Select AI provider"
                className="bg-transparent font-bold text-[#174C35] dark:text-white focus:outline-none cursor-pointer"
              >
                <option value="auto">
                  Auto ({aiStatus?.active_provider === 'gemini' ? 'Gemini Free-Tier' : aiStatus?.active_provider === 'ollama' ? 'Ollama Local' : 'Local RAG'})
                </option>
                <option value="gemini" disabled={!aiStatus?.gemini_available}>
                  Google Gemini {aiStatus?.gemini_available ? '✓ Free Quota' : '(Quota/Key Off)'}
                </option>
                <option value="ollama" disabled={!aiStatus?.ollama_available}>
                  Local Ollama {aiStatus?.ollama_available ? '✓' : '(Offline)'}
                </option>
                <option value="fallback">Local RAG &amp; Verified DB</option>
              </select>
            </div>
            {aiStatus?.gemini_quota?.key_configured && (
              <span
                className="hidden md:inline-flex items-center gap-1 px-2.5 py-1 rounded-xl text-[11px] font-semibold bg-white/80 dark:bg-botanical-900/70 border border-[#A8CDB4]/50 text-[#174C35] dark:text-[#A8CDB4]"
                title="Free-tier Gemini daily quota consumption"
              >
                Quota: {aiStatus.gemini_quota.requests_today}/{aiStatus.gemini_quota.daily_limit} RPD
              </span>
            )}

          <Button
            variant="outline"
            size="sm"
            icon={Trash2}
            onClick={() => setConfirmClearOpen(true)}
            className="text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/50 border-rose-200/70"
            title="Clear Conversation"
          >
            Clear
          </Button>
        </div>
      </Card>

      {/* Main Container: Sidebar + Chat Area */}
      <div className="flex-1 flex gap-4 overflow-hidden relative">
        {/* Left Sidebar: Sessions List */}
        <Card
          className={`${
            sidebarOpen ? 'flex w-72 sm:w-80 absolute lg:relative inset-y-0 left-0 z-20' : 'hidden lg:flex lg:w-72'
          } flex-col p-3.5 transition-all`}
        >
          <Button
            variant="primary"
            icon={Plus}
            onClick={handleNewSession}
            className="w-full mb-3.5"
            size="sm"
          >
            New Consultation
          </Button>

          <div className="text-[11px] font-bold text-[#718477] dark:text-sage-400 uppercase tracking-wider px-2 mb-2">
            Consultation History
          </div>

          <div className="flex-1 overflow-y-auto botanical-scroll space-y-1 pr-1">
            {sessions.map((s) => (
              <div
                key={s.id}
                onClick={() => loadSession(s.id)}
                className={`group flex items-center justify-between p-2.5 rounded-xl cursor-pointer text-xs transition-all ${
                  currentSessionId === s.id
                    ? 'bg-[#EDF5EF] dark:bg-botanical-900 text-[#174C35] dark:text-white font-bold border border-[#A8CDB4]/70 dark:border-botanical-700 shadow-xs'
                    : 'text-[#193529]/80 dark:text-sage-200 hover:bg-white/60 dark:hover:bg-botanical-900/40 border border-transparent'
                }`}
              >
                <div className="flex items-center gap-2 truncate">
                  <MessageSquare
                    className={`w-3.5 h-3.5 shrink-0 ${
                      currentSessionId === s.id ? 'text-[#27834A]' : 'text-[#718477]'
                    }`}
                  />
                  <span className="truncate">{s.title}</span>
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    setSessionToDelete(s.id);
                  }}
                  className="opacity-75 lg:opacity-0 lg:group-hover:opacity-100 text-[#718477] hover:text-rose-600 p-1 rounded-lg transition"
                  title="Delete consultation"
                  aria-label="Delete consultation"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        </Card>

        {/* Right Area: Messages + Input Bar */}
        <Card variant="elevated" className="flex-1 flex flex-col overflow-hidden">
          <div className="flex-1 overflow-y-auto botanical-scroll p-4 sm:p-6 space-y-4">
            {initialLoading || loading ? (
              <div className="h-full flex items-center justify-center">
                <div className="flex flex-col items-center gap-2.5 text-[#718477] text-xs font-medium">
                  <Loader2 className="w-7 h-7 animate-spin text-[#27834A]" />
                  <span>Loading botanical consultation...</span>
                </div>
              </div>
            ) : messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center p-4 sm:p-6 space-y-5">
                <div className="flex items-center gap-2">
                  <div className="w-14 h-14 rounded-2xl overflow-hidden border-2 border-white shadow-botanical">
                    <BotanicalImage commonName="Mint" className="w-full h-full" />
                  </div>
                  <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-[#174C35] to-[#27834A] text-white flex items-center justify-center shadow-glow-emerald -mx-2 z-10">
                    <Sparkles className="w-7 h-7 text-[#A8CDB4]" />
                  </div>
                  <div className="w-14 h-14 rounded-2xl overflow-hidden border-2 border-white shadow-botanical">
                    <BotanicalImage commonName="Brahmi" className="w-full h-full" />
                  </div>
                </div>

                <div className="max-w-md space-y-1.5">
                  <h3 className="font-serif font-bold text-xl text-[#174C35] dark:text-white">
                    Botanical Research & Care Chat
                  </h3>
                  <p className="text-xs sm:text-sm text-[#718477] dark:text-sage-300 leading-relaxed">
                    Ask about plant taxonomy, garden care schedules, plant diseases, or safety precautions across our 60 medicinal species.
                  </p>
                </div>

                <div className="w-full max-w-xl grid grid-cols-1 sm:grid-cols-2 gap-2.5 pt-1">
                  {SUGGESTED_QUESTIONS.map((q, idx) => (
                    <button
                      key={idx}
                      onClick={() => handleSendMessage(q)}
                      className="p-3.5 text-left rounded-2xl glass-surface hover:border-[#329B68] hover:bg-white/90 dark:hover:bg-botanical-900/70 text-xs font-medium text-[#193529] dark:text-sage-100 transition flex items-center justify-between group"
                    >
                      <span className="line-clamp-2">{q}</span>
                      <ChevronRight className="w-4 h-4 text-[#A8CDB4] group-hover:text-[#27834A] shrink-0 ml-2 transition-transform group-hover:translate-x-0.5" />
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m) => (
                <div
                  key={m.id}
                  className={`flex gap-3 ${m.sender === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  {m.sender !== 'user' && (
                    <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-[#174C35] to-[#27834A] text-[#A8CDB4] flex items-center justify-center shrink-0 shadow-sm">
                      <Bot className="w-4 h-4" />
                    </div>
                  )}

                  <div
                    className={`max-w-2xl rounded-2xl p-4 text-xs shadow-subtle ${
                      m.sender === 'user'
                        ? 'bg-gradient-to-br from-[#174C35] to-[#27834A] text-white rounded-tr-xs'
                        : 'glass-surface text-[#193529] dark:text-botanical-50 rounded-tl-xs'
                    }`}
                  >
                    {m.tool_invocations && m.tool_invocations.length > 0 && (
                      <div className="mb-2.5 pb-2 border-b border-[#174C35]/10 dark:border-botanical-700 flex flex-wrap gap-1.5">
                        {m.tool_invocations.map((t, idx) => (
                          <span
                            key={idx}
                            className="inline-flex items-center gap-1 text-[10px] font-mono px-2 py-0.5 rounded-full bg-[#EDF5EF] dark:bg-botanical-900 text-[#174C35] dark:text-[#A8CDB4] border border-[#A8CDB4]/50"
                          >
                            <Wrench className="w-2.5 h-2.5 text-[#27834A]" />
                            {t.tool} ({t.args?.common_name || t.args?.query || 'ok'})
                          </span>
                        ))}
                      </div>
                    )}

                    <div>{m.sender === 'user' ? m.content : formatMessageText(m.content)}</div>

                    {m.sender !== 'user' && Array.isArray(m.citations) && m.citations.length > 0 && (
                      <div className="mt-2.5 pt-2 border-t border-[#174C35]/10 dark:border-botanical-700 space-y-1.5">
                        <p className="text-[10px] font-bold uppercase tracking-wider text-[#27834A] dark:text-[#A8CDB4]">
                          Verified FloraCure Sources ({m.citations.length})
                        </p>
                        <div className="grid grid-cols-1 gap-1.5">
                          {m.citations.map((cit, cIdx) => (
                            <div
                              key={cIdx}
                              className="p-2 rounded-xl bg-white/75 dark:bg-botanical-900/60 border border-[#A8CDB4]/50 text-[11px]"
                            >
                              <div className="flex items-center justify-between gap-2">
                                <span className="font-bold text-[#174C35] dark:text-white truncate">
                                  {cit.title}
                                </span>
                                <span className="font-mono text-[10px] text-[#27834A] shrink-0">
                                  [{cit.citation_id}]
                                </span>
                              </div>
                              <p className="text-[10px] text-[#718477] dark:text-sage-300 mt-0.5 line-clamp-2">
                                {cit.excerpt}
                              </p>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    <div
                      className={`text-[10px] mt-2 flex items-center justify-between gap-2 ${
                        m.sender === 'user' ? 'text-[#EDF5EF]/75 justify-end' : 'text-[#718477] dark:text-sage-400'
                      }`}
                    >
                      {m.sender !== 'user' && m.provider_used && (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-[#EDF5EF] dark:bg-botanical-900 text-[#174C35] dark:text-[#A8CDB4] font-semibold border border-[#A8CDB4]/40">
                          Engine: {m.provider_used === 'gemini' ? 'Gemini (Free-Tier)' : m.provider_used === 'ollama' ? 'Ollama Local' : m.provider_used === 'rag' || m.provider_used === 'rag_insufficient_evidence' ? 'Local RAG' : m.provider_used}
                        </span>
                      )}
                      <span>
                        {new Date(m.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </span>
                    </div>
                  </div>

                  {m.sender === 'user' && (
                    <div className="w-8 h-8 rounded-xl bg-[#EDF5EF] dark:bg-botanical-800 text-[#174C35] dark:text-white border border-[#A8CDB4]/60 flex items-center justify-center shrink-0">
                      <User className="w-4 h-4" />
                    </div>
                  )}
                </div>
              ))
            )}

            {sending && (
              <div className="flex gap-3 justify-start">
                <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-[#174C35] to-[#27834A] text-[#A8CDB4] flex items-center justify-center shrink-0">
                  <Bot className="w-4 h-4" />
                </div>
                <div className="glass-surface rounded-2xl rounded-tl-xs p-4 flex items-center gap-2.5 text-[#718477] dark:text-sage-300 text-xs">
                  <Loader2 className="w-4 h-4 animate-spin text-[#27834A]" />
                  <span>Consulting verified botanical knowledge...</span>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {error && (
            <div className="mx-4 mb-2 p-3 bg-rose-50/90 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs rounded-xl flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* Sticky Bottom Input Bar */}
          <div className="p-3.5 bg-[#EDF5EF]/60 dark:bg-botanical-950/60 border-t border-[#174C35]/10 dark:border-botanical-800/60">
            <div className="flex gap-2.5">
              <textarea
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask about a medicinal herb, plant health symptoms, watering, or safety precautions..."
                rows={1}
                className="flex-1 text-xs sm:text-sm rounded-xl px-4 py-2.5 border border-[#A8CDB4]/70 dark:border-botanical-700 bg-white/85 dark:bg-botanical-950/80 text-[#193529] dark:text-white focus:outline-none focus:ring-2 focus:ring-[#329B68]/35 focus:border-[#27834A] transition resize-none max-h-32"
              />
              <Button
                variant="primary"
                onClick={() => handleSendMessage()}
                disabled={sending || !inputMessage.trim()}
                className="px-4"
                aria-label="Send message"
              >
                {sending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              </Button>
            </div>
            <p className="text-[10px] text-[#718477] dark:text-sage-400 mt-1.5 text-center">
              Botanical & horticultural assistant. Press Enter to send, Shift+Enter for new line.
            </p>
          </div>
        </Card>
      </div>

      <ConfirmationDialog
        isOpen={Boolean(sessionToDelete)}
        onClose={() => setSessionToDelete(null)}
        onConfirm={handleConfirmDeleteSession}
        title="Delete Consultation?"
        message="This will permanently delete the selected consultation and its saved messages."
        confirmText="Delete"
        danger
      />

      <ConfirmationDialog
        isOpen={confirmClearOpen}
        onClose={() => setConfirmClearOpen(false)}
        onConfirm={handleConfirmClearSession}
        title="Clear Current Consultation?"
        message="Clear all messages in this consultation and start a fresh botanical thread?"
        confirmText="Clear Chat"
        danger
      />

      <HerbDrawer
        herb={drawerHerb}
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
      />
    </div>
  );
}

"use client";

import React, { useState, useEffect, useRef } from "react";
import { 
  Heart, Calendar, Compass, User, Brain, 
  Send, RefreshCw, Plus, CheckCircle2, AlertTriangle, 
  Moon, Sun, ShieldAlert, Sparkles, BookOpen, 
  Activity, Award, Lock, LogOut, CheckSquare,
  BellRing, Clock, Zap, Eye
} from "lucide-react";

// API Server Address
const API_BASE = "http://localhost:8000/api/v1";

interface Child {
  id: string;
  name: string;
  date_of_birth: string;
  gender: string;
  allergy_profile: string;
}

interface ChatSession {
  id: string;
  title: string;
}

interface ChatMessage {
  id: string;
  sender_role: "parent" | "agent";
  content: string;
  agent_metadata?: {
    invoked_agents?: string[];
  };
  created_at: string;
}

interface GrowthMetric {
  id: string;
  height_cm: number;
  weight_kg: number;
  recorded_date: string;
}

interface HealthRecord {
  id: string;
  record_type: string;
  data: {
    symptoms?: string;
    temperature?: string;
    duration?: string;
    medication?: string;
    dosage?: string;
    frequency?: string;
  };
  recorded_at: string;
}

interface PlannerItem {
  id: string;
  activity_name: string;
  time_slot: string;
  completed: boolean;
}

interface SleepLog {
  id: string;
  sleep_start: string;
  sleep_end: string;
  duration_hours: number;
  quality: string | null;
  notes: string | null;
  logged_at: string;
}

interface AuraAlert {
  id: string;
  alert_type: string;
  severity: string;
  title: string;
  message: string;
  is_read: boolean;
  generated_at: string;
}

export default function AuraApp() {
  // App States
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<any>(null);
  const [children, setChildren] = useState<Child[]>([]);
  const [activeChild, setActiveChild] = useState<Child | null>(null);
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSession, setActiveSession] = useState<ChatSession | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputText, setInputText] = useState("");
  
  // Dashboard Metrics States
  const [growthLogs, setGrowthLogs] = useState<GrowthMetric[]>([]);
  const [healthLogs, setHealthLogs] = useState<HealthRecord[]>([]);
  const [plannerItems, setPlannerItems] = useState<PlannerItem[]>([]);
  
  // Modals / Input Forms States
  const [isDarkMode, setIsDarkMode] = useState(true);
  const [authEmail, setAuthEmail] = useState("parent@aura.ai");
  const [authPassword, setAuthPassword] = useState("parent123");
  const [authName, setAuthName] = useState("Alice Johnson");
  const [isSignup, setIsSignup] = useState(false);
  const [authError, setAuthError] = useState("");
  
  // New entry forms
  const [newSymptom, setNewSymptom] = useState("");
  const [newTemp, setNewTemp] = useState("");
  const [newHeight, setNewHeight] = useState("");
  const [newWeight, setNewWeight] = useState("");
  const [newActivity, setNewActivity] = useState("");
  const [newTimeSlot, setNewTimeSlot] = useState("10:00 AM");
  
  // Sleep tracker states
  const [sleepLogs, setSleepLogs] = useState<SleepLog[]>([]);
  const [sleepBedtime, setSleepBedtime] = useState("21:00");
  const [sleepWakeTime, setSleepWakeTime] = useState("06:30");
  const [sleepQuality, setSleepQuality] = useState("good");
  const [sleepNotes, setSleepNotes] = useState("");
  
  // Alerts states
  const [alerts, setAlerts] = useState<AuraAlert[]>([]);
  const [showAlerts, setShowAlerts] = useState(false);
  const [scanLoading, setScanLoading] = useState(false);
  
  // Agent Workflow Execution Stream State
  const [executionState, setExecutionState] = useState<{
    stage: "idle" | "planning" | "routing" | "consolidation" | "completed" | "error";
    invokedAgents: string[];
    activeAgent: string | null;
    logs: string[];
    streamingText: string;
  }>({
    stage: "idle",
    invokedAgents: [],
    activeAgent: null,
    logs: [],
    streamingText: "",
  });

  const chatEndRef = useRef<HTMLDivElement>(null);

  // Sync dark mode class
  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add("dark");
    } else {
      document.documentElement.classList.remove("dark");
    }
  }, [isDarkMode]);

  // Scroll chat
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, executionState.streamingText]);

  // Load state from localStorage on startup
  useEffect(() => {
    const savedToken = localStorage.getItem("aura_token");
    const savedUser = localStorage.getItem("aura_user");
    if (savedToken && savedUser) {
      setToken(savedToken);
      setUser(JSON.parse(savedUser));
    }
  }, []);

  // Fetch children and other records once logged in
  useEffect(() => {
    if (token) {
      fetchChildren();
    }
  }, [token]);

  useEffect(() => {
    if (activeChild) {
      fetchSessions();
      fetchGrowthLogs();
      fetchHealthLogs();
      fetchPlannerItems();
      fetchSleepLogs();
      fetchAlerts();
    }
  }, [activeChild]);

  useEffect(() => {
    if (activeSession) {
      fetchMessages();
    }
  }, [activeSession]);

  // =====================================================================
  // API Calls
  // =====================================================================
  const handleAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError("");
    const endpoint = isSignup ? "/auth/signup" : "/auth/login";
    const body = isSignup 
      ? { email: authEmail, password: authPassword, full_name: authName }
      : { email: authEmail, password: authPassword };

    try {
      const res = await fetch(`${API_BASE}${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Authentication failed");
      }

      if (isSignup) {
        setIsSignup(false);
        setAuthError("Account created! Please log in.");
        return;
      }

      const data = await res.json();
      setToken(data.access_token);
      setUser(data.user);
      localStorage.setItem("aura_token", data.access_token);
      localStorage.setItem("aura_user", JSON.stringify(data.user));
    } catch (err: any) {
      setAuthError(err.message);
    }
  };

  const handleLogout = () => {
    setToken(null);
    setUser(null);
    setChildren([]);
    setActiveChild(null);
    setSessions([]);
    setActiveSession(null);
    setMessages([]);
    localStorage.removeItem("aura_token");
    localStorage.removeItem("aura_user");
  };

  const fetchChildren = async () => {
    try {
      const res = await fetch(`${API_BASE}/child`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      setChildren(data);
      if (data.length > 0) {
        setActiveChild(data[0]);
      }
    } catch (err) {
      console.error("Error fetching children", err);
    }
  };

  const fetchSessions = async () => {
    if (!activeChild) return;
    try {
      const res = await fetch(`${API_BASE}/chat/sessions?child_id=${activeChild.id}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      setSessions(data);
      if (data.length > 0) {
        setActiveSession(data[0]);
      } else {
        // Create initial session if none exist
        createChatSession("AURA Daily Consultation");
      }
    } catch (err) {
      console.error("Error fetching sessions", err);
    }
  };

  const createChatSession = async (title: string) => {
    if (!activeChild) return;
    try {
      const res = await fetch(`${API_BASE}/chat/sessions`, {
        method: "POST",
        headers: { 
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}` 
        },
        body: JSON.stringify({ child_id: activeChild.id, title }),
      });
      const data = await res.json();
      setSessions(prev => [data, ...prev]);
      setActiveSession(data);
    } catch (err) {
      console.error("Error creating session", err);
    }
  };

  const fetchMessages = async () => {
    if (!activeSession) return;
    try {
      const res = await fetch(`${API_BASE}/chat/sessions/${activeSession.id}/messages`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      setMessages(data);
    } catch (err) {
      console.error("Error fetching messages", err);
    }
  };

  const fetchGrowthLogs = async () => {
    if (!activeChild) return;
    try {
      const res = await fetch(`${API_BASE}/child/${activeChild.id}/growth`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      setGrowthLogs(data);
    } catch (err) {
      console.error("Error fetching growth logs", err);
    }
  };

  const fetchHealthLogs = async () => {
    if (!activeChild) return;
    try {
      const res = await fetch(`${API_BASE}/child/${activeChild.id}/health`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      setHealthLogs(data);
    } catch (err) {
      console.error("Error fetching health logs", err);
    }
  };

  const fetchPlannerItems = async () => {
    if (!activeChild) return;
    try {
      const res = await fetch(`${API_BASE}/child/${activeChild.id}/planner`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      setPlannerItems(data);
    } catch (err) {
      console.error("Error fetching planner items", err);
    }
  };

  const fetchSleepLogs = async () => {
    if (!activeChild) return;
    try {
      const res = await fetch(`${API_BASE}/child/${activeChild.id}/sleep`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      setSleepLogs(Array.isArray(data) ? data : []);
    } catch (err) {
      console.error("Error fetching sleep logs", err);
    }
  };

  const fetchAlerts = async () => {
    if (!activeChild) return;
    try {
      const res = await fetch(`${API_BASE}/child/${activeChild.id}/alerts`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      setAlerts(Array.isArray(data) ? data : []);
    } catch (err) {
      console.error("Error fetching alerts", err);
    }
  };

  const handleLogSleep = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeChild) return;
    
    // Build ISO datetime from the time inputs using today's/yesterday's date
    const today = new Date();
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);
    
    const [bedH, bedM] = sleepBedtime.split(":").map(Number);
    const [wakeH, wakeM] = sleepWakeTime.split(":").map(Number);
    
    const sleepStart = new Date(yesterday);
    sleepStart.setHours(bedH, bedM, 0, 0);
    
    const sleepEnd = new Date(today);
    sleepEnd.setHours(wakeH, wakeM, 0, 0);
    
    // If bedtime is early morning (e.g. midnight), set it to today
    if (bedH < 12) {
      sleepStart.setDate(today.getDate());
    }
    
    try {
      const res = await fetch(`${API_BASE}/child/${activeChild.id}/sleep`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          sleep_start: sleepStart.toISOString(),
          sleep_end: sleepEnd.toISOString(),
          quality: sleepQuality,
          notes: sleepNotes || null,
        }),
      });
      const data = await res.json();
      setSleepLogs(prev => [data, ...prev]);
      setSleepNotes("");
    } catch (err) {
      console.error("Error logging sleep", err);
    }
  };

  const handleMarkAlertRead = async (alertId: string) => {
    if (!activeChild) return;
    try {
      await fetch(`${API_BASE}/child/${activeChild.id}/alerts/${alertId}/read`, {
        method: "PUT",
        headers: { Authorization: `Bearer ${token}` },
      });
      setAlerts(prev => prev.map(a => a.id === alertId ? { ...a, is_read: true } : a));
    } catch (err) {
      console.error("Error marking alert read", err);
    }
  };

  const handleMarkAllAlertsRead = async () => {
    if (!activeChild) return;
    try {
      await fetch(`${API_BASE}/child/${activeChild.id}/alerts/read-all`, {
        method: "PUT",
        headers: { Authorization: `Bearer ${token}` },
      });
      setAlerts(prev => prev.map(a => ({ ...a, is_read: true })));
    } catch (err) {
      console.error("Error marking all alerts read", err);
    }
  };

  const handleTriggerScan = async () => {
    setScanLoading(true);
    try {
      const res = await fetch(`${API_BASE}/autonomous/scan`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      // Refresh alerts after scan
      await fetchAlerts();
    } catch (err) {
      console.error("Error triggering scan", err);
    } finally {
      setScanLoading(false);
    }
  };

  const togglePlannerItem = async (itemId: string) => {
    if (!activeChild) return;
    try {
      await fetch(`${API_BASE}/child/${activeChild.id}/planner/${itemId}/toggle`, {
        method: "PUT",
        headers: { Authorization: `Bearer ${token}` },
      });
      setPlannerItems(prev => prev.map(item => item.id === itemId ? { ...item, completed: !item.completed } : item));
    } catch (err) {
      console.error("Error toggling planner item", err);
    }
  };

  const handleAddSymptom = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeChild || !newSymptom) return;
    try {
      const res = await fetch(`${API_BASE}/child/${activeChild.id}/health`, {
        method: "POST",
        headers: { 
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}` 
        },
        body: JSON.stringify({ 
          record_type: "symptom", 
          data: { symptoms: newSymptom, temperature: newTemp || "Normal" } 
        }),
      });
      const data = await res.json();
      setHealthLogs(prev => [data, ...prev]);
      setNewSymptom("");
      setNewTemp("");
    } catch (err) {
      console.error("Error adding symptom", err);
    }
  };

  const handleAddGrowth = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeChild || !newHeight || !newWeight) return;
    try {
      const res = await fetch(`${API_BASE}/child/${activeChild.id}/growth`, {
        method: "POST",
        headers: { 
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}` 
        },
        body: JSON.stringify({ 
          height_cm: parseFloat(newHeight), 
          weight_kg: parseFloat(newWeight) 
        }),
      });
      const data = await res.json();
      setGrowthLogs(prev => [...prev, data]);
      setNewHeight("");
      setNewWeight("");
    } catch (err) {
      console.error("Error logging growth", err);
    }
  };

  const handleAddPlanner = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeChild || !newActivity) return;
    try {
      const res = await fetch(`${API_BASE}/child/${activeChild.id}/planner`, {
        method: "POST",
        headers: { 
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}` 
        },
        body: JSON.stringify({ 
          activity_name: newActivity, 
          time_slot: newTimeSlot 
        }),
      });
      const data = await res.json();
      setPlannerItems(prev => [...prev, data].sort((a,b) => a.time_slot.localeCompare(b.time_slot)));
      setNewActivity("");
    } catch (err) {
      console.error("Error adding planner item", err);
    }
  };

  // =====================================================================
  // REAL-TIME SSE CHAT EXECUTION
  // =====================================================================
  const handleSendMessage = async (e?: React.FormEvent, customQuery?: string) => {
    if (e) e.preventDefault();
    const query = customQuery || inputText;
    if (!query.trim() || !activeSession || !token) return;

    // Reset Input
    setInputText("");

    // Append parent message locally immediately
    const tempUserMsg: ChatMessage = {
      id: Math.random().toString(),
      sender_role: "parent",
      content: query,
      created_at: new Date().toISOString(),
    };
    setMessages(prev => [...prev, tempUserMsg]);

    // Setup streaming execution state
    setExecutionState({
      stage: "planning",
      invokedAgents: [],
      activeAgent: null,
      logs: ["Starting AURA multi-agent graph orchestration pipeline..."],
      streamingText: "",
    });

    try {
      // Connect EventSource to backend SSE stream endpoint
      const encodedMsg = encodeURIComponent(query);
      const sseUrl = `${API_BASE}/chat/sessions/${activeSession.id}/stream?message=${encodedMsg}&token=${token}`;
      const eventSource = new EventSource(sseUrl);

      eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);
        
        if (data.event === "start") {
          setExecutionState(prev => ({
            ...prev,
            logs: [...prev.logs, "Planner Node: Analyzing parent intent and decomposing tasks..."]
          }));
        }
        
        else if (data.event === "planning") {
          setExecutionState(prev => ({
            ...prev,
            stage: "planning",
            logs: [...prev.logs, `Planner Agent decomposed plan: ${data.text}`]
          }));
        }
        
        else if (data.event === "agents_invoked") {
          setExecutionState(prev => ({
            ...prev,
            stage: "routing",
            invokedAgents: data.agents,
            logs: [...prev.logs, `Router Node: Triggering specialized tools: [${data.agents.join(", ")}] concurrently via MCP Server.`]
          }));
        }
        
        else if (data.event === "routing") {
          const active = data.node.split("@")[0].split("/").pop() || "MCP Sub-agent";
          setExecutionState(prev => ({
            ...prev,
            stage: "routing",
            activeAgent: active,
            logs: [...prev.logs, `Executing specialized tool call: ${data.author} finished logic.`]
          }));
        }
        
        else if (data.event === "consolidation") {
          setExecutionState(prev => ({
            ...prev,
            stage: "consolidation",
            activeAgent: null,
            streamingText: prev.streamingText + data.text,
            logs: prev.logs.includes("Consolidator Node: Synthesizing specialized outputs...") 
              ? prev.logs 
              : [...prev.logs, "Consolidator Node: Synthesizing specialized outputs into unified format..."]
          }));
        }
        
        else if (data.event === "completed") {
          setExecutionState(prev => ({
            ...prev,
            stage: "completed",
            logs: [...prev.logs, "Workflow completed successfully."]
          }));
          eventSource.close();
          
          // Re-fetch all DB updates since agents might have logged stats
          fetchMessages();
          fetchHealthLogs();
          fetchGrowthLogs();
          fetchPlannerItems();
          fetchSleepLogs();
          fetchAlerts();
        }
        
        else if (data.event === "error") {
          setExecutionState(prev => ({
            ...prev,
            stage: "error",
            logs: [...prev.logs, `Error encountered: ${data.details}`]
          }));
          eventSource.close();
        }
      };

      eventSource.onerror = (err) => {
        console.error("SSE Connection Error", err);
        setExecutionState(prev => ({
          ...prev,
          stage: "error",
          logs: [...prev.logs, "Connection lost to API Server. Auto-closing stream."]
        }));
        eventSource.close();
      };

    } catch (err: any) {
      console.error(err);
      setExecutionState(prev => ({
        ...prev,
        stage: "error",
        logs: [...prev.logs, `Exception thrown: ${err.message}`]
      }));
    }
  };

  // Pre-load prompt triggers
  const suggestedPrompts = [
    "Sophia is feeling lethargic and has a slight fever. What should I feed her and what play activities are safe?",
    "Plan a healthy allergy-safe meal plan for Sophia emphasizing calcium.",
    "Log Sophia's growth parameters: height 96 cm and weight 15 kg. How is her growth milestone looking?",
    "Suggest some educational cognitive games to support Sophia's learning routine."
  ];

  // Helper to convert agent strings to nice UI labels
  const getAgentColor = (agent: string) => {
    switch (agent.toLowerCase()) {
      case "health": return "from-blue-400 to-cyan-500 text-cyan-200 border-cyan-400/30";
      case "nutrition": return "from-emerald-400 to-green-500 text-emerald-200 border-emerald-400/30";
      case "growth": return "from-amber-400 to-orange-500 text-amber-200 border-amber-400/30";
      case "learning": return "from-purple-400 to-indigo-500 text-purple-200 border-purple-400/30";
      case "play": return "from-pink-400 to-rose-500 text-rose-200 border-pink-400/30";
      case "emotion": return "from-violet-400 to-fuchsia-500 text-fuchsia-200 border-fuchsia-400/30";
      case "safety": return "from-red-400 to-orange-600 text-red-200 border-red-500/30";
      default: return "from-slate-400 to-slate-500 text-slate-200 border-slate-500/30";
    }
  };

  // =====================================================================
  // RENDER LOGIN / SIGNUP SCREEN
  // =====================================================================
  if (!token) {
    return (
      <div className="min-h-screen bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-slate-900 via-slate-950 to-black text-white flex items-center justify-center p-4">
        {/* Decorative glass background cards */}
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-blue-600/10 rounded-full blur-3xl"></div>
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-purple-600/10 rounded-full blur-3xl"></div>

        <div className="w-full max-w-md bg-slate-900/60 border border-slate-800 rounded-3xl p-8 backdrop-blur-xl shadow-2xl relative">
          <div className="flex flex-col items-center mb-8">
            <div className="p-3 bg-gradient-to-tr from-cyan-400 to-purple-600 rounded-2xl shadow-lg shadow-cyan-500/20 mb-3 animate-pulse">
              <Brain className="w-8 h-8 text-white" />
            </div>
            <h1 className="text-3xl font-extrabold tracking-tight bg-gradient-to-r from-cyan-400 to-purple-400 bg-clip-text text-transparent">
              AURA
            </h1>
            <p className="text-slate-400 text-sm mt-1 text-center">
              Autonomous Understanding & Responsive Agent for Child Care
            </p>
          </div>

          <form onSubmit={handleAuth} className="space-y-4">
            {isSignup && (
              <div>
                <label className="text-xs text-slate-400 block mb-1">Full Name</label>
                <input 
                  type="text" 
                  value={authName}
                  onChange={(e) => setAuthName(e.target.value)}
                  className="w-full bg-slate-950/80 border border-slate-800 focus:border-cyan-500 rounded-xl px-4 py-3 text-sm focus:outline-none transition-colors"
                  placeholder="Alice Johnson"
                  required
                />
              </div>
            )}

            <div>
              <label className="text-xs text-slate-400 block mb-1">Email Address</label>
              <input 
                type="email" 
                value={authEmail}
                onChange={(e) => setAuthEmail(e.target.value)}
                className="w-full bg-slate-950/80 border border-slate-800 focus:border-cyan-500 rounded-xl px-4 py-3 text-sm focus:outline-none transition-colors"
                placeholder="parent@aura.ai"
                required
              />
            </div>

            <div>
              <label className="text-xs text-slate-400 block mb-1">Password</label>
              <input 
                type="password" 
                value={authPassword}
                onChange={(e) => setAuthPassword(e.target.value)}
                className="w-full bg-slate-950/80 border border-slate-800 focus:border-cyan-500 rounded-xl px-4 py-3 text-sm focus:outline-none transition-colors"
                placeholder="••••••••"
                required
              />
            </div>

            {authError && (
              <div className="flex items-center gap-2 text-xs text-rose-400 bg-rose-500/10 border border-rose-500/20 p-3 rounded-xl">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>{authError}</span>
              </div>
            )}

            <button 
              type="submit" 
              className="w-full bg-gradient-to-r from-cyan-500 to-purple-600 hover:from-cyan-400 hover:to-purple-500 text-white rounded-xl py-3 font-semibold text-sm transition-all duration-300 shadow-lg shadow-cyan-500/10 active:scale-[0.98]"
            >
              {isSignup ? "Create Account" : "Access Platform"}
            </button>
          </form>

          {/* Quick Demo Mode prefilled */}
          <div className="mt-6 pt-6 border-t border-slate-800/80 text-center">
            <button
              onClick={() => {
                setAuthEmail("parent@aura.ai");
                setAuthPassword("parent123");
                setIsSignup(false);
              }}
              className="text-xs text-cyan-400 hover:underline inline-flex items-center gap-1"
            >
              <Sparkles className="w-3.5 h-3.5" /> Use Developer Credentials (Fast Login)
            </button>
          </div>

          <div className="mt-4 text-center">
            <button 
              onClick={() => {
                setIsSignup(!isSignup);
                setAuthError("");
              }}
              className="text-xs text-slate-400 hover:text-white transition-colors"
            >
              {isSignup ? "Already have an account? Log in" : "Need an account? Sign up"}
            </button>
          </div>
        </div>
      </div>
    );
  }

  // =====================================================================
  // RENDER APPLICATION DASHBOARD
  // =====================================================================
  return (
    <div className={`min-h-screen flex flex-col transition-colors duration-300 ${isDarkMode ? "bg-slate-950 text-white" : "bg-slate-50 text-slate-900"}`}>
      {/* Background glowing particles in dark mode */}
      {isDarkMode && (
        <>
          <div className="fixed top-0 left-0 w-full h-full pointer-events-none bg-[radial-gradient(circle_at_20%_30%,_rgba(56,189,248,0.03)_0%,_transparent_50%)]"></div>
          <div className="fixed top-0 left-0 w-full h-full pointer-events-none bg-[radial-gradient(circle_at_80%_70%,_rgba(147,51,234,0.03)_0%,_transparent_50%)]"></div>
        </>
      )}

      {/* HEADER NAVBAR */}
      <header className={`px-6 py-4 flex items-center justify-between border-b backdrop-blur-md sticky top-0 z-40 ${isDarkMode ? "bg-slate-950/80 border-slate-800/80" : "bg-white/80 border-slate-200"}`}>
        <div className="flex items-center gap-3">
          <div className="p-2 bg-gradient-to-tr from-cyan-400 to-purple-600 rounded-xl shadow-md">
            <Brain className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-extrabold tracking-wide text-lg bg-gradient-to-r from-cyan-400 to-purple-500 bg-clip-text text-transparent">
                AURA
              </span>
              <span className="text-[10px] uppercase tracking-widest bg-cyan-500/10 text-cyan-400 px-1.5 py-0.5 rounded-md font-mono font-bold">
                Platform
              </span>
            </div>
            <p className="text-[10px] text-slate-400">Autonomous Child Care Assistant</p>
          </div>
        </div>

        {/* Child Selector Profile */}
        <div className="flex items-center gap-4">
          {activeChild && (
            <div className={`px-3 py-1.5 rounded-full text-xs font-semibold flex items-center gap-2 border ${isDarkMode ? "bg-slate-900 border-slate-800" : "bg-slate-100 border-slate-200"}`}>
              <span className="w-2 h-2 rounded-full bg-cyan-400 animate-ping"></span>
              <span>Child: <strong className="text-cyan-400">{activeChild.name}</strong> ({activeChild.gender})</span>
            </div>
          )}

          {/* Alerts Bell Button */}
          {activeChild && (
            <button
              onClick={() => setShowAlerts(!showAlerts)}
              className={`relative p-2 rounded-xl transition-all duration-300 ${showAlerts ? 'bg-amber-500/20 text-amber-400' : isDarkMode ? 'hover:bg-slate-900 text-slate-400' : 'hover:bg-slate-100 text-slate-600'}`}
            >
              <BellRing className="w-4 h-4" />
              {alerts.filter(a => !a.is_read).length > 0 && (
                <span className="absolute -top-0.5 -right-0.5 min-w-[16px] h-4 px-1 flex items-center justify-center bg-rose-500 text-white text-[9px] font-bold rounded-full animate-bounce">
                  {alerts.filter(a => !a.is_read).length}
                </span>
              )}
            </button>
          )}

          {/* User Profile / System settings */}
          <div className="flex items-center gap-2">
            <button 
              onClick={() => setIsDarkMode(!isDarkMode)} 
              className={`p-2 rounded-xl transition-colors ${isDarkMode ? "hover:bg-slate-900 text-yellow-400" : "hover:bg-slate-100 text-slate-600"}`}
            >
              {isDarkMode ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            <button 
              onClick={handleLogout}
              className={`p-2 rounded-xl transition-colors text-rose-400 ${isDarkMode ? "hover:bg-slate-900" : "hover:bg-slate-100"}`}
              title="Logout"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      {/* MAIN CONTAINER */}
      <main className="flex-1 flex overflow-hidden">
        {/* LEFT COLUMN: PARENT DASHBOARD PANELS */}
        <section className={`w-3/5 overflow-y-auto p-6 space-y-6 border-r ${isDarkMode ? "border-slate-800/60 bg-slate-950/20" : "border-slate-200 bg-white"}`}>
          
          {/* TOP CHILD CARD & METRICS BANNER */}
          <div className={`p-6 rounded-2xl border backdrop-blur-md grid grid-cols-3 gap-6 relative overflow-hidden ${isDarkMode ? "bg-slate-900/40 border-slate-800/80" : "bg-slate-50 border-slate-200"}`}>
            <div className="col-span-2">
              <h2 className="text-xl font-bold mb-1 flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-cyan-400" />
                {activeChild ? `${activeChild.name}'s Status` : "Loading profile..."}
              </h2>
              <p className="text-xs text-slate-400 mb-4">Real-time daily pediatric insights and metrics summaries.</p>
              
              <div className="grid grid-cols-2 gap-4">
                <div className={`p-3 rounded-xl border ${isDarkMode ? "bg-slate-950/60 border-slate-800" : "bg-white border-slate-100"}`}>
                  <span className="text-[10px] text-slate-400 uppercase tracking-wider block mb-1">Growth Percentile</span>
                  <div className="flex items-baseline gap-2">
                    <span className="text-lg font-extrabold text-amber-400">82nd</span>
                    <span className="text-xs text-slate-400">Normal Height/Weight</span>
                  </div>
                </div>
                <div className={`p-3 rounded-xl border ${isDarkMode ? "bg-slate-950/60 border-slate-800" : "bg-white border-slate-100"}`}>
                  <span className="text-[10px] text-slate-400 uppercase tracking-wider block mb-1">Allergies Detected</span>
                  <span className="text-sm font-semibold text-rose-400">{activeChild?.allergy_profile || "None"}</span>
                </div>
              </div>
            </div>

            {/* Health Indicators */}
            <div className={`p-4 rounded-xl border flex flex-col justify-between ${isDarkMode ? "bg-gradient-to-tr from-sky-950/40 to-slate-900/60 border-slate-800" : "bg-sky-50/50 border-sky-100"}`}>
              <div>
                <span className="text-[10px] text-sky-400 uppercase tracking-wider block mb-1 font-semibold">AURA Health Score</span>
                <span className="text-3xl font-extrabold text-sky-400">96/100</span>
              </div>
              <div className="flex items-center gap-1.5 text-xs text-emerald-400 mt-2">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>All metrics stable</span>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-6">
            {/* HEALTH LOG SECTION */}
            <div className={`p-5 rounded-2xl border ${isDarkMode ? "bg-slate-900/40 border-slate-800/80" : "bg-slate-50 border-slate-200"}`}>
              <h3 className="text-sm font-bold uppercase tracking-wider mb-4 flex items-center gap-2 text-cyan-400">
                <Heart className="w-4 h-4" /> Health & Symptoms
              </h3>
              
              <form onSubmit={handleAddSymptom} className="mb-4 flex gap-2">
                <input 
                  type="text"
                  value={newSymptom}
                  onChange={(e) => setNewSymptom(e.target.value)}
                  placeholder="Log symptom (e.g. Mild cough)"
                  className="flex-1 bg-slate-950/80 border border-slate-800 rounded-xl px-3 py-2 text-xs focus:outline-none focus:border-cyan-500"
                  required
                />
                <input 
                  type="text"
                  value={newTemp}
                  onChange={(e) => setNewTemp(e.target.value)}
                  placeholder="Temp"
                  className="w-16 bg-slate-950/80 border border-slate-800 rounded-xl px-2 py-2 text-xs text-center focus:outline-none focus:border-cyan-500"
                />
                <button type="submit" className="p-2 bg-cyan-500 hover:bg-cyan-400 rounded-xl transition-all active:scale-95">
                  <Plus className="w-4 h-4 text-white" />
                </button>
              </form>

              <div className="space-y-3 max-h-48 overflow-y-auto pr-1">
                {healthLogs.length === 0 ? (
                  <p className="text-xs text-slate-400 text-center py-4">No recent health records logged.</p>
                ) : (
                  healthLogs.map((log) => (
                    <div key={log.id} className={`p-2.5 rounded-xl border flex justify-between items-center text-xs ${isDarkMode ? "bg-slate-950/60 border-slate-800" : "bg-white border-slate-100"}`}>
                      <div>
                        <span className="font-semibold">{log.data.symptoms || "Checkup"}</span>
                        <span className="text-[10px] text-slate-400 block">{new Date(log.recorded_at).toLocaleDateString()}</span>
                      </div>
                      <span className={`px-2 py-0.5 rounded text-[10px] font-mono ${log.data.temperature && log.data.temperature !== "Normal" ? "bg-amber-500/10 text-amber-400" : "bg-emerald-500/10 text-emerald-400"}`}>
                        {log.data.temperature || "Normal"}
                      </span>
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* GROWTH & TRACKING SECTION */}
            <div className={`p-5 rounded-2xl border ${isDarkMode ? "bg-slate-900/40 border-slate-800/80" : "bg-slate-50 border-slate-200"}`}>
              <h3 className="text-sm font-bold uppercase tracking-wider mb-4 flex items-center gap-2 text-amber-400">
                <Activity className="w-4 h-4" /> Growth Logs
              </h3>

              <form onSubmit={handleAddGrowth} className="mb-4 flex gap-2">
                <input 
                  type="number"
                  step="0.1"
                  value={newHeight}
                  onChange={(e) => setNewHeight(e.target.value)}
                  placeholder="Height (cm)"
                  className="flex-1 bg-slate-950/80 border border-slate-800 rounded-xl px-3 py-2 text-xs focus:outline-none focus:border-amber-500"
                  required
                />
                <input 
                  type="number"
                  step="0.1"
                  value={newWeight}
                  onChange={(e) => setNewWeight(e.target.value)}
                  placeholder="Weight (kg)"
                  className="flex-1 bg-slate-950/80 border border-slate-800 rounded-xl px-3 py-2 text-xs focus:outline-none focus:border-amber-500"
                  required
                />
                <button type="submit" className="p-2 bg-amber-500 hover:bg-amber-400 rounded-xl transition-all active:scale-95">
                  <Plus className="w-4 h-4 text-white" />
                </button>
              </form>

              <div className="space-y-3 max-h-48 overflow-y-auto pr-1">
                {growthLogs.length === 0 ? (
                  <p className="text-xs text-slate-400 text-center py-4">No growth parameters tracked yet.</p>
                ) : (
                  growthLogs.map((log) => (
                    <div key={log.id} className={`p-2.5 rounded-xl border flex justify-between items-center text-xs ${isDarkMode ? "bg-slate-950/60 border-slate-800" : "bg-white border-slate-100"}`}>
                      <div>
                        <span className="font-semibold">{log.height_cm} cm / {log.weight_kg} kg</span>
                        <span className="text-[10px] text-slate-400 block">{log.recorded_date}</span>
                      </div>
                      <span className="text-[10px] text-slate-400">BMI: {(log.weight_kg / Math.pow(log.height_cm / 100, 2)).toFixed(1)}</span>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>

          {/* DAILY ROUTINE PLANNER */}
          <div className={`p-5 rounded-2xl border ${isDarkMode ? "bg-slate-900/40 border-slate-800/80" : "bg-slate-50 border-slate-200"}`}>
            <h3 className="text-sm font-bold uppercase tracking-wider mb-4 flex items-center justify-between text-purple-400">
              <span className="flex items-center gap-2"><CheckSquare className="w-4 h-4" /> Daily Planner & Activities</span>
              <span className="text-xs text-slate-400">{plannerItems.filter(p => p.completed).length} / {plannerItems.length} Done</span>
            </h3>

            <form onSubmit={handleAddPlanner} className="mb-4 flex gap-2">
              <input 
                type="text"
                value={newActivity}
                onChange={(e) => setNewActivity(e.target.value)}
                placeholder="Add daily routine activity (e.g. Bedtime story)"
                className="flex-1 bg-slate-950/80 border border-slate-800 rounded-xl px-3 py-2 text-xs focus:outline-none focus:border-purple-500"
                required
              />
              <input 
                type="text"
                value={newTimeSlot}
                onChange={(e) => setNewTimeSlot(e.target.value)}
                placeholder="08:00 PM"
                className="w-24 bg-slate-950/80 border border-slate-800 rounded-xl px-2 py-2 text-xs text-center focus:outline-none focus:border-purple-500"
                required
              />
              <button type="submit" className="p-2 bg-purple-500 hover:bg-purple-400 rounded-xl transition-all active:scale-95">
                <Plus className="w-4 h-4 text-white" />
              </button>
            </form>

            <div className="grid grid-cols-2 gap-4 max-h-56 overflow-y-auto pr-1">
              {plannerItems.length === 0 ? (
                <p className="text-xs text-slate-400 text-center py-4 col-span-2">No activities set for today.</p>
              ) : (
                plannerItems.map((item) => (
                  <div 
                    key={item.id}
                    onClick={() => togglePlannerItem(item.id)}
                    className={`p-3 rounded-xl border flex items-center gap-3 cursor-pointer select-none transition-all duration-300 ${
                      item.completed 
                        ? (isDarkMode ? "bg-emerald-500/10 border-emerald-500/30 text-slate-400" : "bg-emerald-50/50 border-emerald-200 text-slate-500 line-through")
                        : (isDarkMode ? "bg-slate-950/60 border-slate-800 hover:border-purple-500/50" : "bg-white border-slate-100 hover:border-purple-300")
                    }`}
                  >
                    <div className={`w-4 h-4 rounded-full border flex items-center justify-center shrink-0 ${item.completed ? "bg-emerald-500 border-emerald-500" : "border-slate-500"}`}>
                      {item.completed && <span className="w-1.5 h-1.5 rounded-full bg-white"></span>}
                    </div>
                    <div className="text-xs">
                      <span className={`block font-semibold ${item.completed && 'line-through'}`}>{item.activity_name}</span>
                      <span className="text-[10px] text-slate-400">{item.time_slot}</span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* SLEEP TRACKER SECTION */}
          <div className="grid grid-cols-2 gap-6">
            <div className={`p-5 rounded-2xl border ${isDarkMode ? "bg-slate-900/40 border-slate-800/80" : "bg-slate-50 border-slate-200"}`}>
              <h3 className="text-sm font-bold uppercase tracking-wider mb-4 flex items-center gap-2 text-indigo-400">
                <Moon className="w-4 h-4" /> Sleep Tracker
              </h3>
              
              <form onSubmit={handleLogSleep} className="mb-4 space-y-2">
                <div className="flex gap-2">
                  <div className="flex-1">
                    <label className="text-[10px] text-slate-400 block mb-0.5">Bedtime</label>
                    <input 
                      type="time" 
                      value={sleepBedtime}
                      onChange={(e) => setSleepBedtime(e.target.value)}
                      className="w-full bg-slate-950/80 border border-slate-800 rounded-xl px-3 py-2 text-xs focus:outline-none focus:border-indigo-500"
                    />
                  </div>
                  <div className="flex-1">
                    <label className="text-[10px] text-slate-400 block mb-0.5">Wake Time</label>
                    <input 
                      type="time" 
                      value={sleepWakeTime}
                      onChange={(e) => setSleepWakeTime(e.target.value)}
                      className="w-full bg-slate-950/80 border border-slate-800 rounded-xl px-3 py-2 text-xs focus:outline-none focus:border-indigo-500"
                    />
                  </div>
                </div>
                <div className="flex gap-2">
                  <select
                    value={sleepQuality}
                    onChange={(e) => setSleepQuality(e.target.value)}
                    className="flex-1 bg-slate-950/80 border border-slate-800 rounded-xl px-3 py-2 text-xs focus:outline-none focus:border-indigo-500"
                  >
                    <option value="good">😊 Good</option>
                    <option value="fair">😐 Fair</option>
                    <option value="poor">😴 Poor</option>
                  </select>
                  <button type="submit" className="px-4 py-2 bg-indigo-500 hover:bg-indigo-400 rounded-xl transition-all active:scale-95 text-xs text-white font-semibold flex items-center gap-1">
                    <Plus className="w-3.5 h-3.5" /> Log
                  </button>
                </div>
              </form>

              {/* 7-Day Sleep Bar Chart */}
              <div className="mt-2">
                <span className="text-[10px] text-slate-400 uppercase tracking-wider block mb-2">Last 7 Nights</span>
                <div className="flex items-end gap-1.5 h-24">
                  {(sleepLogs.length > 0 ? sleepLogs.slice(0, 7).reverse() : Array(7).fill(null)).map((log, idx) => {
                    const hours = log?.duration_hours || 0;
                    const maxH = 14;
                    const pct = Math.min((hours / maxH) * 100, 100);
                    const qualityColor = !log ? "bg-slate-800" : 
                      log.quality === "poor" ? "bg-rose-500/70" : 
                      log.quality === "fair" ? "bg-amber-500/70" : "bg-indigo-500/70";
                    
                    const dayLabel = log ? new Date(log.sleep_start).toLocaleDateString('en', { weekday: 'short' }).slice(0, 2) : ["Mo","Tu","We","Th","Fr","Sa","Su"][idx];
                    
                    return (
                      <div key={idx} className="flex-1 flex flex-col items-center gap-1">
                        <span className="text-[8px] text-slate-400">{hours > 0 ? `${hours.toFixed(1)}h` : "—"}</span>
                        <div className="w-full rounded-t-md relative" style={{ height: `${Math.max(pct, 4)}%` }}>
                          <div className={`absolute inset-0 rounded-t-md ${qualityColor} transition-all duration-500`}></div>
                        </div>
                        <span className="text-[8px] text-slate-500">{dayLabel}</span>
                      </div>
                    );
                  })}
                </div>
                <div className="flex items-center gap-3 mt-2 text-[9px] text-slate-400">
                  <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-sm bg-indigo-500/70"></span>Good</span>
                  <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-sm bg-amber-500/70"></span>Fair</span>
                  <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-sm bg-rose-500/70"></span>Poor</span>
                </div>
              </div>
            </div>

            {/* AUTONOMOUS ALERTS PANEL */}
            <div className={`p-5 rounded-2xl border relative overflow-hidden ${isDarkMode ? "bg-slate-900/40 border-slate-800/80" : "bg-slate-50 border-slate-200"}`}>
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-bold uppercase tracking-wider flex items-center gap-2 text-amber-400">
                  <Zap className="w-4 h-4" /> AURA Alerts
                  {alerts.filter(a => !a.is_read).length > 0 && (
                    <span className="px-1.5 py-0.5 bg-rose-500/20 text-rose-400 text-[10px] rounded-full font-mono">
                      {alerts.filter(a => !a.is_read).length} new
                    </span>
                  )}
                </h3>
                <div className="flex items-center gap-1">
                  <button
                    onClick={handleTriggerScan}
                    disabled={scanLoading}
                    className="px-2 py-1 bg-amber-500/10 hover:bg-amber-500/20 text-amber-400 rounded-lg text-[10px] font-semibold transition-all disabled:opacity-50 flex items-center gap-1"
                  >
                    <RefreshCw className={`w-3 h-3 ${scanLoading ? 'animate-spin' : ''}`} /> Scan Now
                  </button>
                  {alerts.filter(a => !a.is_read).length > 0 && (
                    <button
                      onClick={handleMarkAllAlertsRead}
                      className="px-2 py-1 bg-slate-800 hover:bg-slate-700 text-slate-400 rounded-lg text-[10px] transition-all flex items-center gap-1"
                    >
                      <Eye className="w-3 h-3" /> Read All
                    </button>
                  )}
                </div>
              </div>

              <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
                {alerts.length === 0 ? (
                  <div className="text-center py-8">
                    <CheckCircle2 className="w-8 h-8 text-emerald-400/40 mx-auto mb-2" />
                    <p className="text-xs text-slate-400">No alerts. AURA is monitoring.</p>
                    <p className="text-[10px] text-slate-500 mt-1">Autonomous scan runs every 6 hours</p>
                  </div>
                ) : (
                  alerts.map((alert) => {
                    const severityStyles = {
                      info: { bg: "bg-blue-500/10", border: "border-blue-500/30", icon: "text-blue-400", badge: "bg-blue-500/20 text-blue-400" },
                      warning: { bg: "bg-amber-500/10", border: "border-amber-500/30", icon: "text-amber-400", badge: "bg-amber-500/20 text-amber-400" },
                      critical: { bg: "bg-rose-500/10", border: "border-rose-500/30", icon: "text-rose-400", badge: "bg-rose-500/20 text-rose-400" },
                    }[alert.severity] || { bg: "bg-slate-800", border: "border-slate-700", icon: "text-slate-400", badge: "bg-slate-700 text-slate-400" };
                    
                    const typeEmoji = {
                      sleep: "😴", growth: "📏", vaccination: "💉", nutrition: "🥗", symptom: "🤒"
                    }[alert.alert_type] || "🔔";
                    
                    return (
                      <div 
                        key={alert.id}
                        onClick={() => !alert.is_read && handleMarkAlertRead(alert.id)}
                        className={`p-3 rounded-xl border transition-all duration-300 cursor-pointer ${
                          alert.is_read 
                            ? `${isDarkMode ? 'bg-slate-950/40 border-slate-800/50' : 'bg-slate-100/50 border-slate-200/50'} opacity-60` 
                            : `${severityStyles.bg} ${severityStyles.border} hover:scale-[1.01]`
                        }`}
                      >
                        <div className="flex items-start gap-2">
                          <span className="text-sm mt-0.5">{typeEmoji}</span>
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center gap-2 mb-0.5">
                              <span className="text-xs font-semibold truncate">{alert.title}</span>
                              <span className={`px-1.5 py-0.5 rounded text-[8px] uppercase font-bold shrink-0 ${severityStyles.badge}`}>
                                {alert.severity}
                              </span>
                              {!alert.is_read && (
                                <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-pulse shrink-0"></span>
                              )}
                            </div>
                            <p className="text-[10px] text-slate-400 line-clamp-2">{alert.message}</p>
                            <span className="text-[9px] text-slate-500 mt-1 block">
                              {new Date(alert.generated_at).toLocaleString()}
                            </span>
                          </div>
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          </div>
        </section>

        {/* RIGHT COLUMN: CHAT INTERFACE & REAL-TIME AGENT GRAPH */}
        <section className="w-2/5 flex flex-col overflow-hidden bg-slate-950 relative">
          
          {/* EVENT GRAPH / WORKFLOW MONITOR (TOP HUD) */}
          <div className="p-4 border-b border-slate-800/80 bg-slate-950/80 relative z-10">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                <Compass className="w-3.5 h-3.5 text-cyan-400 animate-spin-slow" />
                ADK 2.0 Workflow Engine HUD
              </span>
              <span className={`text-[10px] px-2 py-0.5 rounded uppercase tracking-wider font-mono font-bold ${
                executionState.stage === "completed" ? "bg-emerald-500/10 text-emerald-400" :
                executionState.stage === "error" ? "bg-rose-500/10 text-rose-400" :
                executionState.stage === "idle" ? "bg-slate-800 text-slate-400" : "bg-cyan-500/10 text-cyan-400 animate-pulse"
              }`}>
                {executionState.stage}
              </span>
            </div>

            {/* LIVE WORKFLOW GRAPH */}
            <div className="p-3 bg-slate-950 border border-slate-900 rounded-xl relative overflow-hidden flex flex-col gap-2">
              <div className="flex items-center justify-center gap-2 text-xs">
                {/* Node: Start */}
                <div className="px-2 py-1 rounded bg-slate-900 border border-slate-800 text-[10px] text-slate-400">
                  START
                </div>
                
                <span className="text-slate-600">→</span>

                {/* Node: Planner */}
                <div className={`px-2 py-1 rounded border text-[10px] font-semibold transition-all duration-300 ${
                  executionState.stage === "planning" ? "bg-cyan-500/20 border-cyan-500 text-cyan-300 animate-pulse" :
                  executionState.stage !== "idle" && executionState.stage !== "error" ? "bg-slate-900 border-slate-800 text-slate-500" : "bg-slate-900 border-slate-800 text-slate-400"
                }`}>
                  Planner
                </div>

                <span className="text-slate-600">→</span>

                {/* Node: Router */}
                <div className={`px-2 py-1 rounded border text-[10px] font-semibold transition-all duration-300 ${
                  executionState.stage === "routing" ? "bg-cyan-500/20 border-cyan-500 text-cyan-300 animate-pulse" :
                  executionState.stage !== "idle" && executionState.stage !== "planning" && executionState.stage !== "error" ? "bg-slate-900 border-slate-800 text-slate-500" : "bg-slate-900 border-slate-800 text-slate-400"
                }`}>
                  Router
                </div>

                <span className="text-slate-600">→</span>

                {/* Node: Consolidator */}
                <div className={`px-2 py-1 rounded border text-[10px] font-semibold transition-all duration-300 ${
                  executionState.stage === "consolidation" ? "bg-cyan-500/20 border-cyan-500 text-cyan-300 animate-pulse" :
                  executionState.stage === "completed" ? "bg-slate-900 border-slate-800 text-slate-500" : "bg-slate-900 border-slate-800 text-slate-400"
                }`}>
                  Synthesizer
                </div>
              </div>

              {/* Sub-agents checklist display during execution */}
              {executionState.invokedAgents.length > 0 && (
                <div className="flex flex-wrap gap-1.5 mt-2 justify-center border-t border-slate-900/60 pt-2">
                  {executionState.invokedAgents.map((agent) => {
                    const isActive = executionState.activeAgent?.toLowerCase() === agent.toLowerCase();
                    return (
                      <span 
                        key={agent}
                        className={`px-2 py-0.5 rounded-full text-[9px] border font-semibold bg-gradient-to-r transition-all duration-300 ${getAgentColor(agent)} ${
                          isActive ? "animate-pulse scale-105 shadow-md shadow-cyan-500/5 ring-1 ring-cyan-400" : "opacity-60"
                        }`}
                      >
                        {isActive ? "●" : "✓"} {agent.toUpperCase()}
                      </span>
                    );
                  })}
                </div>
              )}
            </div>

            {/* Live Logs Feed Drawer (minimizable) */}
            <div className="mt-2 text-[9px] text-slate-400 bg-slate-950 border border-slate-900/80 p-2 rounded-lg max-h-16 overflow-y-auto font-mono">
              {executionState.logs.map((log, idx) => (
                <div key={idx} className="flex gap-1.5">
                  <span className="text-cyan-400 font-bold shrink-0">&gt;</span>
                  <span>{log}</span>
                </div>
              ))}
            </div>
          </div>

          {/* CHAT MESSAGES SCROLLING FEED */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.length === 0 && !executionState.streamingText && (
              <div className="h-full flex flex-col items-center justify-center text-center p-6 space-y-4">
                <div className="p-3.5 bg-gradient-to-tr from-cyan-400 to-purple-600 rounded-2xl opacity-60">
                  <Brain className="w-6 h-6 text-white" />
                </div>
                <h4 className="font-semibold text-sm">Consult with AURA Mother Agent</h4>
                <p className="text-xs text-slate-400 max-w-xs">
                  Ask multi-faceted questions regarding Sophia's milestones, nutrition needs, safety parameters, or daily guidelines.
                </p>
                <div className="w-full space-y-2 mt-4 text-left">
                  {suggestedPrompts.map((p, idx) => (
                    <button
                      key={idx}
                      onClick={() => handleSendMessage(undefined, p)}
                      className="w-full p-2.5 text-xs text-left bg-slate-900 hover:bg-slate-800 border border-slate-800/80 rounded-xl transition-all duration-200"
                    >
                      {p}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Render history messages */}
            {messages.map((msg) => (
              <div 
                key={msg.id}
                className={`flex flex-col ${msg.sender_role === "parent" ? "items-end" : "items-start"}`}
              >
                {/* Agent Subheader detailing tools called */}
                {msg.sender_role === "agent" && msg.agent_metadata?.invoked_agents && (
                  <div className="flex items-center gap-1.5 text-[9px] text-slate-400 mb-1 ml-2">
                    <Award className="w-3 h-3 text-cyan-400" />
                    <span>Invoked: {msg.agent_metadata.invoked_agents.join(", ")}</span>
                  </div>
                )}

                <div className={`p-3.5 rounded-2xl max-w-[85%] text-xs leading-relaxed ${
                  msg.sender_role === "parent"
                    ? "bg-gradient-to-tr from-cyan-500 to-sky-600 text-white rounded-br-none"
                    : "bg-slate-900/60 border border-slate-800/80 text-slate-200 rounded-bl-none prose prose-invert prose-xs"
                }`}>
                  <p className="whitespace-pre-line">{msg.content}</p>
                </div>
              </div>
            ))}

            {/* Render active streaming response */}
            {executionState.streamingText && (
              <div className="flex flex-col items-start">
                <div className="flex items-center gap-1.5 text-[9px] text-slate-400 mb-1 ml-2">
                  <RefreshCw className="w-3 h-3 text-cyan-400 animate-spin" />
                  <span>Synthesizing output...</span>
                </div>
                <div className="p-3.5 rounded-2xl max-w-[85%] text-xs leading-relaxed bg-slate-900/60 border border-slate-800/80 text-slate-200 rounded-bl-none">
                  <p className="whitespace-pre-line">{executionState.streamingText}</p>
                </div>
              </div>
            )}

            {/* Loading Thinking Bubble */}
            {(executionState.stage === "planning" || executionState.stage === "routing") && (
              <div className="flex flex-col items-start">
                <div className="p-3.5 rounded-2xl bg-slate-900 border border-slate-800 text-xs text-slate-400 flex items-center gap-2 rounded-bl-none">
                  <span className="flex gap-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-bounce" style={{ animationDelay: "0ms" }}></span>
                    <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-bounce" style={{ animationDelay: "150ms" }}></span>
                    <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-bounce" style={{ animationDelay: "300ms" }}></span>
                  </span>
                  <span>AURA is coordinating sub-agents...</span>
                </div>
              </div>
            )}

            <div ref={chatEndRef} />
          </div>

          {/* INPUT BAR PANEL */}
          <form 
            onSubmit={handleSendMessage}
            className="p-4 border-t border-slate-800/80 bg-slate-950/80"
          >
            <div className="relative flex items-center">
              <input 
                type="text"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                disabled={executionState.stage !== "idle" && executionState.stage !== "completed" && executionState.stage !== "error"}
                placeholder="Ask AURA (e.g. Help me analyze Sophia's milestones...)"
                className="w-full bg-slate-900 border border-slate-800/80 focus:border-cyan-500 rounded-2xl pl-4 pr-12 py-3.5 text-xs text-white placeholder-slate-400 focus:outline-none disabled:opacity-60 transition-colors"
              />
              <button 
                type="submit"
                disabled={!inputText.trim() || (executionState.stage !== "idle" && executionState.stage !== "completed" && executionState.stage !== "error")}
                className="absolute right-2.5 p-2 bg-gradient-to-tr from-cyan-400 to-purple-600 rounded-xl hover:from-cyan-300 hover:to-purple-500 text-white disabled:opacity-40 transition-all duration-300 active:scale-95"
              >
                <Send className="w-3.5 h-3.5" />
              </button>
            </div>
          </form>

        </section>
      </main>
    </div>
  );
}

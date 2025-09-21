"use client";
import { useState, useEffect, useRef } from "react";

interface CommandResult {
  success: boolean;
  output: string;
  error?: string;
  interpreted_command?: string;
}

interface SystemStats {
  current_directory: string;
  system: {
    cpu: number;
    memory: number;
    disk: number;
  };
}

export default function Terminal() {
  const [history, setHistory] = useState<string[]>([]);
  const [command, setCommand] = useState("");
  const [currentDir, setCurrentDir] = useState("~");
  const [systemStats, setSystemStats] = useState<SystemStats["system"]>({
    cpu: 0,
    memory: 0,
    disk: 0
  });
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [selectedSuggestion, setSelectedSuggestion] = useState(0);
  const [commandHistory, setCommandHistory] = useState<string[]>([]);
  const [historyIndex, setHistoryIndex] = useState(-1);
  const [isLoading, setIsLoading] = useState(false);
  
  const inputRef = useRef<HTMLInputElement>(null);
  const outputRef = useRef<HTMLDivElement>(null);

  // Fetch system status on component mount and periodically
  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const res = await fetch("http://127.0.0.1:5000/api/status");
        const data: SystemStats = await res.json();
        setCurrentDir(data.current_directory);
        setSystemStats(data.system);
      } catch (err) {
        console.log("Could not fetch system status");
      }
    };

    fetchStatus();
    const interval = setInterval(fetchStatus, 5000);
    
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (outputRef.current) {
      outputRef.current.scrollTop = outputRef.current.scrollHeight;
    }
  }, [history]);

  useEffect(() => {
    setHistory([
      "PyTerminal",
      "Type 'help' for available commands or start with '?' for natural language queries",
      "Examples: '? create a folder called test' or '? show me system processes'",
      "─".repeat(80)
    ]);
  }, []);

  const getAutocompleteSuggestions = async (input: string) => {
    if (!input.trim()) {
      setSuggestions([]);
      setShowSuggestions(false);
      return;
    }

    try {
      const res = await fetch("http://127.0.0.1:5000/api/autocomplete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ command: input }),
      });

      const data = await res.json();
      if (data.suggestions && data.suggestions.length > 0) {
        setSuggestions(data.suggestions);
        setShowSuggestions(true);
        setSelectedSuggestion(0);
      } else {
        setShowSuggestions(false);
      }
    } catch (err) {
      setShowSuggestions(false);
    }
  };

  const runCommand = async (e?: React.FormEvent | React.KeyboardEvent) => {
    if (e) e.preventDefault();
    if (!command.trim()) return;

    setIsLoading(true);
    setShowSuggestions(false);
    

    setCommandHistory(prev => [...prev.slice(-49), command]);
    setHistoryIndex(-1);

    const currentCommand = command;
    setCommand("");

    try {
      const res = await fetch("http://127.0.0.1:5000/api/echo", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ command: currentCommand }),
      });

      const data: CommandResult = await res.json();
      
      const commandLine = `${getPrompt()} ${currentCommand}`;
      
      let outputLines = [commandLine];

      if (data.interpreted_command) {
        outputLines.push(`💡 Interpreted as: ${data.interpreted_command}`);
      }

      if (data.success) {
        if (data.output) {
          if (data.output === "CLEAR_SCREEN") {
            setHistory([]);
            setIsLoading(false);
            return;
          }
          outputLines.push(data.output);
        }
      } else {
        if (data.error) {
          outputLines.push(`❌ ${data.error}`);
        }
      }

      setHistory(prev => [...prev, ...outputLines]);
      
      if (currentCommand.trim().startsWith('cd')) {
        setTimeout(async () => {
          try {
            const statusRes = await fetch("http://127.0.0.1:5000/api/status");
            const statusData: SystemStats = await statusRes.json();
            setCurrentDir(statusData.current_directory);
          } catch (err) {
            console.log("Could not fetch updated directory");
          }
        }, 100);
      }

    } catch (err) {
      setHistory(prev => [...prev, 
        `${getPrompt()} ${currentCommand}`,
        "❌ Error: Could not reach backend server"
      ]);
    }

    setIsLoading(false);
  };

  const getPrompt = () => {
    const shortDir = currentDir.length > 30 ? `...${currentDir.slice(-27)}` : currentDir;
    return `🖥️  ${shortDir} $`;
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (showSuggestions) {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        setSelectedSuggestion(prev => 
          prev < suggestions.length - 1 ? prev + 1 : prev
        );
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        setSelectedSuggestion(prev => prev > 0 ? prev - 1 : prev);
      } else if (e.key === "Tab" || e.key === "Enter") {
        if (e.key === "Tab") {
          e.preventDefault();
          const parts = command.split(' ');
          parts[parts.length - 1] = suggestions[selectedSuggestion];
          setCommand(parts.join(' ') + ' ');
          setShowSuggestions(false);
        }
      } else if (e.key === "Escape") {
        setShowSuggestions(false);
      }
    }

    // Handle command history
    if (e.key === "ArrowUp" && !showSuggestions) {
      e.preventDefault();
      if (commandHistory.length > 0) {
        const newIndex = historyIndex === -1 ? commandHistory.length - 1 : Math.max(0, historyIndex - 1);
        setHistoryIndex(newIndex);
        setCommand(commandHistory[newIndex]);
      }
    } else if (e.key === "ArrowDown" && !showSuggestions) {
      e.preventDefault();
      if (historyIndex > -1) {
        const newIndex = historyIndex + 1;
        if (newIndex >= commandHistory.length) {
          setHistoryIndex(-1);
          setCommand("");
        } else {
          setHistoryIndex(newIndex);
          setCommand(commandHistory[newIndex]);
        }
      }
    }

    // Clear screen shortcut
    if (e.ctrlKey && e.key === 'l') {
      e.preventDefault();
      setHistory([]);
    }
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    setCommand(value);
    
    // Trigger autocomplete after a short delay
    setTimeout(() => getAutocompleteSuggestions(value), 150);
  };

  const formatSystemStat = (value: number) => Math.round(value);

  return (
    <div className="bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 border border-green-500 rounded-lg shadow-2xl h-[90vh] flex flex-col overflow-hidden">
      {/* Header with system stats */}
      <div className="bg-gray-800 border-b border-green-500 p-3 flex justify-between items-center">
        <div className="text-green-400 font-bold text-lg flex items-center gap-2">
          <span>🚀</span>
          Enhanced Terminal
        </div>
        <div className="flex gap-4 text-xs">
          <div className="flex items-center gap-1">
            <span className="text-red-400">CPU:</span>
            <span className="text-white">{formatSystemStat(systemStats.cpu)}%</span>
          </div>
          <div className="flex items-center gap-1">
            <span className="text-blue-400">MEM:</span>
            <span className="text-white">{formatSystemStat(systemStats.memory)}%</span>
          </div>
          <div className="flex items-center gap-1">
            <span className="text-yellow-400">DISK:</span>
            <span className="text-white">{formatSystemStat(systemStats.disk)}%</span>
          </div>
        </div>
      </div>

      {/* Terminal output */}
      <div 
        ref={outputRef}
        className="flex-1 p-4 overflow-y-auto font-mono text-sm bg-black"
      >
        {history.map((line, i) => (
          <div key={i} className="mb-1">
            <span 
              className={
                line.startsWith('🖥️') 
                  ? 'text-green-400' 
                  : line.startsWith('❌') 
                  ? 'text-red-400'
                  : line.startsWith('💡')
                  ? 'text-blue-400'
                  : line.includes('📁') || line.includes('📄')
                  ? 'text-cyan-400'
                  : line.includes('🚀') || line.includes('💾') || line.includes('🖥️')
                  ? 'text-yellow-400'
                  : 'text-gray-300'
              }
            >
              {line}
            </span>
          </div>
        ))}
        
        {/* Loading indicator */}
        {isLoading && (
          <div className="text-yellow-400 animate-pulse">
            ⏳ Executing command...
          </div>
        )}
      </div>

      {/* Command input area */}
      <div className="relative">
        {/* Autocomplete suggestions */}
        {showSuggestions && (
          <div className="absolute bottom-full left-0 right-0 bg-gray-800 border border-green-500 rounded-t-lg max-h-32 overflow-y-auto">
            {suggestions.map((suggestion, index) => (
              <div
                key={index}
                className={`p-2 cursor-pointer text-sm ${
                  index === selectedSuggestion 
                    ? 'bg-green-500 text-black' 
                    : 'text-green-400 hover:bg-gray-700'
                }`}
                onClick={() => {
                  const parts = command.split(' ');
                  parts[parts.length - 1] = suggestion;
                  setCommand(parts.join(' ') + ' ');
                  setShowSuggestions(false);
                  inputRef.current?.focus();
                }}
              >
                {suggestion}
              </div>
            ))}
          </div>
        )}

        {/* Input form */}
        <div className="flex items-center p-3 bg-gray-900 border-t border-green-500">
          <span className="text-green-400 mr-2 font-mono">
            {getPrompt()}
          </span>
          <input
            ref={inputRef}
            className="bg-transparent outline-none text-green-400 flex-1 font-mono"
            value={command}
            onChange={handleInputChange}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !showSuggestions) {
                runCommand(e as any);
              } else {
                handleKeyDown(e);
              }
            }}
            autoFocus
            placeholder="Enter command or start with '?' for natural language..."
          />
        </div>
      </div>

      {/* Help text */}
      <div className="text-xs text-gray-500 p-2 border-t border-gray-700">
        💡 Tips: Use ↑↓ for history • Tab for autocomplete • Ctrl+L to clear • Type 'help' for commands
      </div>
    </div>
  );
}
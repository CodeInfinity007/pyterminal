from flask import Flask, jsonify, request
from flask_cors import CORS
import os
import shutil
import psutil
import subprocess
import json
import re
from datetime import datetime
from pathlib import Path
import stat

app = Flask(__name__)
CORS(app)

# Global state
current_dir = os.path.expanduser("~")
command_history = []
MAX_HISTORY = 1000

class TerminalCommands:
    def __init__(self):
        self.current_dir = os.path.expanduser("~")
    
    def execute_command(self, command_str):
        """Main command execution function with comprehensive error handling"""
        global current_dir, command_history
        
        if not command_str.strip():
            return {"success": True, "output": "", "error": None}
        
        # Add to history
        command_history.append({
            "command": command_str,
            "timestamp": datetime.now().isoformat(),
            "directory": current_dir
        })
        
        # Keep history under limit
        if len(command_history) > MAX_HISTORY:
            command_history = command_history[-MAX_HISTORY:]
        
        parts = command_str.strip().split()
        cmd = parts[0].lower()
        
        try:
            # Directory operations
            if cmd == "pwd":
                return {"success": True, "output": current_dir, "error": None}
            
            elif cmd == "cd":
                return self._handle_cd(parts)
            
            elif cmd == "ls":
                return self._handle_ls(parts)
            
            elif cmd == "mkdir":
                return self._handle_mkdir(parts)
            
            elif cmd == "rmdir":
                return self._handle_rmdir(parts)
            
            elif cmd == "rm":
                return self._handle_rm(parts)
            
            elif cmd == "cp":
                return self._handle_cp(parts)
            
            elif cmd == "mv":
                return self._handle_mv(parts)
            
            elif cmd == "touch":
                return self._handle_touch(parts)
            
            elif cmd == "cat":
                return self._handle_cat(parts)
            
            elif cmd == "echo":
                return self._handle_echo(parts)
            
            elif cmd == "find":
                return self._handle_find(parts)
            
            elif cmd == "grep":
                return self._handle_grep(parts)
            
            # System monitoring
            elif cmd == "cpu":
                return self._handle_cpu()
            
            elif cmd == "mem" or cmd == "memory":
                return self._handle_memory()
            
            elif cmd == "disk":
                return self._handle_disk()
            
            elif cmd == "processes" or cmd == "ps":
                return self._handle_processes(parts)
            
            elif cmd == "uptime":
                return self._handle_uptime()
            
            elif cmd == "who":
                return self._handle_who()
            
            # Utility commands
            elif cmd == "clear":
                return {"success": True, "output": "CLEAR_SCREEN", "error": None}
            
            elif cmd == "history":
                return self._handle_history(parts)
            
            elif cmd == "help":
                return self._handle_help()
            
            elif cmd == "date":
                return {"success": True, "output": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "error": None}
            
            elif cmd == "ko":
                return {"success": True, "output": "🚀 Kernel operational. System ready!", "error": None}
            
            # Try to execute as system command
            else:
                return self._execute_system_command(command_str)
                
        except Exception as e:
            return {"success": False, "output": "", "error": str(e)}
    
    def _handle_cd(self, parts):
        global current_dir
        if len(parts) == 1:
            current_dir = os.path.expanduser("~")
        else:
            target = parts[1]
            if target == "..":
                current_dir = os.path.dirname(current_dir)
            elif target == ".":
                pass  # Stay in current directory
            elif target.startswith("/"):
                # Absolute path
                if os.path.isdir(target):
                    current_dir = target
                else:
                    return {"success": False, "output": "", "error": f"cd: no such file or directory: {target}"}
            else:
                # Relative path
                new_path = os.path.join(current_dir, target)
                if os.path.isdir(new_path):
                    current_dir = os.path.abspath(new_path)
                else:
                    return {"success": False, "output": "", "error": f"cd: no such file or directory: {target}"}
        
        return {"success": True, "output": f"📁 {current_dir}", "error": None}
    
    def _handle_ls(self, parts):
        show_hidden = "-a" in parts or "--all" in parts
        show_details = "-l" in parts or "--long" in parts
        
        try:
            items = []
            for item in sorted(os.listdir(current_dir)):
                if not show_hidden and item.startswith('.'):
                    continue
                
                item_path = os.path.join(current_dir, item)
                if show_details:
                    stat_info = os.stat(item_path)
                    is_dir = os.path.isdir(item_path)
                    permissions = stat.filemode(stat_info.st_mode)
                    size = stat_info.st_size
                    modified = datetime.fromtimestamp(stat_info.st_mtime).strftime("%b %d %H:%M")
                    icon = "📁" if is_dir else "📄"
                    items.append(f"{permissions} {size:>8} {modified} {icon} {item}")
                else:
                    icon = "📁" if os.path.isdir(item_path) else "📄"
                    items.append(f"{icon} {item}")
            
            return {"success": True, "output": "\n".join(items) if items else "Directory is empty", "error": None}
        except PermissionError:
            return {"success": False, "output": "", "error": "Permission denied"}
        except Exception as e:
            return {"success": False, "output": "", "error": str(e)}
    
    def _handle_mkdir(self, parts):
        if len(parts) < 2:
            return {"success": False, "output": "", "error": "mkdir: missing operand"}
        
        create_parents = "-p" in parts or "--parents" in parts
        dirs_to_create = [p for p in parts[1:] if not p.startswith('-')]
        
        created_dirs = []
        for dir_name in dirs_to_create:
            dir_path = os.path.join(current_dir, dir_name)
            try:
                if create_parents:
                    os.makedirs(dir_path, exist_ok=True)
                else:
                    os.mkdir(dir_path)
                created_dirs.append(dir_name)
            except FileExistsError:
                return {"success": False, "output": "", "error": f"mkdir: cannot create directory '{dir_name}': File exists"}
            except Exception as e:
                return {"success": False, "output": "", "error": str(e)}
        
        return {"success": True, "output": f"📁 Created: {', '.join(created_dirs)}", "error": None}
    
    def _handle_rm(self, parts):
        if len(parts) < 2:
            return {"success": False, "output": "", "error": "rm: missing operand"}
        
        recursive = "-r" in parts or "-rf" in parts or "--recursive" in parts
        force = "-f" in parts or "-rf" in parts or "--force" in parts
        files_to_remove = [p for p in parts[1:] if not p.startswith('-')]
        
        removed_items = []
        for item in files_to_remove:
            item_path = os.path.join(current_dir, item)
            try:
                if os.path.isfile(item_path):
                    os.remove(item_path)
                    removed_items.append(f"📄 {item}")
                elif os.path.isdir(item_path):
                    if recursive:
                        shutil.rmtree(item_path)
                        removed_items.append(f"📁 {item}")
                    else:
                        return {"success": False, "output": "", "error": f"rm: cannot remove '{item}': Is a directory (use -r for recursive)"}
                else:
                    if not force:
                        return {"success": False, "output": "", "error": f"rm: cannot remove '{item}': No such file or directory"}
            except Exception as e:
                if not force:
                    return {"success": False, "output": "", "error": str(e)}
        
        return {"success": True, "output": f"Removed: {', '.join(removed_items)}", "error": None}
    
    def _handle_cp(self, parts):
        if len(parts) < 3:
            return {"success": False, "output": "", "error": "cp: missing operand"}
        
        recursive = "-r" in parts or "--recursive" in parts
        source = parts[-2]
        dest = parts[-1]
        
        source_path = os.path.join(current_dir, source)
        dest_path = os.path.join(current_dir, dest)
        
        try:
            if os.path.isfile(source_path):
                shutil.copy2(source_path, dest_path)
                return {"success": True, "output": f"📄 Copied '{source}' to '{dest}'", "error": None}
            elif os.path.isdir(source_path):
                if recursive:
                    shutil.copytree(source_path, dest_path)
                    return {"success": True, "output": f"📁 Copied directory '{source}' to '{dest}'", "error": None}
                else:
                    return {"success": False, "output": "", "error": "cp: omitting directory (use -r for recursive)"}
            else:
                return {"success": False, "output": "", "error": f"cp: cannot stat '{source}': No such file or directory"}
        except Exception as e:
            return {"success": False, "output": "", "error": str(e)}
    
    def _handle_mv(self, parts):
        if len(parts) < 3:
            return {"success": False, "output": "", "error": "mv: missing operand"}
        
        source = parts[1]
        dest = parts[2]
        
        source_path = os.path.join(current_dir, source)
        dest_path = os.path.join(current_dir, dest)
        
        try:
            shutil.move(source_path, dest_path)
            return {"success": True, "output": f"🔄 Moved '{source}' to '{dest}'", "error": None}
        except Exception as e:
            return {"success": False, "output": "", "error": str(e)}
    
    def _handle_touch(self, parts):
        if len(parts) < 2:
            return {"success": False, "output": "", "error": "touch: missing operand"}
        
        created_files = []
        for filename in parts[1:]:
            file_path = os.path.join(current_dir, filename)
            try:
                Path(file_path).touch()
                created_files.append(filename)
            except Exception as e:
                return {"success": False, "output": "", "error": str(e)}
        
        return {"success": True, "output": f"📄 Created: {', '.join(created_files)}", "error": None}
    
    def _handle_cat(self, parts):
        if len(parts) < 2:
            return {"success": False, "output": "", "error": "cat: missing operand"}
        
        output_lines = []
        for filename in parts[1:]:
            file_path = os.path.join(current_dir, filename)
            try:
                with open(file_path, 'r') as f:
                    content = f.read()
                    if len(parts) > 2:
                        output_lines.append(f"==> {filename} <==")
                    output_lines.append(content)
            except Exception as e:
                return {"success": False, "output": "", "error": str(e)}
        
        return {"success": True, "output": "\n".join(output_lines), "error": None}
    
    def _handle_echo(self, parts):
        text = " ".join(parts[1:])
        return {"success": True, "output": text, "error": None}
    
    def _handle_find(self, parts):
        if len(parts) < 2:
            pattern = "*"
        else:
            pattern = parts[1]
        
        found_items = []
        try:
            for root, dirs, files in os.walk(current_dir):
                for item in dirs + files:
                    if pattern in item or pattern == "*":
                        rel_path = os.path.relpath(os.path.join(root, item), current_dir)
                        icon = "📁" if os.path.isdir(os.path.join(root, item)) else "📄"
                        found_items.append(f"{icon} {rel_path}")
            
            return {"success": True, "output": "\n".join(found_items[:50]), "error": None}
        except Exception as e:
            return {"success": False, "output": "", "error": str(e)}
    
    def _handle_grep(self, parts):
        if len(parts) < 3:
            return {"success": False, "output": "", "error": "grep: missing operand"}
        
        pattern = parts[1]
        filename = parts[2]
        file_path = os.path.join(current_dir, filename)
        
        try:
            with open(file_path, 'r') as f:
                matches = []
                for i, line in enumerate(f, 1):
                    if pattern in line:
                        matches.append(f"{i}: {line.strip()}")
            
            return {"success": True, "output": "\n".join(matches), "error": None}
        except Exception as e:
            return {"success": False, "output": "", "error": str(e)}
    
    def _handle_cpu(self):
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        cpu_freq = psutil.cpu_freq()
        
        output = f"🖥️  CPU Usage: {cpu_percent}%\n"
        output += f"   Cores: {cpu_count}\n"
        if cpu_freq:
            output += f"   Frequency: {cpu_freq.current:.2f} MHz"
        
        return {"success": True, "output": output, "error": None}
    
    def _handle_memory(self):
        mem = psutil.virtual_memory()
        swap = psutil.swap_memory()
        
        output = f"💾 Memory Usage: {mem.percent}%\n"
        output += f"   Total: {mem.total // (1024**3)} GB\n"
        output += f"   Available: {mem.available // (1024**3)} GB\n"
        output += f"   Used: {mem.used // (1024**3)} GB\n"
        output += f"🔄 Swap: {swap.percent}% ({swap.used // (1024**2)} MB used)"
        
        return {"success": True, "output": output, "error": None}
    
    def _handle_disk(self):
        disk = psutil.disk_usage('/')
        
        output = f"💿 Disk Usage: {disk.used / disk.total * 100:.1f}%\n"
        output += f"   Total: {disk.total // (1024**3)} GB\n"
        output += f"   Used: {disk.used // (1024**3)} GB\n"
        output += f"   Free: {disk.free // (1024**3)} GB"
        
        return {"success": True, "output": output, "error": None}
    
    def _handle_processes(self, parts):
        try:
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                processes.append(proc.info)
            
            # Sort by CPU usage
            processes.sort(key=lambda x: x['cpu_percent'] or 0, reverse=True)
            
            output = "🔄 Top Processes (by CPU):\n"
            output += f"{'PID':<8} {'Name':<20} {'CPU%':<8} {'MEM%':<8}\n"
            output += "-" * 50 + "\n"
            
            for proc in processes[:10]:
                output += f"{proc['pid']:<8} {proc['name'][:20]:<20} {proc['cpu_percent'] or 0:<8.1f} {proc['memory_percent'] or 0:<8.1f}\n"
            
            return {"success": True, "output": output, "error": None}
        except Exception as e:
            return {"success": False, "output": "", "error": str(e)}
    
    def _handle_uptime(self):
        boot_time = datetime.fromtimestamp(psutil.boot_time())
        uptime = datetime.now() - boot_time
        
        output = f"⏰ System uptime: {uptime.days} days, {uptime.seconds // 3600} hours, {(uptime.seconds % 3600) // 60} minutes\n"
        output += f"   Boot time: {boot_time.strftime('%Y-%m-%d %H:%M:%S')}"
        
        return {"success": True, "output": output, "error": None}
    
    def _handle_who(self):
        import getpass
        username = getpass.getuser()
        return {"success": True, "output": f"👤 {username}", "error": None}
    
    def _handle_history(self, parts):
        if not command_history:
            return {"success": True, "output": "No command history", "error": None}
        
        limit = 20
        if len(parts) > 1 and parts[1].isdigit():
            limit = int(parts[1])
        
        history_output = []
        for i, entry in enumerate(command_history[-limit:], 1):
            timestamp = datetime.fromisoformat(entry['timestamp']).strftime('%H:%M:%S')
            history_output.append(f"{i:3d}  {timestamp}  {entry['command']}")
        
        return {"success": True, "output": "\n".join(history_output), "error": None}
    
    def _handle_help(self):
        help_text = """
Enhanced Terminal Commands:

📁 File Operations:
  ls [-a] [-l]    List directory contents
  cd <dir>        Change directory
  pwd             Print working directory
  mkdir [-p] <dir> Create directory
  rmdir <dir>     Remove empty directory
  rm [-r] [-f] <file> Remove file/directory
  cp [-r] <src> <dst> Copy file/directory
  mv <src> <dst>  Move/rename file/directory
  touch <file>    Create empty file
  cat <file>      Display file contents
  find <pattern>  Find files/directories
  grep <pattern> <file> Search in file

🖥️  System Monitoring:
  cpu             CPU usage and info
  mem/memory      Memory usage
  disk            Disk usage
  ps/processes    Running processes
  uptime          System uptime
  who             Current user

🔧 Utilities:
  echo <text>     Print text
  date            Current date/time
  clear           Clear screen
  history [n]     Command history
  help            This help message
  ko              System status

💡 Use -h or --help with commands for more options
        """
        return {"success": True, "output": help_text.strip(), "error": None}
    
    def _handle_rmdir(self, parts):
        if len(parts) < 2:
            return {"success": False, "output": "", "error": "rmdir: missing operand"}
        
        removed_dirs = []
        for dir_name in parts[1:]:
            dir_path = os.path.join(current_dir, dir_name)
            try:
                os.rmdir(dir_path)
                removed_dirs.append(dir_name)
            except OSError as e:
                return {"success": False, "output": "", "error": f"rmdir: failed to remove '{dir_name}': {str(e)}"}
        
        return {"success": True, "output": f"📁 Removed: {', '.join(removed_dirs)}", "error": None}
    
    def _execute_system_command(self, command):
        """Execute system commands safely"""
        try:
            result = subprocess.run(
                command.split(),
                cwd=current_dir,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                return {"success": True, "output": result.stdout.strip(), "error": None}
            else:
                return {"success": False, "output": result.stdout.strip(), "error": result.stderr.strip()}
        
        except subprocess.TimeoutExpired:
            return {"success": False, "output": "", "error": "Command timed out"}
        except FileNotFoundError:
            return {"success": False, "output": "", "error": f"Command not found: {command.split()[0]}"}
        except Exception as e:
            return {"success": False, "output": "", "error": str(e)}

# Initialize command processor
terminal = TerminalCommands()

def interpret_natural_language(query):
    """Basic natural language interpretation"""
    query = query.lower().strip()
    
    # Pattern matching for common requests
    patterns = [
        (r"create.*folder.*called\s+(\w+)", lambda m: f"mkdir {m.group(1)}"),
        (r"make.*directory.*called\s+(\w+)", lambda m: f"mkdir {m.group(1)}"),
        (r"list.*files", lambda m: "ls"),
        (r"show.*files", lambda m: "ls -la"),
        (r"what.*current.*directory", lambda m: "pwd"),
        (r"where.*am.*i", lambda m: "pwd"),
        (r"delete.*file.*(\w+)", lambda m: f"rm {m.group(1)}"),
        (r"remove.*file.*(\w+)", lambda m: f"rm {m.group(1)}"),
        (r"copy.*(\w+).*to.*(\w+)", lambda m: f"cp {m.group(1)} {m.group(2)}"),
        (r"move.*(\w+).*to.*(\w+)", lambda m: f"mv {m.group(1)} {m.group(2)}"),
        (r"show.*cpu", lambda m: "cpu"),
        (r"show.*memory", lambda m: "mem"),
        (r"system.*processes", lambda m: "processes"),
        (r"running.*processes", lambda m: "processes"),
        (r"clear.*screen", lambda m: "clear"),
        (r"go.*to.*(\w+)", lambda m: f"cd {m.group(1)}"),
        (r"change.*directory.*to.*(\w+)", lambda m: f"cd {m.group(1)}"),
        (r"find.*file.*(\w+)", lambda m: f"find {m.group(1)}"),
        (r"search.*for.*(\w+)", lambda m: f"find {m.group(1)}"),
    ]
    
    for pattern, command_func in patterns:
        match = re.search(pattern, query)
        if match:
            return command_func(match)
    
    return None

# Flask Routes
@app.route("/api/echo", methods=["POST"])
def execute_command():
    data = request.json
    command = data.get("command", "").strip()
    
    if not command:
        return jsonify({"success": False, "output": "", "error": "No command provided"})
    
    # Try natural language interpretation first
    if command.startswith("?") or len(command.split()) > 3:
        interpreted = interpret_natural_language(command.lstrip("?"))
        if interpreted:
            result = terminal.execute_command(interpreted)
            result["interpreted_command"] = interpreted
            return jsonify(result)
    
    # Execute regular command
    result = terminal.execute_command(command)
    return jsonify(result)

@app.route("/api/autocomplete", methods=["POST"])
def autocomplete():
    data = request.json
    partial_command = data.get("command", "").strip()
    
    if not partial_command:
        return jsonify({"suggestions": []})
    
    suggestions = []
    parts = partial_command.split()
    
    if len(parts) == 1:
        commands = ["ls", "cd", "pwd", "mkdir", "rm", "cp", "mv", "touch", "cat", 
                   "grep", "find", "cpu", "mem", "disk", "processes", "clear", 
                   "history", "help", "date", "uptime", "who", "ko"]
        suggestions = [cmd for cmd in commands if cmd.startswith(parts[0])]
    else:
        try:
            current_input = parts[-1]
            files = os.listdir(current_dir)
            suggestions = [f for f in files if f.startswith(current_input)]
        except:
            suggestions = []
    
    return jsonify({"suggestions": suggestions[:10]})

@app.route("/api/history", methods=["GET"])
def get_history():
    return jsonify({"history": command_history})

@app.route("/api/status", methods=["GET"])
def get_status():
    return jsonify({
        "current_directory": current_dir,
        "system": {
            "cpu": psutil.cpu_percent(),
            "memory": psutil.virtual_memory().percent,
            "disk": psutil.disk_usage('/').percent
        }
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)

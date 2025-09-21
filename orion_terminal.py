# orion_terminal.py
import os
import shutil
import psutil
import curses
from colorama import Fore, Style, init

# Command history and auto-completion
try:
    import readline  # Linux/macOS
except ImportError:
    import pyreadline as readline  # Windows, pip install pyreadline3

init(autoreset=True)

# ---------------- Command History ---------------- #
HISTORY_FILE = ".orion_history"
try:
    readline.read_history_file(HISTORY_FILE)
except FileNotFoundError:
    pass

import atexit
atexit.register(readline.write_history_file, HISTORY_FILE)

# ---------------- Auto-Completion ---------------- #
COMMANDS = [
    "cpu", "mem", "status", "top", "dashboard",
    "ls", "cd", "pwd", "mkdir", "rm", "mv", "help", "exit"
]

def completer(text, state):
    options = [cmd for cmd in COMMANDS if cmd.startswith(text)]
    if state < len(options):
        return options[state]
    else:
        return None

readline.set_completer(completer)
readline.parse_and_bind("tab: complete")

# ---------------- System Monitoring ---------------- #
def show_cpu():
    cpu_percent = psutil.cpu_percent(interval=1)
    color = Fore.RED if cpu_percent > 80 else Fore.YELLOW if cpu_percent > 50 else Fore.GREEN
    bar = '#' * int(cpu_percent // 2)
    print(f"CPU Usage: {color}[{bar:<50}]{Style.RESET_ALL} {cpu_percent}%")

def show_mem():
    mem = psutil.virtual_memory()
    used = mem.used / (1024**3)
    total = mem.total / (1024**3)
    percent = mem.percent
    color = Fore.RED if percent > 80 else Fore.YELLOW if percent > 50 else Fore.CYAN
    bar = '#' * int(percent // 2)
    print(f"Memory Usage: {color}[{bar:<50}]{Style.RESET_ALL} {percent}% ({used:.2f}GB / {total:.2f}GB)")

def cmd_top(n=5):
    try:
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent']):
            processes.append(proc.info)
        processes = sorted(processes, key=lambda x: x['cpu_percent'], reverse=True)
        print(f"{Fore.YELLOW}{'PID':<10}{'CPU%':<10}{'Process Name'}{Style.RESET_ALL}")
        for p in processes[:n]:
            print(f"{p['pid']:<10}{p['cpu_percent']:<10}{p['name']}")
    except Exception as e:
        print(Fore.RED + f"Error fetching processes: {e}" + Style.RESET_ALL)

# ---------------- File & Directory Operations ---------------- #
def cmd_ls():
    try:
        for f in os.listdir():
            print(f)
    except Exception as e:
        print(Fore.RED + f"Error listing files: {e}" + Style.RESET_ALL)

def cmd_cd(path):
    try:
        os.chdir(path)
    except FileNotFoundError:
        print(Fore.RED + "Directory not found!" + Style.RESET_ALL)
    except Exception as e:
        print(Fore.RED + f"Error: {e}" + Style.RESET_ALL)

def cmd_pwd():
    try:
        print(os.getcwd())
    except Exception as e:
        print(Fore.RED + f"Error: {e}" + Style.RESET_ALL)

def cmd_mkdir(folder):
    try:
        os.mkdir(folder)
        print(Fore.GREEN + f"Folder '{folder}' created successfully!" + Style.RESET_ALL)
    except FileExistsError:
        print(Fore.RED + "Folder already exists!" + Style.RESET_ALL)
    except Exception as e:
        print(Fore.RED + f"Error: {e}" + Style.RESET_ALL)

def cmd_rm(target):
    try:
        if os.path.isfile(target):
            os.remove(target)
            print(Fore.GREEN + f"File '{target}' removed successfully!" + Style.RESET_ALL)
        elif os.path.isdir(target):
            shutil.rmtree(target)
            print(Fore.GREEN + f"Folder '{target}' removed successfully!" + Style.RESET_ALL)
        else:
            print(Fore.RED + f"'{target}' not found!" + Style.RESET_ALL)
    except Exception as e:
        print(Fore.RED + f"Error: {e}" + Style.RESET_ALL)

# ---------------- Natural Language Interpreter ---------------- #
def interpret_natural_command(nl_command):
    cmd = nl_command.lower()
    if "create" in cmd and "folder" in cmd:
        parts = cmd.split("called")
        if len(parts) == 2:
            folder_name = parts[1].strip()
            return f"mkdir {folder_name}"
    elif "delete" in cmd and "file" in cmd:
        parts = cmd.split("delete")[-1].strip().split()
        if len(parts) >= 1:
            file_name = parts[-1]
            return f"rm {file_name}"
    elif "show" in cmd and "files" in cmd:
        return "ls"
    elif "current folder" in cmd or "where am i" in cmd:
        return "pwd"
    elif "move" in cmd:
        try:
            parts = cmd.split("move")[1].split("to")
            file_name = parts[0].strip()
            folder_name = parts[1].strip()
            return f"mv {file_name} {folder_name}"
        except:
            return None
    elif "cpu" in cmd:
        return "cpu"
    elif "memory" in cmd or "ram" in cmd:
        return "mem"
    elif "status" in cmd:
        return "status"
    elif "top" in cmd:
        return "top"
    elif "dashboard" in cmd:
        return "dashboard"
    else:
        return None

# ---------------- Live Dashboard ---------------- #
def draw_dashboard(stdscr):
    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.timeout(1000)  # Refresh every 1 second

    while True:
        stdscr.clear()
        height, width = stdscr.getmaxyx()

        # CPU
        cpu_percent = psutil.cpu_percent(interval=None)
        cpu_bar_len = int((width - 20) * cpu_percent / 100)
        stdscr.addstr(1, 2, f"CPU Usage: {cpu_percent:5.1f}%")
        stdscr.addstr(2, 2, "[" + "#" * cpu_bar_len + "-" * (width - 20 - cpu_bar_len) + "]")

        # Memory
        mem = psutil.virtual_memory()
        mem_percent = mem.percent
        mem_used = mem.used / (1024**3)
        mem_total = mem.total / (1024**3)
        mem_bar_len = int((width - 30) * mem_percent / 100)
        stdscr.addstr(4, 2, f"Memory Usage: {mem_percent:5.1f}% ({mem_used:.2f}GB / {mem_total:.2f}GB)")
        stdscr.addstr(5, 2, "[" + "#" * mem_bar_len + "-" * (width - 30 - mem_bar_len) + "]")

        # Disk
        disk = psutil.disk_usage('/')
        disk_percent = disk.percent
        disk_used = disk.used / (1024**3)
        disk_total = disk.total / (1024**3)
        disk_bar_len = int((width - 30) * disk_percent / 100)
        stdscr.addstr(7, 2, f"Disk Usage: {disk_percent:5.1f}% ({disk_used:.2f}GB / {disk_total:.2f}GB)")
        stdscr.addstr(8, 2, "[" + "#" * disk_bar_len + "-" * (width - 30 - disk_bar_len) + "]")

        # Top Processes
        stdscr.addstr(10, 2, "Top 5 CPU-consuming Processes:")
        processes = sorted(
            psutil.process_iter(['pid', 'name', 'cpu_percent']),
            key=lambda x: x.info['cpu_percent'],
            reverse=True
        )
        for i, proc in enumerate(processes[:5]):
            stdscr.addstr(11 + i, 4, f"{proc.info['pid']:>5} | {proc.info['cpu_percent']:>5.1f}% | {proc.info['name'][:30]}")

        # Footer
        stdscr.addstr(height-2, 2, "Press 'q' to exit dashboard")

        stdscr.refresh()

        try:
            key = stdscr.getkey()
            if key.lower() == 'q':
                break
        except:
            pass

# ---------------- Main Terminal ---------------- #
# ---------------- Main Terminal ---------------- #
def terminal():
    os.system('cls' if os.name == 'nt' else 'clear')
    print(f"{Fore.MAGENTA}Welcome to Orion Terminal! Type 'help' for commands.{Style.RESET_ALL}")

    while True:
        user_input = input(f"{Fore.BLUE}$> {Style.RESET_ALL}").strip()

        if user_input.lower() == "exit":
            print("Exiting Orion Terminal...")
            break
        elif user_input.lower() == "help":
            print("""
System Monitoring:
  cpu       → CPU usage
  mem       → Memory usage
  status    → CPU + Memory usage
  top [N]   → Show top N CPU-consuming processes (default 5)
  dashboard → Live real-time system dashboard

File & Directory Operations:
  ls        → List files/folders
  cd DIR    → Change directory
  pwd       → Show current directory
  mkdir DIR → Create folder
  rm FILE/FOLDER → Delete file/folder
  mv FILE DIR → Move file to folder

Other:
  help      → Show this help
  exit      → Exit terminal

You can also type commands in natural language, e.g.,
  'Create a folder called test'
  'Delete file1.txt'
  'Move file1.txt to test'
  'Show me all files in the folder'
  'Check CPU usage'
""")
        else:
            mapped_cmd = interpret_natural_command(user_input)
            cmd = mapped_cmd if mapped_cmd else user_input

            # Execute commands
            if cmd.lower() == "cpu":
                show_cpu()
            elif cmd.lower() == "mem":
                show_mem()
            elif cmd.lower() == "status":
                show_cpu()
                show_mem()
            elif cmd.lower().startswith("top"):
                parts = cmd.split()
                if len(parts) == 2 and parts[1].isdigit():
                    cmd_top(int(parts[1]))
                else:
                    cmd_top()
            elif cmd.lower() == "dashboard":
                try:
                    import curses
                    curses.wrapper(draw_dashboard)
                except Exception as e:
                    print(Fore.RED + f"Error launching dashboard: {e}" + Style.RESET_ALL)
            elif cmd.startswith("cd "):
                path = cmd[3:].strip()
                cmd_cd(path)
            elif cmd.lower() == "pwd":
                cmd_pwd()
            elif cmd.lower() == "ls":
                cmd_ls()
            elif cmd.startswith("mkdir "):
                folder = cmd[6:].strip()
                cmd_mkdir(folder)
            elif cmd.startswith("rm "):
                target = cmd[3:].strip()
                cmd_rm(target)
            elif cmd.startswith("mv "):
                try:
                    parts = cmd[3:].strip().split()
                    file_name = parts[0]
                    folder_name = parts[1]
                    shutil.move(file_name, folder_name)
                    print(Fore.GREEN + f"Moved '{file_name}' to '{folder_name}'" + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"Error moving file: {e}" + Style.RESET_ALL)
            else:
                print(Fore.RED + "Command not recognized! Type 'help' for commands." + Style.RESET_ALL)
if __name__ == "__main__":
    terminal()

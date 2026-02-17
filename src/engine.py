
import subprocess
import threading
import time
import queue

class Engine:
    def __init__(self, engine_path):
        self.engine_path = engine_path
        self.process = None
        self.output_queue = queue.Queue()
        self.is_running = False
        self.reader_thread = None

    def start(self):
        try:
            self.process = subprocess.Popen(
                self.engine_path,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                bufsize=1
            )
            self.is_running = True
            self.reader_thread = threading.Thread(target=self._read_stdout)
            self.reader_thread.daemon = True
            self.reader_thread.start()
            
            self.send_command("uci")
            # Wait for uciok with timeout
            start_time = time.time()
            while time.time() - start_time < 5: # 5 seconds timeout
                line = self.read_line()
                if line and line.strip() == "uciok":
                    print("Engine initialized successfully.")
                    break
            else:
                print("Warning: Engine did not respond with 'uciok' within 5 seconds.")
                    
        except Exception as e:
            print(f"Error starting engine: {e}")
            self.is_running = False

    def _read_stdout(self):
        while self.is_running and self.process:
            try:
                line = self.process.stdout.readline()
                if line:
                    self.output_queue.put(line.strip())
                else:
                    break
            except Exception:
                break

    def send_command(self, command):
        if self.is_running and self.process:
            try:
                self.process.stdin.write(command + "\n")
                self.process.stdin.flush()
            except Exception as e:
                print(f"Error sending command: {e}")

    def read_line(self, timeout=0.1):
        try:
            return self.output_queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def get_best_move(self, fen, time_limit=1000):
        if not self.is_running:
            return None
            
        # time_limit in milliseconds
        self.send_command("ucinewgame") # Reset internal state
        self.send_command(f"position fen {fen}")
        self.send_command(f"go movetime {time_limit}")
        
        best_move = None
        start_time = time.time()
        max_wait = (time_limit / 1000) + 2 # wait a bit longer than thinking time
        
        while time.time() - start_time < max_wait:
            line = self.read_line(timeout=0.1)
            if line:
                if line.startswith("bestmove"):
                    parts = line.split()
                    if len(parts) >= 2:
                        best_move = parts[1]
                    break
        
        if not best_move:
            print("Warning: Engine did not return bestmove.")
            
        return best_move

    def stop(self):
        self.is_running = False
        if self.process:
            self.send_command("quit")
            try:
                self.process.terminate()
            except:
                pass
            self.process = None

import subprocess
import threading
import time
import re
import logging
import sys
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class GDBController:
    """Handles low-level communication with GDB via MI2."""

    def __init__(self, gdb_path="gdb", sysroot=None, solib_search_path=None, mock=False):
        self.gdb_path = gdb_path
        self.sysroot = sysroot
        self.solib_search_path = solib_search_path
        self.process = None
        self.lock = threading.Lock()
        self.mock = mock

    def start(self):
        """Starts the GDB process with MI2 interpreter."""
        if self.mock:
            logger.info("Starting GDB in MOCK mode.")
            return

        cmd = [self.gdb_path, "--interpreter=mi2", "--quiet"]
        try:
            self.process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            logger.info(f"GDB started ({self.gdb_path}).")
            # Consume initial GDB greeting
            self._consume_output(timeout=1.0)
            
            # Set paths if provided
            if self.sysroot:
                logger.info(f"Setting sysroot to: {self.sysroot}")
                self.send_command(f"-gdb-set sysroot {self.sysroot}")
            
            if self.solib_search_path:
                logger.info(f"Setting solib-search-path to: {self.solib_search_path}")
                self.send_command(f"-gdb-set solib-search-path {self.solib_search_path}")
                
        except FileNotFoundError:
            logger.error(f"GDB executable not found at '{self.gdb_path}'.")
            raise

    def stop(self):
        """Stops the GDB process."""
        if self.process:
            try:
                self.send_command("-gdb-exit")
            except:
                pass
            self.process.terminate()
            self.process = None

    def send_command(self, command: str, timeout: float = 5.0) -> List[Dict[str, Any]]:
        """Sends a command to GDB and returns structured output."""
        if self.mock:
            return self._mock_response(command)

        if not self.process:
            raise RuntimeError("GDB is not running.")

        with self.lock:
            full_cmd = f"{command}\n"
            logger.debug(f"Sending: {command}")
            try:
                self.process.stdin.write(full_cmd)
                self.process.stdin.flush()
                return self._consume_output(timeout)
            except BrokenPipeError:
                raise RuntimeError("GDB process seems to have died.")

    def _consume_output(self, timeout: float) -> List[Dict[str, Any]]:
        """Reads output from GDB until the prompt (gdb) is found."""
        output_lines = []
        parsed_results = []
        start_time = time.time()
        
        while True:
            # Check for timeout
            if time.time() - start_time > timeout:
                logger.warning("GDB command timed out.")
                break

            line = self.process.stdout.readline()
            if not line:
                break
            
            line = line.strip()
            if not line:
                continue

            logger.debug(f"GDB Output: {line}")
            output_lines.append(line)

            if line == "(gdb)":
                break
            
            # Basic parsing of result records (starts with ^)
            if line.startswith('^'):
                parsed_results.append(self._parse_mi_record(line))
            elif line.startswith('~'):
                # Console stream output, unescape and collect
                text = line[2:-1] # Remove ~" and closing "
                text = text.replace(r'\n', '\n').replace(r'\t', '\t').replace(r'\"', '"')
                parsed_results.append({"type": "console", "payload": text})
        
        return parsed_results

    def _parse_mi_record(self, record: str) -> Dict[str, Any]:
        """Very basic MI record parser."""
        record = record.strip()
        if not record:
            return {}

        result = {}
        if record.startswith('^'):
            # Result record: ^done,key="val",...
            record = record[1:]
            parts = record.split(",", 1)
            result["status"] = parts[0]
            if len(parts) > 1:
                result.update(self._parse_key_values(parts[1]))
        elif record.startswith('*'):
             # Async record: *stopped,reason="...",...
            record = record[1:]
            parts = record.split(",", 1)
            result["type"] = parts[0]
            if len(parts) > 1:
                result.update(self._parse_key_values(parts[1]))
        
        return result

    def _parse_key_values(self, text: str) -> Dict[str, Any]:
        """Parses MI key-value pairs like key="value",group={...}."""
        data = {}
        
        # Matches key="value"
        simple_matches = re.finditer(r'([a-zA-Z0-9_-]+)="([^"]*)"', text)
        for m in simple_matches:
            data[m.group(1)] = m.group(2).replace(r'\"', '"').replace(r'\\', '\\')
            
        if "stack=[" in text:
             start = text.find("stack=[")
             if start != -1:
                 data["raw_stack_text"] = text[start:]

        if "locals=[" in text:
             start = text.find("locals=[")
             if start != -1:
                 # capture everything from locals=...
                 data["locals"] = text[start:]
        
        return data

    def _mock_response(self, command: str) -> List[Dict[str, Any]]:
        """Returns mock responses for testing."""
        logger.info(f"[MOCK] Processing command: {command}")
        
        if "-file-exec-and-symbols" in command:
            return [{"status": "done"}]
        
        if "-target-select core" in command:
            return [{"status": "done"}]
            
        if "-thread-info" in command:
            return [{
                "status": "done", 
                "threads": '[{id="1",target-id="Thread 0x1234",frame={level="0",addr="0x00",func="crash_function",args=[]},state="stopped"}]'
            }]
            
        if "-stack-list-frames" in command:
            return [{
                "status": "done",
                "raw_data": 'stack=[frame={level="0",addr="0x4005d5",func="crash_function",file="crash_demo.c",line="25"},frame={level="1",addr="0x400600",func="main",file="crash_demo.c",line="50"}]',
                "raw_stack_text": 'stack=[frame={level="0",addr="0x4005d5",func="crash_function",file="crash_demo.c",line="25"},frame={level="1",addr="0x400600",func="main",file="crash_demo.c",line="50"}]'
            }]
            
        if "info proc mappings" in command:
            return [{"status": "done"}]
            
        if "-stack-list-locals" in command:
            return [{
                "status": "done",
                "locals": '[{name="i",value="42"},{name="ptr",value="0x0"}]'
            }]
            
        return [{"status": "done"}]

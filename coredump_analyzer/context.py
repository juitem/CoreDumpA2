import re
import logging
from typing import List, Dict, Any, Set, Optional
from gdb_controller import GDBController

logger = logging.getLogger(__name__)

class AnalysisContext:
    """Shared state for the analysis session."""
    def __init__(self, controller: Optional[GDBController], core_path: str, exec_path: str):
        self.controller = controller
        self.core_path = core_path
        self.exec_path = exec_path
        self.threads = []
        self.current_thread = None
        self.stack_frames = []
        self.memory_cache = {}
        self.findings = []
        self.triggered_plugins = set()
        self.stop_reason = {}
        self.hints = {} # [NEW] Log-Guided Analysis Hints

    def add_finding(self, finding: str, data: Dict[str, Any] = None):
        if data is None:
            data = {}
        data['message'] = finding
        self.findings.append(data)
        logger.info(f"Finding: {finding}")

    def hydrate(self):
        """Populates the context with initial data from GDB."""
        # 2. Get Threads
        threads_res = self.controller.send_command("-thread-info")
        # (Thread parsing logic omitted for brevity in prototype, but place for it)

        # 3. Get Stack
        frames_res = self.controller.send_command("-stack-list-frames")
        logger.debug(f"DEBUG: Raw frames response: {frames_res}")
        
        for record in frames_res:
             if "raw_stack_text" in record:
                 raw_text = record["raw_stack_text"]
                 
                 frame_iter = re.finditer(r'frame={([^}]+)}', raw_text)
                 for match in frame_iter:
                     content = match.group(1)
                     
                     func_match = re.search(r'func="([^"]+)"', content)
                     addr_match = re.search(r'addr="([^"]+)"', content)
                     file_match = re.search(r'file="([^"]+)"', content)
                     line_match = re.search(r'line="([^"]+)"', content)
                     
                     frame_info = {
                         "func": func_match.group(1) if func_match else "??",
                         "addr": addr_match.group(1) if addr_match else "??",
                         "file": file_match.group(1) if file_match else "??",
                         "line": line_match.group(1) if line_match else "??"
                     }
                     
                     if frame_info["func"] != "??":
                         self.stack_frames.append(frame_info)
             
             # Fallback
             if "func" in record:
                 self.stack_frames.append({
                     "func": record.get("func", "??"),
                     "addr": record.get("addr", "??"),
                     "file": record.get("file", "??"),
                     "line": record.get("line", "??")
                 })

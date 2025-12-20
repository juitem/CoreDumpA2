from .base import AnalyzerPlugin, AnalysisContext
import logging
import re

logger = logging.getLogger(__name__)

class DeadlockDetectorPlugin(AnalyzerPlugin):
    """
    Detects deadlocks by analyzing threads blocked on mutexes.
    Builds a Wait-For Graph (WFG) and checks for cycles.
    """
    
    @property
    def name(self) -> str:
        return "DeadlockDetector"

    def run(self, context: AnalysisContext) -> bool:
        logger.info("Starting Deadlock Analysis...")
        
        # 1. Get all threads
        threads = self._get_threads(context)
        if not threads:
            logger.warning("No threads found for deadlock analysis.")
            return False
            
        # 2. Build Wait-For Graph
        # Node: Thread ID
        # Edge: T1 -> T2 (T1 is waiting for a lock held by T2)
        adj_list = {} # { tid: [waiting_for_tid] }
        
        for tid, thread_info in threads.items():
            # Check if thread is waiting on a lock
            blocked_mutex = self._find_blocked_mutex(context, tid, thread_info['frame'])
            
            if blocked_mutex:
                owner_tid = self._get_mutex_owner(context, blocked_mutex)
                if owner_tid is not None:
                    # T_tid is waiting for T_owner_tid
                    logger.info(f"Thread {tid} is waiting for Mutex {hex(blocked_mutex)} held by Thread {owner_tid}")
                    if tid not in adj_list:
                        adj_list[tid] = []
                    adj_list[tid].append(owner_tid)
                else:
                    logger.info(f"Thread {tid} is waiting for Mutex {hex(blocked_mutex)} but owner unknown.")
        
        # 3. Detect Cycles
        cycles = self._find_cycles(adj_list)
        
        if cycles:
            for cycle in cycles:
                # Format: T1 -> T2 -> T1
                cycle_str = " -> ".join(map(str, cycle)) + " -> " + str(cycle[0])
                
                # Detailed info
                details = []
                for tid in cycle:
                    info = threads.get(tid, {})
                    frame_info = info.get('frame_info', 'Unknown Frame')
                    details.append(f"Thread {tid} ({frame_info})")
                
                details_str = "\n   ".join(details)
                
                finding = f"DEADLOCK DETECTED! Cycle found in threads: {cycle_str}\n   Details:\n   {details_str}"
                context.add_finding(finding)
                logger.warning(finding)
        else:
            logger.info("No deadlock cycles found.")

        return bool(cycles)

    def trigger(self, context: AnalysisContext) -> bool:
        return True

    def _get_threads(self, context) -> dict:
        """
        Returns { '1': {'target-id': '...', 'frame': {...}}, ... }
        Uses -thread-info
        """
        resp = context.controller.send_command("-thread-info")
        threads = {}
        for r in resp:
            # GDB MI returns 'threads=[{...}, {...}]'
            # But GDBController simple parser might just give list of thread dicts if it parses nested list?
            # Actually GDBController _parse_key_values puts list string in 'threads' key if it exists?
            # Let's check GDBController implementation again or assume output.
            pass 
        
        # Easier: parse CLI output of "info threads" or use context if already hydrated?
        # Context usually has context.threads if hydrated? context.hydrate() does partial implementation?
        # Let's implemented manual parsing for robustness or reuse context if available.
        # Check context.py? Assuming raw call for now.
        
        # Let's try raw CLI "info threads" parsing as it's often safer than MI complexity without proper libraries
        # Scan for "Id   Target Id         Frame"
        # 1    Thread 0x... (LWP 123) 0x... in func...
        
        # Actually let's just loop over threads using GDB's convenience
        # "thread apply all bt 1" is good to see where everyone is.
        # But for structured data, let's look at what available commands we have.
        
        # Implementation via "-thread-info"
        resp = context.controller.send_command("-thread-info")
        # Python naive parsing of the 'threads=[...]' string from MI might be hard.
        # Let's rely on basic CLI `info threads` for now.
        
        resp = context.controller.send_command("info threads")
        # Parse:
        #   Id   Target Id                               Frame 
        # * 1    Thread 0x7ffff7c00740 (LWP 16212) "demo" 0x0000000000401178 in main ...
        #   2    Thread ...
        
        threads_map = {}
        target_id_map = {} # LWP -> GDB ID
        
        curr_lines = []
        for r in resp:
            if r.get("type") == "console":
                curr_lines.append(r.get("payload", "").strip())
                
        for line in curr_lines:
            # Capture extra info at the end of the line
            match = re.search(r"^[\*\s]*(\d+)\s+Thread\s+0x[0-9a-f]+\s+\(LWP\s+(\d+)\)\s+(.*)$", line)
            if match:
                gdb_id = int(match.group(1))
                lwp = int(match.group(2))
                frame_info = match.group(3).strip()
                threads_map[gdb_id] = {'lwp': lwp, 'frame': {}, 'frame_info': frame_info} 
                target_id_map[lwp] = gdb_id
        
        return threads_map

    def _find_blocked_mutex(self, context, tid, frame):
        # 1. Switch to thread
        context.controller.send_command(f"-thread-select {tid}")
        
        # 2. Check backtrace for __lll_lock_wait or pthread_mutex_lock
        bt_resp = context.controller.send_command("bt 5")
        
        is_blocked = False
        wait_func = ""
        
        output = ""
        for r in bt_resp:
             if r.get("type") == "console":
                 output += r.get("payload", "")
        
        # Common blocking functions:
        # __lll_lock_wait (in pthread_mutex_lock)
        # __pthread_mutex_lock
        
        if "__lll_lock_wait" in output or "pthread_mutex_lock" in output:
             is_blocked = True
        
        if not is_blocked:
            return None
            
        # 3. Find Mutex Address
        # In x86_64, arg1 is in RDI. In ARM/AArch, R0/X0.
        # We need ArchStrategy!
        # For now, let's just peek at context or infer. 
        # But we need registers of THAT thread.
        
        # "info registers" after thread select gives registers of that thread.
        context.controller.send_command(f"frame 0") # Go to top frame? 
        # Typically the waiting loop is deep.
        # Mutex ptr is passed down.
        # Often RDI (x86) in 'pthread_mutex_lock' frame.
        
        # Let's try to find frame for 'pthread_mutex_lock'
        # Then read RDI (x86) / R0 (ARM).
        # We need architecture detection here again...
        # Instead of generic ArchStrategy usage which is local to one file,
        # we might need to duplicate specific register name logic or import it.
        # Let's assume x86_64 for MVP or try check 'show arch' again?
        # Actually we can just try to read "mutex" variable if symbols present?
        # Or look at registers.
        
        reg_to_read = "rdi" # Default x86
        # Quick arch check hack or import
        # (Assuming x86 for this demo, will refactor later for multi-arch consistency)
        
        # Find frame number for pthread_mutex_lock
        # output has lines like "#2  0x... in __pthread_mutex_lock (mutex=0x404060) ..."
        # GDB often prints args!
        
        # Try specific regex first
        match = re.search(r"pthread_mutex_lock.*\(mutex=(0x[0-9a-f]+)\)", output)
        if match:
             mutex_addr = int(match.group(1), 16)
             return mutex_addr
             
        # Fallback: Relaxed regex
        match = re.search(r"mutex=(0x[0-9a-f]+)", output)
        if match:
             mutex_addr = int(match.group(1), 16)
             return mutex_addr

        return None

    def _get_mutex_owner(self, context, mutex_addr):
        # Inspect pthread_mutex_t.__data.__owner
        
        cmd = f"p ((pthread_mutex_t*){hex(mutex_addr)})->__data.__owner"
        resp = context.controller.send_command(cmd)
        
        # Output: $1 = 12345
        for r in resp:
            if r.get("type") == "console":
                payload = r.get("payload", "").strip()
                match = re.search(r"=\s+(\d+)", payload)
                if match:
                    lwp_id = int(match.group(1))
                    
                    # Owner is LWP ID. Map to GDB ID.
                    # We need the map from _get_threads
                    # Re-getting mapping is expensive. Let's cache or refresh.
                    # For MVP, let's refresh mapping quick.
                    mapping = self._get_lwp_mapping(context)
                    return mapping.get(lwp_id) # Returns GDB Thread ID
                    
        return None

    def _get_lwp_mapping(self, context):
        resp = context.controller.send_command("info threads")
        mapping = {}
        curr_lines = []
        for r in resp:
             if r.get("type") == "console":
                 curr_lines.append(r.get("payload", "").strip())
        for line in curr_lines:
             match = re.search(r"(\d+)\s+Thread\s+0x[0-9a-f]+\s+\(LWP\s+(\d+)\)", line)
             if match:
                 mapping[int(match.group(2))] = int(match.group(1))
        return mapping

    def _find_cycles(self, adj):
        # adj: { node: [neighbors] }
        visited = set()
        stack = set()
        cycles = []
        
        def visit(node, path):
            if node in stack:
                # Cycle found
                cycle_part = path[path.index(node):]
                cycles.append(cycle_part)
                return
            if node in visited:
                return
            
            visited.add(node)
            stack.add(node)
            path.append(node)
            
            for neighbor in adj.get(node, []):
                visit(neighbor, path)
                
            path.pop()
            stack.remove(node)
            
        for node in list(adj.keys()):
            visit(node, [])
            
        return cycles

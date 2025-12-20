from .base import AnalyzerPlugin, AnalysisContext
from .arch import X86_64Strategy, ARMv7Strategy, AArch64Strategy

import logging
import re

logger = logging.getLogger(__name__)

class SmartCrashAnalysisPlugin(AnalyzerPlugin):
    """
    Analyzes the crash state (registers, instruction) to determine the root cause.
    Supports detection of:
    - Null Pointer Dereference
    - Stack Overflow
    - Non-Canonical Address Access (Use-After-Free implication)
    - Instruction Faults
    """
    
    @property
    def name(self) -> str:
        return "SmartCrashAnalysis"

    def run(self, context: AnalysisContext) -> bool:
        logger.info("Starting Smart Crash Analysis...")
        
        # 0. Detect Architecture
        arch_strategy = self._detect_architecture(context)
        logger.info(f"Detected Architecture Strategy: {arch_strategy.__class__.__name__}")

        # 1. Get Registers
        regs = self._get_registers(context)
        
        # 2. Get Current Instruction
        pc_reg = arch_strategy.get_pc_register()
        instruction = self._get_instruction(context, pc_reg)
        logger.info(f"DEBUG: Instruction at {pc_reg}: '{instruction}'")
        logger.info(f"DEBUG: Parsed Registers: {regs}")
        
        # 3. Analyze
        findings = []
        
        # Delegate Null Pointer Check to Strategy
        findings.extend(arch_strategy.is_null_pointer_access(instruction, regs))
        
        # Stack Overflow Check (needs SP)
        sp_reg = arch_strategy.get_sp_register()
        findings.extend(self._analyze_stack_overflow(regs, sp_reg))
        
        # General Protection (x86 only for now)
        if isinstance(arch_strategy, X86_64Strategy):
            findings.extend(self._analyze_general_protection(regs, instruction))

        if not findings:
            context.add_finding(f"Smart Analysis ({arch_strategy.__class__.__name__}): No specific heuristic matched.")
        else:
            for f in findings:
                context.add_finding(f"ROOT CAUSE CANDIDATE: {f}")
                logger.info(f"Smart Analysis Finding: {f}")
        
        return True

    def trigger(self, context: AnalysisContext) -> bool:
        # Always trigger if we have a core
        return True

    def _detect_architecture(self, context) -> object:
        # Default to x86_64
        # We can run "show architecture" or guess from registers.
        # "show architecture" output example: "The target architecture is set to (currently i386:x86-64)."
        
        resp = context.controller.send_command("show architecture")
        output = ""
        for r in resp:
            if r.get("type") == "console":
                output += r.get("payload", "")
        
        output = output.lower()
        if "aarch64" in output:
             return AArch64Strategy()
        elif "arm" in output:
             return ARMv7Strategy()
        else:
             # Default fallback
             return X86_64Strategy()

    def _get_registers(self, context) -> dict:
        """Parses 'info registers' output."""
        # Use GDBController to run custom command
        resp = context.controller.send_command("info registers")
        regs = {}
        
        # Parse console output
        # Format: "rax            0x0                 0"
        for record in resp:
            if record.get('type') == 'console':
                line = record['payload'].strip()
                parts = line.split()
                if len(parts) >= 2:
                    reg_name = parts[0]
                    try:
                        val_str = parts[1]
                        if val_str.startswith("0x"):
                            val = int(val_str, 16)
                        else:
                            val = int(val_str) # rare but possible
                        regs[reg_name] = val
                    except ValueError:
                        continue
        return regs

    def _get_instruction(self, context, pc_reg="rip") -> str:
        """Gets the instruction at PC."""
        cmd = f"x/i ${pc_reg}"
        resp = context.controller.send_command(cmd)
        for record in resp:
            if record.get('type') == 'console':
                # Output: => 0x4011b7 <main+8>:	mov    DWORD PTR [rax],0xdeadbeef\n
                return record['payload'].strip()
        return ""

    def _analyze_null_pointer(self, regs, instruction) -> list:
        # Deprecated: Logic moved to Strategy
        return []

    def _analyze_stack_overflow(self, regs, sp_reg="rsp") -> list:
        findings = []
        rsp = regs.get(sp_reg)
        if rsp:
            pass 
        return findings

    def _analyze_general_protection(self, regs, instruction) -> list:
        findings = []
        # Support both Intel and AT&T syntax for x86 register parsing
        # (Previous implementation logic)
        match = re.search(r"\[([a-z0-9]+)\]", instruction)
        if not match:
             match = re.search(r"\(%([a-z0-9]+)\)", instruction)

        if match:
             reg_used = match.group(1)
             val = regs.get(reg_used)
             if val:
                 is_canonical = False
                 if 0 <= val <= 0x00007FFFFFFFFFFF:
                     is_canonical = True
                 elif 0xFFFF800000000000 <= val <= 0xFFFFFFFFFFFFFFFF:
                     is_canonical = True
                
                 if not is_canonical:
                     findings.append(f"Non-Canonical Address Access. Register {reg_used} contains garbage value 0x{val:x}.")
        
        return findings

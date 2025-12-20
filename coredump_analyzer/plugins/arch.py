import re
import logging

logger = logging.getLogger(__name__)

class ArchStrategy:
    """Abstract base class for architecture-specific analysis strategies."""
    def get_pc_register(self) -> str:
        raise NotImplementedError
        
    def get_sp_register(self) -> str:
        raise NotImplementedError

    def parse_instruction(self, instruction: str) -> dict:
        """
        Parses an instruction string into components.
        Returns dict with keys: 'opcode', 'operands', 'raw'
        """
        # Default simple parsing
        parts = instruction.split(None, 1)
        opcode = parts[0] if parts else ""
        operands = parts[1] if len(parts) > 1 else ""
        return {"opcode": opcode, "operands": operands, "raw": instruction}

    def is_null_pointer_access(self, instruction: str, regs: dict) -> list:
        raise NotImplementedError

class X86_64Strategy(ArchStrategy):
    def get_pc_register(self) -> str:
        return "rip"
        
    def get_sp_register(self) -> str:
        return "rsp"

    def is_null_pointer_access(self, instruction: str, regs: dict) -> list:
        findings = []
        # Support both Intel "mov [rax]" and AT&T "mov (%rax)"
        
        # Regex for register usage in memory access
        # Intel: [reg]
        match = re.search(r"\[([a-z0-9]+)\]", instruction)
        if not match:
            # AT&T: (%reg) or offset(%reg)
            match = re.search(r"\(%([a-z0-9]+)\)", instruction)

        if match:
            reg_used = match.group(1)
            val = regs.get(reg_used)
            # Check for exactly 0 or low address
            if val == 0:
                findings.append(f"Null Pointer Dereference detected. Instruction '{instruction}' attempts to access memory at address 0x0 (via register {reg_used}).")
            elif val is not None and val < 0x1000:
                 findings.append(f"Low Pointer Access detected. Register {reg_used} has value 0x{val:x} (near NULL).")
        
        return findings

class ARMv7Strategy(ArchStrategy):
    def get_pc_register(self) -> str:
        return "pc"
        
    def get_sp_register(self) -> str:
        return "sp"

    def is_null_pointer_access(self, instruction: str, regs: dict) -> list:
        findings = []
        # ARM Syntax: ldr r0, [r1] or str r0, [r1, #4]
        # Target is the register inside brackets
        
        match = re.search(r"\[([a-z0-9]+).+\]", instruction) # [r0, ...]
        if not match:
             match = re.search(r"\[([a-z0-9]+)\]", instruction) # [r0]
             
        if match:
            reg_used = match.group(1)
            val = regs.get(reg_used)
            if val == 0:
                findings.append(f"Null Pointer Dereference detected (ARM). Instruction '{instruction}' accesses 0x0 via {reg_used}.")
            elif val is not None and val < 0x1000:
                findings.append(f"Low Pointer Access detected (ARM). Register {reg_used} is 0x{val:x}.")
                
        return findings

class AArch64Strategy(ArchStrategy):
    def get_pc_register(self) -> str:
        return "pc" # GDB usually shows 'pc' for aarch64 too
        
    def get_sp_register(self) -> str:
        return "sp"

    def is_null_pointer_access(self, instruction: str, regs: dict) -> list:
        # Syntax is similar to ARMv7 but registers are x0..x30
        return ARMv7Strategy().is_null_pointer_access(instruction, regs)

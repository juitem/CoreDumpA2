from context import AnalysisContext
from plugins.base import AnalyzerPlugin
import re

class LocalVariablesPlugin(AnalyzerPlugin):
    name = "LocalVariables"

    def run(self, context: AnalysisContext) -> bool:
        # Iterate over top 3 frames
        findings = []
        for frame_idx in range(min(3, len(context.stack_frames))):
            # Select frame
            context.controller.send_command(f"-stack-select-frame {frame_idx}")
            
            # Get locals
            res = context.controller.send_command("-stack-list-locals --simple-values")
            
            found_locals = []
            for record in res:
                if "locals" in record:
                    # Naive regex parse for mock/simple output
                    # In real GDB, MI structure comes as python dicts/lists if parser is good,
                    # but my parser in gdb_controller (based on previous view) might return raw strings if not fully implemented.
                    # Wait, the log showed: ^done,locals=[]
                    # The current parser likely returns the list if it parses correctly.
                    # Let's inspect the parser return in GDBController if possible.
                    # Assuming it returns a list of dictionaries in 'locals' key if parsed, OR the raw string.
                    
                    locals_data = record["locals"]
                    if isinstance(locals_data, list):
                         for loc in locals_data:
                             name = loc.get("name", "??")
                             val = loc.get("value", "??")
                             found_locals.append(f"{name} = {val}")
                    elif isinstance(locals_data, str):
                        # Regex fallback for mock/string output
                        # GDB MI can include type="...", so we use non-greedy match for value
                        matches = re.finditer(r'name="([^"]+)".*?value="([^"]+)"', locals_data)
                        for m in matches:
                            found_locals.append(f"{m.group(1)} = {m.group(2)}")
            
            if found_locals:
                findings.append(f"Frame {frame_idx}: {', '.join(found_locals)}")
            else:
                findings.append(f"Frame {frame_idx}: No locals found.")

        if findings:
            for f in findings:
                 context.add_finding(f"Local Variables: {f}")
        else:
            context.add_finding("No local variables found in top frames.")
            
        return True

    def trigger(self, context: AnalysisContext) -> bool:
        # Always run if we have stack frames
        return len(context.stack_frames) > 0

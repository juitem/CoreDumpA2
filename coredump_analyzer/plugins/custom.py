from .base import AnalyzerPlugin, AnalysisContext
import logging

logger = logging.getLogger(__name__)

class CustomCommandPlugin(AnalyzerPlugin):
    """
    User-defined plugin to execute custom GDB commands.
    Example: 'info registers'
    """
    
    @property
    def name(self) -> str:
        return "CustomCommand"

    def run(self, context: AnalysisContext) -> bool:
        command = "info registers"
        logger.info(f"Executing Custom Command: '{command}'")
        
        # Send command. With updated controller, we should get 'console' records.
        res = context.controller.send_command(command)
        
        output_text = []
        for record in res:
            if record.get("type") == "console":
                output_text.append(record["payload"])
        
        full_output = "".join(output_text).strip()
        
        # Display to console as requested
        print(f"\n[Custom Plugin Result: {command}]")
        print(full_output)
        print("-" * 40)
        
        context.add_finding(f"Custom Command '{command}' executed. Output length: {len(full_output)} chars.")
        # We also log it for the report/log file
        logger.debug(f"Custom Command Output:\n{full_output}")
        
        return True

    def trigger(self, context: AnalysisContext) -> bool:
        # Always run for demonstration
        return True

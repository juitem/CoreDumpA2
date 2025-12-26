import argparse
import sys
import logging
import os
import datetime
import json
import datetime
from typing import List, Dict, Any, Optional


from gdb_controller import GDBController
from context import AnalysisContext
from plugins.base import AnalyzerPlugin
from plugins.basic import BasicInfoPlugin, StackAnalysisPlugin
from plugins.memory import ScanMemoryPlugin, HeapIntegrityPlugin
from plugins.integrity import BitFlipDetectorPlugin
from plugins.variables import LocalVariablesPlugin
from plugins.custom import CustomCommandPlugin
from plugins.smart_crash import SmartCrashAnalysisPlugin
from plugins.deadlock import DeadlockDetectorPlugin

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class PluginRegistry:
    """Manages analysis plugins."""
    def __init__(self):
        self.plugins = []

    def register(self, plugin_cls):
        self.plugins.append(plugin_cls())

    def get_triggered_plugins(self, context: AnalysisContext) -> List[AnalyzerPlugin]:
        to_run = []
        for plugin in self.plugins:
            if plugin.name not in context.triggered_plugins and plugin.trigger(context):
                to_run.append(plugin)
        return to_run


# --- Main Driver ---

def main():
    parser = argparse.ArgumentParser(description="Core Dump Analyzer")
    parser.add_argument("--core", required=True, help="Path to core dump file")
    parser.add_argument("--exec", required=True, help="Path to executable binary")
    parser.add_argument("--gdb-path", default="gdb", help="Path to GDB executable (default: gdb)")
    parser.add_argument("--sysroot", help="Path to system root for shared libraries")
    parser.add_argument("--solib-search-path", help="Path to shared library search path")
    parser.add_argument("--mock", action="store_true", help="Run in mock mode (no GDB required)")
    args = parser.parse_args()

    # Convert to absolute paths
    core_path = os.path.abspath(args.core)
    exec_path = os.path.abspath(args.exec)

    # Create subfolder: reports/<core_basename>_<timestamp>
    core_basename = os.path.basename(core_path)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    subfolder_name = f"{core_basename}_{timestamp}"
    
    reports_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports", subfolder_name)
    os.makedirs(reports_dir, exist_ok=True)
    
    # Setup file logging
    log_file = os.path.join(reports_dir, "analysis.log")
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG) # Allow all logs to flow
    root_logger.addHandler(file_handler)
    
    # Adjust console handler (created by basicConfig) to INFO
    for handler in root_logger.handlers:
        if isinstance(handler, logging.StreamHandler) and handler != file_handler:
            handler.setLevel(logging.INFO)

    logger.info(f"Analysis session started. Logging to {log_file}")

    controller = GDBController(
        gdb_path=args.gdb_path, 
        sysroot=args.sysroot, 
        solib_search_path=args.solib_search_path, 
        mock=args.mock
    )
    context = AnalysisContext(controller, core_path, exec_path)
    registry = PluginRegistry()

    try:
        controller.start()
        
        # Load Core
        logger.info("Loading core dump...")
        controller.send_command(f"-file-exec-and-symbols {exec_path}")
        controller.send_command(f"-target-select core {core_path}")
        
        # Hydration Phase
        logger.info("Hydrating context...")
        context.hydrate()
        
        # Plugin Registration
        registry.register(BasicInfoPlugin)
        registry.register(StackAnalysisPlugin)
        registry.register(ScanMemoryPlugin)
        registry.register(HeapIntegrityPlugin)
        registry.register(BitFlipDetectorPlugin)
        registry.register(LocalVariablesPlugin)
        registry.register(SmartCrashAnalysisPlugin)
        registry.register(DeadlockDetectorPlugin)
        registry.register(CustomCommandPlugin)
        
        # Conditional Analysis Phase
        # Loop until no new plugins are triggered
        while True:
            triggered = registry.get_triggered_plugins(context)
            if not triggered:
                break
            
            for plugin in triggered:
                logger.info(f"Running triggered plugin: {plugin.name}")
                context.triggered_plugins.add(plugin.name)
                plugin.run(context)

        # Reporting
        report_lines = []
        report_lines.append("\n" + "="*40)
        report_lines.append(" CORE DUMP ANALYSIS REPORT")
        report_lines.append("="*40)
        
        # 1. Basic Info Section
        report_lines.append("\n[BASIC INFO]")
        report_lines.append(f"Core: {core_path}")
        report_lines.append(f"Exec: {exec_path}")
        
        # 2. Stack Trace Section
        report_lines.append("\n[STACK TRACE]")
        if context.stack_frames:
            for i, frame in enumerate(context.stack_frames):
                addr = frame.get('addr', '??')
                func = frame.get('func', '??')
                file = frame.get('file', '??')
                line = frame.get('line', '??')
                report_lines.append(f"#{i} {addr} in {func} at {file}:{line}")
        else:
            report_lines.append("No stack frames found.")

        # 3. Findings Section
        report_lines.append("\n[ANALYSIS FINDINGS]")
        for i, finding_data in enumerate(context.findings, 1):
             # Finding data is now a dict, getting message
             msg = finding_data.get('message', str(finding_data))
             report_lines.append(f"{i}. {msg}")
        report_lines.append("="*40 + "\n")
        
        report_content = "\n".join(report_lines)
        print(report_content)
        
        # Save to TXT file
        report_filename = "analysis_report.txt"
        report_path = os.path.join(reports_dir, report_filename)
        
        with open(report_path, "w") as f:
            f.write(report_content)
            
        logger.info(f"Report saved to: {report_path}")

        # Save to JSON file (for UI)
        json_report = {
            "core_path": core_path,
            "exec_path": exec_path,
            "stack_frames": context.stack_frames,
            "findings": context.findings,
            "timestamp": timestamp
        }
        json_report_path = os.path.join(reports_dir, "analysis_report.json")
        with open(json_report_path, "w") as f:
            json.dump(json_report, f, indent=2)
        
        logger.info(f"JSON Report saved to: {json_report_path}")

    except Exception as e:
        logger.error(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()
    finally:
        controller.stop()
        logger.info("Analysis complete.")

if __name__ == "__main__":
    main()

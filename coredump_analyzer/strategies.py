import os
import logging
import json
import re
import tarfile
import shutil
import tempfile
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

from gdb_controller import GDBController
from context import AnalysisContext
from plugins.basic import BasicInfoPlugin, StackAnalysisPlugin
from plugins.memory import ScanMemoryPlugin, HeapIntegrityPlugin
from plugins.integrity import BitFlipDetectorPlugin
from plugins.variables import LocalVariablesPlugin
from plugins.custom import CustomCommandPlugin
from plugins.smart_crash import SmartCrashAnalysisPlugin
from plugins.deadlock import DeadlockDetectorPlugin

logger = logging.getLogger(__name__)

class AnalyzerStrategy(ABC):
    """Abstract base class for analysis strategies."""
    
    @abstractmethod
    def analyze(self, core_path: str, exec_path: str, context: Optional[AnalysisContext] = None) -> AnalysisContext:
        pass

class GDBAnalyzerStrategy(AnalyzerStrategy):
    """Classic analysis strategy using GDB."""

    def __init__(self, gdb_path="gdb", sysroot=None, solib_search_path=None, mock: bool = False):
        self.gdb_path = gdb_path
        self.sysroot = sysroot
        self.solib_search_path = solib_search_path
        self.mock = mock

    def analyze(self, core_path: str, exec_path: str, context: Optional[AnalysisContext] = None) -> AnalysisContext:
        controller = GDBController(
            gdb_path=self.gdb_path, 
            sysroot=self.sysroot, 
            solib_search_path=self.solib_search_path, 
            mock=self.mock
        )
        if context is None:
            context = AnalysisContext(controller, core_path, exec_path)
        else:
            # If context exists (e.g. from TizenBundleStrategy), injection controller
            context.controller = controller
            context.core_path = core_path
            context.exec_path = exec_path
        
        try:
            controller.start()
            logger.info("Loading core dump...")
            controller.send_command(f"-file-exec-and-symbols {exec_path}")
            controller.send_command(f"-target-select core {core_path}")

            # Hydration (moved from Context)
            logger.info("Hydrating context...")
            context.hydrate()

            # Plugin Registration (Using a local registry or direct list for now to simplify)
            plugins = [
                BasicInfoPlugin(),
                StackAnalysisPlugin(),
                ScanMemoryPlugin(),
                HeapIntegrityPlugin(),
                BitFlipDetectorPlugin(),
                LocalVariablesPlugin(),
                SmartCrashAnalysisPlugin(),
                DeadlockDetectorPlugin(),
                CustomCommandPlugin()
            ]

            # Run Conditional Analysis
            # Loop until no new plugins are triggered
            while True:
                triggered_count = 0
                for plugin in plugins:
                    if plugin.name not in context.triggered_plugins and plugin.trigger(context):
                        logger.info(f"Running triggered plugin: {plugin.name}")
                        context.triggered_plugins.add(plugin.name)
                        plugin.run(context)
                        triggered_count += 1
                
                if triggered_count == 0:
                    break
                    
        except Exception as e:
            logger.error(f"GDB Analysis failed: {e}")
            context.add_finding(f"GDB Analysis Error: {e}", {"severity": "ERROR"})
        finally:
            controller.stop()
            
        return context

class TizenBundleStrategy(AnalyzerStrategy):
    """Hybrid analysis strategy for Tizen log bundles (.tar.gz)."""
    
    def __init__(self, gdb_path="gdb", sysroot=None, solib_search_path=None, mock: bool = False):
        self.gdb_path = gdb_path
        self.sysroot = sysroot
        self.solib_search_path = solib_search_path
        self.mock = mock

    def analyze(self, core_path: str, exec_path: str, context: Optional[AnalysisContext] = None) -> AnalysisContext:
        # core_path is the .tar.gz bundle here
        if context is None:
            context = AnalysisContext(None, core_path, exec_path)

        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                logger.info(f"Extracting Tizen bundle {core_path} to {temp_dir}")
                with tarfile.open(core_path, "r:gz") as tar:
                    tar.extractall(path=temp_dir)
                
                # Assume single directory inside tar or flat files
                # Find the root of extracted content
                extracted_root = temp_dir
                contents = os.listdir(temp_dir)
                if len(contents) == 1 and os.path.isdir(os.path.join(temp_dir, contents[0])):
                    extracted_root = os.path.join(temp_dir, contents[0])
                
                logger.info(f"Analysis Root: {extracted_root}")

                # 1. Log Analysis
                self._analyze_logs(extracted_root, context)
                
                # 2. Check for Core
                inner_core_path = os.path.join(extracted_root, "core")
                if os.path.exists(inner_core_path):
                    logger.info(f"Found embedded core file: {inner_core_path}")
                    
                    # Verify if it's a real ELF or dummy
                    if self._is_valid_elf(inner_core_path):
                        logger.info("Valid ELF core detected. Launching GDB analysis...")
                        gdb_strategy = GDBAnalyzerStrategy(
                            gdb_path=self.gdb_path,
                            sysroot=self.sysroot,
                            solib_search_path=self.solib_search_path,
                            mock=self.mock
                        )
                        context = gdb_strategy.analyze(inner_core_path, exec_path, context)
                    else:
                        logger.warning("Embedded core file is not a valid ELF (likely dummy). Skipping GDB.")
                        context.add_finding("Skipped GDB analysis: 'core' file is not a valid ELF.", {"severity": "WARNING"})
                else:
                    logger.info("No embedded core file found.")

        except Exception as e:
            logger.error(f"Tizen Bundle Analysis failed: {e}")
            context.add_finding(f"Tizen Analysis Error: {e}", {"severity": "ERROR"})
            import traceback
            traceback.print_exc()

        return context

    def _analyze_logs(self, root_dir: str, context: AnalysisContext):
        # Parse coredump_info
        info_path = os.path.join(root_dir, "coredump_info")
        if os.path.exists(info_path):
            try:
                with open(info_path, "r") as f:
                    content = f.read()
                    context.add_finding("Tizen Core Info Parsed", {"severity": "INFO", "data": content})
                    # Extract Hints
                    if "Signal: 11" in content:
                        context.hints['signal'] = 'SIGSEGV'
            except Exception as e:
                logger.error(f"Failed to parse coredump_info: {e}")

        # Parse logs/syslog
        syslog_path = os.path.join(root_dir, "logs", "syslog")
        if os.path.exists(syslog_path):
            self._scan_log_for_patterns(syslog_path, context, "Syslog")

        # Parse logs/dlog_main
        dlog_path = os.path.join(root_dir, "logs", "dlog_main")
        if os.path.exists(dlog_path):
            self._scan_log_for_patterns(dlog_path, context, "Dlog")

    def _scan_log_for_patterns(self, log_path: str, context: AnalysisContext, source_name: str):
        keywords = {
            "Crash": "CRASH",
            "Exception": "EXCEPTION",
            "Out of memory": "OOM",
            "Deadlock": "DEADLOCK"
        }
        
        try:
            with open(log_path, "r", errors='ignore') as f:
                for line in f:
                    for key, tag in keywords.items():
                        if key.lower() in line.lower():
                            context.add_finding(f"[{source_name}] Suspicious detected: {line.strip()}", {"severity": "WARNING"})
                            context.hints[tag] = True
        except Exception as e:
            logger.error(f"Error scanning {source_name}: {e}")

    def _is_valid_elf(self, path: str) -> bool:
        try:
            with open(path, "rb") as f:
                header = f.read(4)
                return header == b'\x7fELF'
        except:
            return False

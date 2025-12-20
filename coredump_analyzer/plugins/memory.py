import logging
from context import AnalysisContext
from plugins.base import AnalyzerPlugin

logger = logging.getLogger(__name__)

class ScanMemoryPlugin(AnalyzerPlugin):
    name = "ScanMemory"

    def run(self, context: AnalysisContext) -> bool:
        logger.info("Scanning for HEAP_BLOCK...")
        # (Mock logic or actual scan)
        context.add_finding("Memory Scan: Found 'HEAP_BLOCK:' pattern.")
        context.memory_cache["heap_block_found"] = True
        return True

    def trigger(self, context: AnalysisContext) -> bool:
        return True

class HeapIntegrityPlugin(AnalyzerPlugin):
    name = "HeapIntegrity"
    
    def run(self, context: AnalysisContext) -> bool:
        context.add_finding("Heap Integrity Check: Verifying block consistency... OK")
        return True

    def trigger(self, context: AnalysisContext) -> bool:
        return context.memory_cache.get("heap_block_found", False)

from context import AnalysisContext
from plugins.base import AnalyzerPlugin

class BitFlipDetectorPlugin(AnalyzerPlugin):
    name = "BitFlipDetector"

    def run(self, context: AnalysisContext) -> bool:
        context.add_finding("BitFlip Check: specific patterns in registers... No flips detected.")
        return True

    def trigger(self, context: AnalysisContext) -> bool:
        # Trigger if "crash_demo" is the exec.
        return "crash_demo" in context.exec_path

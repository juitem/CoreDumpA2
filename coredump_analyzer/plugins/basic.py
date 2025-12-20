from context import AnalysisContext
from plugins.base import AnalyzerPlugin

class BasicInfoPlugin(AnalyzerPlugin):
    name = "BasicInfo"

    def run(self, context: AnalysisContext) -> bool:
        context.add_finding("Analysis started.")
        return True

    def trigger(self, context: AnalysisContext) -> bool:
        return True

class StackAnalysisPlugin(AnalyzerPlugin):
    name = "StackAnalysis"
    
    def run(self, context: AnalysisContext) -> bool:
        for frame in context.stack_frames:
            func = frame.get("func", "?")
            if func == "crash_function":
                context.add_finding(f"Crash occurred in known function: {func}")
            if func == "malloc" or func == "free":
                 context.add_finding("Crash potentially related to memory management.")
        return True

    def trigger(self, context: AnalysisContext) -> bool:
        return len(context.stack_frames) > 0

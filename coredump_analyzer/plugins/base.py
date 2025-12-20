from context import AnalysisContext

class AnalyzerPlugin:
    """Base class for analysis plugins."""
    name = "BasePlugin"

    def run(self, context: AnalysisContext) -> bool:
        """
        Runs the analysis logic.
        Returns True if this plugin triggered subsequent actions or found something significant.
        """
        raise NotImplementedError

    def trigger(self, context: AnalysisContext) -> bool:
        """Checks if this plugin should run based on context state."""
        return False

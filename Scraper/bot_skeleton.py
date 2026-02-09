"""Bot skeleton: base template all supplier bots inherit from; customize per target website."""


class BaseScraperBot:
    """
    Pre-defined template for all bots. Subclasses customize for their target supplier site.
    Allows scaling to new suppliers without rewriting core logic.
    """

    def __init__(self, target_url, config=None):
        ...

    def run(self):
        """Execute the scrape for this bot's target. Override in subclass."""
        ...

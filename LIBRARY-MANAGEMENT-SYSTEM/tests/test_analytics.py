import unittest
from src.engine import LibraryEngine
from src.analytics import AnalyticsEngine
from seed_data import seed_database


class TestAnalytics(unittest.TestCase):

    def setUp(self):
        self.engine = LibraryEngine()
        seed_database(self.engine)
        self.engine.load_all()
        self.analytics = AnalyticsEngine(self.engine)

    def test_executive_summary_structure(self):
        summary = self.analytics.generate_executive_summary()
        self.assertIn("catalog", summary)
        self.assertIn("members", summary)
        self.assertIn("circulation", summary)
        self.assertIn("financial", summary)

        self.assertGreaterEqual(summary["catalog"]["total_titles"], 10)
        self.assertGreaterEqual(summary["members"]["total_members"], 5)
        self.assertGreater(summary["circulation"]["total_transactions"], 0)

    def test_ascii_bar_chart_rendering(self):
        sample_data = {"Science": 10, "Math": 5, "Literature": 2}
        chart = self.analytics.render_ascii_bar_chart(sample_data, max_width=20)
        self.assertIn("Science", chart)
        self.assertIn("█", chart)


if __name__ == "__main__":
    unittest.main()

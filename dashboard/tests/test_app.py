import time
import unittest

from streamlit.testing.v1 import AppTest


class TestDashboard(unittest.TestCase):
    def test_demo_reruns(self):
        app = AppTest.from_file("../app.py", default_timeout=20).run()
        self.assertFalse(app.toggle[0].value)
        app.toggle[0].set_value(True).run()
        app.button[1].click().run()
        try:
            time.sleep(1.1)
            for _ in range(3):
                app.run()
                self.assertFalse(app.exception)
                self.assertEqual(len(app.get("plotly_chart")), 4)
                table = app.dataframe[0].value
                self.assertGreaterEqual(len(table), 2)
                self.assertTrue(table.Sequence.is_unique)
        finally:
            app.button[2].click().run()
        self.assertTrue(app.button[2].disabled)

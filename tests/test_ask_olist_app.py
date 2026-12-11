import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "website" / "app.py"


class AskOlistAppTest(unittest.TestCase):
    def test_page_loads_and_accepts_a_question(self):
        app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
        app.radio[0].set_value("Ask Olist").run()

        self.assertFalse(app.exception)
        app.text_input[0].set_value("哪个州延迟率最高？")
        app.button[-1].click()
        app.run()

        self.assertFalse(app.exception)
        messages = app.session_state["ask_olist_messages"]
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]["response"]["intent"], "state")
        self.assertTrue(app.expander)


if __name__ == "__main__":
    unittest.main()

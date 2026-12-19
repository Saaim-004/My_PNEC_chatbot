from unittest import TestCase

from streamlit.testing.v1 import AppTest

from pnec.knowledge import ROOT


class Interface(TestCase):
    def test_session(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=35).run()
        self.assertFalse(app.exception)
        app.button(key="ask_schedule").click().run()
        self.assertIn("22:00", app.session_state["messages"][-1]["content"])
        app.chat_input[0].set_value("What about its number?").run()
        self.assertIn("021-48503016", app.session_state["messages"][-1]["content"])
        app.toggle(key="details").set_value(True).run()
        self.assertTrue(app.dataframe)
        app.button(key="nav_document_scanner").click().run()
        self.assertEqual(app.title[0].value, "Understand a form")
        app.button(key="nav_menu_book").click().run()
        self.assertEqual(len(app.expander), 25)
        next(b for b in app.selectbox if b.label == "Page").set_value(24).run()
        self.assertEqual(len(app.expander), 24)
        app.text_input[0].set_value("wardEN").run()
        self.assertGreater(len(app.expander), 0)
        self.assertLess(len(app.expander), 10)
        next(b for b in app.button if b.label == "New chat").click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.session_state["messages"])

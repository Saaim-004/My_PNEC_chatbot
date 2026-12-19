import json
import os
import socket
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from ai_response import generate_ai_response, rephrase_locally, safe_rewrite
from chatbot import Assistant, find_answer, get_assistant
from pnec.knowledge import read_records
from pnec.nlp import canonical, clean_text, resolve_follow_up, stem
from pnec.search import BM25
from train_model import predict_category


class NLP(unittest.TestCase):
    def test_unicode_and_stemming(self):
        self.assertEqual("لائبریری", clean_text("لائبریری؟"))
        self.assertEqual(stem("studying"), stem("studies"))
        self.assertEqual(stem("applying"), stem("applied"))

    def test_longest_phrase(self):
        self.assertEqual(canonical("email address"), ["email"])
        self.assertNotIn("entry", canonical("Internet access"))
        self.assertEqual(canonical("NET"), ["entry", "test"])
        self.assertNotEqual(canonical("coffee"), canonical("fee"))

    def test_topic_switch(self):
        h = [{"role": "user", "content": "Where is the library?"}]
        self.assertIn("library", resolve_follow_up("Its hours?", h))
        self.assertNotIn("library", resolve_follow_up("tell me about the hostel", h))

    def test_inverted_index(self):
        bm = BM25([["alpha", "beta"], ["beta", "delta"], ["beta"]])
        self.assertEqual(len(bm.postings["alpha"]), 1)
        self.assertGreater(bm.idf["alpha"], bm.idf["beta"])
        self.assertEqual(int(bm.scores(["delta"]).argmax()), 1)
        self.assertFalse(bm.scores(["missing"]).any())


class Records(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "custom.csv"

    def test_legacy_csv(self):
        self.path.write_text(
            "\ufeffQuestion,Answer,Category\nWhere is the lab?,Block Z,Test\n", encoding="utf-8"
        )
        bot = Assistant(self.path, neural=False)
        self.assertEqual(bot.ask("Where is the lab?").text, "Block Z")
        self.assertFalse(bot.records[0].source)

    def test_bad_records(self):
        for content in [
            "name,data\nx,y",
            "question,answer,category\nq,,c",
            "question,answer,category\nq,a,c\nq,b,c",
            "question,answer,category,id\nq,a,c,1\nx,y,b,1",
            "question,answer,category\n",
        ]:
            with self.subTest(content=content):
                self.path.write_text(content, encoding="utf-8")
                with self.assertRaises(ValueError):
                    read_records(self.path)

    def test_source_validation_and_reload(self):
        self.path.write_text(
            "question,answer,category,source_link\nWho is on duty?,Team A,Test,javascript:evil",
            encoding="utf-8",
        )
        a = get_assistant(self.path, False)
        self.assertFalse(a.records[0].source)
        stamp = self.path.stat().st_mtime_ns
        self.path.write_text(
            "question,answer,category,source_link\nWho is on duty?,Team B,Test,https://example.org",
            encoding="utf-8",
        )
        os.utime(self.path, ns=(stamp + 10**9, stamp + 10**9))
        self.assertEqual(get_assistant(self.path, False).ask("Who is on duty?").text, "Team B")

    def test_default_data_sources(self):
        rows = read_records()
        self.assertEqual([str(i) for i in range(1, 600)], [row.id for row in rows])
        self.assertEqual(10, len({row.category for row in rows}))
        self.assertEqual(64, len({row.topic for row in rows}))
        self.assertEqual({"30", "50", "51", "52"}, {r.id for r in rows if r.source_2})
        self.assertEqual(603, sum(len(r.links) for r in rows))
        keys = [clean_text(v) for r in rows for v in r.variants]
        self.assertEqual(len(keys), len(set(keys)))
        for row in rows:
            self.assertTrue(row.source_note and row.source and row.topic)
            for link in row.links:
                self.assertTrue(link.startswith(("https://", "http://")))
                self.assertNotIn("|", link)

    def test_compound_source_urls(self):
        self.path.write_text(
            "question,answer,category,source_url,source_note\n"
            "Where?,Here,Test,https://a.example | https://b.example,Two pages\n"
            "Why?,Because,Test,javascript:bad | https://c.example,One valid page",
            encoding="utf-8",
        )
        first, second = read_records(self.path)
        self.assertEqual(first.links, ("https://a.example", "https://b.example"))
        self.assertEqual(first.source_note, "Two pages")
        self.assertEqual(second.links, ("https://c.example",))

    def test_degraded_mode(self):
        with patch("pnec.neural.load_models", side_effect=ImportError("missing")):
            with self.assertWarns(RuntimeWarning):
                bot = Assistant()
        self.assertEqual(bot.index.mode, "Lexical")
        self.assertIn("021-48503016", bot.ask("Library phone number?").text)


class Dialogue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot = get_assistant(neural=True)
        cls.light = get_assistant(neural=False)

    def test_real_transformers(self):
        self.assertEqual(self.bot.index.mode, "Hybrid")
        self.assertEqual(self.bot.index.vectors.shape[1], 384)
        self.assertGreater(
            self.bot.index.rank("Is there an undergraduate degree in naval architecture?")
            .hits[0]
            .semantic,
            0.5,
        )
        self.assertGreater(
            self.bot.index.rank("Is there an undergraduate degree in naval architecture?")
            .hits[0]
            .cross,
            0,
        )

    def test_no_key_no_network(self):
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "unused"}),
            patch.object(
                socket.socket, "connect", side_effect=AssertionError("Unexpected network")
            ),
        ):
            self.assertIn("Computer Science", find_answer("Can I study Computer Science?"))
            self.assertEqual(predict_category("library opening hours"), "Library")

    def test_original_examples(self):
        for bot in [self.bot, self.light]:
            for q, expected in [
                ("Where is the PNEC library?", "520"),
                ("Does PNEC have a cafeteria?", "528"),
                ("Tell me about hostel facilities.", "151"),
                ("Can I study Computer Science?", "121"),
                ("How does the admission process work at PNEC?", "201"),
                ("Which academic departments does PNEC have?", "123"),
                ("What is student life like at PNEC?", "160"),
                ("Does PNEC provide transport facilities for students?", "94"),
                ("What scholarships and financial aid are available at PNEC?", "234"),
            ]:
                with self.subTest(query=q, mode=bot.index.mode):
                    self.assertEqual([x.id for x in bot.ask(q).sources], [expected])

    def test_typos_and_roman_urdu(self):
        for q in ["librrary timngs", "Library kab khulti hai?", "لائبریری کب کھلتی ہے؟"]:
            with self.subTest(question=q):
                self.assertIn("22:00", self.bot.ask(q).text)
        self.assertEqual(self.bot.index.spelling.correct("names")[0], "names")

    def test_followup_and_new_topic(self):
        h = [
            {"role": "user", "content": "Where is the library?"},
            {"role": "assistant", "content": "Fabricated 555 data"},
        ]
        ans = self.bot.ask("What about its timings?", h)
        self.assertIn("08:00", ans.text)
        self.assertNotIn("555", ans.text)
        h.append(ans.history_entry())
        self.assertIn("021-48503016", self.bot.ask("What’s its number?", h).text)
        self.assertIn("warden@", self.bot.ask("How do I contact the hostel?", h).text)

    def test_multi_part(self):
        a = self.bot.ask("Library ka number aur timings?")
        self.assertEqual([v.id for v in a.sources], ["338", "329"])
        self.assertEqual(
            self.bot.ask("Where is the library? What is the WiFi password?").status, "partial"
        )

    def test_unknown_is_never_generated(self):
        with patch("chatbot.rephrase_locally", side_effect=AssertionError("generator was called")):
            for q in [
                "Is there a drone racing course?",
                "Can I borrow a laptop from the library?",
                "Weather in Karachi?",
                "What is my university WiFi password?",
                "Do you offer civil engineering?",
                "Is hostel parking free?",
            ]:
                with self.subTest(question=q):
                    self.assertFalse(self.bot.ask(q, local_model="qwen3:1.7b").sources)

    def test_clarification(self):
        self.assertEqual(self.bot.ask("phone number").status, "clarify")
        follow = self.bot.ask("library")
        self.assertEqual(follow.status, "clarify")
        self.assertTrue(follow.suggestions)
        self.assertIn("22:00", self.bot.ask("Timings?", [follow.history_entry()]).text)

    def test_policy_scope_and_private_records(self):
        for question in [
            "What is the fine for a lost library book?",
            "Which hostel room was I assigned to?",
            "Who are the top ten students in CS?",
        ]:
            self.assertFalse(self.bot.ask(question).sources)
        self.assertFalse(self.bot.ask("I lost a library book").sources)
        self.assertEqual(self.bot.ask("What is the penalty for late tuition?").sources[0].id, "564")
        self.assertIn("do not have verified", self.bot.ask("PNEC swimming pool?").text)

    def test_disagreements_stay_visible(self):
        records = [r for r in self.light.records if r.caution]
        self.assertEqual(14, len(records))
        for r in records:
            reply = self.light.ask(r.question)
            self.assertIn(r.answer, reply.text)
            self.assertIn(r.caution, reply.text)
        self.assertIn("75%", self.light.ask("Minimum attendance").text)
        self.assertIn("80%", self.light.ask("Minimum attendance").text)

    def test_complete_questions_override_previous_topic(self):
        first = self.bot.ask("How can I get a hostel room?")
        q = "What does a semester cost?"
        self.assertEqual("447", self.bot.ask(q, [first.history_entry()]).sources[0].id)

    def test_all_aliases_in_low_memory_mode(self):
        for row in self.light.records:
            for query in row.variants:
                with self.subTest(query=query):
                    self.assertEqual(self.light.ask(query).sources[0].id, row.id)

    def test_distinct_session_history(self):
        self.assertEqual(
            self.bot.ask("And its number?", [{"role": "user", "content": "Library hours"}])
            .sources[0]
            .id,
            "338",
        )
        self.assertEqual(
            self.bot.ask("And its number?", [{"role": "user", "content": "Hostel facilities"}])
            .sources[0]
            .id,
            "539",
        )
        self.assertEqual(self.bot.ask("And its number?", []).status, "clarify")

    def test_input_bounds(self):
        for q in [None, "", "???", "x" * 601, "one? two? three? four?"]:
            self.assertEqual(self.bot.ask(q).status, "invalid")
        self.assertEqual(self.bot.ask("Salam").status, "greeting")
        self.assertEqual(self.bot.ask("Shukriya").status, "greeting")


class Generation(unittest.TestCase):
    def test_grounding_guards(self):
        self.assertFalse(safe_rewrite("Pay PKR 100.", "Pay PKR 200."))
        self.assertFalse(safe_rewrite("The hostel is open.", "The hostel is not open."))
        self.assertFalse(
            safe_rewrite(
                "BSCS and MS started in 2025.", "PNEC offers BSCS and MS. BSCS started in 2025."
            )
        )
        self.assertFalse(safe_rewrite("Call 021-48503016 or 999.", "Call 021-48503016."))
        self.assertTrue(safe_rewrite("The library opens at 8 am.", "The library opens at 8 am."))

    def test_default_only_uses_evidence(self):
        self.assertEqual(generate_ai_response("test", [{"answer": "local answer"}]), "local answer")

    def test_failure_and_cloud_tag(self):
        with patch("ai_response.http.client.HTTPConnection") as client:
            self.assertEqual(rephrase_locally("q", "e", "test:cloud"), ("e", False))
            client.assert_not_called()
            client.return_value.request.side_effect = TimeoutError()
            self.assertEqual(rephrase_locally("q", "e", "test"), ("e", False))
            client.assert_called_with("127.0.0.1", 11434, timeout=24)

    def test_local_schema_with_partial_fallback(self):
        with patch("ai_response.http.client.HTTPConnection") as client:
            res = client.return_value.getresponse.return_value
            res.status = 200
            res.read.return_value = json.dumps(
                {
                    "message": {
                        "content": json.dumps(
                            {"sentences": ["Your library card is ready.", "Call 456."]}
                        )
                    }
                }
            ).encode()
            self.assertEqual(
                rephrase_locally("q", "The library card is ready. Call 123.", "test"),
                ("Your library card is ready. Call 123.", True),
            )

    def test_changed_contact_falls_back(self):
        with patch("ai_response.http.client.HTTPConnection") as client:
            res = client.return_value.getresponse.return_value
            res.status = 200
            res.read.return_value = json.dumps(
                {"message": {"content": json.dumps({"sentences": ["Call 999."]})}}
            ).encode()
            self.assertEqual(rephrase_locally("q", "Call 123.", "test"), ("Call 123.", False))


if __name__ == "__main__":
    unittest.main()

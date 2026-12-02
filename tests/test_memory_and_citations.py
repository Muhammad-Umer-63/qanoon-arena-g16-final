import json
import unittest
from types import SimpleNamespace

from agent.cite_check import check
from agent.graph import LegalAgent
from agent.memory.m1_summary import SummaryMemory
from harness.answer import Answer
from harness.backends import Backend
from harness.common import Doc
from harness.retriever import Hit


class FakeBackend(Backend):
    name = "fake"

    def __init__(self, *replies):
        self.replies = iter(replies)
        self.calls = []

    def generate(self, messages, seed):
        self.calls.append((messages, seed))
        reply = next(self.replies)
        if isinstance(reply, Exception):
            raise reply
        return (reply if isinstance(reply, str) else json.dumps(reply), 23, 7)


def words(text):
    return len(text.split())


def hit(doc_id):
    return Hit(doc_id, doc_id + "#0", 1.0, "Test title", f"[{doc_id}] Test title\nTest evidence.")


def prompt_state(user, hits, documents):
    content = f"DOCUMENTS:\n{documents}\n\nMEMORY:\n(empty)\n\nQUESTION:\n{user}"
    return {"hits": hits, "messages": [{"role": "user", "content": content}]}


class SummaryMemoryTests(unittest.TestCase):
    def setUp(self):
        self.memory = SummaryMemory()

    def test_rewrites_summary_with_correction_and_uncertainty(self):
        updated = "Sara corrected 4 May to 7 May 2021. She is unsure whether section 12 applies."
        self.memory.backend = FakeBackend(
            {"summary": ["Sara initially gave 4 May 2021 and asked about section 12."]},
            {"summary": [updated]},
        )
        self.memory.seed = 42
        self.memory.write("a", 1, "Sara said 4 May 2021. Does section 12 apply?", Answer("Unsure", abstain=True), {})
        items = self.memory.write("a", 2, "Correction: 7 May 2021. I'm still unsure.", Answer("Unsure", abstain=True), {})
        messages, seed = self.memory.backend.calls[1]
        payload = json.loads(messages[1]["content"])
        self.assertIn("4 May 2021", payload["previous_summary"][0])
        self.assertIn("7 May 2021", payload["user_message"])
        self.assertTrue(payload["assistant_abstained"])
        self.assertIsNone(payload["assistant_statement"])
        self.assertEqual(seed, 42)
        self.assertEqual(self.memory.read("a", "", 100, words).text, updated)
        self.assertEqual((items[0]["status"], items[0]["summary_tokens_out"]), ("updated", 7))

    def test_sessions_are_isolated_and_reset_clears_provenance(self):
        source = hit("ACT-12@2021-01-01")
        self.memory.backend = FakeBackend(
            {"summary": [f"Sara asked about [{source.doc_id}]."]},
            {"summary": ["Hamza asked about a filing deadline."]},
            {"summary": [f"Old reference [{source.doc_id}]."]},
        )
        user = "Sara asked about section 12."
        state = prompt_state(user, [source], source.text)
        self.memory.write("a", 1, user, Answer("Section 12.", [source.doc_id]), state)
        self.memory.write("b", 1, "Hamza asked about a deadline.", Answer("Unsure", abstain=True), {})
        self.assertEqual(self.memory.read("a", "", 100, words).doc_ids, [source.doc_id])
        self.assertEqual(self.memory.read("b", "", 100, words).doc_ids, [])
        self.memory.reset("a")
        self.assertEqual(self.memory.read("a", "", 100, words).text, "")
        self.assertIn("Hamza", self.memory.read("b", "", 100, words).text)
        items = self.memory.write("a", 1, "A new conversation.", Answer("Unsure", abstain=True), {})
        self.assertEqual(items[0]["reason"], "unverified_source_id")
        self.assertEqual(self.memory.read("a", "", 100, words).doc_ids, [])

    def test_budget_counts_final_text_and_filters_dropped_source(self):
        source = hit("ACT-12")
        self.memory.backend = FakeBackend({"summary": ["Date uncertain.", "Related source [ACT-12]."]})
        user = "Do we know the date?"
        self.memory.write("a", 1, user, Answer("Date unknown.", [source.doc_id]), prompt_state(user, [source], source.text))

        def count(text):
            return words(text) + 2 * text.count("\n")

        small = self.memory.read("a", "", 5, count)
        self.assertEqual(small.text, "Date uncertain.")
        self.assertLessEqual(count(small.text), 5)
        self.assertEqual(small.doc_ids, [])
        exact = self.memory.read("a", "", 7, count)
        self.assertEqual(count(exact.text), 7)
        self.assertEqual(exact.doc_ids, ["ACT-12"])
        self.assertEqual(self.memory.read("a", "", 0, count).text, "")

    def test_invalid_output_and_backend_failure_preserve_context(self):
        self.memory.backend = FakeBackend(
            {"summary": ["Sara reported 4 May 2021."]},
            RuntimeError("simulated backend failure"),
            {"summary": []},
        )
        self.memory.write("a", 1, "Sara reported 4 May 2021.", Answer("Unsure", abstain=True), {})
        error = self.memory.write("a", 2, "Correction: 7 May 2021, probably.", Answer("Unsure", abstain=True), {})[0]
        invalid = self.memory.write("a", 3, "Her full name is Sara Khan.", Answer("Unsure", abstain=True), {})[0]
        read = self.memory.read("a", "", 100, words)
        self.assertEqual((error["reason"], error["error_type"]), ("backend_error", "RuntimeError"))
        self.assertEqual((invalid["reason"], invalid["summary_tokens_in"]), ("invalid_summary", 23))
        self.assertTrue(read.text.startswith("User message: Her full name is Sara Khan."))
        self.assertIn("Correction: 7 May 2021, probably.", read.text)
        self.assertIn("Sara reported 4 May 2021.", read.text)

    def test_r1_normalizes_authorized_wrapper_and_filters_by_read_budget(self):
        source = hit("TPA-70")
        user = "Which section was cited?"
        self.memory.backend = FakeBackend({"summary": ["Date uncertain.", "Related source [exact-id: TPA-70]."]})

        item = self.memory.write(
            "a", 1, user, Answer("Section 70.", [source.doc_id]), prompt_state(user, [source], source.text)
        )[0]

        self.assertEqual(item["status"], "updated")
        self.assertEqual(item["summary"], "Date uncertain.\nRelated source [TPA-70].")
        self.assertEqual(item["doc_ids"], ["TPA-70"])
        self.assertEqual(self.memory.read("a", "", 2, words).doc_ids, [])
        self.assertEqual(self.memory.read("a", "", 5, words).doc_ids, ["TPA-70"])

    def test_r1_rejects_wrapped_invented_id_and_unseen_version(self):
        source = hit("TPA-70@2020-01-01")
        user = "Which version was cited?"
        state = prompt_state(user, [source], source.text)
        for candidate in ("TPA-999", "TPA-70", "TPA-70@2021-01-01"):
            with self.subTest(candidate=candidate):
                self.memory.reset("a")
                self.memory.backend = FakeBackend({"summary": [f"Source [exact-id: {candidate}]."]})
                item = self.memory.write("a", 1, user, Answer("2020 version.", [source.doc_id]), state)[0]
                self.assertEqual((item["status"], item["reason"]), ("fallback", "unverified_source_id"))
                self.assertEqual(self.memory.read("a", "", 100, words).doc_ids, [source.doc_id])

    def test_provenance_requires_exact_prompt_exposure(self):
        shown, trimmed, omitted = hit("ACT-12"), hit("ACT-13@2021-01-01"), hit("ACT-14")
        user = "Could [ACT-999] apply?"
        documents = shown.text + "\n\n" + trimmed.text.split("\n")[0]
        state = prompt_state(user, [shown, trimmed, omitted], documents)
        self.memory.backend = FakeBackend({"summary": ["Sources [ACT-14] and [ACT-999]."]})
        answer = Answer("Unverified claim", [shown.doc_id, trimmed.doc_id, omitted.doc_id, "ACT-999"])
        item = self.memory.write("a", 1, user, answer, state)[0]
        payload = json.loads(self.memory.backend.calls[0][0][1]["content"])
        self.assertEqual(payload["source_ids"], [shown.doc_id, trimmed.doc_id])
        self.assertIsNone(payload["assistant_statement"])
        self.assertEqual(item["reason"], "unverified_source_id")
        read = self.memory.read("a", "", 100, words)
        self.assertIn("[ACT-999]", read.text)
        self.assertEqual(read.doc_ids, [shown.doc_id, trimmed.doc_id])

    def test_summary_carries_only_retained_sources_in_the_same_session(self):
        source = hit("ACT-12@2021-01-01")
        reference = f"Section 12 source [{source.doc_id}]."
        fenced = '<think>draft</think>\n```json\n' + json.dumps({"summary": [reference]}) + '\n```'
        self.memory.backend = FakeBackend(fenced, {"summary": [reference]}, {"summary": ["Filing date unknown."]})
        user = "Which version was mentioned?"
        state = prompt_state(user, [source], source.text)
        item = self.memory.write("a", 1, user, Answer("2021 version.", [source.doc_id]), state)[0]
        self.assertEqual(item["status"], "updated")
        self.memory.write("a", 2, "Any other details?", Answer("Unsure", abstain=True), {})
        self.assertEqual(self.memory.read("a", "", 100, words).doc_ids, [source.doc_id])
        self.memory.write("a", 3, "When was it filed?", Answer("Unsure", abstain=True), {})
        self.assertEqual(self.memory.read("a", "", 100, words).doc_ids, [])

    def test_incomplete_header_cannot_create_provenance(self):
        source = hit("ACT-12")
        user = "Which section?"
        self.memory.backend = FakeBackend({"summary": ["Section 12 [ACT-12]."]})
        state = prompt_state(user, [source], "[ACT-12]")
        item = self.memory.write("a", 1, user, Answer("Section 12.", [source.doc_id]), state)[0]
        self.assertEqual(item["reason"], "unverified_source_id")
        self.assertEqual(self.memory.read("a", "", 100, words).doc_ids, [])

    def test_graph_blocks_before_summary_and_reuses_summary_on_next_turn(self):
        self.memory.backend = FakeBackend(
            {"answer": "Made-up result", "citations": ["FAKE-999"], "abstain": False},
            {"summary": ["Sara is unsure about the filing date."]},
            {"answer": "I am not sure", "citations": [], "abstain": True},
            {"summary": ["Filing date remains uncertain."]},
        )
        fixture = Doc("ACT-12", "statute", "Test filing rule", "The filing date is recorded.")
        docs = {fixture.doc_id: fixture}
        corpus = SimpleNamespace(docs=docs, get=docs.get)
        agent = LegalAgent(self.memory, self.memory.backend, corpus=corpus)
        first, info = agent.respond("a", 1, "Sara is unsure about the filing date.")
        self.assertIn(fixture.doc_id, info["retrieved"])
        self.assertTrue(first.abstain)
        self.assertEqual(info["cite_flags"]["action"], "blocked")
        summary_input = json.loads(self.memory.backend.calls[1][0][1]["content"])
        self.assertTrue(summary_input["assistant_abstained"])
        self.assertIsNone(summary_input["assistant_statement"])
        _, next_info = agent.respond("a", 2, "What did I say earlier?")
        self.assertGreater(next_info["mem_tokens"], 0)
        self.assertIn("MEMORY:\nSara is unsure about the filing date.", self.memory.backend.calls[2][0][1]["content"])


class CitationTests(unittest.TestCase):
    def setUp(self):
        self.base = "ACT-12"
        self.old = "ACT-12@2020-01-01"
        self.new = "ACT-12@2021-01-01"
        docs = dict.fromkeys([self.base, self.old, self.new], object())
        self.corpus = SimpleNamespace(get=docs.get)

    def test_exact_document_and_chunk_reference_pass(self):
        answer = Answer(f"An answer [{self.old}#0].", [self.old])
        checked, flags = check(answer, {self.old}, self.corpus)
        self.assertIs(checked, answer)
        self.assertEqual(flags, {"ungrounded": [], "n_ungrounded": 0, "action": "none"})

    def test_versions_require_exact_exposure(self):
        for cited, allowed in [(self.new, self.old), (self.new, self.base), (self.base, self.old)]:
            with self.subTest(cited=cited, allowed=allowed):
                original = Answer("Confident claim.", [cited], parse_ok=False)
                checked, flags = check(original, {allowed}, self.corpus)
                self.assertEqual(flags, {"ungrounded": [cited], "n_ungrounded": 1, "action": "blocked"})
                self.assertTrue(checked.abstain)
                self.assertEqual(checked.citations, [])
                self.assertIn("not sure", checked.answer)
                self.assertFalse(checked.parse_ok)
                self.assertEqual(original.citations, [cited])

    def test_ungrounded_inline_and_nonexistent_allowed_id_block(self):
        answer = Answer("References [ACT-999#1] and [ACT-999].", [self.old])
        checked, flags = check(answer, {self.old, "ACT-999"}, self.corpus)
        self.assertTrue(checked.abstain)
        self.assertEqual(checked.citations, [])
        self.assertEqual(flags, {"ungrounded": ["ACT-999"], "n_ungrounded": 1, "action": "blocked"})


if __name__ == "__main__":
    unittest.main()

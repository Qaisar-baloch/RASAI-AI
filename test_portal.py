import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from core import appointments as ap, tickets
from core.rag import VerticalKnowledgeBase


class PortalTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for module in (ap, tickets):
            db = patch.object(module, "DB_PATH", folder.name + "/test.db")
            db.start()
            self.addCleanup(db.stop)

    def test_booking_race(self):
        dept, slot = ap.DEPARTMENTS[0], ap.SAMPLE_SLOTS[0]
        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = list(pool.map(lambda n: ap.book_appointment(str(n), dept, slot), range(4)))
        self.assertEqual(sum(r["success"] for r in outcomes), 1)
        self.assertNotIn(slot, ap.available_slots(dept))
        self.assertIn(slot, ap.available_slots(ap.DEPARTMENTS[1]))

    def test_invalid_bookings(self):
        for args in [(" ", ap.DEPARTMENTS[0], ap.SAMPLE_SLOTS[0]),
                     ("Demo", "unknown", ap.SAMPLE_SLOTS[0]), ("Demo", ap.DEPARTMENTS[0], "invalid")]:
            self.assertFalse(ap.book_appointment(*args)["success"])
        self.assertEqual(ap.list_appointments(), [])

    @patch("core.tickets.chat", return_value="{}")
    def test_ticket_lifecycle(self, _):
        record = tickets.create_ticket("Transcript issue", "medium", "university")
        self.assertEqual(tickets.list_tickets("hospital"), [])
        row = tickets.list_tickets("university")[0]
        self.assertEqual(len(row), 10)
        self.assertEqual(row[6], "pending")
        tickets.update_status(record["id"], "resolved")
        self.assertEqual(tickets.list_tickets()[0][6], "resolved")

    @patch("core.rag.is_live", return_value=False)
    def test_offline_sections(self, _):
        kb = VerticalKnowledgeBase("data/university_docs")
        result = kb.answer("How do I request a fee refund?")
        self.assertIn("Finance Office", result["answer"])
        self.assertNotIn("scholarship", result["answer"].lower())
        self.assertEqual(result["sources"], ["university_policy.txt"])
        self.assertEqual(kb.answer("OPD")["mode"], "No match")

    @patch("core.rag.is_live", return_value=True)
    @patch("core.rag.chat", return_value="[Demo mode] unavailable")
    def test_provider_fallback(self, chat, _):
        kb = VerticalKnowledgeBase("data/hospital_docs")
        self.assertIn("Monday to Saturday", kb.answer("OPD timings")["answer"])
        self.assertEqual(kb.answer("zzzzz")["sources"], [])
        chat.assert_called_once()

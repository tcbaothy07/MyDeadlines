"""Test phần đọc ảnh và phần lưu việc. Chạy: python3 -m unittest discover tests"""
import re
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import alerts
import exams
import shot
import texts
from store import Store, occurrence

NOW = datetime(2026, 12, 27, 19, 0)


def lines(*items):
    """Giả lập các dòng chữ mà Vision đọc được: (chữ, chiều cao)."""
    result = []
    for text, height in items:
        result.append({"text": text, "height": height})
    return result


class ShotTest(unittest.TestCase):
    """Tìm tên bài và hạn nộp từ chữ trong ảnh."""

    def test_one_assignment(self):
        found = shot.parse(lines(("COMP3030 > Assignments", 0.02), ("Design document", 0.05),
                                 ("Due Dec 28 by 11:59pm", 0.02),
                                 ("Available until Jan 3 at 11:59pm", 0.02)), NOW)
        self.assertEqual(found, [{"title": "Design document", "course": "COMP3030",
                                  "due": "2026-12-28T23:59", "guessed": False}])

    def test_list_of_assignments(self):
        found = shot.parse(lines(("Report A", 0.02), ("Due Dec 30 at 11:59pm", 0.02),
                                 ("Quiz B", 0.02), ("Due Dec 31 at 3:19pm", 0.02)), NOW)
        self.assertEqual([found[0]["title"], found[1]["title"]], ["Report A", "Quiz B"])
        self.assertEqual(found[1]["due"], "2026-12-31T15:19")

    def test_vietnamese_date(self):
        found = shot.parse(lines(("Bài tập tuần 12", 0.05),
                                 ("Đến hạn 2 tháng 1 lúc 23:59", 0.02)), NOW)
        self.assertEqual(found[0]["due"], "2027-01-02T23:59")

    def test_missing_time_is_marked(self):
        found = shot.parse(lines(("Essay", 0.05), ("Due Dec 30", 0.02)), NOW)
        self.assertTrue(found[0]["guessed"])


class StoreTest(unittest.TestCase):
    """Lưu việc, nhãn và việc lặp lại."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.folder.name) / "test.db")

    def tearDown(self):
        self.store.db.close()
        self.folder.cleanup()

    def test_label_is_reused(self):
        self.store.add({"title": "A", "due": "2026-12-30T10:00", "course": "Prob Stat"})
        self.store.add({"title": "B", "due": "2026-12-30T11:00", "course": " prob  stat "})
        self.assertEqual(len(self.store.labels()), 1)

    def test_delete_series_and_undo(self):
        self.store.add({"title": "A", "due": "2026-12-01T10:00", "repeat": "daily",
                        "until": "2026-12-05"})
        tasks = self.store.range("2026-12-01", "2026-12-05")
        undo = self.store.delete(tasks[2]["id"], "future")
        self.assertEqual(len(self.store.range("2026-12-01", "2026-12-05")), 2)
        self.store.restore(undo)
        self.assertEqual(len(self.store.range("2026-12-01", "2026-12-05")), 5)

    def test_monthly_uses_last_day(self):
        self.assertEqual(occurrence(datetime(2027, 1, 31), "monthly", 1).day, 28)


class AlertTest(unittest.TestCase):
    """Giờ nhắc của từng việc."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.folder.name) / "test.db")

    def tearDown(self):
        self.store.db.close()
        self.folder.cleanup()

    def count_alerts(self, start, end):
        """Giả lập app mở liên tục, đếm số thông báo."""
        moments = []
        now = start
        while now <= end:
            if self.store.take_alerts(now):
                moments.append(now.strftime("%d %H:%M"))
            now += timedelta(minutes=1)
        return moments

    def test_default_and_custom(self):
        rules = alerts.DEFAULT + [{"days": 2, "time": "20:00"}]
        self.store.add({"title": "A", "due": "2026-12-30T23:59", "reminders": rules})
        found = self.count_alerts(datetime(2026, 12, 28, 19, 0), datetime(2026, 12, 31, 1, 0))
        self.assertEqual(found, ["28 20:00", "29 23:59", "30 22:59", "30 23:59"])

    def test_reopened_app_alerts_once(self):
        self.store.add({"title": "A", "due": "2026-12-30T23:59"})
        self.store.take_alerts(datetime(2026, 12, 29, 8, 0))
        self.assertEqual(len(self.store.take_alerts(datetime(2026, 12, 30, 23, 30))), 1)
        self.assertEqual(self.store.take_alerts(datetime(2026, 12, 30, 23, 31)), [])

    def test_alert_after_deadline_is_rejected(self):
        with self.assertRaises(ValueError):
            self.store.add({"title": "A", "due": "2026-12-30T10:00",
                            "reminders": [{"days": 0, "time": "20:00"}]})


class PlannerTest(unittest.TestCase):
    """Chia phần học ra từng ngày."""

    def test_ranges_are_expanded(self):
        found = exams.split_topics("Chương 1-3\n\nChương 4 slide 1-40\nĐề năm ngoái")
        self.assertEqual(found, ["Chương 1", "Chương 2", "Chương 3", "Chương 4 slide 1-40",
                                 "Đề năm ngoái"])

    def test_comma_lists_are_expanded(self):
        for text in ("Chapter 1 ,2,3,4,5,6", "Chapters 1-6", "chapter 1-3, 4 and 5, 6"):
            found = exams.split_topics(text)
            self.assertEqual((len(found), found[0], found[-1]), (6, "Chapter 1", "Chapter 6"))
        for text in ("Chapter 1.2", "Lab 9", "Slide 1-400", "R language Revision"):
            self.assertEqual(exams.split_topics(text), [text])

    def test_old_list_is_split_in_place(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / "test.db")
            day = date.today() + timedelta(days=18)
            exam = store.exams.save({"course": "DS", "at": day.isoformat() + "T08:00",
                                     "review_days": 10, "topics": "A\nMock exam"})
            store.db.execute("UPDATE topics SET title='Chapter 1 ,2,3,4,5,6' WHERE title='A'")
            store.db.commit()
            store.db.close()
            store = Store(Path(folder) / "test.db")
            topics = store.exams.all(datetime.now())[0]["topics"]
            titles, days = [], []
            for topic in topics:
                if not topic["review"]:
                    titles.append(topic["title"])
                    days.append(topic["day"])
            store.db.close()
        self.assertEqual((titles[0], titles[5], titles[6]), ("Chapter 1", "Chapter 6", "Mock exam"))
        self.assertEqual(days, sorted(days))
        self.assertEqual(len(set(days)), 7)

    def test_last_day_is_for_review(self):
        exam = {"at": "2027-01-04T08:00", "start_day": "2026-12-27", "review_days": 1}
        days, review = exams.study_days(exam, date(2026, 12, 30))
        self.assertEqual((days[0], days[-1]), (date(2026, 12, 30), date(2027, 1, 2)))
        self.assertEqual(review, [date(2027, 1, 3)])

    def test_exam_tomorrow_still_gets_a_day(self):
        exam = {"at": "2026-12-31T08:00", "start_day": "2026-12-30", "review_days": 1}
        self.assertEqual(exams.study_days(exam, date(2026, 12, 30)), ([date(2026, 12, 30)], []))

    def test_busy_days_get_less_and_order_is_kept(self):
        days = [date(2026, 12, 28), date(2026, 12, 29), date(2026, 12, 30)]
        topics = []
        for number in range(6):
            topics.append({"id": number, "size": 2})
        plan = exams.share_out(topics, days, {days[1]: 6})
        order = list(plan.values())
        self.assertEqual(order, sorted(order))
        self.assertEqual(order.count(days[1]), 0)
        self.assertEqual(order.count(days[0]), 3)

    def test_exam_table_from_screenshot(self):
        cells = []
        for row, texts in enumerate([["Course", "Date", "Time", "Room"],
                                     ["MATH2010 Probability", "04/01/2027", "08:00 - 10:00", "C201"],
                                     ["COMP3030 Databases", "06/01/2027", "13:30", "E305"]]):
            for column, text in enumerate(texts):
                cells.append({"text": text, "height": 0.02, "top": row * 0.1, "left": column * 0.2})
        found = shot.parse_exams(cells, ["Databases"], NOW)
        self.assertEqual([found[0]["course"], found[0]["at"], found[0]["room"]],
                         ["MATH2010", "2027-01-04T08:00", "C201"])
        self.assertEqual([found[1]["course"], found[1]["at"]], ["Databases", "2027-01-06T13:30"])


class TranslationTest(unittest.TestCase):
    """Chế độ tiếng Anh."""

    def test_every_error_is_translated(self):
        folder = Path(__file__).resolve().parent.parent / "app"
        for path in folder.glob("*.py"):
            for message in re.findall(r'ValueError\(\s*"([^"]+)"', path.read_text(encoding="utf-8")):
                self.assertIn(message, texts.EN, path.name)

    def test_english_time_left(self):
        due = datetime(2026, 12, 30, 10, 0)
        self.assertEqual(alerts.time_left(due, datetime(2026, 12, 29, 9, 0), "en"),
                         "1 day 1 hour left")


if __name__ == "__main__":
    unittest.main()

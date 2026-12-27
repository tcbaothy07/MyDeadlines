"""Lịch thi, danh sách phải học, và cách chia phần học ra từng ngày."""
import re
from datetime import date, datetime, timedelta

from texts import tr

FMT = "%Y-%m-%dT%H:%M"
SCHEMA = """
CREATE TABLE IF NOT EXISTS exams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course TEXT NOT NULL,
    at TEXT NOT NULL,
    room TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    start_day TEXT NOT NULL,
    review_days INTEGER NOT NULL DEFAULT 1,
    deleted INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    size INTEGER NOT NULL DEFAULT 2,
    review INTEGER NOT NULL DEFAULT 0,
    day TEXT,
    done_day TEXT
);
"""
EXAM_ALERTS = [{"minutes": 7 * 1440}, {"minutes": 3 * 1440}, {"minutes": 1440}, {"minutes": 120}]
STUDY_ALERT_HOUR = 20  # mỗi tối nhắc những phần còn lại của hôm nay
FULL_DAY = 4  # ngày thi và ngày ôn coi như đã bận chừng này
# Một số hoặc một khoảng, ví dụ 3 hoặc 1-5
NUMBERS = r"\d+(?:\s*(?:-|–|đến|to)\s*\d+)?"
LIST_RE = re.compile(r"^(chương|chapter|chap|ch|slide|bài|tuần|week|lecture|lec|unit|phần|lab)s?\s*"
                     r"(" + NUMBERS + r"(?:\s*(?:,|;|&|\+|và|and)\s*" + NUMBERS + r")*)\s*[,;.]?$", re.I)
MAX_PARTS = 60


def expand_numbers(text):
    """Đổi '1-3, 5' thành [1, 2, 3, 5]. Bỏ số trùng."""
    result = []
    for part in re.findall(NUMBERS, text, re.I):
        ends = re.findall(r"\d+", part)
        first, last = int(ends[0]), int(ends[-1])
        if last - first >= MAX_PARTS:
            return []
        for number in range(first, last + 1):
            if number not in result:
                result.append(number)
    return result


def split_line(line):
    """Tách 'Chương 1-3' hoặc 'Chương 1, 2, 3' thành từng chương."""
    match = LIST_RE.match(line)
    numbers = expand_numbers(match.group(2)) if match else []
    if not 1 < len(numbers) <= MAX_PARTS:
        return [line]
    result = []
    for number in numbers:
        result.append("%s %d" % (match.group(1).capitalize(), number))
    return result


def split_topics(text):
    """Đổi chữ người dùng nhập thành danh sách phần học, mỗi dòng ít nhất một phần."""
    result = []
    for line in text.splitlines():
        line = line.strip(" \t•*").strip()
        if line:
            result += split_line(line[:200])
    return result


def study_days(exam, today):
    """Những ngày có thể học môn này, và những ngày để dành ôn lại."""
    exam_day = date.fromisoformat(exam["at"][:10])
    first = max(today, date.fromisoformat(exam["start_day"]))
    if first >= exam_day:
        first = min(today, exam_day)
    days = []
    day = first
    while day < exam_day:
        days.append(day)
        day += timedelta(days=1)
    if not days:
        return [exam_day], []  # thi ngay hôm nay
    # Luôn giữ ít nhất một ngày để học phần mới
    review = min(exam["review_days"], len(days) - 1)
    if review == 0:
        return days, []
    return days[:-review], days[-review:]


def share_out(topics, days, load):
    """Rải các phần học ra nhiều ngày, giữ đúng thứ tự chương.

    Ngày nào đã nhiều việc thì nhận ít hơn, để các ngày nặng gần bằng nhau.
    """
    total = sum(topic["size"] for topic in topics)
    # Tìm mức sao cho đổ hết phần học vào thì các ngày đầy bằng nhau
    low, high = 0.0, max(load.get(day, 0) for day in days) + total + 1.0
    for _ in range(50):
        level = (low + high) / 2
        room = sum(max(0.0, level - load.get(day, 0)) for day in days)
        if room < total:
            low = level
        else:
            high = level
    plan = {}
    index = 0
    filled = max(0.0, high - load.get(days[0], 0))
    used = 0.0
    for topic in topics:
        while used >= filled - 1e-6 and index < len(days) - 1:
            index += 1
            filled += max(0.0, high - load.get(days[index], 0))
        plan[topic["id"]] = days[index]
        used += topic["size"]
    for topic in topics:
        day = plan[topic["id"]]
        load[day] = load.get(day, 0) + topic["size"]
    return plan


class Exams:
    """Mọi thao tác với lịch thi và phần học. Dùng chung database với Store."""

    def __init__(self, store):
        self.store = store
        self.db = store.db
        self.lock = store.lock
        self.db.executescript(SCHEMA)
        self._upgrade()

    def _upgrade(self):
        """Tách những dòng bản cũ chưa hiểu, như 'Chapter 1, 2, 3'."""
        names = []
        for column in self.db.execute("PRAGMA table_info(topics)"):
            names.append(column["name"])
        with self.db:
            if "pos" not in names:
                self.db.execute("ALTER TABLE topics ADD COLUMN pos REAL NOT NULL DEFAULT 0")
                self.db.execute("UPDATE topics SET pos=id")
            changed = False
            for topic in self.db.execute("SELECT * FROM topics WHERE review=0 "
                                         "AND done_day IS NULL").fetchall():
                parts = split_line(topic["title"])
                if len(parts) == 1:
                    continue
                changed = True
                self.db.execute("DELETE FROM topics WHERE id=?", (topic["id"],))
                for index, title in enumerate(parts):
                    # Chèn đúng chỗ của dòng cũ để giữ thứ tự học
                    self.db.execute("INSERT INTO topics (exam_id, title, size, pos) "
                                    "VALUES (?,?,?,?)", (topic["exam_id"], title, topic["size"],
                                                         topic["pos"] + index / 1000))
            if changed:
                self._plan(datetime.now())

    # ---------- Đọc ----------
    def _topics(self, exam_id):
        rows = self.db.execute("SELECT * FROM topics WHERE exam_id=? "
                               "ORDER BY review, pos, day, id",
                               (exam_id,)).fetchall()
        result = []
        for row in rows:
            topic = dict(row)
            topic["done"] = topic["done_day"] is not None
            result.append(topic)
        return result

    def all(self, now):
        """Mọi môn thi, môn gần nhất đứng đầu, kèm tiến độ."""
        with self.lock:
            self._refresh(now)
            result = []
            for row in self.db.execute("SELECT * FROM exams WHERE deleted=0 ORDER BY at").fetchall():
                exam = dict(row)
                exam["topics"] = self._topics(exam["id"])
                exam["past"] = exam["at"] < now.strftime(FMT)
                exam["days_left"] = (date.fromisoformat(exam["at"][:10]) - now.date()).days
                exam["total"] = 0
                exam["finished"] = 0
                for topic in exam["topics"]:
                    if not topic["review"]:
                        exam["total"] += 1
                        exam["finished"] += int(topic["done"])
                result.append(exam)
        return result

    def study(self, exams, start, end):
        """Phần học từ ngày start đến end, gom theo ngày và theo môn."""
        groups = []
        for exam in exams:
            if exam["past"]:
                continue
            by_day = {}
            for topic in exam["topics"]:
                if topic["day"] and start <= topic["day"] <= end:
                    by_day.setdefault(topic["day"], []).append(topic)
            for day in by_day:
                groups.append({"day": day, "exam_id": exam["id"], "course": exam["course"],
                               "items": by_day[day]})
        groups.sort(key=lambda group: group["day"])
        return groups

    # ---------- Môn thi ----------
    def _clean(self, data):
        if not str(data.get("course", "")).strip():
            raise ValueError("Chọn hoặc tạo nhãn môn thi trước đã.")
        try:
            at = datetime.strptime(data.get("at") or "", FMT).strftime(FMT)
        except ValueError:
            raise ValueError("Chọn đủ ngày và giờ thi.")
        try:
            start = date.fromisoformat(data.get("start_day") or date.today().isoformat())
            review = int(data.get("review_days", 1))
        except ValueError:
            raise ValueError("Ngày bắt đầu học hoặc số ngày ôn chưa đúng.")
        if not 0 <= review <= 14:
            raise ValueError("Số ngày ôn lại phải từ 0 đến 14.")
        return (str(data.get("course")), at, str(data.get("room", "")).strip(),
                str(data.get("notes", "")).strip(), start.isoformat(), review)

    def check(self, data):
        """Báo lỗi nếu dữ liệu chưa hợp lệ, không lưu gì."""
        self._clean(data)

    def save(self, data, exam_id=None):
        """Thêm hoặc sửa một môn thi, rồi chia lại lịch học."""
        clean = self._clean(data)
        with self.lock, self.db:
            values = (self.store._use_label(clean[0]),) + clean[1:]
            if exam_id:
                self.db.execute("UPDATE exams SET course=?, at=?, room=?, notes=?, start_day=?, "
                                "review_days=? WHERE id=?", values + (exam_id,))
            else:
                cursor = self.db.execute("INSERT INTO exams (course, at, room, notes, start_day, "
                                         "review_days) VALUES (?,?,?,?,?,?)", values)
                exam_id = cursor.lastrowid
            self._insert_topics(exam_id, data.get("topics") or "")
            self._plan(datetime.now())
        return exam_id

    def set_deleted(self, exam_id, deleted):
        """Xóa hoặc khôi phục một môn thi."""
        with self.lock, self.db:
            self.db.execute("UPDATE exams SET deleted=? WHERE id=?", (int(deleted), exam_id))
            self._plan(datetime.now())

    # ---------- Phần học ----------
    def _insert_topics(self, exam_id, text):
        last = self.db.execute("SELECT MAX(pos) FROM topics").fetchone()[0] or 0
        for index, title in enumerate(split_topics(text)):
            self.db.execute("INSERT INTO topics (exam_id, title, pos) VALUES (?,?,?)",
                            (exam_id, title, int(last) + 1 + index))

    def add_topics(self, exam_id, text):
        """Thêm nhiều phần học cùng lúc."""
        if not split_topics(text):
            raise ValueError("Nhập ít nhất một phần phải học.")
        with self.lock, self.db:
            self._insert_topics(exam_id, text)
            self._plan(datetime.now())

    def set_done(self, topic_id, done):
        """Tick một phần. Không chia lại lịch để hôm nay không bị dồn thêm việc."""
        with self.lock, self.db:
            self.db.execute("UPDATE topics SET done_day=? WHERE id=?",
                            (date.today().isoformat() if done else None, topic_id))

    def set_size(self, topic_id, size):
        """Đổi độ nặng: 1 nhẹ, 2 vừa, 4 nặng."""
        if size not in (1, 2, 4):
            raise ValueError("Độ nặng không hợp lệ.")
        with self.lock, self.db:
            self.db.execute("UPDATE topics SET size=? WHERE id=?", (size, topic_id))
            self._plan(datetime.now())

    def delete_topic(self, topic_id):
        """Bỏ một phần khỏi danh sách."""
        with self.lock, self.db:
            self.db.execute("DELETE FROM topics WHERE id=?", (topic_id,))
            self._plan(datetime.now())

    # ---------- Chia lịch ----------
    def replan(self):
        """Chia lại toàn bộ phần chưa học, tính từ hôm nay."""
        with self.lock, self.db:
            self._plan(datetime.now())

    def _refresh(self, now):
        """Hôm trước còn phần chưa học thì dồn sang các ngày còn lại."""
        late = self.db.execute(
            "SELECT 1 FROM topics JOIN exams ON exams.id=topics.exam_id WHERE exams.deleted=0 "
            "AND exams.at>=? AND topics.done_day IS NULL AND topics.day<?",
            (now.strftime(FMT), now.date().isoformat())).fetchone()
        if late:
            with self.db:
                self._plan(now)

    def _plan(self, now):
        """Xếp ngày cho mọi phần chưa học, môn thi trước được xếp trước."""
        today = now.date()
        exams = self.db.execute("SELECT * FROM exams WHERE deleted=0 AND at>=? ORDER BY at",
                                (now.strftime(FMT),)).fetchall()
        load = {}
        # Việc đã học hôm nay vẫn tính, để hôm nay không bị nhét thêm
        for row in self.db.execute("SELECT done_day, SUM(size) AS total FROM topics "
                                   "WHERE done_day IS NOT NULL GROUP BY done_day").fetchall():
            load[date.fromisoformat(row["done_day"])] = row["total"]
        for exam in exams:
            exam_day = date.fromisoformat(exam["at"][:10])
            load[exam_day] = load.get(exam_day, 0) + FULL_DAY
            self.db.execute("DELETE FROM topics WHERE exam_id=? AND review=1 AND done_day IS NULL",
                            (exam["id"],))
            has_topics = self.db.execute("SELECT 1 FROM topics WHERE exam_id=? AND review=0",
                                         (exam["id"],)).fetchone()
            for day in study_days(exam, today)[1] if has_topics else []:
                load[day] = load.get(day, 0) + FULL_DAY
                done = self.db.execute("SELECT 1 FROM topics WHERE exam_id=? AND review=1 AND day=?",
                                       (exam["id"], day.isoformat())).fetchone()
                if not done:
                    self.db.execute("INSERT INTO topics (exam_id, title, review, day) "
                                    "VALUES (?, 'Ôn lại toàn bộ', 1, ?)",
                                    (exam["id"], day.isoformat()))
        for exam in exams:
            topics = self.db.execute("SELECT * FROM topics WHERE exam_id=? AND review=0 "
                                     "AND done_day IS NULL ORDER BY pos, id", (exam["id"],)).fetchall()
            if topics:
                plan = share_out(topics, study_days(exam, today)[0], load)
                for topic_id, day in plan.items():
                    self.db.execute("UPDATE topics SET day=? WHERE id=?",
                                    (day.isoformat(), topic_id))

    # ---------- Nhắc ----------
    def alert_tasks(self, now):
        """Các môn sắp thi, ở dạng mà phần nhắc hiểu được."""
        result = []
        for exam in self.all(now):
            if not exam["past"]:
                result.append({"title": exam["course"], "due": exam["at"], "exam": True,
                               "course": exam["room"], "reminders": EXAM_ALERTS})
        return result

    def study_alert(self, last, now, lang="vi"):
        """Thông báo buổi tối nếu hôm nay còn phần chưa học."""
        moment = now.replace(hour=STUDY_ALERT_HOUR, minute=0, second=0, microsecond=0)
        if not last < moment <= now:
            return []
        today = now.date().isoformat()
        left = []
        for group in self.study(self.all(now), today, today):
            for topic in group["items"]:
                if not topic["done"]:
                    title = tr(topic["title"], lang) if topic["review"] else topic["title"]
                    left.append(group["course"] + ": " + title)
        if not left:
            return []
        text = ", ".join(left[:3]) + ("…" if len(left) > 3 else "")
        return [(tr("Hôm nay còn %d phần chưa học", lang) % len(left), text)]

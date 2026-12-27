"""Lưu và đọc task trong một file SQLite trên máy."""
import calendar
import json
import sqlite3
import threading
from datetime import date, datetime, timedelta

import alerts
from exams import Exams

FMT = "%Y-%m-%dT%H:%M"
HORIZON_DAYS = 60  # tạo sẵn việc lặp lại trong 60 ngày tới
COLORS = ["#E9B7A9", "#B5CBA0", "#A6C8DC", "#EACB82", "#CBB5DE",
          "#DD9F7B", "#97CDBF", "#EDB5CE", "#CDC47A", "#B3BDD1"]
REPEATS = ("daily", "weekly", "biweekly", "monthly")

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    course TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    due TEXT,
    done INTEGER NOT NULL DEFAULT 0,
    subtasks TEXT NOT NULL DEFAULT '[]',
    deleted INTEGER NOT NULL DEFAULT 0,
    series_id INTEGER
);
CREATE INDEX IF NOT EXISTS idx_due ON tasks(due);
CREATE TABLE IF NOT EXISTS series (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    course TEXT NOT NULL,
    notes TEXT NOT NULL,
    subtasks TEXT NOT NULL,
    anchor TEXT NOT NULL,
    repeat TEXT NOT NULL,
    until TEXT,
    next_n INTEGER NOT NULL DEFAULT 0,
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS labels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    color TEXT NOT NULL
);
"""


def occurrence(anchor, repeat, n):
    """Tính lần lặp thứ n, tính từ ngày bắt đầu."""
    if repeat == "daily":
        return anchor + timedelta(days=n)
    if repeat == "weekly":
        return anchor + timedelta(weeks=n)
    if repeat == "biweekly":
        return anchor + timedelta(weeks=2 * n)
    # Hàng tháng: ngày 31 sẽ lùi về ngày cuối của tháng ngắn hơn
    month_index = anchor.month - 1 + n
    year = anchor.year + month_index // 12
    month = month_index % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    return anchor.replace(year=year, month=month, day=min(anchor.day, last_day))


class Store:
    """Mọi thao tác với dữ liệu đi qua lớp này."""

    def __init__(self, path):
        self.path = str(path)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(self.path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self.exams = Exams(self)
        self._upgrade()

    def _upgrade(self):
        """Nâng cấp dữ liệu của bản app cũ."""
        with self.db:
            # Việc tạo từ trước khi có lời nhắc thì dùng ba mốc mặc định
            for table in ("tasks", "series"):
                names = []
                for column in self.db.execute("PRAGMA table_info(" + table + ")"):
                    names.append(column["name"])
                if "reminders" not in names:
                    self.db.execute("ALTER TABLE " + table + " ADD COLUMN reminders TEXT "
                                    "NOT NULL DEFAULT '" + json.dumps(alerts.DEFAULT) + "'")
            # Tên môn đã nhập ở bản cũ trở thành nhãn
            if not self.db.execute("SELECT 1 FROM labels").fetchone():
                for table in ("tasks", "series"):
                    rows = self.db.execute("SELECT DISTINCT course FROM " + table +
                                           " WHERE course<>''").fetchall()
                    for row in rows:
                        name = self._use_label(row["course"])
                        self.db.execute("UPDATE " + table + " SET course=? WHERE course=?",
                                        (name, row["course"]))

    # ---------- Đọc task ----------
    def _to_dict(self, row):
        """Đổi một dòng trong database thành dict cho giao diện."""
        task = dict(row)
        task["subtasks"] = json.loads(task["subtasks"])
        task["reminders"] = json.loads(task["reminders"])
        task["done"] = bool(task["done"])
        task["repeat"] = ""
        task["until"] = ""
        if task["series_id"]:
            series = self.db.execute(
                "SELECT repeat, until FROM series WHERE id=?", (task["series_id"],)).fetchone()
            task["repeat"] = series["repeat"]
            task["until"] = series["until"] or ""
        return task

    def _select(self, where, params=()):
        """Lấy các task đang hiện, xếp theo giờ."""
        sql = ("SELECT * FROM tasks WHERE deleted=0 AND " + where +
               " ORDER BY due, id")
        result = []
        for row in self.db.execute(sql, params).fetchall():
            result.append(self._to_dict(row))
        return result

    def range(self, start, end):
        """Task có hạn từ ngày start đến hết ngày end (YYYY-MM-DD)."""
        date.fromisoformat(start)
        last = date.fromisoformat(end)
        with self.lock:
            self.fill_series(last)
            after = (last + timedelta(days=1)).isoformat()
            return self._select("due>=? AND due<?", (start, after))

    def overdue(self, today):
        """Việc chưa xong có hạn trước hôm nay."""
        with self.lock:
            return self._select("done=0 AND due<?", (today,))

    # ---------- Cài đặt ----------
    def get_setting(self, key, default=""):
        """Đọc một cài đặt."""
        with self.lock:
            row = self.db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key, value):
        """Lưu một cài đặt."""
        with self.lock, self.db:
            self.db.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (key, value))

    # ---------- Lời nhắc ----------
    def take_alerts(self, now):
        """Lấy các thông báo tới giờ. Mỗi mốc chỉ được lấy một lần."""
        with self.lock, self.db:
            row = self.db.execute("SELECT value FROM settings WHERE key='last_check'").fetchone()
            self.db.execute("INSERT OR REPLACE INTO settings VALUES ('last_check', ?)",
                            (now.isoformat(),))
            if row is None:
                return []
            last = datetime.fromisoformat(row["value"])
            tasks = self._select("done=0 AND due>=? AND due<=?",
                                 ((now - timedelta(days=1)).strftime(FMT),
                                  (now + timedelta(days=alerts.MAX_DAYS + 1)).strftime(FMT)))
        lang = self.get_setting("lang", "vi")
        messages = alerts.find_due_alerts(tasks + self.exams.alert_tasks(now), last, now, lang)
        return messages + self.exams.study_alert(last, now, lang)

    # ---------- Nhãn (môn học, nhóm việc) ----------
    def labels(self):
        """Mọi nhãn, kèm số việc chưa xong."""
        result = []
        with self.lock:
            for row in self.db.execute("SELECT * FROM labels ORDER BY id").fetchall():
                label = dict(row)
                label["count"] = self.db.execute(
                    "SELECT COUNT(*) FROM tasks WHERE course=? AND done=0 AND deleted=0",
                    (row["name"],)).fetchone()[0]
                result.append(label)
        return result

    def _find_label(self, name):
        """Tìm nhãn theo tên, không phân biệt chữ hoa và khoảng trắng thừa."""
        wanted = " ".join(name.split()).casefold()
        for row in self.db.execute("SELECT * FROM labels").fetchall():
            if row["name"].casefold() == wanted:
                return row
        return None

    def _use_label(self, name):
        """Trả về tên nhãn chuẩn, chưa có thì tạo mới với màu ít dùng nhất."""
        name = " ".join(name.split())
        if not name:
            return ""
        found = self._find_label(name)
        if found:
            return found["name"]
        used = []
        for row in self.db.execute("SELECT color FROM labels").fetchall():
            used.append(row["color"])
        color = min(COLORS, key=used.count)
        self.db.execute("INSERT INTO labels (name, color) VALUES (?,?)", (name, color))
        return name

    def add_label(self, name):
        """Tạo sẵn một nhãn."""
        if not name.strip():
            raise ValueError("Nhập tên nhãn trước đã.")
        with self.lock, self.db:
            if self._find_label(name):
                raise ValueError("Đã có nhãn này rồi.")
            self._use_label(name)

    def update_label(self, label_id, name, color):
        """Đổi tên hoặc màu. Các việc đang dùng nhãn cũng đổi theo."""
        name = " ".join(name.split())
        if not name:
            raise ValueError("Tên nhãn không được để trống.")
        if color not in COLORS:
            raise ValueError("Màu không hợp lệ.")
        with self.lock, self.db:
            old = self.db.execute("SELECT * FROM labels WHERE id=?", (label_id,)).fetchone()
            same = self._find_label(name)
            if same and same["id"] != label_id:
                raise ValueError("Đã có nhãn này rồi.")
            self.db.execute("UPDATE labels SET name=?, color=? WHERE id=?", (name, color, label_id))
            for table in ("tasks", "series", "exams"):
                self.db.execute("UPDATE " + table + " SET course=? WHERE course=?",
                                (name, old["name"]))

    def delete_label(self, label_id):
        """Xóa nhãn. Các việc vẫn còn, chỉ không có nhãn nữa."""
        with self.lock, self.db:
            old = self.db.execute("SELECT * FROM labels WHERE id=?", (label_id,)).fetchone()
            for table in ("tasks", "series"):
                self.db.execute("UPDATE " + table + " SET course='' WHERE course=?", (old["name"],))
            self.db.execute("DELETE FROM labels WHERE id=?", (label_id,))

    # ---------- Thêm và sửa ----------
    def _clean(self, data):
        """Kiểm tra dữ liệu người dùng nhập."""
        title = str(data.get("title", "")).strip()
        if not title:
            raise ValueError("Nhập tên việc trước đã.")
        try:
            due = datetime.strptime(data.get("due") or "", FMT).strftime(FMT)
        except ValueError:
            raise ValueError("Chọn đủ ngày và giờ của deadline.")
        repeat = data.get("repeat") or ""
        if repeat and repeat not in REPEATS:
            raise ValueError("Kiểu lặp lại không hợp lệ.")
        until = data.get("until") or None
        if until:
            until = date.fromisoformat(until).isoformat()
            if repeat and until < due[:10]:
                raise ValueError("Ngày dừng lặp phải sau ngày deadline đầu tiên.")
        return {"title": title, "course": str(data.get("course", "")).strip(),
                "notes": str(data.get("notes", "")).strip(), "due": due,
                "repeat": repeat, "until": until,
                "subtasks": self._clean_subtasks(data.get("subtasks")),
                "reminders": json.dumps(alerts.clean_rules(data.get("reminders"), due))}

    def _clean_subtasks(self, items):
        """Bỏ các dòng việc nhỏ để trống."""
        result = []
        for item in items or []:
            title = str(item.get("title", "")).strip()
            if title:
                result.append({"title": title, "done": bool(item.get("done"))})
        return result

    def check(self, data):
        """Báo lỗi nếu dữ liệu chưa hợp lệ, không lưu gì."""
        self._clean(data)

    def add(self, data):
        """Thêm một task, hoặc một chuỗi task lặp lại."""
        clean = self._clean(data)
        with self.lock, self.db:
            clean["course"] = self._use_label(clean["course"])
            if clean["repeat"]:
                self._new_series(clean)
            else:
                self.db.execute(
                    "INSERT INTO tasks (title, course, notes, due, subtasks, reminders) "
                    "VALUES (?,?,?,?,?,?)",
                    (clean["title"], clean["course"], clean["notes"], clean["due"],
                     json.dumps(clean["subtasks"], ensure_ascii=False), clean["reminders"]))

    def _new_series(self, clean, first_task_id=None):
        """Tạo chuỗi lặp. first_task_id là task có sẵn được dùng làm lần đầu."""
        template = []
        for item in clean["subtasks"]:
            template.append({"title": item["title"], "done": False})
        cursor = self.db.execute(
            "INSERT INTO series (title, course, notes, subtasks, anchor, repeat, until, next_n, "
            "reminders) VALUES (?,?,?,?,?,?,?,?,?)",
            (clean["title"], clean["course"], clean["notes"],
             json.dumps(template, ensure_ascii=False), clean["due"], clean["repeat"],
             clean["until"], 1 if first_task_id else 0, clean["reminders"]))
        if first_task_id:
            self.db.execute("UPDATE tasks SET series_id=? WHERE id=?",
                            (cursor.lastrowid, first_task_id))
        self._fill(date.today() + timedelta(days=HORIZON_DAYS))
        # Hạn đầu tiên ở rất xa vẫn phải được tạo ngay
        self._fill(datetime.strptime(clean["due"], FMT).date())

    def fill_series(self, last=None):
        """Tạo thêm các lần lặp cho tới ngày last."""
        horizon = date.today() + timedelta(days=HORIZON_DAYS)
        if last and last > horizon:
            # Chặn ở 2 năm để không tạo quá nhiều dòng
            horizon = min(last, date.today() + timedelta(days=730))
        with self.lock, self.db:
            self._fill(horizon)

    def _fill(self, horizon):
        """Thêm các dòng còn thiếu cho từng chuỗi."""
        for series in self.db.execute("SELECT * FROM series WHERE active=1").fetchall():
            anchor = datetime.strptime(series["anchor"], FMT)
            n = series["next_n"]
            while True:
                due = occurrence(anchor, series["repeat"], n)
                if due.date() > horizon:
                    break
                if series["until"] and due.date().isoformat() > series["until"]:
                    break
                self.db.execute(
                    "INSERT INTO tasks (title, course, notes, due, subtasks, series_id, "
                    "reminders) VALUES (?,?,?,?,?,?,?)",
                    (series["title"], series["course"], series["notes"], due.strftime(FMT),
                     series["subtasks"], series["id"], series["reminders"]))
                n += 1
            if n != series["next_n"]:
                self.db.execute("UPDATE series SET next_n=? WHERE id=?", (n, series["id"]))

    def _get(self, task_id):
        """Lấy một task theo id."""
        row = self.db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        if row is None:
            raise ValueError("Không tìm thấy việc này.")
        return row

    def update(self, task_id, data, scope="one"):
        """Sửa task. scope='future' áp dụng cho cả các lần lặp sau."""
        with self.lock, self.db:
            old = self._get(task_id)
            clean = self._clean(data)
            clean["course"] = self._use_label(clean["course"])
            self.db.execute(
                "UPDATE tasks SET title=?, course=?, notes=?, due=?, subtasks=?, "
                "reminders=? WHERE id=?",
                (clean["title"], clean["course"], clean["notes"], clean["due"],
                 json.dumps(clean["subtasks"], ensure_ascii=False), clean["reminders"],
                 task_id))
            if old["series_id"] and scope == "future":
                self._stop_series(old)
                self.db.execute("UPDATE tasks SET series_id=NULL WHERE id=?", (task_id,))
                if clean["repeat"]:
                    self._new_series(clean, task_id)
            elif not old["series_id"] and clean["repeat"]:
                self._new_series(clean, task_id)

    def _stop_series(self, task):
        """Dừng chuỗi và ẩn các lần chưa làm sau task này."""
        rows = self.db.execute(
            "SELECT id FROM tasks WHERE series_id=? AND due>? AND done=0 AND deleted=0",
            (task["series_id"], task["due"])).fetchall()
        ids = []
        for row in rows:
            ids.append(row["id"])
            self.db.execute("UPDATE tasks SET deleted=1 WHERE id=?", (row["id"],))
        self.db.execute("UPDATE series SET active=0 WHERE id=?", (task["series_id"],))
        return ids

    def set_done(self, task_id, done):
        """Đánh dấu xong hoặc chưa xong."""
        with self.lock, self.db:
            self.db.execute("UPDATE tasks SET done=? WHERE id=?", (int(done), task_id))

    def set_subtask(self, task_id, index, done):
        """Tick một việc nhỏ."""
        with self.lock, self.db:
            items = json.loads(self._get(task_id)["subtasks"])
            items[index]["done"] = bool(done)
            self.db.execute("UPDATE tasks SET subtasks=? WHERE id=?",
                            (json.dumps(items, ensure_ascii=False), task_id))

    def delete(self, task_id, scope="one"):
        """Ẩn task đi và trả về thông tin để hoàn tác."""
        with self.lock, self.db:
            task = self._get(task_id)
            ids = [task_id]
            series_id = None
            if scope == "future" and task["series_id"]:
                ids += self._stop_series(task)
                series_id = task["series_id"]
            self.db.execute("UPDATE tasks SET deleted=1 WHERE id=?", (task_id,))
            return {"ids": ids, "series_id": series_id}

    def restore(self, undo):
        """Hoàn tác lần xóa vừa rồi."""
        with self.lock, self.db:
            for task_id in undo["ids"]:
                self.db.execute("UPDATE tasks SET deleted=0 WHERE id=?", (task_id,))
            if undo["series_id"]:
                self.db.execute("UPDATE series SET active=1 WHERE id=?", (undo["series_id"],))

"""Mở cửa sổ app và nối giao diện với phần dữ liệu."""
import base64
import fcntl
import os
import sys
import threading
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import alerts
import shot
from store import COLORS, Store
from texts import tr

HERE = Path(__file__).resolve().parent
CHOICES = {"lang": ("vi", "en"), "theme": ("light", "dark")}
DATA_DIR = Path.home() / "Library" / "Application Support" / "Deadline"


class Api:
    """Giao diện chỉ gọi được hàm call(), và chỉ những lệnh có tên _cmd_..."""

    def __init__(self, store):
        self._store = store

    def call(self, name, args=None):
        """Chạy một lệnh và gói kết quả hoặc lỗi lại cho giao diện."""
        try:
            command = getattr(self, "_cmd_" + name)
            return {"ok": True, "data": command(**(args or {}))}
        except ValueError as error:
            return {"ok": False, "error": tr(str(error), self._lang())}
        except Exception as error:
            print("Lỗi", name, repr(error), file=sys.stderr)
            return {"ok": False, "error": tr("App gặp lỗi: ", self._lang()) + str(error)}

    def _lang(self):
        """Ngôn ngữ đang chọn."""
        return self._store.get_setting("lang", "vi")

    def _cmd_pref(self, key, value):
        """Đổi ngôn ngữ hoặc giao diện sáng, tối."""
        if value not in CHOICES.get(key, ()):
            raise ValueError("Cài đặt không hợp lệ.")
        self._store.set_setting(key, value)

    def _cmd_state(self):
        return {"today": date.today().isoformat(), "labels": self._store.labels(),
                "colors": COLORS, "lang": self._lang(),
                "theme": self._store.get_setting("theme", "light")}

    def _cmd_dashboard(self, span, day):
        """Việc trong một ngày hoặc 7 ngày, kèm việc quá hạn nếu đang xem hôm nay."""
        today = date.today().isoformat()
        end = day
        if span == "week":
            end = (date.fromisoformat(day) + timedelta(days=6)).isoformat()
        tasks = self._store.range(day, end)  # cũng tạo thêm các lần lặp còn thiếu
        todo, done = [], []
        if day <= today <= end:
            todo = self._store.overdue(day)
        for task in tasks:
            if task["done"]:
                done.append(task)
            else:
                todo.append(task)
        exams = self._store.exams.all(datetime.now())
        coming = []
        for exam in exams:
            if not exam["past"]:
                coming.append(exam)
        return {"tasks": todo, "done": done, "start": day, "end": end, "exams": coming,
                "study": self._store.exams.study(exams, day, end)}

    # ---------- Mùa thi ----------
    def _cmd_exams(self):
        exams = self._store.exams.all(datetime.now())
        return {"exams": exams, "study": self._store.exams.study(
            exams, date.today().isoformat(), "9999-12-31")}

    def _cmd_exam_save(self, data, id=None):
        return self._store.exams.save(data, id)

    def _cmd_exam_add_many(self, items):
        for item in items:
            self._store.exams.check(item)
        for item in items:
            self._store.exams.save(item)

    def _cmd_exam_delete(self, id, deleted=True):
        self._store.exams.set_deleted(id, deleted)

    def _cmd_topics_add(self, id, text):
        self._store.exams.add_topics(id, text)

    def _cmd_topic_done(self, id, done):
        self._store.exams.set_done(id, done)

    def _cmd_topic_size(self, id, size):
        self._store.exams.set_size(id, size)

    def _cmd_topic_delete(self, id):
        self._store.exams.delete_topic(id)

    def _cmd_replan(self):
        self._store.exams.replan()

    def _cmd_read_exam_shot(self, image=None):
        """Đọc ảnh chụp lịch thi."""
        raw = base64.b64decode(image) if image else shot.clipboard_image()
        names = []
        for label in self._store.labels():
            names.append(label["name"])
        items = shot.parse_exams(shot.read_text(raw), names)
        if not items:
            raise ValueError("Không thấy ngày thi nào trong ảnh. Chụp rõ cột môn, ngày và giờ nhé.")
        return items

    def _cmd_label_add(self, name):
        self._store.add_label(name)

    def _cmd_label_update(self, id, name, color):
        self._store.update_label(id, name, color)

    def _cmd_label_delete(self, id):
        self._store.delete_label(id)

    def _cmd_add(self, data):
        self._store.add(data)

    def _cmd_add_many(self, items):
        for item in items:
            self._store.check(item)  # kiểm tra hết trước khi lưu bài đầu tiên
        for item in items:
            self._store.add(item)

    def _cmd_update(self, id, data, scope="one"):
        self._store.update(id, data, scope)

    def _cmd_done(self, id, done):
        self._store.set_done(id, done)

    def _cmd_subtask(self, id, index, done):
        self._store.set_subtask(id, index, done)

    def _cmd_delete(self, id, scope="one"):
        return self._store.delete(id, scope)

    def _cmd_restore(self, undo):
        self._store.restore(undo)

    def _cmd_test_alert(self):
        """Hiện thử một thông báo."""
        try:
            alerts.notify("Deadline", tr("Thông báo đang hoạt động.", self._lang()))
        except Exception:
            raise ValueError("Mac chưa hiện được thông báo.")

    def _cmd_read_shot(self, image=None):
        """Đọc ảnh được chọn, hoặc ảnh trong clipboard nếu không có ảnh nào."""
        raw = base64.b64decode(image) if image else shot.clipboard_image()
        items = shot.parse(shot.read_text(raw))
        if not items:
            raise ValueError("Không thấy bài nào trong ảnh. Chụp rõ tên bài và hạn nộp nhé.")
        return items


def alert_loop(store):
    """Cứ 20 giây kiểm tra xem có mốc nhắc nào tới giờ không."""
    while True:
        try:
            for title, text in store.take_alerts(datetime.now()):
                alerts.notify(title, text)
        except Exception as error:
            print("Lỗi nhắc:", repr(error), file=sys.stderr)
        time.sleep(20)


def keep_awake():
    """Không cho macOS làm chậm app khi cửa sổ bị ẩn, để nhắc đúng giờ."""
    try:
        from Foundation import NSProcessInfo
        allow_sleep = 0x00FFFFFF & ~(1 << 20)  # máy vẫn được ngủ bình thường
        return NSProcessInfo.processInfo().beginActivityWithOptions_reason_(
            allow_sleep, "Nhắc deadline đúng giờ")
    except Exception:
        return None


def only_one(lock_path):
    """Nếu app đã mở thì đưa cửa sổ cũ lên thay vì mở thêm cửa sổ mới."""
    lock_file = open(lock_path, "a+")
    try:
        fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        lock_file.seek(0)
        try:
            from AppKit import NSRunningApplication
            running = NSRunningApplication.runningApplicationWithProcessIdentifier_(
                int(lock_file.read()))
            running.activateWithOptions_(3)
        except Exception:
            pass
        sys.exit(0)
    lock_file.truncate(0)
    lock_file.write(str(os.getpid()))
    lock_file.flush()
    return lock_file


def set_mac_name():
    """Đổi tên trên thanh menu từ Python thành Deadline."""
    try:
        from Foundation import NSBundle
        NSBundle.mainBundle().infoDictionary()["CFBundleName"] = "Deadline"
    except Exception:
        pass


def set_mac_icon():
    """Đặt icon ở Dock."""
    try:
        from AppKit import NSApplication, NSImage
        from PyObjCTools import AppHelper
        image = NSImage.alloc().initWithContentsOfFile_(str(HERE / "icon.png"))
        AppHelper.callAfter(NSApplication.sharedApplication().setApplicationIconImage_, image)
    except Exception:
        pass


def build_page():
    """Gộp HTML, CSS và JavaScript thành một trang để đưa vào cửa sổ."""
    folder = HERE / "ui"
    page = (folder / "index.html").read_text(encoding="utf-8")
    style = (folder / "style.css").read_text(encoding="utf-8")
    page = page.replace('<link rel="stylesheet" href="style.css">', "<style>" + style + "</style>")
    for name in ("i18n.js", "app.js"):
        script = (folder / name).read_text(encoding="utf-8")
        page = page.replace('<script src="' + name + '"></script>',
                            "<script>" + script + "</script>")
    return page


def main():
    """Khởi động app."""
    import webview

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    lock_file = only_one(DATA_DIR / "app.lock")
    set_mac_name()
    store = Store(DATA_DIR / "deadline.db")
    api = Api(store)
    activity = keep_awake()  # giữ biến này cho tới khi đóng app
    threading.Thread(target=alert_loop, args=(store,), daemon=True).start()
    background = "#1D1712" if store.get_setting("theme") == "dark" else "#FFFFFF"
    webview.create_window("Deadline", html=build_page(), js_api=api, width=1020, height=740,
                          min_size=(720, 520), background_color=background, text_select=True)
    webview.start(set_mac_icon)
    del activity
    lock_file.close()


if __name__ == "__main__":
    main()

"""Tính giờ nhắc và hiện thông báo của macOS."""
import subprocess
from datetime import datetime, timedelta

from texts import short_date, tr

FMT = "%Y-%m-%dT%H:%M"
# Ba mốc bật sẵn: trước 1 ngày, trước 1 giờ, đúng giờ hạn
DEFAULT = [{"minutes": 1440}, {"minutes": 60}, {"minutes": 0}]
MAX_DAYS = 60
MAX_ALERTS = 10


def alert_time(due, rule):
    """Đổi một mốc nhắc thành thời điểm cụ thể."""
    if "minutes" in rule:
        return due - timedelta(minutes=rule["minutes"])
    hour, minute = rule["time"].split(":")
    day = due - timedelta(days=rule["days"])
    return day.replace(hour=int(hour), minute=int(minute))


def clean_rules(rules, due_text):
    """Kiểm tra các mốc nhắc người dùng chọn."""
    if rules is None:
        return list(DEFAULT)
    due = datetime.strptime(due_text, FMT)
    result = []
    for rule in rules:
        if "minutes" in rule:
            clean = {"minutes": int(rule["minutes"])}
            if clean not in DEFAULT:
                raise ValueError("Mốc nhắc không hợp lệ.")
        else:
            try:
                days = int(rule.get("days"))
                time = datetime.strptime(rule.get("time") or "", "%H:%M").strftime("%H:%M")
            except (TypeError, ValueError):
                raise ValueError("Điền đủ số ngày và giờ cho lời nhắc.")
            if not 0 <= days <= MAX_DAYS:
                raise ValueError("Số ngày nhắc trước phải từ 0 đến 60.")
            clean = {"days": days, "time": time}
            if alert_time(due, clean) > due:
                raise ValueError("Có giờ nhắc cùng ngày muộn hơn hạn nộp.")
        if clean not in result:
            result.append(clean)
    if len(result) > MAX_ALERTS:
        raise ValueError("Mỗi việc có tối đa 10 lời nhắc.")
    return result


def time_left(due, now, lang="vi", exam=False):
    """Viết khoảng thời gian còn lại bằng chữ."""
    minutes = round((due - now).total_seconds() / 60)
    if minutes <= 0:
        return tr("Tới giờ thi" if exam else "Tới hạn rồi", lang)
    days, rest = divmod(minutes, 1440)
    hours, rest = divmod(rest, 60)
    parts = []
    for amount, vi, en in ((days, "ngày", "day"), (hours, "giờ", "hour"),
                           (0 if days else rest, "phút", "minute")):
        if amount and lang == "en":
            parts.append("%d %s%s" % (amount, en, "" if amount == 1 else "s"))
        elif amount:
            parts.append("%d %s" % (amount, vi))
    if lang == "en":
        return " ".join(parts) + " left"
    return "Còn " + " ".join(parts)


def find_due_alerts(tasks, last, now, lang="vi"):
    """Tìm thông báo có giờ nhắc nằm sau lần kiểm tra trước và tới lúc này.

    Nếu app vừa mở lại sau một lúc tắt, mỗi việc chỉ báo một lần,
    và bỏ qua việc đã quá hạn từ lâu.
    """
    messages = []
    for task in tasks:
        due = datetime.strptime(task["due"], FMT)
        if due < now - timedelta(minutes=10):
            continue
        for rule in task["reminders"]:
            if last < alert_time(due, rule) <= now:
                exam = task.get("exam", False)
                text = "%s, %s %s %s" % (time_left(due, now, lang, exam),
                                         tr("thi lúc" if exam else "hạn", lang),
                                         due.strftime("%H:%M"), short_date(due, lang))
                if task["course"]:
                    text += " · " + task["course"]
                title = tr("Thi ", lang) + task["title"] if exam else task["title"]
                messages.append((title, text))
                break
    if len(messages) > 4:
        names = []
        for title, _ in messages[:3]:
            names.append(title)
        return [(tr("%d việc sắp tới hạn", lang) % len(messages), ", ".join(names) + "…")]
    return messages


def notify(title, text):
    """Hiện thông báo. Chữ được truyền qua argv nên không bị hiểu nhầm thành lệnh."""
    script = ["on run argv",
              'display notification (item 1 of argv) with title (item 2 of argv) '
              'sound name "Glass"',
              "end run"]
    command = ["osascript"]
    for line in script:
        command += ["-e", line]
    result = subprocess.run(command + [text, title], capture_output=True, text=True, timeout=20)
    if result.returncode != 0:
        raise OSError(result.stderr.strip())

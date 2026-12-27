"""Đọc chữ trong ảnh chụp bằng Vision có sẵn của Mac, rồi tìm tên bài và hạn nộp."""
import re
from datetime import datetime, timedelta

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
MONTH_RE = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
DAY_RE = r"(mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?\b"
DUE_RE = re.compile(r"\bdue\b|đến hạn|hạn nộp|hạn chót|ngày đến hạn|deadline", re.I)
OTHER_RE = re.compile(r"available|until|not available|có sẵn|khả dụng|posted|submitted|đã nộp|graded", re.I)
COURSE_RE = re.compile(r"\b([A-Z]{3,5}\s?\d{3,4})(?![0-9])")
# Những dòng của giao diện Canvas, không phải tên bài
MENU_RE = re.compile(
    r"^(home|modules|assignments?|grades?|people|discussions?|quizzes|files|syllabus|calendar|"
    r"dashboard|account|inbox|history|help|courses?|announcements?|details|submit|start|"
    r"start assignment|new attempt|points?( possible)?|submitting.*|file types.*|attempts?.*|"
    r"allowed.*|search.*|upcoming.*|past.*|undated.*|overdue.*|to do|next|previous|"
    r"[-–\d./\s]+(pts|points|điểm)?|.{0,2})$", re.I)


def find_time(text):
    """Tìm giờ trong một đoạn chữ. Không có thì trả về None."""
    match = re.search(r"\b(\d{1,2})(?:[:.](\d{2}))?\s*([ap])\.?m\b\.?", text, re.I)
    if match:
        hour = int(match.group(1)) % 12
        if match.group(3).lower() == "p":
            hour += 12
        minute = int(match.group(2) or 0)
    else:
        match = re.search(r"\b(\d{1,2})[:h](\d{2})\b", text)
        if not match:
            return None
        hour, minute = int(match.group(1)), int(match.group(2))
    if hour > 23 or minute > 59:
        return None
    return hour, minute


def build_date(year, month, day, now):
    """Tạo ngày. Thiếu năm thì chọn năm làm ngày gần hiện tại nhất."""
    years = [int(year)] if year else [now.year - 1, now.year, now.year + 1]
    best = None
    for candidate in years:
        try:
            value = datetime(candidate, month, day)
        except ValueError:
            continue
        if best is None or abs(value - now) < abs(best - now):
            best = value
    return best


def find_date(text, now):
    """Tìm ngày trong một đoạn chữ. Không có thì trả về None."""
    low = text.lower()
    match = re.search(r"\b" + MONTH_RE + r"\s*(\d{1,2})(?:st|nd|rd|th)?\b(?:,?\s*(20\d\d))?", low)
    if match:
        return build_date(match.group(3), MONTHS.index(match.group(1)) + 1, int(match.group(2)), now)
    match = re.search(r"\b(\d{1,2})\s+" + MONTH_RE + r"(?:,?\s*(20\d\d))?", low)
    if match:
        return build_date(match.group(3), MONTHS.index(match.group(2)) + 1, int(match.group(1)), now)
    match = re.search(r"\b(\d{1,2})\s*(?:tháng|thg|th)\s*(\d{1,2})(?:,?\s*(?:năm\s*)?(20\d\d))?", low)
    if match and 1 <= int(match.group(2)) <= 12:
        return build_date(match.group(3), int(match.group(2)), int(match.group(1)), now)
    match = re.search(r"\b(20\d\d)-(\d{1,2})-(\d{1,2})\b", low)
    if match and 1 <= int(match.group(2)) <= 12:
        return build_date(match.group(1), int(match.group(2)), int(match.group(3)), now)
    match = re.search(r"\b(\d{1,2})/(\d{1,2})(?:/(20\d\d))?\b", low)
    if match and 1 <= int(match.group(2)) <= 12:
        return build_date(match.group(3), int(match.group(2)), int(match.group(1)), now)
    today = datetime(now.year, now.month, now.day)
    if re.search(r"\b(today|tonight)\b|hôm nay", low):
        return today
    if re.search(r"\btomorrow\b|ngày mai", low):
        return today + timedelta(days=1)
    match = re.search(r"\b" + DAY_RE, low)
    if match:
        ahead = (WEEKDAYS.index(match.group(1)[:3]) - now.weekday()) % 7
        return today + timedelta(days=ahead)
    return None


def due_part(text):
    """Chỉ giữ phần nói về hạn nộp, bỏ phần 'Available until ...'."""
    match = DUE_RE.search(text)
    if match:
        text = text[match.start():]
        other = OTHER_RE.search(text)
        return text[:other.start()] if other else text
    return "" if OTHER_RE.search(text) else text


def is_title(line):
    """Dòng này có thể là tên bài không."""
    text = line["text"].strip()
    if MENU_RE.match(text) or DUE_RE.search(text) or OTHER_RE.search(text):
        return False
    if re.fullmatch(COURSE_RE.pattern + r"\S*", text):
        return False
    return len(re.findall(r"[^\W\d_]", text)) >= 3


def parse(lines, now=None):
    """Tìm các bài trong những dòng chữ đã đọc được, xếp từ trên xuống."""
    now = now or datetime.now()
    found = []
    for i, line in enumerate(lines):
        part = due_part(line["text"])
        labelled = bool(DUE_RE.search(line["text"]))
        # Chữ 'Due' và ngày đôi khi nằm ở hai dòng liền nhau
        if labelled and i + 1 < len(lines) and not DUE_RE.search(lines[i + 1]["text"]):
            if not find_date(part, now) or not find_time(part):
                part += " " + due_part(lines[i + 1]["text"])
        day = find_date(part, now) if part else None
        if day and (labelled or find_time(part)):
            found.append({"row": i, "labelled": labelled, "day": day, "time": find_time(part)})
    labelled_only = [item for item in found if item["labelled"]]
    found = labelled_only or found
    # Cùng một hạn ghi ở hai dòng sát nhau thì chỉ tính một lần
    unique = []
    for item in found:
        if unique and item["row"] - unique[-1]["row"] <= 1 and item["day"] == unique[-1]["day"]:
            continue
        unique.append(item)

    course = ""
    for line in lines:
        match = COURSE_RE.search(line["text"])
        if match:
            course = match.group(1).replace(" ", "")
            break

    titles = []
    for i, line in enumerate(lines):
        if is_title(line):
            titles.append((i, line))
    result = []
    if len(unique) <= 1:
        # Trang một bài: tên bài là dòng chữ to nhất
        title = max(titles, key=lambda pair: pair[1]["height"])[1]["text"] if titles else ""
        if title or unique:
            result.append(make_item(title, course, unique[0] if unique else None))
        return result
    for item in unique:
        # Trang danh sách: tên bài là dòng gần nhất phía trên hạn nộp
        title = ""
        for i, line in titles:
            if i < item["row"]:
                title = line["text"]
        result.append(make_item(title, course, item))
    return result


def make_rows(lines):
    """Gom các ô chữ nằm ngang hàng thành một dòng của bảng."""
    rows = []
    for line in sorted(lines, key=lambda item: item["top"]):
        middle = line["top"] + line["height"] / 2
        if rows and abs(middle - rows[-1]["middle"]) < line["height"] * 0.7:
            rows[-1]["cells"].append(line)
        else:
            rows.append({"middle": middle, "cells": [line]})
    for row in rows:
        row["cells"].sort(key=lambda item: item["left"])
    return rows


def parse_exams(lines, names, now=None):
    """Tìm các môn trong ảnh lịch thi. names là những nhãn đã có trong app."""
    now = now or datetime.now()
    result = []
    before = ""
    for row in make_rows(lines):
        texts = []
        for cell in row["cells"]:
            texts.append(cell["text"].strip())
        text = "  ".join(texts)
        day = find_date(text, now) if re.search(r"\d", text) else None
        if day is None:
            before = text
            continue
        course = ""
        # Ưu tiên nhãn đã có, rồi tới mã môn, rồi tới ô chữ dài nhất
        for source in (text, before):
            for name in names:
                if name.casefold() in source.casefold():
                    course = course or name
            match = COURSE_RE.search(source)
            if match and not course:
                course = match.group(1).replace(" ", "")
        if not course:
            for part in texts:
                letters = re.findall(r"[^\W\d_]", part)
                if len(letters) > 4 and find_date(part, now) is None and len(part) > len(course):
                    course = part
        course = course or before
        moment = find_time(text)
        hour, minute = moment or (8, 0)
        room = re.search(r"(?:room|phòng|p\.)\s*:?\s*([A-Z]?\.?\d+\w*)|\b([A-Z]\d{3,4})\b", text, re.I)
        result.append({"course": course, "guessed": moment is None,
                       "at": day.replace(hour=hour, minute=minute).strftime("%Y-%m-%dT%H:%M"),
                       "room": (room.group(1) or room.group(2)) if room else ""})
        before = ""
    return result


def make_item(title, course, item):
    """Đóng gói một bài cho giao diện."""
    due, guessed = "", False
    if item:
        hour, minute = item["time"] or (23, 59)
        guessed = item["time"] is None
        due = item["day"].replace(hour=hour, minute=minute).strftime("%Y-%m-%dT%H:%M")
    return {"title": title.strip(), "course": course, "due": due, "guessed": guessed}


# ---------- Phần dưới chỉ chạy trên Mac ----------
def clipboard_image():
    """Lấy ảnh đang có trong clipboard."""
    from AppKit import NSPasteboard
    board = NSPasteboard.generalPasteboard()
    for kind in ("public.png", "public.tiff", "public.jpeg"):
        data = board.dataForType_(kind)
        if data:
            return bytes(data)
    raise ValueError("Clipboard chưa có ảnh. Bấm Ctrl + Cmd + Shift + 4 để chụp rồi dán lại.")


def read_text(image):
    """Đọc chữ trong ảnh, ngay trên máy và không gửi ảnh đi đâu."""
    import Vision
    from Foundation import NSData
    data = NSData.dataWithBytes_length_(image, len(image))
    handler = Vision.VNImageRequestHandler.alloc().initWithData_options_(data, None)
    request = Vision.VNRecognizeTextRequest.alloc().init()
    request.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    supported, _ = request.supportedRecognitionLanguagesAndReturnError_(None)
    languages = []
    for language in ("en-US", "vi-VT"):
        if supported and language in supported:
            languages.append(language)
    if languages:
        request.setRecognitionLanguages_(languages)
    ok, error = handler.performRequests_error_([request], None)
    if not ok:
        raise ValueError("Không đọc được ảnh này. Thử chụp lại rõ hơn.")
    lines = []
    for item in request.results() or []:
        best = item.topCandidates_(1)
        if best:
            box = item.boundingBox()
            lines.append({"text": str(best[0].string()), "height": box.size.height,
                          "top": 1 - box.origin.y - box.size.height, "left": box.origin.x})
    lines.sort(key=lambda line: (round(line["top"], 2), line["left"]))
    return lines

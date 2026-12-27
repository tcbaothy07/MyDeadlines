"""Bản dịch tiếng Anh cho thông báo và lỗi viết trong Python."""

EN = {
    "App gặp lỗi: ": "Something went wrong: ",
    "Mốc nhắc không hợp lệ.": "That reminder is not valid.",
    "Điền đủ số ngày và giờ cho lời nhắc.": "Fill in the days and time for the reminder.",
    "Số ngày nhắc trước phải từ 0 đến 60.": "Reminders can be 0 to 60 days before.",
    "Có giờ nhắc cùng ngày muộn hơn hạn nộp.": "A same-day reminder is later than the deadline.",
    "Mỗi việc có tối đa 10 lời nhắc.": "A task can have at most 10 reminders.",
    "Chọn hoặc tạo nhãn môn thi trước đã.": "Choose or create a course label first.",
    "Chọn đủ ngày và giờ thi.": "Choose the exam date and time.",
    "Ngày bắt đầu học hoặc số ngày ôn chưa đúng.": "Check the start date and review days.",
    "Số ngày ôn lại phải từ 0 đến 14.": "Review days must be between 0 and 14.",
    "Nhập ít nhất một phần phải học.": "Enter at least one thing to study.",
    "Độ nặng không hợp lệ.": "That workload is not valid.",
    "Không thấy ngày thi nào trong ảnh. Chụp rõ cột môn, ngày và giờ nhé.":
        "No exam dates found. Make sure the course, date and time are visible.",
    "Mac chưa hiện được thông báo.": "The Mac could not show a notification.",
    "Không thấy bài nào trong ảnh. Chụp rõ tên bài và hạn nộp nhé.":
        "No assignments found. Make sure the title and due date are visible.",
    "Clipboard chưa có ảnh. Bấm Ctrl + Cmd + Shift + 4 để chụp rồi dán lại.":
        "There is no image on the clipboard. Press Ctrl + Cmd + Shift + 4, then paste again.",
    "Không đọc được ảnh này. Thử chụp lại rõ hơn.": "This image could not be read. Try a clearer one.",
    "Nhập tên nhãn trước đã.": "Enter a label name first.",
    "Đã có nhãn này rồi.": "That label already exists.",
    "Tên nhãn không được để trống.": "The label name cannot be empty.",
    "Màu không hợp lệ.": "That colour is not valid.",
    "Nhập tên việc trước đã.": "Enter a task name first.",
    "Chọn đủ ngày và giờ của deadline.": "Choose the date and time of the deadline.",
    "Kiểu lặp lại không hợp lệ.": "That repeat option is not valid.",
    "Ngày dừng lặp phải sau ngày deadline đầu tiên.": "The end date must be after the first deadline.",
    "Không tìm thấy việc này.": "This task could not be found.",
    "Cài đặt không hợp lệ.": "That setting is not valid.",
    "Thông báo đang hoạt động.": "Notifications are working.",
    "Tới hạn rồi": "Due now",
    "Tới giờ thi": "Starting now",
    "hạn": "due",
    "thi lúc": "exam at",
    "Thi ": "Exam: ",
    "Ôn lại toàn bộ": "Review everything",
    "%d việc sắp tới hạn": "%d deadlines coming up",
    "Hôm nay còn %d phần chưa học": "%d left to study today",
}


def tr(text, lang):
    """Dịch một câu. Không có bản dịch thì giữ nguyên."""
    return EN.get(text, text) if lang == "en" else text


def short_date(moment, lang):
    """Ngày ngắn: 28/12 hoặc 28 Dec."""
    if lang == "en":
        return "%d %s" % (moment.day, moment.strftime("%b"))
    return moment.strftime("%d/%m")

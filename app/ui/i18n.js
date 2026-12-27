// Bản dịch tiếng Anh. Khóa là câu tiếng Việt dùng trong app.js.
// {0}, {1} là chỗ điền số hoặc chữ. {s} là chữ s số nhiều, bỏ khi {0} bằng 1.
const EN = {
  // Chung
  'Dashboard': 'Dashboard', 'Thêm deadline': 'Add deadline', 'Mùa thi': 'Exam season',
  'Sáng': 'Light', 'Tối': 'Dark', 'Ngôn ngữ': 'Language', 'Giao diện': 'Theme', 'Các tab': 'Tabs',
  'Sửa': 'Edit', 'Xóa': 'Delete', 'Bỏ': 'Remove', 'Hủy': 'Cancel', 'Đóng': 'Close', 'Xong': 'Done',
  'Đã xong': 'Done', 'Hoàn tác': 'Undo', 'Đã xóa': 'Deleted', 'Đã thêm deadline': 'Deadline added',
  'Đã lưu thay đổi': 'Changes saved',
  // Ngày
  'Hôm nay': 'Today', 'Ngày mai': 'Tomorrow', 'Hôm qua': 'Yesterday',
  'Chủ Nhật': 'Sunday', 'Thứ Hai': 'Monday', 'Thứ Ba': 'Tuesday', 'Thứ Tư': 'Wednesday',
  'Thứ Năm': 'Thursday', 'Thứ Sáu': 'Friday', 'Thứ Bảy': 'Saturday',
  // Dashboard
  'Theo ngày': 'Day', 'Theo tuần': 'Week', 'Ngày trước': 'Previous day', 'Tuần trước': 'Previous week',
  'Ngày sau': 'Next day', 'Tuần sau': 'Next week', 'Chọn ngày': 'Choose a date',
  'Còn {0} việc': '{0} task{s} left', 'Không còn việc nào': 'No tasks left',
  ', {0} phần phải học': ', {0} to study', ', đã xong {0}': ', {0} done',
  'Nhãn này không có việc nào.': 'No tasks with this label.', 'Ngày này trống.': 'Nothing on this day.',
  'Tuần này trống.': 'Nothing this week.',
  'Nhập tay hoặc dán ảnh chụp bài tập.': 'Type it in, or paste a screenshot of the assignment.',
  '{0}/{1} việc nhỏ': '{0}/{1} subtasks', 'Quá hạn {0}': 'Overdue {0}', 'quá hạn': 'overdue',
  'đã quá hạn': 'overdue', 'Chưa có mô tả.': 'No description.', 'Không nhắc': 'No reminders',
  // Xóa
  'Đã xóa {0} lần lặp': 'Deleted {0} repeats', 'Xóa việc lặp lại': 'Delete repeating task',
  'Chỉ lần này': 'Only this one', 'Lần này và các lần sau': 'This and all later ones',
  // Nhãn
  'Nhãn': 'Label', 'Không có nhãn': 'No label', 'Tạo nhãn mới…': 'New label…', 'Tạo nhãn': 'Create label',
  'Tên nhãn mới': 'New label name', 'Tên nhãn': 'Label name', 'Ví dụ: Prob Stat': 'For example: Prob Stat',
  'Chỉnh nhãn': 'Edit labels', 'Xóa? {0} việc mất nhãn': 'Delete? {0} task{s} will lose it', 'Màu': 'Colour',
  // Thêm và sửa
  'Sửa việc': 'Edit task', 'Nhập thủ công': 'Enter manually', 'Từ ảnh chụp': 'From a screenshot',
  'Cách thêm': 'How to add', 'Tên việc': 'Task', 'Ngày': 'Date', 'Giờ': 'Time', 'Mô tả': 'Description',
  'Áp dụng cho': 'Apply to', 'Lặp lại': 'Repeat', 'Không lặp': 'Never', 'Hằng ngày': 'Every day',
  'Hằng tuần': 'Every week', 'Hai tuần một lần': 'Every two weeks', 'Hằng tháng': 'Every month',
  'Lặp đến ngày (có thể bỏ trống)': 'Repeat until (optional)', 'Việc nhỏ': 'Subtasks',
  'Thêm việc nhỏ': 'Add subtask', 'Ví dụ: đọc đề, làm nháp': 'For example: read the brief, write a draft',
  'Lưu thay đổi': 'Save changes', 'Xóa việc này': 'Delete this task',
  // Nhắc
  'Nhắc': 'Reminders', 'Trước 1 ngày': '1 day before', 'Trước 1 giờ': '1 hour before',
  'Đúng giờ hạn': 'At the deadline', 'Trước': '', 'ngày, lúc': 'days before, at',
  'Số ngày trước hạn': 'Days before the deadline', 'Giờ nhắc': 'Reminder time',
  'trước {0} ngày lúc {1}': '{0} day{s} before at {1}', 'cùng ngày lúc {0}': 'same day at {0}',
  'Thêm mốc nhắc': 'Add reminder', 'Gửi thử thông báo': 'Send a test notification',
  'Thông báo hiện trên Mac khi app đang mở. Thu nhỏ cửa sổ vẫn nhắc, đóng app thì không.':
    'Notifications appear on this Mac while the app is running. Minimising the window is fine, quitting is not.',
  'Đã gửi. Không thấy thì bật thông báo cho Script Editor trong System Settings, Notifications.':
    'Sent. If nothing appeared, allow notifications for Script Editor in System Settings, Notifications.',
  // Ảnh chụp
  'Đọc ngay trên máy, không gửi ảnh đi đâu.': 'Read on this Mac. Images are never uploaded.',
  'Chụp phần tên bài và hạn nộp, rồi bấm Cmd + V': 'Capture the title and due date, then press Cmd + V',
  'Ctrl + Cmd + Shift + 4 để chụp một vùng màn hình vào clipboard.':
    'Ctrl + Cmd + Shift + 4 copies part of the screen to the clipboard.',
  'Đang đọc…': 'Reading…', 'Dán ảnh': 'Paste image', 'Chọn file ảnh': 'Choose a file',
  'Kiểm tra lại rồi lưu': 'Check, then save', 'Bỏ bài này': 'Remove this one',
  'Không thấy hạn nộp trong ảnh, bạn chọn ngày nhé.': 'No due date found in the image. Please choose one.',
  'Ảnh không ghi giờ nên tạm để 23:59.': 'The image shows no time, so 23:59 is used for now.',
  'Lưu {0} việc': 'Save {0} task{s}', 'Đã lưu {0} việc': '{0} task{s} saved',
  // Mùa thi
  'Thi hôm nay': 'Exam today', 'Ngày mai thi': 'Exam tomorrow', 'Còn {0} ngày': '{0} days left',
  'Đã thi': 'Finished', 'Đã học {0}/{1} phần': '{0} of {1} studied', 'Chưa nhập phần phải học': 'Nothing to study yet',
  'Học hôm nay': 'Study today', 'Học {0}': 'Study {0}', 'Xem cả môn': 'Open this exam',
  'Còn {0} môn': '{0} exam{s} left', ', hôm nay học {0}/{1} phần': ', {0} of {1} studied today',
  'Thêm lịch thi, rồi nhập những phần phải học.': 'Add your exams, then list what you need to study.',
  'Thêm môn thi': 'Add exam', 'Sửa môn thi': 'Edit exam', 'Dán ảnh lịch thi': 'Paste timetable image',
  'Môn': 'Course', 'Phòng': 'Room', 'Ngày thi': 'Exam date', 'Giờ thi': 'Exam time',
  'Ảnh không ghi giờ nên tạm để 8:00.': 'The image shows no time, so 8:00 is used for now.',
  'Bỏ môn này': 'Remove this exam', 'Lưu {0} môn': 'Save {0} exam{s}', 'Chưa có môn thi nào.': 'No exams yet.',
  'Nhập tay từng môn, hoặc chụp lịch thi vào clipboard rồi bấm Dán ảnh lịch thi.':
    'Add them one by one, or copy a screenshot of your timetable and press Paste timetable image.',
  'Lịch học': 'Study plan', 'Chia lại từ hôm nay': 'Replan from today', 'Về Mùa thi': 'Back to Exam season',
  ', phòng {0}': ', room {0}', 'Thêm phần phải học': 'Add things to study',
  'Phải học những gì': 'What do you need to study?',
  'Chương 1-5&#10;Slide 6&#10;Đề thi năm ngoái': 'Chapter 1-5&#10;Slide 6&#10;Last year\'s paper',
  'Mỗi dòng một phần. Gõ "Chương 1-5" hoặc "Slide 1, 2, 3" để tách sẵn từng cái.':
    'One item per line. "Chapter 1-5" or "Slide 1, 2, 3" is split into separate items.',
  'Có thể thêm sau.': 'You can add more later.', 'Thêm và chia lịch': 'Add and plan',
  'Lưu và chia lại lịch': 'Save and replan', 'Đã học': 'Studied', 'Độ nặng': 'Workload',
  'Nhẹ': 'Light', 'Vừa': 'Medium', 'Nặng': 'Heavy', 'Ôn lại toàn bộ': 'Review everything',
  'Hình thức, được mang gì vào': 'Format and allowed materials', 'Bắt đầu học từ': 'Start studying on',
  'Số ngày cuối để ôn lại': 'Days kept for review', 'Đã chia lịch học': 'Study plan ready',
  'Đang đọc ảnh…': 'Reading the image…', 'Đã xóa môn thi': 'Exam deleted', 'Đã chia lại lịch học': 'Study plan updated',
  'Đã lưu. Bấm vào từng môn để nhập phần phải học.': 'Saved. Open each exam to list what to study.',
};
let lang = 'vi';
const T = key => (lang === 'en' ? EN[key] ?? key : key);
const P = (key, ...values) => T(key)
  .replace('{s}', Number(values[0]) === 1 ? '' : 's')
  .replace(/\{(\d)\}/g, (_, i) => values[i]);

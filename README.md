# Deadline

A small macOS app for keeping track of assignments and to-dos. Everything is stored locally; there is no account and no server. The interface is available in English and Vietnamese, with light and dark themes.

![Dashboard](docs/dashboard.png)

![Study plan in dark mode](docs/exam-dark.png)

## Features

- **Dashboard**: every task is a circle coloured by its label. Switch between day and week, move to other dates, and click a circle to read, finish, edit or delete the task.
- **Add a deadline**: date and time, label, description, subtasks, and daily, weekly, biweekly or monthly repeats.
- **From a screenshot**: paste a screenshot of an assignment page (Canvas, for example). The app reads the title, course code and due date, and you check them before saving. Text recognition runs on the Mac with Apple's Vision framework, so images never leave the computer.
- **Reminders**: macOS notifications one day before, one hour before and at the deadline. Each can be turned off per task, and you can add your own, such as two days before at 20:00. The app must be running, but its window can be minimised.
- **Exam season**: add exams with a countdown shown on the dashboard, list the chapters and slides to study, and the app spreads them over the days left. Earlier exams come first, busy days get less, and the last day is kept for review. Missed parts move to the remaining days. Exam timetables can be read from a screenshot.
- **Language and theme**: switch between English and Vietnamese, light and dark, from the sidebar.
- **Labels**: create, rename and recolour labels for courses or projects.

## Install

Requires macOS and Python 3.9 or later.

```bash
git clone https://github.com/tcbaothy07/MyDeadlines.git
cd MyDeadlines
bash cai-dat.command
```

The script creates a virtual environment, installs the dependencies, and puts `Deadline.app` in `~/Applications`. Run it again to update; your data is kept.

## Project structure

| Path | Purpose |
| --- | --- |
| `app/main.py` | Opens the window and connects the interface to Python |
| `app/store.py` | Saves tasks, labels and repeats in SQLite |
| `app/shot.py` | Reads a screenshot and finds titles and due dates |
| `app/alerts.py` | Works out reminder times and shows notifications |
| `app/exams.py` | Exams, study topics and the study planner |
| `app/texts.py` | English translations for messages written in Python |
| `app/ui/` | Interface: `index.html`, `style.css`, `app.js`, and translations in `i18n.js` |
| `cai-dat.command` | Installer |
| `tests/` | Unit tests |

Built with Python, [pywebview](https://pywebview.flowrl.com/), SQLite and Apple Vision.

## Tests

```bash
python3 -m unittest discover tests
```

## Data

Tasks are saved in `~/Library/Application Support/Deadline/deadline.db`, outside this repository.

To uninstall, delete `~/Applications/Deadline.app` and `~/Library/Application Support/Deadline`. The second folder contains your tasks.

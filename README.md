
# FocusFlow

FocusFlow is a lightweight Windows desktop application written in Python that helps users maintain focus by tracking application usage, reducing distractions, measuring productivity through a momentum-based scoring system, and generating adaptive recovery plans after missed sessions.

Unlike traditional productivity applications that rely on streaks, FocusFlow emphasizes consistent long-term progress through three core components:

- Momentum Engine
- Recovery Engine
- Smart Pivot Engine

All data is stored locally using SQLite. No accounts, cloud services, or internet connection are required.

---

## Why FocusFlow?

Many productivity applications reward perfect consistency. Missing a single day often feels like starting over.

FocusFlow takes a different approach by measuring **momentum** instead of perfection. Its goal is to encourage sustainable productivity through adaptive planning, gradual recovery, and explainable recommendations.

---

## Quick Start

```bash
git clone https://github.com/sriramcharan2008/FocusFlow.git
cd FocusFlow
pip install -r requirements.txt
python main.py
```

---

## Features

### Focus Timer

- Create custom focus sessions
- Set a planned focus duration
- Monitor elapsed time with a visual progress indicator
- Automatically record completed sessions

### Momentum Engine

Calculates a momentum score using:

- Session completion
- Focus consistency
- Planned versus completed work
- Distraction time
- Recovery progress
- Recent activity

Every score includes a clear explanation.

### Recovery Engine

Detects inactivity and generates a gradual recovery plan instead of resetting progress.

### Smart Pivot Engine

Evaluates whether the current day's plan is still realistic and recommends whether to:

- Continue
- Reduce today's workload
- Split work into smaller sessions
- Reschedule unfinished work

### Application Usage Tracking

Tracks:

- Active application
- Time spent per application
- Focus duration
- Distraction duration

### Application Blocking

Automatically closes configured distracting desktop applications during focus sessions.

Examples include:

- Discord
- Steam
- Spotify
- Games
- Other desktop applications

### Statistics

Provides:

- Momentum score
- Session history
- Application usage
- Most-used applications
- Distraction statistics

---

## Screenshots

### Focus Timer

Main workspace for creating and managing focus sessions.

![Focus Timer](assets/screenshots/focus_timer.png)

---

### Statistics

Displays momentum, session history, and application usage statistics.

![Statistics](assets/screenshots/statistics.png)

---

### Settings

Configure blocked applications and application preferences.

![Settings](assets/screenshots/settings.png)

---

## Technology Stack

- Python
- Tkinter
- SQLite
- psutil

---

## Requirements

- Windows
- Python 3.9 or later

---

## Project Structure

```text
FocusFlow/
├── assets/
│   ├── icon.ico
│   └── screenshots/
├── algorithms.py
├── blocker.py
├── database.py
├── main.py
├── tracker.py
├── ui.py
├── utils.py
├── README.md
└── requirements.txt
```

---

## Installation

```bash
git clone https://github.com/sriramcharan2008/FocusFlow.git
cd FocusFlow
pip install -r requirements.txt
```

---


## Data Storage

All application data is stored locally using SQLite.

No cloud synchronization, online accounts, or internet connection are required.

---

## Design Principles

- Progress over streaks
- Recovery over perfection
- Explainable recommendations
- Local-first storage
- Lightweight architecture
- Python-first implementation

---

## Current Limitations

FocusFlow can:

- Track desktop application usage
- Monitor focus sessions
- Close configured desktop applications during focus sessions

FocusFlow cannot:

- Block individual browser tabs
- Block specific websites
- Use administrator-level or kernel-level blocking

These limitations are intentional to keep the project lightweight, maintainable, and suitable for a Python desktop application.

---

## Roadmap

Planned improvements include:

- Weekly productivity summaries
- Better analytics
- Improved statistics
- Data export
- Dark mode
- Additional focus insights

---

## Project Status

FocusFlow is currently under active development. Additional features, improvements, and refinements are planned for future releases.

---

## Contributing

Bug reports, feature requests, and pull requests are welcome.

For major changes, please open an issue first to discuss the proposed improvement.

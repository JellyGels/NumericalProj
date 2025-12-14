# Construction Project Manager (CLI)

Simple Python CLI to manage construction projects, daily logs, and forecasting.

Features
- Create projects with name, start/end dates, and total budget.
- Add/Edit/Delete daily logs with date, cost, and progress percentage.
- Forecast progress and cumulative cost at project end using Newton's divided differences.
- Require minimum 4 logs to generate forecast; user chooses how many recent points to use.

Files
- `main.py`: CLI application.
- `projects.json`: created automatically in the same folder to persist projects/logs.

Run

```bash
python main.py
```

Usage notes
- When forecasting, supply at least 4 logs. Choose the number of points (4..N) to use for extrapolation.
- Forecast output shows projected progress at the end date, projected cumulative cost, whether the project is within schedule (progress >= 100%) and within budget.

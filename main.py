#!/usr/bin/env python3
"""
Construction Project Management CLI

Features:
- Create projects with name, start/end dates, total budget
- Add/edit/delete daily logs (date, cost, progress %)
- Forecast progress and cumulative cost using Newton's divided differences
- Require minimum 4 logs to forecast; user chooses number of points (degree+1)

Run: python main.py
"""
from __future__ import annotations
import json
import os
from datetime import datetime, date, timedelta
from typing import List

DATA_FILE = os.path.join(os.path.dirname(__file__), "projects.json")


def load_data() -> dict:
    if not os.path.exists(DATA_FILE):
        return {"projects": []}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            # accept older formats where root might be a list of projects
            if isinstance(data, list):
                return {"projects": data}
            if not isinstance(data, dict):
                return {"projects": []}
            # ensure projects key exists and is a list
            if "projects" not in data or not isinstance(data["projects"], list):
                data["projects"] = []
            return data
    except Exception:
        return {"projects": []}


def save_data(data: dict) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def input_date(prompt: str) -> date:
    while True:
        s = input(f"{prompt} (YYYY-MM-DD): ").strip()
        try:
            return datetime.strptime(s, "%Y-%m-%d").date()
        except Exception:
            print("Invalid date format. Use YYYY-MM-DD.")


def input_float(prompt: str, default=None) -> float:
    while True:
        s = input(f"{prompt}" + (f" [{default}]" if default is not None else "") + ": ").strip()
        if s == "" and default is not None:
            return default
        try:
            return float(s)
        except Exception:
            print("Enter a numeric value.")


def list_projects(data: dict) -> None:
    if not data.get("projects"):
        print("No projects yet.")
        return
    for i, p in enumerate(data["projects"]):
        print(f"{i+1}. {p['name']} ({p['start_date']} -> {p['end_date']}) Budget: {p['total_budget']}")


def add_project(data: dict) -> None:
    name = input("Project name: ").strip()
    start = input_date("Start date")
    end = input_date("End date")
    while end < start:
        print("End date must be on or after start date.")
        end = input_date("End date")
    budget = input_float("Total budget")
    proj = {
        "name": name,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "total_budget": float(budget),
        "logs": []
    }
    data.setdefault("projects", []).append(proj)
    save_data(data)
    print("Project added.")


def select_project(data: dict) -> None:
    if not data.get("projects"):
        print("No projects to select.")
        return
    list_projects(data)
    try:
        idx = int(input("Select project number: ")) - 1
    except Exception:
        print("Invalid selection.")
        return
    if idx < 0 or idx >= len(data["projects"]):
        print("Invalid selection.")
        return
    project_menu(data, idx)


def add_log_to_project(project: dict) -> None:
    d = input_date("Log date")
    cost = input_float("Cost (for this log)")
    progress = input_float("Progress percentage (0-100)")
    log = {"date": d.isoformat(), "cost": float(cost), "progress": float(progress)}
    project.setdefault("logs", []).append(log)
    project["logs"].sort(key=lambda L: L["date"])
    print("Log added.")


def edit_log(project: dict) -> None:
    if not project.get("logs"):
        print("No logs to edit.")
        return
    for i, l in enumerate(project["logs"]):
        print(f"{i+1}. {l['date']} cost={l['cost']} progress={l['progress']}")
    try:
        idx = int(input("Select log number to edit: ")) - 1
    except Exception:
        print("Invalid choice.")
        return
    if idx < 0 or idx >= len(project["logs"]):
        print("Invalid choice.")
        return
    l = project["logs"][idx]
    print("Press Enter to keep current value.")
    new_date = input(f"Date [{l['date']}] (YYYY-MM-DD): ").strip()
    if new_date:
        try:
            datetime.strptime(new_date, "%Y-%m-%d")
            l["date"] = new_date
        except Exception:
            print("Invalid date, keeping old.")
    new_cost = input(f"Cost [{l['cost']}]: ").strip()
    if new_cost:
        try:
            l["cost"] = float(new_cost)
        except Exception:
            print("Invalid cost, keeping old.")
    new_prog = input(f"Progress [{l['progress']}]: ").strip()
    if new_prog:
        try:
            l["progress"] = float(new_prog)
        except Exception:
            print("Invalid progress, keeping old.")
    project["logs"].sort(key=lambda L: L["date"])
    print("Log updated.")


def delete_log(project: dict) -> None:
    if not project.get("logs"):
        print("No logs to delete.")
        return
    for i, l in enumerate(project["logs"]):
        print(f"{i+1}. {l['date']} cost={l['cost']} progress={l['progress']}")
    try:
        idx = int(input("Select log number to delete: ")) - 1
    except Exception:
        print("Invalid choice.")
        return
    if idx < 0 or idx >= len(project["logs"]):
        print("Invalid choice.")
        return
    project["logs"].pop(idx)
    print("Log deleted.")


def days_since_start(project: dict, d: date) -> float:
    s = datetime.strptime(project["start_date"], "%Y-%m-%d").date()
    return (d - s).days


def prepare_series(project: dict):
    logs = sorted(project.get("logs", []), key=lambda L: L["date"])
    xs = []
    ys_prog = []
    ys_cost = []
    cum = 0.0
    for l in logs:
        d = datetime.strptime(l["date"], "%Y-%m-%d").date()
        xs.append(days_since_start(project, d))
        ys_prog.append(float(l["progress"]))
        cum += float(l["cost"])
        ys_cost.append(cum)
    return xs, ys_prog, ys_cost


def divided_differences(xs: List[float], ys: List[float]) -> List[float]:
    n = len(xs)
    if n == 0:
        return []
    coef = ys.copy()
    for j in range(1, n):
        for i in range(n - 1, j - 1, -1):
            denom = xs[i] - xs[i - j]
            if denom == 0:
                coef[i] = 0.0
            else:
                coef[i] = (coef[i] - coef[i - 1]) / denom
    return coef


def eval_newton(coef: List[float], xs: List[float], x: float) -> float:
    n = len(coef)
    if n == 0:
        return 0.0
    result = coef[-1]
    for i in range(n - 2, -1, -1):
        result = result * (x - xs[i]) + coef[i]
    return result


def forecast_for_project(project: dict) -> None:
    xs_full, ys_prog_full, ys_cost_full = prepare_series(project)
    n_logs = len(xs_full)
    if n_logs < 4:
        print("At least 4 logs are required to generate a forecast.")
        return
    print(f"Project has {n_logs} logs.")
    print("Choose polynomial degree for Newton extrapolation (1-5).")
    print("Note: number of points used = degree + 1. Forecasting requires at least 4 logs to run")
    while True:
        try:
            degree = int(input("Degree (1-5): "))
        except Exception:
            print("Invalid input.")
            continue
        if 1 <= degree <= 5:
            pts = degree + 1
            if pts > n_logs:
                print(f"Not enough logs: selected degree requires {pts} points, but only {n_logs} logs available.")
                continue
            break
        print("Enter a degree between 1 and 5.")

    xs = xs_full[-pts:]
    ys_prog = ys_prog_full[-pts:]
    ys_cost = ys_cost_full[-pts:]

    coef_prog = divided_differences(xs, ys_prog)
    coef_cost = divided_differences(xs, ys_cost)

    end_date = datetime.strptime(project["end_date"], "%Y-%m-%d").date()
    x_end = days_since_start(project, end_date)

    prog_at_end = eval_newton(coef_prog, xs, x_end)
    cost_at_end = eval_newton(coef_cost, xs, x_end)

    total_budget = float(project.get("total_budget", 0.0))

    print("\nForecast results:")
    print(f"Projected progress at end date ({project['end_date']}): {prog_at_end:.2f}%")
    print(f"Projected cumulative cost at end date: {cost_at_end:.2f} (budget {total_budget:.2f})")
    within_time = prog_at_end >= 100.0
    within_budget = cost_at_end <= total_budget
    print(f"Within schedule (progress >=100% by end date): {'YES' if within_time else 'NO'}")
    print(f"Within budget: {'YES' if within_budget else 'NO'}")

    # estimate completion date where progress(x)=100 using simple search + bisection
    last_x = xs[-1]
    last_prog = ys_prog[-1]
    if last_prog >= 100.0:
        print("Project already at or above 100% progress.")
        return

    def prog_at(x: float) -> float:
        return float(eval_newton(coef_prog, xs, x))

    b = last_x + 10
    found = False
    for _ in range(1000):
        if prog_at(b) >= 100.0:
            found = True
            break
        b += 10
        if b - last_x > 3650:
            break
    if not found:
        print("Unable to bracket completion date within search limits.")
        return

    a = last_x
    fa = prog_at(a) - 100.0
    fb = prog_at(b) - 100.0
    if fa * fb > 0:
        print("No sign change found for completion date; cannot estimate reliably.")
        return

    for _ in range(60):
        m = (a + b) / 2.0
        fm = prog_at(m) - 100.0
        if abs(fm) < 1e-4:
            break
        if fa * fm <= 0:
            b = m
            fb = fm
        else:
            a = m
            fa = fm
    comp_days = (a + b) / 2.0
    start_d = datetime.strptime(project["start_date"], "%Y-%m-%d").date()
    comp_date = start_d + timedelta(days=round(comp_days))
    print(f"Estimated completion date (progress reaches 100%): {comp_date.isoformat()}")


def project_menu(data: dict, idx: int) -> None:
    project = data["projects"][idx]
    while True:
        print("\n--- Project Menu ---")
        print(f"Project: {project['name']} ({project['start_date']} -> {project['end_date']})")
        print("1. List logs")
        print("2. Add log")
        print("3. Edit log")
        print("4. Delete log")
        print("5. Forecast")
        print("6. Back to main menu")
        print("7. Delete project")
        choice = input("Choice: ").strip()
        if choice == "1":
            if not project.get("logs"):
                print("No logs yet.")
            else:
                for i, l in enumerate(sorted(project["logs"], key=lambda L: L["date"])):
                    print(f"{i+1}. {l['date']} cost={l['cost']} progress={l['progress']}")
        elif choice == "2":
            add_log_to_project(project)
            save_data(data)
        elif choice == "3":
            edit_log(project)
            save_data(data)
        elif choice == "4":
            delete_log(project)
            save_data(data)
        elif choice == "5":
            forecast_for_project(project)
        elif choice == "6":
            save_data(data)
            break
        elif choice == "7":
            confirm = input(f"Are you sure you want to delete project '{project['name']}'? (y/N): ").strip().lower()
            if confirm == 'y':
                data['projects'].pop(idx)
                save_data(data)
                print('Project deleted.')
                break
            else:
                print('Deletion canceled.')
        else:
            print("Invalid choice.")


def main() -> None:
    data = load_data()
    while True:
        print("\n=== Construction Project Manager ===")
        print("1. Add project")
        print("2. List projects")
        print("3. Select project")
        print("4. Quit")
        choice = input("Choice: ").strip()
        if choice == "1":
            add_project(data)
        elif choice == "2":
            list_projects(data)
        elif choice == "3":
            select_project(data)
        elif choice == "4":
            print("Goodbye.")
            break
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()

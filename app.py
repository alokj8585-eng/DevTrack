"""
DevTrack - Python version of app.js

This file runs inside the browser using PyScript.
It works with the SAME index.html and styles.css (all ids / classes match).

Features in this file (in order):
  1. Setup & storage      - save / load data in the browser (localStorage)
  2. Helper functions     - small tools used everywhere
  3. Navigation           - switching between the 4 pages
  4. Tasks                - add, edit, delete, complete, filter
  5. Coding sessions      - focus timer (start, pause, resume, finish)
  6. Learning journal     - add, edit, delete, search
  7. Overview             - stats, daily goal, weekly chart
  8. Start the app        - connect buttons and show everything
"""

import json
import math
import time
import uuid
from datetime import datetime, timedelta
from html import escape

from pyodide.ffi import create_proxy
from pyscript import document, window


# ===============================================================
# 1. SETUP & STORAGE
# Same storage keys as app.js, so old saved data still works.
# ===============================================================
STORAGE = {
    "tasks": "devtrack_tasks_v1",
    "sessions": "devtrack_sessions_v1",
    "journal": "devtrack_journal_v1",
    "timer": "devtrack_timer_v1",
}


def read(key):
    """Read a list from localStorage. Returns [] if nothing is saved."""
    try:
        text = window.localStorage.getItem(key)
        if not text:
            return []
        return json.loads(text)
    except Exception:
        return []


def write(key, value):
    """Save a list into localStorage."""
    window.localStorage.setItem(key, json.dumps(value))


def read_timer():
    """Read the saved timer. Returns None if there is no timer."""
    try:
        text = window.localStorage.getItem(STORAGE["timer"])
        if not text:
            return None
        return json.loads(text)
    except Exception:
        return None


# All app data lives in this one dictionary
data = {
    "tasks": read(STORAGE["tasks"]),
    "sessions": read(STORAGE["sessions"]),
    "journal": read(STORAGE["journal"]),
    "timer": read_timer(),
    "toast_timer": None,
}


# ===============================================================
# 2. HELPER FUNCTIONS
# ===============================================================
def get(element_id):
    """Short way to find an element by its id (like $ in app.js)."""
    return document.getElementById(element_id)


def uid():
    """Make a unique id for a task / session / entry."""
    return str(uuid.uuid4())


def now_iso():
    """Current date and time as text."""
    return datetime.now().isoformat()


def date_key(date=None):
    """Date as text like 2026-12-02. If no date is given, use today."""
    if date is None:
        date = datetime.now()
    return date.strftime("%Y-%m-%d")


def format_duration(seconds):
    """Turn seconds into text: 3725 -> '1h 2m', 130 -> '2m 10s', 5 -> '5s'."""
    seconds = max(0, int(seconds))
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    if h > 0:
        return str(h) + "h " + str(m) + "m"
    elif m > 0:
        return str(m) + "m " + str(s) + "s"
    else:
        return str(s) + "s"


def find_by_id(items, item_id):
    """Find one item (dictionary) in a list using its id. Returns None if not found."""
    for item in items:
        if item["id"] == item_id:
            return item
    return None


def show_toast(message):
    """Show a small message at the bottom for 2.4 seconds."""
    toast = get("toast")
    toast.textContent = message
    toast.classList.add("show")
    window.clearTimeout(data["toast_timer"])
    data["toast_timer"] = window.setTimeout(create_proxy(hide_toast), 2400)


def hide_toast():
    get("toast").classList.remove("show")


def is_overdue(task, today):
    """A task is overdue if its due date is before today and it is not completed."""
    if task["dueDate"] != "" and task["dueDate"] < today and task["status"] != "Completed":
        return True
    return False


# ===============================================================
# 3. NAVIGATION (Overview / Tasks / Sessions / Journal)
# ===============================================================
def go(page):
    """Show one page and hide the others."""
    titles = {
        "overview": "Overview",
        "tasks": "Tasks",
        "sessions": "Coding sessions",
        "journal": "Learning journal",
    }

    for p in document.querySelectorAll(".page"):
        p.classList.toggle("active", p.id == "page-" + page)

    for b in document.querySelectorAll(".nav-link"):
        b.classList.toggle("active", b.getAttribute("data-page") == page)

    get("page-title").textContent = titles.get(page, "Overview")


def on_nav_click(event):
    """Sidebar button clicked."""
    go(event.currentTarget.getAttribute("data-page"))


def on_go_click(event):
    """Buttons like 'Add a task' / 'View all' that jump to a page."""
    go(event.currentTarget.getAttribute("data-go"))


# ===============================================================
# 4. TASKS
# ===============================================================
def reset_task_form():
    """Clear the task form and go back to 'Add a task' mode."""
    get("task-form").reset()
    get("task-id").value = ""
    get("task-form-title").textContent = "Add a task"
    get("task-submit").textContent = "Save task"
    get("task-cancel").classList.add("hidden")


def on_task_cancel(event):
    reset_task_form()


def on_task_submit(event):
    """Form submitted: add a new task OR update an old one."""
    event.preventDefault()

    task_id = get("task-id").value
    title = get("task-title").value.strip()

    # Title is required
    if title == "":
        show_toast("Please enter a task title.")
        return

    old = find_by_id(data["tasks"], task_id)
    status = get("task-status").value

    # Keep the old created time when editing
    created_at = now_iso()
    if old is not None:
        created_at = old["createdAt"]

    # Set completed time only for completed tasks
    completed_at = None
    if status == "Completed":
        completed_at = now_iso()
        if old is not None and old["completedAt"]:
            completed_at = old["completedAt"]

    # Edit mode keeps the same id, add mode makes a new id
    if task_id != "":
        new_id = task_id
    else:
        new_id = uid()

    task = {
        "id": new_id,
        "title": title,
        "category": get("task-category").value,
        "priority": get("task-priority").value,
        "status": status,
        "dueDate": get("task-due").value,
        "createdAt": created_at,
        "updatedAt": now_iso(),
        "completedAt": completed_at,
    }

    if task_id != "":
        # Update: replace the old task in the list
        for i in range(len(data["tasks"])):
            if data["tasks"][i]["id"] == task_id:
                data["tasks"][i] = task
        message = "Task updated."
    else:
        # Add: put the new task at the top
        data["tasks"].insert(0, task)
        message = "Task added."

    write(STORAGE["tasks"], data["tasks"])
    reset_task_form()
    render()
    show_toast(message)


def edit_task(task_id):
    """Put a task's values in the form so the user can edit them."""
    t = find_by_id(data["tasks"], task_id)
    if t is None:
        return

    get("task-id").value = t["id"]
    get("task-title").value = t["title"]
    get("task-category").value = t["category"]
    get("task-priority").value = t["priority"]
    get("task-status").value = t["status"]
    get("task-due").value = t["dueDate"]
    get("task-form-title").textContent = "Edit task"
    get("task-submit").textContent = "Update task"
    get("task-cancel").classList.remove("hidden")
    window.scrollTo(0, 0)


def task_action(action, task_id):
    """Handle the 'delete' and 'toggle' buttons of a task."""
    t = find_by_id(data["tasks"], task_id)
    if t is None:
        return

    if action == "delete":
        if not window.confirm('Delete "' + t["title"] + '"?'):
            return
        data["tasks"].remove(t)
        show_toast("Task deleted.")

    elif action == "toggle":
        # Completed -> To do, anything else -> Completed
        if t["status"] == "Completed":
            t["status"] = "To do"
            t["completedAt"] = None
            show_toast("Task reopened.")
        else:
            t["status"] = "Completed"
            t["completedAt"] = now_iso()
            show_toast("Task completed.")
        t["updatedAt"] = now_iso()

    write(STORAGE["tasks"], data["tasks"])
    render()


def on_task_list_click(event):
    """One click handler for all buttons inside the task list."""
    button = event.target
    if button.tagName != "BUTTON":
        return

    action = button.getAttribute("data-action")
    task_id = button.getAttribute("data-id")

    if action == "edit":
        edit_task(task_id)
    else:
        task_action(action, task_id)


def on_filter_change(event):
    render_tasks()


def render_tasks():
    """Draw the task list (Tasks page) and 'Next up' list (Overview page)."""
    filter_name = get("task-filter").value
    today = date_key()

    # Pick the tasks that match the selected filter
    visible = []
    for t in data["tasks"]:
        if filter_name == "All":
            visible.append(t)
        elif filter_name == "Overdue":
            if is_overdue(t, today):
                visible.append(t)
        elif t["status"] == filter_name:
            visible.append(t)

    # "1 task" or "3 tasks"
    count_text = str(len(visible)) + " task"
    if len(visible) != 1:
        count_text = count_text + "s"
    get("task-count").textContent = count_text

    # Build the HTML for every task row
    rows = ""
    for t in visible:
        overdue = is_overdue(t, today)

        title = escape(t["title"])
        category = escape(t["category"])
        priority = escape(t["priority"])
        status = escape(t["status"])
        task_id = t["id"]
        priority_class = t["priority"].lower()

        row_class = "task-row"
        if overdue:
            row_class = row_class + " overdue"
        if t["status"] == "Completed":
            row_class = row_class + " is-done"

        status_class = "pill"
        if t["status"] == "Completed":
            status_class = "pill done"

        due_text = "No deadline"
        if t["dueDate"] != "":
            due_text = "Due " + escape(t["dueDate"])

        overdue_text = ""
        if overdue:
            overdue_text = "· OVERDUE"

        rows = rows + f"""
        <div class="{row_class}">
          <div class="task-main">
            <div class="task-name">{title}</div>
            <div class="task-meta">{category} · {due_text} {overdue_text}</div>
          </div>
          <div class="row-actions">
            <span class="pill {priority_class}">{priority}</span>
            <span class="{status_class}">{status}</span>
            <button class="icon-button" data-action="toggle" data-id="{task_id}" title="Toggle complete">✓</button>
            <button class="icon-button" data-action="edit" data-id="{task_id}">Edit</button>
            <button class="icon-button" data-action="delete" data-id="{task_id}">Delete</button>
          </div>
        </div>"""

    if rows == "":
        rows = '<div class="empty-state">No tasks here yet. Add a task above to get started.</div>'
    get("task-list").innerHTML = rows

    # "Next up" on the Overview page = first 4 open tasks
    preview = ""
    shown = 0
    for t in data["tasks"]:
        if t["status"] != "Completed" and shown < 4:
            title = escape(t["title"])
            category = escape(t["category"])
            status = escape(t["status"])
            priority = escape(t["priority"])
            priority_class = t["priority"].lower()
            preview = preview + f"""
            <div class="preview-row">
              <div class="task-main">
                <div class="task-name">{title}</div>
                <div class="task-meta">{category} · {status}</div>
              </div>
              <span class="pill {priority_class}">{priority}</span>
            </div>"""
            shown = shown + 1

    if preview == "":
        preview = '<div class="empty-state">No open tasks. Enjoy the clear space.</div>'
    get("overview-tasks").innerHTML = preview


# ===============================================================
# 5. CODING SESSIONS (focus timer)
# The timer saves the START TIME (not a running counter),
# so it stays correct even if the page is refreshed.
# ===============================================================
def save_timer():
    """Save the timer in localStorage, or remove it if there is none."""
    if data["timer"] is not None:
        window.localStorage.setItem(STORAGE["timer"], json.dumps(data["timer"]))
    else:
        window.localStorage.removeItem(STORAGE["timer"])


def elapsed_ms():
    """Total milliseconds the timer has run."""
    timer = data["timer"]
    if timer is None:
        return 0

    total = timer["accumulatedMs"]
    if timer["status"] == "running":
        total = total + (int(time.time() * 1000) - timer["startedAt"])
    return total


def on_timer_start(event):
    if data["timer"] is not None:
        show_toast("Finish or resume your current session first.")
        return

    project = get("session-project").value.strip()
    if project == "":
        show_toast("Enter what you're working on first.")
        get("session-project").focus()
        return

    data["timer"] = {
        "id": uid(),
        "project": project,
        "language": get("session-language").value,
        "status": "running",
        "startedAt": int(time.time() * 1000),
        "accumulatedMs": 0,
    }
    save_timer()
    render_timer()
    show_toast("Coding session started.")


def on_timer_pause(event):
    timer = data["timer"]
    if timer is None or timer["status"] != "running":
        return

    # Save the time used so far, then stop counting
    timer["accumulatedMs"] = elapsed_ms()
    timer["status"] = "paused"
    timer["startedAt"] = None
    save_timer()
    render_timer()
    show_toast("Session paused.")


def on_timer_resume(event):
    timer = data["timer"]
    if timer is None or timer["status"] != "paused":
        return

    timer["status"] = "running"
    timer["startedAt"] = int(time.time() * 1000)
    save_timer()
    render_timer()
    show_toast("Session resumed.")


def on_timer_stop(event):
    """Finish the session and save it in the history."""
    timer = data["timer"]
    if timer is None:
        return

    ms = elapsed_ms()
    if ms < 1000:
        if not window.confirm("This session is less than one second. Save it anyway?"):
            return

    session = {
        "id": timer["id"],
        "project": timer["project"],
        "language": timer["language"],
        "durationSeconds": ms // 1000,
        "date": date_key(),
        "endedAt": now_iso(),
    }
    data["sessions"].insert(0, session)
    write(STORAGE["sessions"], data["sessions"])

    data["timer"] = None
    save_timer()
    render()
    show_toast("Session saved.")


def render_timer():
    """Update the timer display and show only the correct buttons."""
    timer = data["timer"]

    # Show time as HH:MM:SS
    s = elapsed_ms() // 1000
    h = str(s // 3600).zfill(2)
    m = str((s % 3600) // 60).zfill(2)
    sec = str(s % 60).zfill(2)
    get("timer-display").textContent = h + ":" + m + ":" + sec

    # Status text under the timer
    if timer is None:
        status_text = "Ready when you are."
    elif timer["status"] == "running":
        status_text = "Tracking " + timer["project"]
    else:
        status_text = "Session paused"
    get("timer-status").textContent = status_text

    # Hide / show buttons depending on the timer state
    has_timer = timer is not None
    is_running = has_timer and timer["status"] == "running"
    is_paused = has_timer and timer["status"] == "paused"

    get("timer-start").classList.toggle("hidden", has_timer)
    get("timer-pause").classList.toggle("hidden", not is_running)
    get("timer-resume").classList.toggle("hidden", not is_paused)
    get("timer-stop").classList.toggle("hidden", not has_timer)


def on_session_list_click(event):
    """Delete button inside the session history."""
    button = event.target
    if button.tagName != "BUTTON":
        return

    session_id = button.getAttribute("data-session-delete")

    if window.confirm("Delete this session?"):
        session = find_by_id(data["sessions"], session_id)
        if session is not None:
            data["sessions"].remove(session)
        write(STORAGE["sessions"], data["sessions"])
        render()
        show_toast("Session deleted.")


def render_sessions():
    """Draw the session history list."""
    rows = ""
    for s in data["sessions"]:
        project = escape(s["project"])
        language = escape(s["language"])
        date = escape(s["date"])
        duration = format_duration(s["durationSeconds"])
        session_id = s["id"]

        rows = rows + f"""
        <div class="session-row">
          <div class="task-main">
            <div class="task-name">{project}</div>
            <div class="task-meta">{language} · {date}</div>
          </div>
          <span class="session-duration">{duration}</span>
          <button class="icon-button" data-session-delete="{session_id}">Delete</button>
        </div>"""

    if rows == "":
        rows = '<div class="empty-state">No sessions recorded yet. Start your first focus session.</div>'
    get("session-list").innerHTML = rows


def tick():
    """Runs every second: update the timer display if it is running."""
    timer = data["timer"]
    if timer is not None and timer["status"] == "running":
        render_timer()


# ===============================================================
# 6. LEARNING JOURNAL
# ===============================================================
def reset_journal_form():
    """Clear the journal form and go back to 'New entry' mode."""
    get("journal-form").reset()
    get("journal-id").value = ""
    get("journal-form-title").textContent = "New entry"
    get("journal-cancel").classList.add("hidden")


def on_journal_cancel(event):
    reset_journal_form()


def on_journal_submit(event):
    """Form submitted: add a new entry OR update an old one."""
    event.preventDefault()

    entry_id = get("journal-id").value
    title = get("journal-title").value.strip()
    content = get("journal-content").value.strip()

    # Both fields are required
    if title == "" or content == "":
        show_toast("Add a title and some notes.")
        return

    old = find_by_id(data["journal"], entry_id)

    created_at = now_iso()
    if old is not None:
        created_at = old["createdAt"]

    if entry_id != "":
        new_id = entry_id
    else:
        new_id = uid()

    entry = {
        "id": new_id,
        "title": title,
        "content": content,
        "createdAt": created_at,
        "updatedAt": now_iso(),
    }

    if entry_id != "":
        # Update: replace the old entry
        for i in range(len(data["journal"])):
            if data["journal"][i]["id"] == entry_id:
                data["journal"][i] = entry
        message = "Entry updated."
    else:
        # Add: put the new entry at the top
        data["journal"].insert(0, entry)
        message = "Learning entry saved."

    write(STORAGE["journal"], data["journal"])
    reset_journal_form()
    render()
    show_toast(message)


def on_journal_list_click(event):
    """Edit / Delete buttons inside the journal list."""
    button = event.target
    if button.tagName != "BUTTON":
        return

    if button.hasAttribute("data-journal-edit"):
        # Put the entry in the form for editing
        j = find_by_id(data["journal"], button.getAttribute("data-journal-edit"))
        if j is None:
            return
        get("journal-id").value = j["id"]
        get("journal-title").value = j["title"]
        get("journal-content").value = j["content"]
        get("journal-form-title").textContent = "Edit entry"
        get("journal-cancel").classList.remove("hidden")
        window.scrollTo(0, 0)

    elif button.hasAttribute("data-journal-delete"):
        if window.confirm("Delete this journal entry?"):
            j = find_by_id(data["journal"], button.getAttribute("data-journal-delete"))
            if j is not None:
                data["journal"].remove(j)
            write(STORAGE["journal"], data["journal"])
            render()
            show_toast("Entry deleted.")


def on_journal_search(event):
    render_journal()


def render_journal():
    """Draw the journal entries (only the ones matching the search box)."""
    query = get("journal-search").value.lower()

    cards = ""
    for j in data["journal"]:
        text = (j["title"] + " " + j["content"]).lower()
        if query in text:
            title = escape(j["title"])
            content = escape(j["content"])
            date = j["createdAt"][:10]
            entry_id = j["id"]

            cards = cards + f"""
            <article class="journal-card">
              <div class="journal-card-head"><strong>{title}</strong><span class="journal-date">{date}</span></div>
              <p>{content}</p>
              <div class="row-actions">
                <button class="icon-button" data-journal-edit="{entry_id}">Edit</button>
                <button class="icon-button" data-journal-delete="{entry_id}">Delete</button>
              </div>
            </article>"""

    if cards == "":
        cards = '<div class="empty-state">No journal entries found.</div>'
    get("journal-list").innerHTML = cards


# ===============================================================
# 7. OVERVIEW (stats, daily goal, weekly chart)
# ===============================================================
def seconds_on_date(key):
    """Total coding seconds on one date."""
    total = 0
    for s in data["sessions"]:
        if s["date"] == key:
            total = total + s["durationSeconds"]
    return total


def render_overview():
    today = date_key()
    today_seconds = seconds_on_date(today)

    # Count completed and open tasks
    completed = 0
    open_tasks = 0
    for t in data["tasks"]:
        if t["status"] == "Completed":
            completed = completed + 1
        else:
            open_tasks = open_tasks + 1

    # The 4 stat cards
    get("stat-today").textContent = format_duration(today_seconds)
    get("stat-completed").textContent = str(completed)
    get("stat-open").textContent = str(open_tasks)
    get("stat-journal").textContent = str(len(data["journal"]))

    # Daily goal = 2 hours (7200 seconds)
    percent = min(100, int(today_seconds / 7200 * 100 + 0.5))
    get("goal-ring").setAttribute(
        "style",
        "background: conic-gradient(var(--accent) " + str(percent) + "%, #edf0f5 " + str(percent) + "%)",
    )
    get("goal-percent").textContent = str(percent) + "%"

    if today_seconds >= 7200:
        get("goal-caption").textContent = "Daily goal achieved. Great work."
    else:
        minutes_left = math.ceil((7200 - today_seconds) / 60)
        get("goal-caption").textContent = str(minutes_left) + " minutes remaining today"

    # Weekly chart: last 7 days (6 days ago ... today)
    days = []
    for i in range(7):
        d = datetime.now() - timedelta(days=6 - i)
        days.append({
            "label": d.strftime("%a"),
            "seconds": seconds_on_date(date_key(d)),
        })

    # The tallest bar is at least 1 hour, so small values look small
    biggest = 3600
    for d in days:
        if d["seconds"] > biggest:
            biggest = d["seconds"]

    bars = ""
    for d in days:
        seconds = d["seconds"]
        label = d["label"]

        height = seconds / biggest * 100
        if seconds > 0 and height < 3:
            height = 3

        value_text = "—"
        if seconds > 0:
            value_text = format_duration(seconds)

        bars = bars + f"""
        <div class="chart-col">
          <span class="chart-value">{value_text}</span>
          <div class="bar-track"><div class="bar" style="height:{height}%"></div></div>
          <span class="chart-day">{label}</span>
        </div>"""

    get("weekly-chart").innerHTML = bars


# ===============================================================
# 8. START THE APP
# ===============================================================
def render():
    """Redraw everything on the screen."""
    render_tasks()
    render_sessions()
    render_journal()
    render_overview()
    render_timer()


def on(element, event_name, function):
    """Connect a function to an event (click, submit, ...) of an element."""
    element.addEventListener(event_name, create_proxy(function))


# Today's date at the top (example: Wednesday, December 2, 2026)
now = datetime.now()
get("today-label").textContent = now.strftime("%A, %B ") + str(now.day) + now.strftime(", %Y")

# Sidebar buttons and 'go to page' buttons
for button in document.querySelectorAll(".nav-link"):
    on(button, "click", on_nav_click)
for button in document.querySelectorAll("[data-go]"):
    on(button, "click", on_go_click)

# Tasks
on(get("task-form"), "submit", on_task_submit)
on(get("task-cancel"), "click", on_task_cancel)
on(get("task-filter"), "change", on_filter_change)
on(get("task-list"), "click", on_task_list_click)

# Coding sessions
on(get("timer-start"), "click", on_timer_start)
on(get("timer-pause"), "click", on_timer_pause)
on(get("timer-resume"), "click", on_timer_resume)
on(get("timer-stop"), "click", on_timer_stop)
on(get("session-list"), "click", on_session_list_click)

# Journal
on(get("journal-form"), "submit", on_journal_submit)
on(get("journal-cancel"), "click", on_journal_cancel)
on(get("journal-search"), "input", on_journal_search)
on(get("journal-list"), "click", on_journal_list_click)

# Show everything and update the timer every second
render()
window.setInterval(create_proxy(tick), 1000)

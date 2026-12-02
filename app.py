"""DevTrack - Python version of app.js. Runs in the browser using PyScript (same index.html + styles.css)."""
import json, math, time, uuid
from datetime import datetime, timedelta
from html import escape
from pyodide.ffi import create_proxy
from pyscript import document, window

# ===== 1. STORAGE (same keys as app.js, so old saved data still works) =====
KEYS = {"tasks": "devtrack_tasks_v1", "sessions": "devtrack_sessions_v1",
        "journal": "devtrack_journal_v1", "timer": "devtrack_timer_v1"}

def read(name, default):
    """Read saved data from localStorage (default if nothing is saved)."""
    try:
        return json.loads(window.localStorage.getItem(KEYS[name]))
    except Exception:
        return default

def save(name):
    """Save data[name] into localStorage."""
    window.localStorage.setItem(KEYS[name], json.dumps(data[name]))

# All app data lives in this one dictionary
data = {"tasks": read("tasks", []), "sessions": read("sessions", []), "journal": read("journal", []),
        "timer": read("timer", None), "toast": None}

# ===== 2. HELPER FUNCTIONS =====
def get(element_id): return document.getElementById(element_id)       # like $ in app.js
def uid(): return str(uuid.uuid4())                                   # unique id
def now_iso(): return datetime.now().isoformat()                      # current date + time
def now_ms(): return int(time.time() * 1000)                          # current time in milliseconds
def date_key(date=None): return (date or datetime.now()).strftime("%Y-%m-%d")   # 2026-12-02
def is_late(t): return t["dueDate"] != "" and t["dueDate"] < date_key() and t["status"] != "Completed"

def duration(seconds):
    """3725 -> '1h 2m', 130 -> '2m 10s', 5 -> '5s'."""
    h, m, s = seconds // 3600, seconds % 3600 // 60, seconds % 60
    if h > 0: return f"{h}h {m}m"
    if m > 0: return f"{m}m {s}s"
    return f"{s}s"

def find(name, item_id):
    """Find one item in data[name] by its id (None if not found)."""
    for item in data[name]:
        if item["id"] == item_id:
            return item

def upsert(name, item, editing):
    """Editing: replace the old item. Otherwise: add the new item at the top."""
    if editing:
        for i in range(len(data[name])):
            if data[name][i]["id"] == item["id"]:
                data[name][i] = item
    else:
        data[name].insert(0, item)
    save(name)

def remove(name, item_id, message):
    """Delete one item, then redraw the screen and show a message."""
    data[name].remove(find(name, item_id))
    save(name); render(); toast(message)

def toast(message):
    """Small message at the bottom for 2.4 seconds."""
    get("toast").textContent = message
    get("toast").classList.add("show")
    window.clearTimeout(data["toast"])
    data["toast"] = window.setTimeout(create_proxy(hide_toast), 2400)

def hide_toast(): get("toast").classList.remove("show")

# ===== 3. NAVIGATION =====
def go(page):
    """Show one page, hide the others, update the title."""
    titles = {"overview": "Overview", "tasks": "Tasks", "sessions": "Coding sessions", "journal": "Learning journal"}
    for p in document.querySelectorAll(".page"):
        p.classList.toggle("active", p.id == "page-" + page)
    for b in document.querySelectorAll(".nav-link"):
        b.classList.toggle("active", b.getAttribute("data-page") == page)
    get("page-title").textContent = titles[page]

def on_nav(event):
    """Sidebar buttons (data-page) and 'Add a task' / 'View all' buttons (data-go)."""
    b = event.currentTarget
    go(b.getAttribute("data-page") or b.getAttribute("data-go"))

# ===== 4. TASKS =====
TASK_FIELDS = {"id": "task-id", "title": "task-title", "category": "task-category",
               "priority": "task-priority", "status": "task-status", "dueDate": "task-due"}

def reset_task_form(event=None):
    get("task-form").reset()
    get("task-id").value = ""
    get("task-form-title").textContent = "Add a task"
    get("task-submit").textContent = "Save task"
    get("task-cancel").classList.add("hidden")

def on_task_submit(event):
    """Add a new task OR update an old one."""
    event.preventDefault()
    task = {"createdAt": now_iso(), "updatedAt": now_iso(), "completedAt": None}
    for field, element_id in TASK_FIELDS.items():     # copy every form field into the task
        task[field] = get(element_id).value
    task["title"] = task["title"].strip()
    if task["title"] == "":
        return toast("Please enter a task title.")
    old = find("tasks", task["id"])
    if old is not None:
        task["createdAt"] = old["createdAt"]
    if task["status"] == "Completed":                 # keep the old completed time if there is one
        task["completedAt"] = (old and old["completedAt"]) or now_iso()
    editing = task["id"] != ""
    if not editing:
        task["id"] = uid()
    upsert("tasks", task, editing)
    reset_task_form(); render()
    toast("Task updated." if editing else "Task added.")

def on_task_click(event):
    """Buttons inside the task list: toggle (✓), edit, delete."""
    b = event.target
    if b.tagName != "BUTTON":
        return
    action, task_id = b.getAttribute("data-action"), b.getAttribute("data-id")
    t = find("tasks", task_id)
    if action == "edit":                              # put the task in the form
        for field, element_id in TASK_FIELDS.items():
            get(element_id).value = t[field]
        get("task-form-title").textContent = "Edit task"
        get("task-submit").textContent = "Update task"
        get("task-cancel").classList.remove("hidden")
        window.scrollTo(0, 0)
    elif action == "delete":
        if window.confirm('Delete "' + t["title"] + '"?'):
            remove("tasks", task_id, "Task deleted.")
    else:                                             # toggle: Completed -> To do, else -> Completed
        done = t["status"] != "Completed"
        t["status"] = "Completed" if done else "To do"
        t["completedAt"] = now_iso() if done else None
        t["updatedAt"] = now_iso()
        save("tasks"); render()
        toast("Task completed." if done else "Task reopened.")

def render_tasks(event=None):
    """Draw the task list (Tasks page) and the 'Next up' list (Overview page)."""
    chosen, rows, preview, count, shown = get("task-filter").value, "", "", 0, 0
    for t in data["tasks"]:
        late, done, title = is_late(t), t["status"] == "Completed", escape(t["title"])
        pill = f'<span class="pill {t["priority"].lower()}">{t["priority"]}</span>'
        if chosen == "All" or t["status"] == chosen or (chosen == "Overdue" and late):
            count += 1
            due = ("Due " + t["dueDate"]) if t["dueDate"] else "No deadline"
            buttons = ""
            for action, label in [("toggle", "✓"), ("edit", "Edit"), ("delete", "Delete")]:
                buttons += f'<button class="icon-button" data-action="{action}" data-id="{t["id"]}">{label}</button>'
            rows += (f'<div class="task-row{" overdue" if late else ""}{" is-done" if done else ""}">'
                     f'<div class="task-main"><div class="task-name">{title}</div>'
                     f'<div class="task-meta">{t["category"]} · {due}{" · OVERDUE" if late else ""}</div></div>'
                     f'<div class="row-actions">{pill}<span class="pill{" done" if done else ""}">{t["status"]}</span>{buttons}</div></div>')
        if not done and shown < 4:                    # 'Next up' = first 4 open tasks
            shown += 1
            preview += (f'<div class="preview-row"><div class="task-main"><div class="task-name">{title}</div>'
                        f'<div class="task-meta">{t["category"]} · {t["status"]}</div></div>{pill}</div>')
    get("task-count").textContent = f"{count} task" + ("" if count == 1 else "s")
    get("task-list").innerHTML = rows or '<div class="empty-state">No tasks here yet. Add a task above to get started.</div>'
    get("overview-tasks").innerHTML = preview or '<div class="empty-state">No open tasks. Enjoy the clear space.</div>'

# ===== 5. CODING SESSIONS (focus timer) =====
# The timer saves its START TIME (not a counter), so it stays correct after a page refresh.
def elapsed():
    """Milliseconds the timer has run."""
    t = data["timer"]
    if t is None:
        return 0
    return t["accumulatedMs"] + (now_ms() - t["startedAt"] if t["status"] == "running" else 0)

def on_timer(event):
    """Start / Pause / Resume / Finish buttons (found by the button's id)."""
    action, t = event.currentTarget.id, data["timer"]
    if action == "timer-start":
        project = get("session-project").value.strip()
        if t is not None:
            return toast("Finish or resume your current session first.")
        if project == "":
            get("session-project").focus()
            return toast("Enter what you're working on first.")
        data["timer"] = {"id": uid(), "project": project, "language": get("session-language").value,
                         "status": "running", "startedAt": now_ms(), "accumulatedMs": 0}
        message = "Coding session started."
    elif action == "timer-pause" and t is not None and t["status"] == "running":
        t["accumulatedMs"], t["status"], t["startedAt"] = elapsed(), "paused", None    # save time used so far
        message = "Session paused."
    elif action == "timer-resume" and t is not None and t["status"] == "paused":
        t["status"], t["startedAt"] = "running", now_ms()
        message = "Session resumed."
    elif action == "timer-stop" and t is not None:
        if elapsed() < 1000 and not window.confirm("This session is less than one second. Save it anyway?"):
            return
        data["sessions"].insert(0, {"id": t["id"], "project": t["project"], "language": t["language"],
                                    "durationSeconds": elapsed() // 1000, "date": date_key(), "endedAt": now_iso()})
        save("sessions")
        data["timer"], message = None, "Session saved."
    else:
        return
    save("timer"); render(); toast(message)

def render_timer():
    """Update the timer display and show only the correct buttons."""
    t, s = data["timer"], elapsed() // 1000
    state = "none" if t is None else t["status"]      # none / running / paused
    get("timer-display").textContent = f"{s // 3600:02}:{s % 3600 // 60:02}:{s % 60:02}"
    get("timer-status").textContent = {"none": "Ready when you are.", "paused": "Session paused",
                                       "running": "Tracking " + (t["project"] if t else "")}[state]
    get("timer-start").classList.toggle("hidden", state != "none")
    get("timer-pause").classList.toggle("hidden", state != "running")
    get("timer-resume").classList.toggle("hidden", state != "paused")
    get("timer-stop").classList.toggle("hidden", state == "none")

def on_session_click(event):
    """Delete button inside the session history."""
    b = event.target
    if b.tagName == "BUTTON" and window.confirm("Delete this session?"):
        remove("sessions", b.getAttribute("data-session-delete"), "Session deleted.")

def render_sessions():
    rows = ""
    for s in data["sessions"]:
        rows += (f'<div class="session-row"><div class="task-main"><div class="task-name">{escape(s["project"])}</div>'
                 f'<div class="task-meta">{s["language"]} · {s["date"]}</div></div>'
                 f'<span class="session-duration">{duration(s["durationSeconds"])}</span>'
                 f'<button class="icon-button" data-session-delete="{s["id"]}">Delete</button></div>')
    get("session-list").innerHTML = rows or '<div class="empty-state">No sessions recorded yet. Start your first focus session.</div>'

# ===== 6. LEARNING JOURNAL =====
JOURNAL_FIELDS = {"id": "journal-id", "title": "journal-title", "content": "journal-content"}

def reset_journal_form(event=None):
    get("journal-form").reset()
    get("journal-id").value = ""
    get("journal-form-title").textContent = "New entry"
    get("journal-cancel").classList.add("hidden")

def on_journal_submit(event):
    """Add a new entry OR update an old one."""
    event.preventDefault()
    entry = {"createdAt": now_iso(), "updatedAt": now_iso()}
    for field, element_id in JOURNAL_FIELDS.items():
        entry[field] = get(element_id).value
    entry["title"], entry["content"] = entry["title"].strip(), entry["content"].strip()
    if entry["title"] == "" or entry["content"] == "":
        return toast("Add a title and some notes.")
    old = find("journal", entry["id"])
    if old is not None:
        entry["createdAt"] = old["createdAt"]
    editing = entry["id"] != ""
    if not editing:
        entry["id"] = uid()
    upsert("journal", entry, editing)
    reset_journal_form(); render()
    toast("Entry updated." if editing else "Learning entry saved.")

def on_journal_click(event):
    """Edit / Delete buttons inside the journal list."""
    b = event.target
    if b.tagName != "BUTTON":
        return
    if b.hasAttribute("data-journal-edit"):          # put the entry in the form
        j = find("journal", b.getAttribute("data-journal-edit"))
        for field, element_id in JOURNAL_FIELDS.items():
            get(element_id).value = j[field]
        get("journal-form-title").textContent = "Edit entry"
        get("journal-cancel").classList.remove("hidden")
        window.scrollTo(0, 0)
    elif window.confirm("Delete this journal entry?"):
        remove("journal", b.getAttribute("data-journal-delete"), "Entry deleted.")

def render_journal(event=None):
    """Draw the entries that match the search box."""
    query, cards = get("journal-search").value.lower(), ""
    for j in data["journal"]:
        if query in (j["title"] + " " + j["content"]).lower():
            cards += (f'<article class="journal-card"><div class="journal-card-head"><strong>{escape(j["title"])}</strong>'
                      f'<span class="journal-date">{j["createdAt"][:10]}</span></div><p>{escape(j["content"])}</p>'
                      f'<div class="row-actions"><button class="icon-button" data-journal-edit="{j["id"]}">Edit</button>'
                      f'<button class="icon-button" data-journal-delete="{j["id"]}">Delete</button></div></article>')
    get("journal-list").innerHTML = cards or '<div class="empty-state">No journal entries found.</div>'

# ===== 7. OVERVIEW (stats, daily goal, weekly chart) =====
def seconds_on(key):
    """Total coding seconds on one date."""
    total = 0
    for s in data["sessions"]:
        if s["date"] == key:
            total += s["durationSeconds"]
    return total

def render_overview():
    today, completed = seconds_on(date_key()), 0
    for t in data["tasks"]:
        if t["status"] == "Completed":
            completed += 1
    get("stat-today").textContent = duration(today)
    get("stat-completed").textContent = str(completed)
    get("stat-open").textContent = str(len(data["tasks"]) - completed)
    get("stat-journal").textContent = str(len(data["journal"]))
    percent = min(100, int(today / 7200 * 100 + 0.5))                 # daily goal = 2 hours = 7200 seconds
    get("goal-ring").setAttribute("style", f"background: conic-gradient(var(--accent) {percent}%, #edf0f5 {percent}%)")
    get("goal-percent").textContent = f"{percent}%"
    get("goal-caption").textContent = ("Daily goal achieved. Great work." if today >= 7200
                                       else f"{math.ceil((7200 - today) / 60)} minutes remaining today")
    days, biggest = [], 3600                                          # weekly chart: last 7 days
    for i in range(7):
        d = datetime.now() - timedelta(days=6 - i)
        days.append((d.strftime("%a"), seconds_on(date_key(d))))
        biggest = max(biggest, days[-1][1])
    bars = ""
    for label, seconds in days:
        height = max(3 if seconds else 0, seconds / biggest * 100)
        bars += (f'<div class="chart-col"><span class="chart-value">{duration(seconds) if seconds else "—"}</span>'
                 f'<div class="bar-track"><div class="bar" style="height:{height}%"></div></div>'
                 f'<span class="chart-day">{label}</span></div>')
    get("weekly-chart").innerHTML = bars

# ===== 8. START THE APP =====
def render():
    """Redraw everything."""
    render_tasks(); render_sessions(); render_journal(); render_overview(); render_timer()

def tick():
    """Every second: refresh the timer display if it is running."""
    if data["timer"] is not None and data["timer"]["status"] == "running":
        render_timer()

now = datetime.now()                                                  # example: Wednesday, December 2, 2026
get("today-label").textContent = now.strftime("%A, %B ") + str(now.day) + now.strftime(", %Y")
for b in document.querySelectorAll(".nav-link, [data-go]"):
    b.addEventListener("click", create_proxy(on_nav))
for element_id, event, function in [                                  # connect buttons / forms to functions
        ("task-form", "submit", on_task_submit), ("task-cancel", "click", reset_task_form),
        ("task-filter", "change", render_tasks), ("task-list", "click", on_task_click),
        ("timer-start", "click", on_timer), ("timer-pause", "click", on_timer),
        ("timer-resume", "click", on_timer), ("timer-stop", "click", on_timer),
        ("session-list", "click", on_session_click), ("journal-form", "submit", on_journal_submit),
        ("journal-cancel", "click", reset_journal_form), ("journal-search", "input", render_journal),
        ("journal-list", "click", on_journal_click)]:
    get(element_id).addEventListener(event, create_proxy(function))
render()
window.setInterval(create_proxy(tick), 1000)


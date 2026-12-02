DevTrack

A simple productivity tracker for developers and students. Plan your tasks, track your coding time, and keep a journal of what you learn, all in one place.

The app logic is written in Python and runs directly in the browser using PyScript.

Features
Overview dashboard
Coding time today, completed tasks, open tasks and journal entries
Daily goal ring (target: 2 hours)
Weekly coding activity chart (last 7 days)
"Next up" list of your latest open tasks
Tasks
Add, edit, delete and mark tasks as complete
Category, priority, due date and status for every task
Filter by status or see only overdue tasks
Coding sessions
Focus timer with start, pause, resume and finish
Timer keeps the correct time even if you refresh the page
Session history with delete option
Learning journal
Add, edit and delete notes about what you learned
Search through your entries
Tech Used
Part	Technology
Page structure	HTML
Design	CSS
App logic	Python (via PyScript)
Data storage	Browser localStorage
Project Structure
DevTrack/
├── index.html    # Page layout
├── styles.css    # Design and styling
├── app.py        # All the logic (written in Python)
└── README.md     # This file
How to Run
Clone or download this project.
Open a terminal in the project folder and start a local server:
python -m http.server
Open your browser and go to:
http://localhost:8000
Wait 5-10 seconds on the first load while PyScript downloads Python.

Notes

Internet is needed, because PyScript is loaded from its website.
Do not open index.html by double-clicking it. The browser blocks loading app.py that way, so a local server is required.
After changing app.py, refresh with Ctrl + Shift + R to avoid the old cached file.
How the Code Is Organised (app.py)
Section	What it does
1. Storage	Saves and loads data from localStorage
2. Helpers	Small reusable functions (dates, time format, find by id, messages)
3. Navigation	Switches between the four pages
4. Tasks	Add, edit, delete, complete and filter tasks
5. Coding sessions	Focus timer and session history
6. Learning journal	Add, edit, delete and search notes
7. Overview	Stats, daily goal and weekly chart
8. Start the app	Connects buttons to functions and draws the screen

Python concepts used: variables, lists, dictionaries, functions, if / else, for loops, try / except and f-strings.

Data and Privacy

All data is saved only in your own browser (localStorage). Nothing is sent to any server. Clearing your browser data will delete your tasks, sessions and journal entries.

Author

Made by Alok Jha as a first-semester project.
import sqlite3
from datetime import date
from flask import Flask, request, redirect, url_for, render_template_string

app = Flask(__name__)
DB_FILE = "expenses.db"
CATEGORIES = ["Food", "Travel", "Bills", "Shopping", "Other"]
ICONS = {"Food": "🍔", "Travel": "🚌", "Bills": "🧾", "Shopping": "🛍️", "Other": "📦"}

STYLE = """
:root { --bg:#f4f6fb; --card:#ffffff; --text:#1f2937; --muted:#6b7280;
        --primary:#6c5ce7; --danger:#e74c3c; }
* { box-sizing: border-box; }
body { margin:0; font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
       background: var(--bg); color: var(--text); }
.hero { background: linear-gradient(135deg, #6c5ce7, #a29bfe); color:#fff;
        padding: 28px 20px 64px; border-radius: 0 0 28px 28px; }
.hero h1 { margin:0; font-size:18px; font-weight:600; opacity:.9; }
.hero .amount { font-size:36px; font-weight:700; margin-top:6px; }
.hero .sub { opacity:.9; font-size:13px; margin-top:8px; }
.bar { height:10px; background: rgba(255,255,255,.3); border-radius:999px;
       margin-top:14px; overflow:hidden; }
.fill { height:100%; background:#fff; border-radius:999px; }
.fill.over { background:#ff7675; }
.setbudget { display:inline-block; margin-top:14px; color:#fff; font-size:13px;
             font-weight:600; background: rgba(255,255,255,.2); padding:6px 14px;
             border-radius:999px; text-decoration:none; }
.container { max-width:520px; margin:-36px auto 100px; padding:0 16px; }
.card { background: var(--card); border-radius:18px; padding:14px 16px;
        box-shadow: 0 6px 18px rgba(31,41,55,.08); margin-bottom:12px; }
.sec-title { font-weight:700; font-size:15px; margin-bottom:12px; }
.section-label { font-size:13px; color: var(--muted); font-weight:600;
                 margin:18px 4px 10px; text-transform:uppercase; letter-spacing:.5px; }
.cat { margin-bottom:14px; }
.cat:last-child { margin-bottom:0; }
.cat-top { display:flex; justify-content:space-between; font-size:14px;
           font-weight:600; margin-bottom:6px; }
.cat-top .pct { color: var(--muted); font-weight:500; font-size:12px; margin-left:6px; }
.cat-bar { height:8px; background:#eef0ff; border-radius:999px; overflow:hidden; }
.cat-fill { height:100%; background: linear-gradient(90deg, #6c5ce7, #a29bfe);
            border-radius:999px; }
.item { display:flex; align-items:center; gap:12px; }
.icon { width:44px; height:44px; border-radius:14px; display:flex; align-items:center;
        justify-content:center; font-size:22px; background:#f0edff; flex-shrink:0; }
.info { flex:1; min-width:0; }
.title { font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.meta { color: var(--muted); font-size:12px; margin-top:2px; }
.price { font-weight:700; }
.actions { display:flex; gap:8px; margin-top:12px; justify-content:flex-end; }
.actions form { margin:0; }
.btn { border:none; border-radius:10px; padding:7px 14px; font-size:13px;
       font-weight:600; cursor:pointer; text-decoration:none; }
.btn-edit { background:#eef0ff; color: var(--primary); }
.btn-del { background:#ffecec; color: var(--danger); }
.fab { position:fixed; right:20px; bottom:24px; width:58px; height:58px; border-radius:50%;
       background: var(--primary); color:#fff; font-size:32px; display:flex;
       align-items:center; justify-content:center; text-decoration:none;
       box-shadow: 0 8px 20px rgba(108,92,231,.45); }
.empty { text-align:center; color: var(--muted); padding:30px 10px; }
label { display:block; font-size:13px; color: var(--muted); margin:14px 0 6px; }
input, select { width:100%; padding:12px 14px; border:1.5px solid #e5e7eb;
                border-radius:12px; font-size:16px; background:#fff; }
input:focus, select:focus { outline:none; border-color: var(--primary); }
.btn-primary { width:100%; margin-top:22px; padding:14px; background: var(--primary);
               color:#fff; font-size:16px; border-radius:14px; border:none; font-weight:600; }
.back { display:block; text-align:center; margin-top:14px; color: var(--muted);
        text-decoration:none; font-size:14px; }
"""

HOME_PAGE = """
<!doctype html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>My Expenses</title>
  <style>{{ style|safe }}</style>
</head>
<body>
  <div class="hero">
    <h1>Spent in {{ month_label }}</h1>
    <div class="amount">₹{{ "{:,.2f}".format(spent) }}</div>

    {% if budget > 0 %}
      <div class="bar">
        <div class="fill {{ 'over' if over else '' }}" style="width: {{ percent }}%"></div>
      </div>
      <div class="sub">
        {% if over %}
          Over budget by ₹{{ "{:,.2f}".format(spent - budget) }}
        {% else %}
          ₹{{ "{:,.2f}".format(left) }} left of ₹{{ "{:,.2f}".format(budget) }}
        {% endif %}
      </div>
    {% else %}
      <div class="sub">No monthly budget set</div>
    {% endif %}

    <a class="setbudget" href="/budget">Set budget</a>
  </div>

  <div class="container">
    {% if breakdown %}
    <div class="card">
      <div class="sec-title">By category</div>
      {% for b in breakdown %}
      <div class="cat">
        <div class="cat-top">
          <span>{{ icons.get(b["category"], "📦") }} {{ b["category"] }}
            <span class="pct">{{ b["percent"]|round(0)|int }}%</span></span>
          <span>₹{{ "{:,.2f}".format(b["total"]) }}</span>
        </div>
        <div class="cat-bar"><div class="cat-fill" style="width: {{ b['percent'] }}%"></div></div>
      </div>
      {% endfor %}
    </div>
    {% endif %}

    <div class="section-label">All expenses</div>

    {% if expenses %}
      {% for e in expenses %}
      <div class="card">
        <div class="item">
          <div class="icon">{{ icons.get(e["category"], "📦") }}</div>
          <div class="info">
            <div class="title">{{ e["note"] or e["category"] }}</div>
            <div class="meta">{{ e["category"] }} · {{ e["date"] }}</div>
          </div>
          <div class="price">₹{{ "{:,.2f}".format(e["amount"]) }}</div>
        </div>
        <div class="actions">
          <a class="btn btn-edit" href="/edit/{{ e['id'] }}">Edit</a>
          <form method="POST" action="/delete/{{ e['id'] }}"
                onsubmit="return confirm('Delete this expense?')">
            <button class="btn btn-del" type="submit">Delete</button>
          </form>
        </div>
      </div>
      {% endfor %}
    {% else %}
      <div class="card empty">No expenses yet.<br>Tap + to add your first one.</div>
    {% endif %}
  </div>

  <a class="fab" href="/add">+</a>
</body>
</html>
"""

FORM_PAGE = """
<!doctype html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ heading }}</title>
  <style>{{ style|safe }}</style>
</head>
<body>
  <div class="hero" style="padding-bottom:56px;">
    <h1>{{ heading }}</h1>
  </div>

  <div class="container">
    <form method="POST" class="card">
      <label>Amount (₹)</label>
      <input type="number" name="amount" step="0.01"
             value="{{ e['amount'] if e else '' }}" required>

      <label>Category</label>
      <select name="category">
        {% for c in categories %}
        <option {% if e and c == e['category'] %}selected{% endif %}>{{ c }}</option>
        {% endfor %}
      </select>

      <label>Note</label>
      <input type="text" name="note" placeholder="What was it for?"
             value="{{ e['note'] if e and e['note'] else '' }}">

      <label>Date</label>
      <input type="date" name="date" value="{{ e['date'] if e else today }}">

      <button class="btn-primary" type="submit">{{ button }}</button>
      <a class="back" href="/">Cancel</a>
    </form>
  </div>
</body>
</html>
"""

BUDGET_PAGE = """
<!doctype html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Monthly budget</title>
  <style>{{ style|safe }}</style>
</head>
<body>
  <div class="hero" style="padding-bottom:56px;">
    <h1>Monthly budget</h1>
  </div>

  <div class="container">
    <form method="POST" class="card">
      <label>How much can you spend each month? (₹)</label>
      <input type="number" name="budget" step="1" min="0"
             value="{{ current if current else '' }}" required>

      <button class="btn-primary" type="submit">Save budget</button>
      <a class="back" href="/">Cancel</a>
    </form>
  </div>
</body>
</html>
"""


def render(template, **kwargs):
    return render_template_string(template, style=STYLE, icons=ICONS, **kwargs)


def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            note TEXT,
            date TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def get_budget(conn):
    row = conn.execute("SELECT value FROM settings WHERE key = 'budget'").fetchone()
    return float(row["value"]) if row else 0.0


@app.route("/")
def home():
    conn = get_db()
    expenses = conn.execute(
        "SELECT * FROM expenses ORDER BY date DESC, id DESC"
    ).fetchall()

    month = date.today().strftime("%Y-%m")
    spent = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE strftime('%Y-%m', date) = ?",
        (month,),
    ).fetchone()[0]

    rows = conn.execute(
        """SELECT category, SUM(amount) AS total FROM expenses
           WHERE strftime('%Y-%m', date) = ?
           GROUP BY category ORDER BY total DESC""",
        (month,),
    ).fetchall()

    budget = get_budget(conn)
    conn.close()

    breakdown = []
    for r in rows:
        percent = r["total"] / spent * 100 if spent > 0 else 0
        breakdown.append(
            {"category": r["category"], "total": r["total"], "percent": percent}
        )

    left = budget - spent
    over = budget > 0 and spent > budget
    percent = min(100, spent / budget * 100) if budget > 0 else 0

    return render(
        HOME_PAGE, expenses=expenses, spent=spent, budget=budget, left=left,
        over=over, percent=percent, breakdown=breakdown,
        month_label=date.today().strftime("%B %Y"),
    )


@app.route("/budget", methods=["GET", "POST"])
def budget():
    conn = get_db()

    if request.method == "POST":
        value = float(request.form["budget"])
        conn.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('budget', ?)",
            (str(value),),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("home"))

    current = get_budget(conn)
    conn.close()
    return render(BUDGET_PAGE, current=current)


@app.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        amount = float(request.form["amount"])
        category = request.form["category"]
        note = request.form["note"]
        date_text = request.form["date"]

        conn = get_db()
        conn.execute(
            "INSERT INTO expenses (amount, category, note, date) VALUES (?, ?, ?, ?)",
            (amount, category, note, date_text),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("home"))

    return render(
        FORM_PAGE, e=None, heading="Add expense", button="Save",
        categories=CATEGORIES, today=date.today().isoformat(),
    )


@app.route("/edit/<int:expense_id>", methods=["GET", "POST"])
def edit(expense_id):
    conn = get_db()

    if request.method == "POST":
        amount = float(request.form["amount"])
        category = request.form["category"]
        note = request.form["note"]
        date_text = request.form["date"]
        conn.execute(
            "UPDATE expenses SET amount = ?, category = ?, note = ?, date = ? WHERE id = ?",
            (amount, category, note, date_text, expense_id),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("home"))

    expense = conn.execute(
        "SELECT * FROM expenses WHERE id = ?", (expense_id,)
    ).fetchone()
    conn.close()

    if expense is None:
        return "Expense not found", 404

    return render(
        FORM_PAGE, e=expense, heading="Edit expense", button="Update",
        categories=CATEGORIES, today=date.today().isoformat(),
    )


@app.route("/delete/<int:expense_id>", methods=["POST"])
def delete(expense_id):
    conn = get_db()
    conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("home"))


init_db()

if __name__ == "__main__":
    app.run(debug=True)

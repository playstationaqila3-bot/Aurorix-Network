#!/usr/bin/env python3
from flask import Flask, render_template_string, redirect, url_for, session
import time, os, sys
from threading import Lock

app = Flask(__name__)
app.secret_key = "aurorix_dummy_key"
lock = Lock()

# ====== DATA ======
balance_total = 0.0
mining_balance = 0.0
boost = 200
rate_per_day = 5.00000
team_bonus = 0.005
active_members = 1
start_time = None
mining_time = 24 * 3600  # 24 jam
mining_active = False

# ====== TEMPLATE ======
TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Aurorix (ARX) Mining</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-black text-green-400 flex flex-col items-center justify-center min-h-screen p-4">
  <div class="text-center w-full max-w-md">
    <h1 class="text-4xl font-bold mb-4">Aurorix (ARX)</h1>

    <div class="rounded-xl bg-green-700 p-6 shadow-lg animate-pulse mb-6">
      <h2 class="text-2xl">⏳ {{ timer }}</h2>
    </div>

    <h1 class="text-3xl font-bold mb-2">{{ balance_total }} ARX</h1>
    <p class="mb-2 text-xl">Mining: {{ mining_balance }} ARX</p>
    <p class="mb-6 text-lg">{{ boost }}% boosted</p>

    <div class="grid grid-cols-2 gap-4 mb-6">
      {% if not mining_active %}
      <a href="/start" class="bg-green-700 py-3 rounded-xl text-xl">▶ Start</a>
      {% else %}
      <a href="/stop" class="bg-red-700 py-3 rounded-xl text-xl">⏸ Stop</a>
      {% endif %}
      <a href="/settings" class="bg-green-700 py-3 rounded-xl text-xl">⚙ Settings</a>
    </div>

    <div class="bg-gray-900 p-4 rounded-xl text-left text-lg mb-6">
      <p>👥 Active Members: {{ active }}</p>
      <p>⛏ Team Bonus: {{ bonus }} ARX/h</p>
      <p>⚡ Rate: {{ rate }} ARX/day</p>
    </div>

    <div class="grid grid-cols-2 gap-4 text-lg">
      <a href="/airdrops" class="bg-green-800 p-3 rounded-xl">🎁 Airdrops</a>
      <a href="/rewards" class="bg-green-800 p-3 rounded-xl">🏆 Rewards</a>
      <a href="/gaming" class="bg-green-800 p-3 rounded-xl">🎮 Gaming</a>
      <a href="/exit" class="bg-red-800 p-3 rounded-xl">❌ Exit</a>
    </div>
  </div>
</body>
</html>
"""

LOGIN_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Login - Aurorix</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-black flex items-center justify-center min-h-screen">
  <div class="bg-gray-900 text-green-400 p-8 rounded-xl shadow-lg text-center w-full max-w-md">
    <h1 class="text-3xl font-bold mb-6">Login to Aurorix</h1>
    <a href="/do_login" class="bg-green-700 px-6 py-3 rounded-xl text-xl">🔑 Login with Google</a>
  </div>
</body>
</html>
"""

SETTINGS_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Settings</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-black text-green-400 flex items-center justify-center min-h-screen">
  <div class="bg-gray-900 p-6 rounded-xl shadow-lg text-left w-full max-w-md">
    <h1 class="text-3xl font-bold mb-4">⚙ Settings</h1>
    <p class="mb-2">💳 Dompet: 0xABC123DEF456...</p>
    <p class="mb-2">📦 Suplai Token: 5,000,000,000 ARX</p>
    <p class="mb-2">🏷 Nama Token: Aurorix (ARX)</p>
    <p class="mb-2">📅 Listing: 2026</p>
    <a href="/" class="mt-6 inline-block bg-green-700 px-6 py-3 rounded-xl text-xl">⬅ Back</a>
  </div>
</body>
</html>
"""

GENERIC_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>{{ title }}</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-black text-green-400 flex items-center justify-center min-h-screen">
  <div class="text-center p-6 w-full max-w-md">
    <h1 class="text-3xl font-bold mb-6">{{ title }}</h1>
    <p class="text-xl">{{ desc }}</p>
    <a href="/" class="mt-6 inline-block bg-green-700 px-6 py-3 rounded-xl text-xl">⬅ Back</a>
  </div>
</body>
</html>
"""

# ====== FUNCTIONS ======
def reset_all():
    global mining_balance, start_time, mining_active
    mining_balance = 0.0
    start_time = None
    mining_active = False

def update_mining():
    global mining_balance, balance_total, start_time, mining_active
    if mining_active and start_time:
        elapsed = time.time() - start_time
        if elapsed >= mining_time:
            mining_balance = rate_per_day
            balance_total += mining_balance
            reset_all()
        else:
            mining_balance = round((elapsed / mining_time) * rate_per_day, 5)

def timer_display():
    if not mining_active or not start_time:
        return "24:00:00"
    remaining = int(start_time + mining_time - time.time())
    if remaining < 0: remaining = 0
    hrs = remaining // 3600
    mins = (remaining % 3600) // 60
    secs = remaining % 60
    return f"{hrs:02}:{mins:02}:{secs:02}"

# ====== ROUTES ======
@app.route("/")
def home():
    if not session.get("logged_in"):
        return LOGIN_PAGE
    with lock:
        update_mining()
        return render_template_string(TEMPLATE,
                                      balance_total=round(balance_total,5),
                                      mining_balance=round(mining_balance,5),
                                      boost=boost,
                                      rate=rate_per_day,
                                      bonus=team_bonus,
                                      active=active_members,
                                      timer=timer_display(),
                                      mining_active=mining_active)

@app.route("/do_login")
def do_login():
    session["logged_in"] = True
    return redirect(url_for("home"))

@app.route("/start")
def start():
    global start_time, mining_active
    start_time = time.time()
    mining_active = True
    return redirect(url_for("home"))

@app.route("/stop")
def stop():
    reset_all()
    return redirect(url_for("home"))

@app.route("/airdrops")
def airdrops():
    return render_template_string(GENERIC_PAGE, title="Weekly Airdrop", desc="Claim 10 ARX every week!")

@app.route("/rewards")
def rewards():
    return render_template_string(GENERIC_PAGE, title="Rewards", desc=f"Your total rewards: {balance_total} ARX")

@app.route("/gaming")
def gaming():
    return render_template_string(GENERIC_PAGE, title="Gaming Center", desc="Coming Soon!")

@app.route("/settings")
def settings():
    return SETTINGS_PAGE

@app.route("/exit")
def exit_app():
    return "<h1 style='color:red;background:black;height:100vh;display:flex;align-items:center;justify-content:center;'>App Closed</h1>"

# ====== START ======
if __name__ == "__main__":
    reset_all()
    port = int(os.environ.get("PORT", 5000))
    print(f"Running on port {port}")
    app.run(host="0.0.0.0", port=port)

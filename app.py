# app.py
import os
from flask import (
    Flask, jsonify, render_template, request, redirect, url_for, flash, Response
)
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from db import (
    upsert_ship,
    get_all_ships,
    upsert_schedule_row,
    get_upcoming_schedule,
    get_next_7_days_counts,
    get_next_arrival,
)
from scraper import scrape_many_pages, scrape_ships_page
from schedule_parser import extract_schedule_rows

from threading import Thread

update_progress = {
    "running": False,
    "current": 0,
    "total": 0,
    "updated": 0,
}


load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET", "dev-secret")

# Upload config
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20MB


# -------------------------
# Pages
# -------------------------
@app.route("/")
def index():
    week_counts = get_next_7_days_counts()
    next_ship = get_next_arrival()
    return render_template(
        "index.html",
        week_counts=week_counts,
        next_ship=next_ship,
    )


@app.route("/ships")
def ship():
    ships = get_all_ships(limit=200)
    return render_template("index.html", ships=ships)


@app.route("/schedule")
def schedule():
    schedule_rows = get_upcoming_schedule(limit=20)
    return render_template("schedule.html", schedule=schedule_rows)


@app.route("/upload-schedule", methods=["GET", "POST"])
def upload_schedule():
    if request.method == "POST":
        if "pdf" not in request.files:
            flash("No file field called 'pdf' found.", "danger")
            return redirect(url_for("upload_schedule"))

        f = request.files["pdf"]
        if not f.filename:
            flash("No file selected.", "warning")
            return redirect(url_for("upload_schedule"))

        filename = secure_filename(f.filename)
        if not filename.lower().endswith(".pdf"):
            flash("Please upload a PDF file.", "warning")
            return redirect(url_for("upload_schedule"))

        save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        f.save(save_path)

        # Parse PDF -> rows
        try:
            rows = extract_schedule_rows(save_path, source_file=filename)
        except Exception as e:
            flash(f"PDF parsing failed: {e}", "danger")
            return redirect(url_for("upload_schedule"))

        # Upsert into DB
        imported = 0
        try:
            for row in rows:
                upsert_schedule_row(row)
                imported += 1
        except Exception as e:
            flash(f"Database insert failed after {imported} rows: {e}", "danger")
            return redirect(url_for("upload_schedule"))

        flash(f"✅ Imported/updated {imported} schedule rows from {filename}.", "success")
        return redirect(url_for("schedule"))

    return render_template("upload_schedule.html")


# -------------------------
# JSON API: update ships
# -------------------------
@app.route("/update-ships", methods=["POST"])
def update_ships():
    if update_progress["running"]:
        return jsonify({"status": "already_running"})

    def run_update():
        update_progress.update({
            "running": True,
            "current": 0,
            "updated": 0,
            "total": 105,   # or detect dynamically
        })

        for page in range(1, update_progress["total"] + 1):
            ships = scrape_ships_page(page)
            for ship in ships:
                upsert_ship(ship)
                update_progress["updated"] += 1

            update_progress["current"] = page
            time.sleep(1)

        update_progress["running"] = False

    Thread(target=run_update, daemon=True).start()
    return jsonify({"status": "started"})

@app.route("/update-progress")
def update_progress_status():
    return jsonify(update_progress)

@app.route("/update-ships-stream")
def update_ships_stream():
    def generate():
        total = 105
        updated = 0

        for page in range(1, total + 1):
            ships = scrape_ships_page(page)
            for ship in ships:
                upsert_ship(ship)
                updated += 1

            yield f"data: {{\"status\":\"progress\",\"page\":{page},\"total\":{total}}}\n\n"

        yield f"data: {{\"status\":\"done\",\"updated\":{updated}}}\n\n"

    return Response(generate(), mimetype="text/event-stream")

if __name__ == "__main__":
    app.run(debug=True)

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
import sqlite3
import datetime
import threading
import time

app = Flask(__name__)
app.secret_key = "your_secret_key"  # Needed for sessions and flash notifications

# --- Database Setup ---
def get_db_connection():
    conn = sqlite3.connect("wellness.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    # Users table for signup/login
    cursor.execute("""CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT,
                        email TEXT UNIQUE,
                        password TEXT)""")
    # Profile table for camp participants
    cursor.execute("""CREATE TABLE IF NOT EXISTS profile (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT,
                        age INTEGER,
                        gender TEXT,
                        height REAL,
                        weight REAL,
                        mobile TEXT,
                        email TEXT,
                        camp_id TEXT)""")
    # Feedback table for reviews
    cursor.execute("""CREATE TABLE IF NOT EXISTS feedback (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT,
                        email TEXT,
                        rating INTEGER,
                        comments TEXT,
                        date TEXT)""")
    conn.commit()
    conn.close()

# Initialize tables
init_db()

# --- Page Routes ---
@app.route("/")
def landing():
    return render_template("landing.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)", 
                           (name, email, password))
            conn.commit()
            conn.close()
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            return render_template("signup.html", error="Email already exists!")
    return render_template("signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email=? AND password=?", (email, password))
        user = cursor.fetchone()
        conn.close()
        if user:
            session["user"] = user["name"]
            session["email"] = user["email"]
            return redirect(url_for("bmi_page"))
        else:
            return render_template("login_page.html", error="Invalid credentials!")
    return render_template("login_page.html")

@app.route("/bmi")
def bmi_page():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("index.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"))

# --- REST APIs ---

# 1. GET /profiles
@app.route("/profiles", methods=["GET"])
def get_profiles():
    if "user" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, age, gender, height, weight, mobile, email, camp_id FROM profile ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    profiles = [dict(row) for row in rows]
    return jsonify(profiles)

# 2. POST /profiles
@app.route("/profiles", methods=["POST"])
def add_profile():
    if "user" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    data = request.get_json() or {}
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""INSERT INTO profile (name, age, gender, height, weight, mobile, email, camp_id)
                          VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                       (data["name"], int(data["age"]), data["gender"], 
                        float(data["height"]), float(data["weight"]), 
                        data["mobile"], data["email"], data["camp_id"]))
        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": "Profile created successfully!"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400

# 3. PUT /profiles/<int:id>
@app.route("/profiles/<int:id>", methods=["PUT"])
def update_profile(id):
    if "user" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    data = request.get_json() or {}
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""UPDATE profile SET name=?, age=?, gender=?, height=?, weight=?, mobile=?, email=?, camp_id=?
                          WHERE id=?""",
                       (data["name"], int(data["age"]), data["gender"], 
                        float(data["height"]), float(data["weight"]), 
                        data["mobile"], data["email"], data["camp_id"], id))
        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": "Profile updated successfully!"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400

# 4. DELETE /profiles/<int:id>
@app.route("/profiles/<int:id>", methods=["DELETE"])
def delete_profile(id):
    if "user" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM profile WHERE id=?", (id,))
        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": "Profile deleted successfully!"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400

# 5. POST /calculate-bmi (Threading Requirement used here)
def log_bmi_history(name, bmi, band):
    # Simulate slight background processing latency
    time.sleep(0.5)
    now = datetime.datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M:%S")
    log_line = f"Date: {date_str} | Time: {time_str} | Name: {name} | BMI: {bmi} | Health Band: {band}\n"
    # Write history details into local txt file
    with open("bmi_history.txt", "a") as f:
        f.write(log_line)
    print(f"[Thread Log] Asynchronously wrote calculation log for {name}")

@app.route("/calculate-bmi", methods=["POST"])
def calculate_bmi():
    data = request.get_json() or {}
    try:
        height_cm = float(data.get("height"))
        weight = float(data.get("weight"))
        # Fallback to logged-in user if no specific name is passed
        name = data.get("name") or session.get("user") or "Anonymous"
        
        height_m = height_cm / 100.0
        bmi = round(weight / (height_m ** 2), 1)
        
        if bmi < 18.5:
            band = "Underweight"
            badge = "underweight"
            msg = "Your weight is lower than average. Consider nutrient-dense diets and strength training."
        elif bmi < 24.9:
            band = "Normal"
            badge = "normal"
            msg = "Congratulations! Your BMI is Normal."
        elif bmi < 29.9:
            band = "Overweight"
            badge = "overweight"
            msg = "Your weight is slightly higher than average. Modest lifestyle changes can help."
        else:
            band = "Obese"
            badge = "obese"
            msg = "Your BMI indicates obesity. Consider seeking supportive advice from a physician."
            
        # Spawning background thread to log calculations
        t = threading.Thread(target=log_bmi_history, args=(name, bmi, band))
        t.start()
        
        return jsonify({
            "success": True,
            "bmi": bmi,
            "band": band,
            "badge_class": badge,
            "message": msg
        })
    except (ValueError, TypeError, ZeroDivisionError) as e:
        return jsonify({"success": False, "error": "Invalid height or weight parameters."}), 400

@app.route("/diet", methods=["GET"])
def get_diet():
    band = request.args.get("band", "Normal")
    diet_data = {
        "Normal": {
            "status": "Normal",
            "message": "Congratulations! Your BMI is Normal.",
            "foods": [
                {"name": "Whole Grains", "desc": "Oats, quinoa, brown rice for sustained energy.", "icon": "🌾"},
                {"name": "Clean Protein", "desc": "Eggs, chicken breast, fish, tofu for muscle maintenance.", "icon": "🍗"},
                {"name": "Fresh Greens", "desc": "Spinach, broccoli, lettuce for essential vitamins.", "icon": "🥦"},
                {"name": "Healthy Fats", "desc": "Avocados, olive oil, almonds for heart health.", "icon": "🥑"}
            ],
            "tips": [
                "Maintain a balanced diet rich in grains, greens, and clean protein.",
                "Engage in at least 150 minutes of moderate activity per week.",
                "Keep hydrated (2-3 liters of water daily).",
                "Ensure 7-8 hours of quality sleep.",
                "No special therapeutic diet is required."
            ]
        },
        "Underweight": {
            "status": "Underweight",
            "message": "Your BMI is in the Underweight range. Focus on nutrient-dense calorie building.",
            "foods": [
                {"name": "Milk", "desc": "Whole milk for proteins & calcium.", "icon": "🥛"},
                {"name": "Eggs", "desc": "Packed with high-quality protein and fats.", "icon": "🥚"},
                {"name": "Banana", "desc": "Rich in healthy carbohydrates and potassium.", "icon": "🍌"},
                {"name": "Peanut butter", "desc": "Dense calorie source loaded with healthy fats.", "icon": "🥜"},
                {"name": "Rice", "desc": "Easily digestible, carb-heavy energy source.", "icon": "🍚"},
                {"name": "Chicken", "desc": "Lean protein for muscle synthesis.", "icon": "🍗"}
            ],
            "tips": [
                "Eat 5 to 6 smaller, frequent meals throughout the day.",
                "Choose nutrient-dense foods (nuts, seeds, avocados, cheese).",
                "Avoid drinking water right before meals to prevent premature fullness.",
                "Incorporate strength training exercises to build lean muscle mass.",
                "Consult with a doctor or nutritionist for structured calorie guidance."
            ]
        },
        "Overweight": {
            "status": "Overweight",
            "message": "Your BMI is in the Overweight range. Focus on portion control and metabolic increase.",
            "foods": [
                {"name": "Vegetables", "desc": "Fiber-rich, low-calorie greens to boost satiety.", "icon": "🥗"},
                {"name": "Oats", "desc": "Slow-release carbs that keep you feeling full longer.", "icon": "🥣"},
                {"name": "Brown rice", "desc": "Whole grain packed with nutrients and fiber.", "icon": "🌾"},
                {"name": "Green tea", "desc": "Antioxidant-rich beverage to stimulate fat oxidation.", "icon": "🍵"},
                {"name": "Fruit", "desc": "Hydrating, vitamin-packed natural sugars.", "icon": "🍎"}
            ],
            "tips": [
                "Practice strict portion control and avoid eating while distracted.",
                "Increase daily active time (target 10,000 steps per day).",
                "Focus on low-glycemic, fiber-heavy foods that prevent insulin spikes.",
                "Limit calorie-dense processed snacks and sugary beverages.",
                "Ensure proper hydration; drink water 30 minutes before meals."
            ]
        },
        "Obese": {
            "status": "Obese",
            "message": "Your BMI is in the Obese range. Focus on energy deficit and cardiovascular safety.",
            "foods": [
                {"name": "More water", "desc": "Drink water before meals to naturally reduce hunger.", "icon": "💧"},
                {"name": "Walking", "desc": "Low impact cardiovascular activity for joints.", "icon": "🚶"},
                {"name": "Avoid junk food", "desc": "Cut out processed sugars and saturated trans fats.", "icon": "🚫🍔"},
                {"name": "Exercise daily", "desc": "30-45 minutes of moderate exercise to kickstart metabolism.", "icon": "🏃"}
            ],
            "tips": [
                "Focus on a clean energy deficit using volume-eating (low calorie, high fiber).",
                "Aim for 30-45 minutes of daily low-impact exercise (walking, swimming, cycling).",
                "Cut out refined carbs, pastries, sugary soda, and deep-fried foods.",
                "Record food intake to identify emotional eating patterns.",
                "Schedule a clinical checkup with a physician for cardiac safety evaluation."
            ]
        }
    }
    return jsonify(diet_data.get(band, diet_data["Normal"]))

# 7. POST /feedback
@app.route("/feedback", methods=["POST"])
def add_feedback():
    data = request.get_json() or {}
    try:
        name = data["name"]
        email = data["email"]
        rating = int(data["rating"])
        comments = data["comments"]
        date_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""INSERT INTO feedback (name, email, rating, comments, date)
                          VALUES (?, ?, ?, ?, ?)""",
                       (name, email, rating, comments, date_str))
        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": "Thank you for your valuable feedback."})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400

# 8. GET /feedback
@app.route("/feedback", methods=["GET"])
def get_feedback():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, email, rating, comments, date FROM feedback ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    feedback_list = [dict(row) for row in rows]
    return jsonify(feedback_list)

if __name__ == "__main__":
    app.run(debug=True)

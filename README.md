# Wellness Camp – BMI & Health Band Classifier

## Introduction
This project calculates BMI, classifies health bands, and provides diet recommendations.  
It was built using Flask, SQLite, HTML/CSS, and Python threading.

## Technologies Used
- **Frontend:** HTML, CSS, Jinja2 (Flask templates)
- **Backend:** Flask, Python, Threading
- **Database:** SQLite

## Features
- Signup/Login system
- BMI calculation with instant results
- Diet recommendations
- Feedback system
- Background logging of BMI history

## How to Run
1. Clone the repository
2. Install dependencies: `pip install flask`
3. Run the app: `python bmi_app.py`
4. Open `http://127.0.0.1:5000` in your browser

## Project Structure
- `bmi_app.py` → Main Flask application
- `templates/` → HTML files (landing, signup, login, dashboard)
- `static/` → CSS and assets
- `wellness.db` → SQLite database
- `bmi_history.txt` → BMI log file

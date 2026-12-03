# Workout Tracker (Flask)

Dashboard to add, edit and delete workouts (exercise, reps, kg) with search, 7-day chart, personal bests, CSV export and light/dark mode. Password protected, mobile friendly, data stored in a database.

## Run on your computer

    python -m venv venv
    source venv/bin/activate        # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    export APP_PASSWORD=mypassword SECRET_KEY=any-long-random-text
    python app.py

Open http://127.0.0.1:5000 (data is saved in `instance/workouts.db`, SQLite).
To use it on your phone on the same Wi-Fi, open http://YOUR-COMPUTER-IP:5000.

## Put it online

### Option A: PythonAnywhere (free, SQLite is kept permanently)
1. Create a free account at pythonanywhere.com.
2. Files tab: upload this folder (or `git clone` your repo in a Bash console).
3. Web tab > Add a new web app > Manual configuration > Python 3.10+.
4. Set the source code folder, and create a virtualenv: `mkvirtualenv wt --python=python3.10 && pip install -r requirements.txt`.
5. In the WSGI file, point to the app and set your variables:

        import os, sys
        sys.path.insert(0, "/home/YOURNAME/flask-workout")
        os.environ["APP_PASSWORD"] = "your-password"
        os.environ["SECRET_KEY"] = "long-random-text"
        from app import app as application

6. Reload the web app, then open `YOURNAME.pythonanywhere.com` on your phone.

### Option B: Render + Neon (PostgreSQL)
Create a Neon database, then a Render Web Service from your GitHub repo with build command `pip install -r requirements.txt`, start command `gunicorn app:app`, and environment variables `DATABASE_URL`, `APP_PASSWORD`, `SECRET_KEY`.
Note: do not use SQLite on Render's free plan; its disk is wiped on every restart.

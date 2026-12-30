# ProTrack AI offline edition

Extract the full zip into a fresh folder. Use Python 3.12 (recommended). Double-click Start-Windows.bat or run python -S app.py and visit http://127.0.0.1:5000. Keep the console open. Stop with Ctrl+C. No pip install is required. Flask and supporting packages are bundled in vendor with their licenses. The trained coefficients are in weights.json. Optional retraining requires installing training-requirements.txt in a separate environment.

Open http://127.0.0.1:5000. Create an account using a unique practice password. The database is created beside app.py. Restarting the server signs everyone out but preserves records. To grant admin access, register a separate account such as Instructor, then run the following command from this folder in a second terminal.

    python app.py --admin Instructor

Refresh the browser. The Admin view shows totals across all accounts. Student count excludes admins. Individual records are private to each account in the interface. Anyone with filesystem access can read the unencrypted local database. Use fictitious data on a trusted computer. Do not expose the development server publicly.

## Demonstration
1. Add a database assignment with high priority. Add a small first step and check it off.
2. Enter daily hours and mood. Social media is included in screen time. Screen and study hours may overlap.
3. Record a delay against an assignment. Check the seven-day distribution on the dashboard.
4. Open What-if analysis. The latest check-in sets the baseline or an example is shown. Experiment with hours, save a scenario, reset sliders and load it again. Add the proposed routine to the study planner and edit the date or action.
5. Start a timer. Pause, resume and log the session. A running timer stays in this tab while navigating between pages. Reloading discards unlogged time. Streaks count consecutive dates with a logged session including today.
6. Mark a task complete and check achievements and weekly reports. Print to PDF from the browser. Check admin totals from a separate account.

## How it works
The browser sends JSON requests to Flask. SQLite users hold a unique name, password hash, admin flag and revision number. Each user owns many records keyed by owner, kind and reference. Records store task, check-in, plan, focus, delay and scenario fields as JSON. Single-transaction writes use the account revision to reject stale changes. Reports summarize saved records. Suggested tasks follow due date and priority rules. Mood and delay reasons are descriptive and do not feed the model.

## Machine learning
Run python train.py to regenerate synthetic.csv and print holdout metrics. Training also updates weights.json. Restart the server to use the new weights. The first 4,000 samples train a scikit-learn logistic regression. The final 1,000 test only how closely it reproduces the synthetic relationships. No real students participated. The illustrative target is a simulated delay flag, with coefficients specified in train.py. The four inputs are daily screen, sleep, study and social media hours. Risk bands use 35% and 65% cutoffs for demonstration. What-if results compare two model outputs, cannot establish causation and should not guide health or academic decisions. Real deployment would require consented longitudinal observations, a clear delay definition, validation on independent students and security review.

Run python -m unittest to verify access control, record separation, revision conflicts, input checks and model comparison in a temporary database.


## Deploying to Vercel (public internet)

This version is prepared for Vercel's native Flask/Python runtime. It uses PostgreSQL when `DATABASE_URL` is set, and SQLite only for local development. Do not rely on SQLite files for production data on Vercel: function filesystems are not durable.

1. Create a PostgreSQL database with a hosted provider such as Neon. Copy its pooled or direct connection string and ensure SSL is enabled.
2. Push the contents of this `ProTrack` folder to a private GitHub repository. Do not upload `.venv`, `.env`, or `protrack.db`.
3. In Vercel, choose **Add New → Project**, import the GitHub repository, and keep the project root at the folder containing `app.py`.
4. In **Project → Settings → Environment Variables**, add `DATABASE_URL` (your PostgreSQL connection string) and `SECRET_KEY` (a long random secret). Add them for Production and Preview as needed.
5. Deploy. Vercel detects Flask from `requirements.txt` and `app.py`. Open the deployment URL and register a new account.

The first request initializes the PostgreSQL tables. The current admin flag defaults to false; use a secure database admin operation to promote a trusted account if the admin dashboard is needed. Never make a public admin-promotion endpoint.

Note: the ML model uses the included precomputed logistic-regression weights (`weights.json`); scikit-learn is not needed at runtime.

# Patient Admission Management App (No Node.js)

A patient admission CRUD application built with:
- **Frontend:** React 18 (browser-loaded React libraries; no Node.js, npm, Vite or bundler)
- **Backend:** Python 3 + FastAPI
- **Database:** SQLite

## 1. Requirements
- Python 3.10 or newer (Python 3.11 is suitable)
- Internet connection for the browser to load React/Babel libraries from CDN during local use
- No Node.js installation is required.

## 2. Run the backend on Windows

Open Command Prompt or PowerShell in the project folder:

```powershell
cd backend
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
py -m uvicorn main:app --reload
```

The API runs at `http://127.0.0.1:8000`.
API documentation: `http://127.0.0.1:8000/docs`

## 3. Run the frontend (second terminal)

Open a second Command Prompt or PowerShell:

```powershell
cd frontend
py -m http.server 5500
```

Open `http://127.0.0.1:5500` in your browser.

Keep both terminals running while using the application. SQLite creates `backend/patients.db` automatically. Records remain after the backend is restarted.

## 4. Features
- Add and view patient records
- Search by patient name
- Filter by ward, department and doctor
- Edit patient information
- Delete with confirmation
- Mark a patient as discharged
- Responsive layout
- Frontend and backend validation

## 5. Configure the frontend API address

Edit `frontend/config.js`:

```js
window.API_BASE_URL = "http://127.0.0.1:8000";
```

When deploying, replace this with your deployed backend URL (without a trailing slash).

## 6. Deployment notes

Deploy the Python FastAPI backend on a Python-compatible host and the static `frontend` folder on a static hosting provider. Configure the backend environment variable `FRONTEND_URLS` with the exact deployed frontend origin(s), comma-separated.

**Important:** SQLite data on many free hosting instances may be erased when an instance is redeployed or restarted. Use a host with a persistent disk and set `DB_PATH` to a file on that disk, or use a managed persistent database. Confirm persistence on the chosen host before submitting.

## 7. Before submitting
- Test every feature locally.
- Deploy both frontend and backend and confirm they communicate.
- Add screenshots to this README.
- Publish the source to a public GitHub repository.
- Email the repository and live application links to `adithya@dscribe.in`. Put your full name in the email subject.
- Never commit passwords, API keys or other secrets.

## Notes
The React and Babel browser scripts are loaded from public CDNs in this starter, so a network connection is needed when the page loads. No Node.js runtime or build tooling is used.

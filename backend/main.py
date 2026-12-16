import os
import sqlite3
from datetime import date
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.getenv("DB_PATH", os.path.join(BASE_DIR, "patients.db"))

GENDERS = ["Male", "Female", "Other"]
WARDS = ["General", "ICU", "Private", "Emergency"]
DEPARTMENTS = ["Cardiology", "Neurology", "Orthopedics", "Pediatrics", "General Medicine"]
DOCTORS = ["Dr. Sharma", "Dr. Kumar", "Dr. Reddy", "Dr. Patel"]

app = FastAPI(title="Patient Admission Management API", version="1.0.0")

# Local static frontend is served by Python's built-in web server on port 5500.
# For deployment, set FRONTEND_URLS to your deployed frontend origin(s), comma-separated.
origins = os.getenv(
    "FRONTEND_URLS",
    "http://localhost:5500,http://127.0.0.1:5500,http://localhost:5501,http://127.0.0.1:5501"
).split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://patient-admission-frontend-jb7i.onrender.com",
        "http://127.0.0.1:5500",
        "http://127.0.0.1:5501",
        "http://localhost:5500",
        "http://localhost:5501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def initialize_db():
    with connect_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                gender TEXT NOT NULL,
                ward TEXT NOT NULL,
                department TEXT NOT NULL,
                doctor TEXT NOT NULL,
                admission_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Admitted'
            )
        """)

initialize_db()

class PatientInput(BaseModel):
    name: str = Field(..., min_length=1)
    age: int
    gender: str
    ward: str
    department: str
    doctor: str
    admission_date: date
    status: str = "Admitted"

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Patient name is required.")
        if not all(ch.isalpha() or ch.isspace() for ch in cleaned):
            raise ValueError("Name must contain letters only.")
        return cleaned

    @field_validator("age")
    @classmethod
    def validate_age(cls, value):
        if value < 0 or value > 120:
            raise ValueError("Age must be between 0 and 120.")
        return value

    @field_validator("gender")
    @classmethod
    def validate_gender(cls, value):
        if value not in GENDERS:
            raise ValueError("Please select a valid gender.")
        return value

    @field_validator("ward")
    @classmethod
    def validate_ward(cls, value):
        if value not in WARDS:
            raise ValueError("Please select a valid ward.")
        return value

    @field_validator("department")
    @classmethod
    def validate_department(cls, value):
        if value not in DEPARTMENTS:
            raise ValueError("Please select a valid department.")
        return value

    @field_validator("doctor")
    @classmethod
    def validate_doctor(cls, value):
        if value not in DOCTORS:
            raise ValueError("Please select a valid doctor.")
        return value

    @field_validator("admission_date")
    @classmethod
    def validate_admission_date(cls, value):
        if value > date.today():
            raise ValueError("Admission date cannot be in the future.")
        return value

    @field_validator("status")
    @classmethod
    def validate_status(cls, value):
        if value not in ["Admitted", "Discharged"]:
            raise ValueError("Status must be Admitted or Discharged.")
        return value

def row_to_dict(row):
    item = dict(row)
    return item

@app.get("/")
def home():
    return {"message": "Patient Admission Management API is running"}

@app.get("/options")
def get_options():
    return {
        "genders": GENDERS,
        "wards": WARDS,
        "departments": DEPARTMENTS,
        "doctors": DOCTORS
    }

@app.get("/patients")
def list_patients(
    search: Optional[str] = Query(default=None),
    ward: Optional[str] = Query(default=None),
    department: Optional[str] = Query(default=None),
    doctor: Optional[str] = Query(default=None),
):
    sql = "SELECT * FROM patients WHERE 1=1"
    params = []
    if search:
        sql += " AND name LIKE ?"
        params.append(f"%{search.strip()}%")
    if ward:
        sql += " AND ward = ?"
        params.append(ward)
    if department:
        sql += " AND department = ?"
        params.append(department)
    if doctor:
        sql += " AND doctor = ?"
        params.append(doctor)
    sql += " ORDER BY id DESC"
    with connect_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [row_to_dict(row) for row in rows]

@app.post("/patients", status_code=201)
def create_patient(patient: PatientInput):
    data = patient.model_dump()
    data["admission_date"] = data["admission_date"].isoformat()
    with connect_db() as conn:
        cursor = conn.execute("""
            INSERT INTO patients
            (name, age, gender, ward, department, doctor, admission_date, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["name"], data["age"], data["gender"], data["ward"],
            data["department"], data["doctor"], data["admission_date"], data["status"]
        ))
        new_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM patients WHERE id = ?", (new_id,)).fetchone()
    return row_to_dict(row)

@app.put("/patients/{patient_id}")
def update_patient(patient_id: int, patient: PatientInput):
    data = patient.model_dump()
    data["admission_date"] = data["admission_date"].isoformat()
    with connect_db() as conn:
        existing = conn.execute("SELECT id FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Patient not found.")
        conn.execute("""
            UPDATE patients SET name=?, age=?, gender=?, ward=?, department=?,
            doctor=?, admission_date=?, status=? WHERE id=?
        """, (
            data["name"], data["age"], data["gender"], data["ward"],
            data["department"], data["doctor"], data["admission_date"],
            data["status"], patient_id
        ))
        row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    return row_to_dict(row)

@app.patch("/patients/{patient_id}/discharge")
def discharge_patient(patient_id: int):
    with connect_db() as conn:
        cursor = conn.execute(
            "UPDATE patients SET status='Discharged' WHERE id=?", (patient_id,)
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Patient not found.")
        row = conn.execute("SELECT * FROM patients WHERE id=?", (patient_id,)).fetchone()
    return row_to_dict(row)

@app.delete("/patients/{patient_id}")
def delete_patient(patient_id: int):
    with connect_db() as conn:
        cursor = conn.execute("DELETE FROM patients WHERE id=?", (patient_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Patient not found.")
    return {"message": "Patient deleted successfully."}
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8003)

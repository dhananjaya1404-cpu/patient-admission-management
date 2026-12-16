const { useEffect, useMemo, useState } = React;

const emptyForm = {
  name: "", age: "", gender: "", ward: "", department: "",
  doctor: "", admission_date: "", status: "Admitted"
};

function App() {
  const API = window.API_BASE_URL.replace(/\/$/, "");
  const [patients, setPatients] = useState([]);
  const [options, setOptions] = useState({genders:[], wards:[], departments:[], doctors:[]});
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState(null);
  const [search, setSearch] = useState("");
  const [filters, setFilters] = useState({ward:"", department:"", doctor:""});
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  async function loadOptions() {
    const response = await fetch(`${API}/options`);
    if (!response.ok) throw new Error("Could not load form options.");
    setOptions(await response.json());
  }

  async function loadPatients() {
    const params = new URLSearchParams();
    if (search.trim()) params.set("search", search.trim());
    Object.entries(filters).forEach(([key, value]) => { if (value) params.set(key, value); });
    const response = await fetch(`${API}/patients?${params.toString()}`);
    if (!response.ok) throw new Error("Could not load patients. Check that the Python backend is running.");
    setPatients(await response.json());
  }

  useEffect(() => {
    loadOptions().catch(err => setError(err.message));
  }, []);

  useEffect(() => {
    loadPatients().catch(err => setError(err.message));
  }, [search, filters]);

  function updateField(event) {
    const {name, value} = event.target;
    setForm(current => ({...current, [name]: value}));
  }

  function validateForm() {
    if (!form.name.trim()) return "Patient name is required.";
    if (!/^[A-Za-z ]+$/.test(form.name.trim())) return "Name must contain letters and spaces only.";
    if (form.age === "" || Number(form.age) < 0 || Number(form.age) > 120) return "Age must be between 0 and 120.";
    for (const key of ["gender", "ward", "department", "doctor", "admission_date"]) {
      if (!form[key]) return `Please select or enter ${key.replace("_", " ")}.`;
    }
    const today = new Date();
    const selected = new Date(form.admission_date + "T00:00:00");
    today.setHours(0,0,0,0);
    if (selected > today) return "Admission date cannot be in the future.";
    return "";
  }

  async function submitForm(event) {
    event.preventDefault();
    setError(""); setMessage("");
    const validation = validateForm();
    if (validation) { setError(validation); return; }

    const payload = {...form, name: form.name.trim(), age: Number(form.age)};
    const url = editingId ? `${API}/patients/${editingId}` : `${API}/patients`;
    const method = editingId ? "PUT" : "POST";
    setLoading(true);
    try {
      const response = await fetch(url, {
        method,
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify(payload)
      });
      const data = await response.json();
      if (!response.ok) {
        const detail = data.detail;
        throw new Error(Array.isArray(detail) ? detail.map(x => x.msg).join(", ") : (detail || "Request failed."));
      }
      setForm(emptyForm); setEditingId(null);
      setMessage(editingId ? "Patient details updated." : "Patient added successfully.");
      await loadPatients();
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  function editPatient(patient) {
    setEditingId(patient.id);
    setForm({...patient});
    setError(""); setMessage("");
    window.scrollTo({top:0, behavior:"smooth"});
  }

  async function deletePatient(id) {
    if (!window.confirm("Are you sure you want to delete this patient?")) return;
    try {
      const response = await fetch(`${API}/patients/${id}`, {method:"DELETE"});
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Delete failed.");
      setMessage("Patient deleted.");
      await loadPatients();
    } catch (err) { setError(err.message); }
  }

  async function dischargePatient(id) {
    try {
      const response = await fetch(`${API}/patients/${id}/discharge`, {method:"PATCH"});
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not update status.");
      setMessage("Patient marked as discharged.");
      await loadPatients();
    } catch (err) { setError(err.message); }
  }

  function resetForm() {
    setForm(emptyForm); setEditingId(null); setError(""); setMessage("");
  }

  return (
    <main className="page">
      <header className="topbar">
        <div><div className="eyebrow">HOSPITAL STAFF PORTAL</div><h1>Patient Admissions</h1><p>Manage patient records, wards and discharge status.</p></div>
        <div className="top-icon">✚</div>
      </header>

      {error && <div className="alert error">{error}</div>}
      {message && <div className="alert success">{message}</div>}

      <section className="panel">
        <div className="section-heading"><div><h2>{editingId ? "Edit patient" : "Add a patient"}</h2><p>Enter the patient admission details below.</p></div></div>
        <form onSubmit={submitForm}>
          <div className="form-grid">
            <label>Patient name<input name="name" value={form.name} onChange={updateField} placeholder="Enter full name" /></label>
            <label>Age<input name="age" type="number" min="0" max="120" value={form.age} onChange={updateField} placeholder="Age" /></label>
            <label>Gender<select name="gender" value={form.gender} onChange={updateField}><option value="">Select gender</option>{options.genders.map(x=><option key={x}>{x}</option>)}</select></label>
            <label>Ward<select name="ward" value={form.ward} onChange={updateField}><option value="">Select ward</option>{options.wards.map(x=><option key={x}>{x}</option>)}</select></label>
            <label>Department<select name="department" value={form.department} onChange={updateField}><option value="">Select department</option>{options.departments.map(x=><option key={x}>{x}</option>)}</select></label>
            <label>Doctor<select name="doctor" value={form.doctor} onChange={updateField}><option value="">Select doctor</option>{options.doctors.map(x=><option key={x}>{x}</option>)}</select></label>
            <label>Admission date<input name="admission_date" type="date" max={new Date().toISOString().slice(0,10)} value={form.admission_date} onChange={updateField} /></label>
            <label>Status<select name="status" value={form.status} onChange={updateField}><option>Admitted</option><option>Discharged</option></select></label>
          </div>
          <div className="form-actions"><button className="primary" disabled={loading}>{loading ? "Saving..." : editingId ? "Update patient" : "Add patient"}</button>{editingId && <button type="button" className="secondary" onClick={resetForm}>Cancel edit</button>}</div>
        </form>
      </section>

      <section className="panel">
        <div className="section-heading list-heading"><div><h2>Patient records</h2><p>{patients.length} patient record(s) found</p></div></div>
        <div className="toolbar">
          <input className="search" value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search by patient name..." />
          <select value={filters.ward} onChange={e=>setFilters(f=>({...f,ward:e.target.value}))}><option value="">All wards</option>{options.wards.map(x=><option key={x}>{x}</option>)}</select>
          <select value={filters.department} onChange={e=>setFilters(f=>({...f,department:e.target.value}))}><option value="">All departments</option>{options.departments.map(x=><option key={x}>{x}</option>)}</select>
          <select value={filters.doctor} onChange={e=>setFilters(f=>({...f,doctor:e.target.value}))}><option value="">All doctors</option>{options.doctors.map(x=><option key={x}>{x}</option>)}</select>
          <button className="secondary" onClick={()=>{setSearch("");setFilters({ward:"",department:"",doctor:""});}}>Clear</button>
        </div>

        {patients.length === 0 ? <div className="empty"><div className="empty-symbol">▤</div><h3>No patient records</h3><p>Add a patient or change your search filters.</p></div> :
          <div className="table-wrap"><table><thead><tr><th>Patient</th><th>Age / Gender</th><th>Ward</th><th>Department</th><th>Doctor</th><th>Admission</th><th>Status</th><th>Actions</th></tr></thead>
          <tbody>{patients.map(p=><tr key={p.id}>
            <td><strong>{p.name}</strong><small>Patient #{p.id}</small></td><td>{p.age} / {p.gender}</td><td>{p.ward}</td><td>{p.department}</td><td>{p.doctor}</td><td>{p.admission_date}</td>
            <td><span className={`status ${p.status.toLowerCase()}`}>{p.status}</span></td>
            <td><div className="actions"><button className="link-btn" onClick={()=>editPatient(p)}>Edit</button>{p.status === "Admitted" && <button className="link-btn discharge" onClick={()=>dischargePatient(p.id)}>Discharge</button>}<button className="link-btn delete" onClick={()=>deletePatient(p.id)}>Delete</button></div></td>
          </tr>)}</tbody></table></div>}
      </section>
      <footer>Patient Admission Management · React + Python FastAPI + SQLite</footer>
    </main>
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);

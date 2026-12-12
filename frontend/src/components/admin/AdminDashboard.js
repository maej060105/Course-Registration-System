import { useCallback, useEffect, useState } from "react";
import { api } from "../../api/client";

const EMPTY_FORM = {
  id: null,
  course_code: "",
  title: "",
  description: "",
  credits: 3,
  capacity: 30,
  instructor: "",
  schedule: "",
};

export default function AdminDashboard() {
  const [stats, setStats] = useState(null);
  const [courses, setCourses] = useState([]);
  const [users, setUsers] = useState([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [roster, setRoster] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const [statsData, courseData, userData] = await Promise.all([
        api.get("/api/admin/stats"),
        api.get("/api/courses"),
        api.get("/api/admin/users"),
      ]);
      setStats(statsData);
      setCourses(courseData.courses);
      setUsers(userData.users);
      setError("");
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const update = (field) => (event) =>
    setForm((prev) => ({ ...prev, [field]: event.target.value }));

  const submit = async (event) => {
    event.preventDefault();
    setMessage("");
    setError("");
    try {
      const payload = {
        ...form,
        credits: Number(form.credits),
        capacity: Number(form.capacity),
      };
      if (form.id) {
        const data = await api.put(`/api/courses/${form.id}`, payload);
        setMessage(data.message);
      } else {
        const data = await api.post("/api/courses", payload);
        setMessage(data.message);
      }
      setForm(EMPTY_FORM);
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const editCourse = (course) =>
    setForm({
      id: course.id,
      course_code: course.course_code,
      title: course.title,
      description: course.description || "",
      credits: course.credits,
      capacity: course.capacity,
      instructor: course.instructor || "",
      schedule: course.schedule || "",
    });

  const deleteCourse = async (courseId) => {
    setMessage("");
    setError("");
    try {
      const data = await api.del(`/api/courses/${courseId}`);
      setMessage(data.message);
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const viewRoster = async (courseId) => {
    try {
      const data = await api.get(`/api/courses/${courseId}/roster`);
      setRoster(data.roster);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div>
      <div className="page-head">
        <h1>Admin panel</h1>
        <p className="muted">Manage courses and users for your school only.</p>
      </div>

      {message && <div className="alert success">{message}</div>}
      {error && <div className="alert error">{error}</div>}

      {stats && (
        <div className="stat-row">
          <div className="stat-card">
            <span className="stat-value">{stats.students}</span>
            <span className="muted">Students</span>
          </div>
          <div className="stat-card">
            <span className="stat-value">{stats.courses}</span>
            <span className="muted">Courses</span>
          </div>
          <div className="stat-card">
            <span className="stat-value">{stats.registrations}</span>
            <span className="muted">Active registrations</span>
          </div>
        </div>
      )}

      <div className="two-col">
        <section className="panel">
          <h2>{form.id ? `Edit course ${form.course_code}` : "Add a course"}</h2>
          <form onSubmit={submit} className="grid-form">
            <input
              placeholder="Course code (e.g. CS301)"
              value={form.course_code}
              onChange={update("course_code")}
              required
            />
            <input
              placeholder="Course title"
              value={form.title}
              onChange={update("title")}
              required
            />
            <input
              placeholder="Instructor"
              value={form.instructor}
              onChange={update("instructor")}
            />
            <input placeholder="Schedule" value={form.schedule} onChange={update("schedule")} />
            <input
              type="number"
              min="1"
              placeholder="Credits"
              value={form.credits}
              onChange={update("credits")}
              required
            />
            <input
              type="number"
              min="1"
              placeholder="Capacity"
              value={form.capacity}
              onChange={update("capacity")}
              required
            />
            <textarea
              placeholder="Description"
              value={form.description}
              onChange={update("description")}
              rows={2}
            />
            <div className="form-actions">
              <button type="submit">{form.id ? "Save changes" : "Add course"}</button>
              {form.id && (
                <button type="button" className="ghost" onClick={() => setForm(EMPTY_FORM)}>
                  Cancel
                </button>
              )}
            </div>
          </form>
        </section>

        <section className="panel">
          <h2>Courses</h2>
          <table>
            <thead>
              <tr>
                <th>Code</th>
                <th>Title</th>
                <th>Seats</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {courses.map((course) => (
                <tr key={course.id}>
                  <td>{course.course_code}</td>
                  <td>{course.title}</td>
                  <td>
                    {course.enrolled}/{course.capacity}
                  </td>
                  <td className="actions">
                    <button className="link-btn" onClick={() => viewRoster(course.id)}>
                      Roster
                    </button>
                    <button className="link-btn" onClick={() => editCourse(course)}>
                      Edit
                    </button>
                    <button className="link-btn danger-text" onClick={() => deleteCourse(course.id)}>
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {roster && (
            <div className="roster">
              <h3>Roster ({roster.length} students)</h3>
              <ul>
                {roster.map((row) => (
                  <li key={row.email}>
                    {row.full_name} ({row.email}) {row.student_number ? `- ${row.student_number}` : ""}
                  </li>
                ))}
                {roster.length === 0 && <li className="muted">No students registered yet.</li>}
              </ul>
              <button className="link-btn" onClick={() => setRoster(null)}>
                Close
              </button>
            </div>
          )}
        </section>
      </div>

      <section className="panel">
        <h2>Users in this school</h2>
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Email</th>
              <th>Role</th>
              <th>Student No.</th>
              <th>Registrations</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td>{u.full_name}</td>
                <td>{u.email}</td>
                <td>
                  <span className="badge">{u.role}</span>
                </td>
                <td>{u.student_number || "-"}</td>
                <td>{u.active_registrations}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}

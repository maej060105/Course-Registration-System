import { useCallback, useEffect, useState } from "react";
import { api } from "../../api/client";
import { useAuth } from "../auth/AuthContext";

export default function StudentDashboard() {
  const { user } = useAuth();
  const [courses, setCourses] = useState([]);
  const [registrations, setRegistrations] = useState([]);
  const [search, setSearch] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const [courseData, regData] = await Promise.all([
        api.get(`/api/courses${search ? `?q=${encodeURIComponent(search)}` : ""}`),
        api.get("/api/registrations/mine"),
      ]);
      setCourses(courseData.courses);
      setRegistrations(regData.registrations);
      setError("");
    } catch (err) {
      setError(err.message);
    }
  }, [search]);

  useEffect(() => {
    load();
  }, [load]);

  const activeCourseIds = new Set(
    registrations.filter((r) => r.status === "registered").map((r) => r.course_id)
  );

  const registerForCourse = async (courseId) => {
    setMessage("");
    setError("");
    try {
      const data = await api.post("/api/registrations", { course_id: courseId });
      setMessage(data.message);
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const dropCourse = async (courseId) => {
    setMessage("");
    setError("");
    try {
      const data = await api.del(`/api/registrations/${courseId}`);
      setMessage(data.message);
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const active = registrations.filter((r) => r.status === "registered");
  const credits = active.reduce((sum, r) => sum + (r.credits || 0), 0);

  return (
    <div>
      <div className="page-head">
        <h1>Welcome, {user.full_name}</h1>
        <p className="muted">
          {active.length} active registration(s) &middot; {credits} credits
        </p>
      </div>

      {message && <div className="alert success">{message}</div>}
      {error && <div className="alert error">{error}</div>}

      <div className="two-col">
        <section className="panel">
          <div className="panel-head">
            <h2>Course catalog</h2>
            <input
              className="search"
              placeholder="Search code, title, instructor..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <table>
            <thead>
              <tr>
                <th>Code</th>
                <th>Title</th>
                <th>Schedule</th>
                <th>Seats</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {courses.map((course) => (
                <tr key={course.id}>
                  <td>{course.course_code}</td>
                  <td>
                    <strong>{course.title}</strong>
                    <div className="muted small">
                      {course.credits} credits &middot; {course.instructor || "TBA"}
                    </div>
                  </td>
                  <td>{course.schedule || "-"}</td>
                  <td>
                    {course.enrolled}/{course.capacity}
                  </td>
                  <td>
                    {activeCourseIds.has(course.id) ? (
                      <button className="danger" onClick={() => dropCourse(course.id)}>
                        Drop
                      </button>
                    ) : (
                      <button
                        onClick={() => registerForCourse(course.id)}
                        disabled={course.enrolled >= course.capacity}
                      >
                        {course.enrolled >= course.capacity ? "Full" : "Register"}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {courses.length === 0 && (
                <tr>
                  <td colSpan="5" className="muted">
                    No courses found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </section>

        <section className="panel">
          <h2>My registrations</h2>
          <table>
            <thead>
              <tr>
                <th>Code</th>
                <th>Title</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {registrations.map((reg) => (
                <tr key={reg.id}>
                  <td>{reg.course_code}</td>
                  <td>{reg.title}</td>
                  <td>
                    <span className={`badge ${reg.status}`}>{reg.status}</span>
                  </td>
                  <td>
                    {reg.status === "registered" && (
                      <button className="danger" onClick={() => dropCourse(reg.course_id)}>
                        Drop
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {registrations.length === 0 && (
                <tr>
                  <td colSpan="4" className="muted">
                    You have not registered for any courses yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </section>
      </div>
    </div>
  );
}

import { useEffect, useState } from "react";
import { Plus, CalendarDays, Search, X } from "lucide-react";
import { apiRequest } from "./api";

export default function Reservations() {
  const [reservations, setReservations] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [search, setSearch] = useState("");

  const [form, setForm] = useState({
    customer: "",
    reservation_date: "",
    reservation_time: "",
    number_of_guests: 2,
    special_requests: "",
  });

  async function loadData() {
    setLoading(true);
    setError("");

    try {
      const [reservationData, customerData] = await Promise.all([
        apiRequest("/reservations/"),
        apiRequest("/customers/"),
      ]);

      setReservations(reservationData.results || reservationData);
      setCustomers(customerData.results || customerData);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setError("");

    try {
      await apiRequest("/reservations/", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          number_of_guests: Number(form.number_of_guests),
        }),
      });

      setForm({
        customer: "",
        reservation_date: "",
        reservation_time: "",
        number_of_guests: 2,
        special_requests: "",
      });

      setShowForm(false);
      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  const filteredReservations = reservations.filter((item) =>
    `${item.customer_name || ""} ${item.status}`
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  return (
    <div className="customers-page">
      <div className="customers-heading">
        <div>
          <h2>Reservations</h2>
          <p>Manage restaurant table reservations.</p>
        </div>

        <button
          className="primary-button"
          onClick={() => setShowForm(!showForm)}
        >
          {showForm ? <X size={17} /> : <Plus size={17} />}
          {showForm ? "Close" : "New Reservation"}
        </button>
      </div>

      {error && <div className="customer-error">{error}</div>}

      {showForm && (
        <form className="customer-form" onSubmit={handleSubmit}>
          <h3>Create Reservation</h3>

          <div className="customer-form-grid">
            <select
              value={form.customer}
              required
              onChange={(e) =>
                setForm({ ...form, customer: e.target.value })
              }
            >
              <option value="">Select customer *</option>
              {customers.map((customer) => (
                <option key={customer.id} value={customer.id}>
                  {customer.name} - {customer.phone}
                </option>
              ))}
            </select>

            <input
              type="date"
              value={form.reservation_date}
              required
              onChange={(e) =>
                setForm({ ...form, reservation_date: e.target.value })
              }
            />

            <input
              type="time"
              value={form.reservation_time}
              required
              onChange={(e) =>
                setForm({ ...form, reservation_time: e.target.value })
              }
            />

            <input
              type="number"
              min="1"
              value={form.number_of_guests}
              required
              onChange={(e) =>
                setForm({ ...form, number_of_guests: e.target.value })
              }
              placeholder="Number of guests"
            />

            <input
              placeholder="Special requests"
              value={form.special_requests}
              onChange={(e) =>
                setForm({ ...form, special_requests: e.target.value })
              }
            />
          </div>

          <button className="primary-button" disabled={saving}>
            {saving ? "Saving..." : "Create Reservation"}
          </button>
        </form>
      )}

      <div className="customer-toolbar">
        <div className="customer-count">
          <CalendarDays size={20} />
          <div>
            <strong>{reservations.length}</strong>
            <span>Total reservations</span>
          </div>
        </div>

        <div className="search-box">
          <Search size={17} />
          <input
            placeholder="Search reservations..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </div>

      <div className="panel customers-table-panel">
        {loading ? (
          <p>Loading reservations...</p>
        ) : filteredReservations.length === 0 ? (
          <p>No reservations found.</p>
        ) : (
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>CUSTOMER</th>
                  <th>DATE</th>
                  <th>TIME</th>
                  <th>GUESTS</th>
                  <th>STATUS</th>
                  <th>REQUESTS</th>
                </tr>
              </thead>
              <tbody>
                {filteredReservations.map((item) => (
                  <tr key={item.id}>
                    <td className="order-id">{item.customer_name}</td>
                    <td>{item.reservation_date}</td>
                    <td>{item.reservation_time}</td>
                    <td>{item.number_of_guests}</td>
                    <td>
                      <span className={`status ${item.status.toLowerCase()}`}>
                        {item.status}
                      </span>
                    </td>
                    <td className="muted-cell">
                      {item.special_requests || "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

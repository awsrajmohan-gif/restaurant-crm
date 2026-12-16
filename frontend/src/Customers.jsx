import { useEffect, useState } from "react";
import { Search, Plus, Users, X } from "lucide-react";
import { apiRequest } from "./api";

export default function Customers() {
  const [customers, setCustomers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [saving, setSaving] = useState(false);

  const [form, setForm] = useState({
    name: "",
    phone: "",
    email: "",
    address: "",
  });

  async function loadCustomers() {
    setLoading(true);
    setError("");

    try {
      const data = await apiRequest("/customers/");
      setCustomers(data.results || data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadCustomers();
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setError("");

    try {
      await apiRequest("/customers/", {
        method: "POST",
        body: JSON.stringify(form),
      });

      setForm({ name: "", phone: "", email: "", address: "" });
      setShowForm(false);
      await loadCustomers();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  const filteredCustomers = customers.filter((customer) =>
    `${customer.name} ${customer.phone} ${customer.email || ""}`
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  return (
    <div className="customers-page">
      <div className="customers-heading">
        <div>
          <h2>Customers</h2>
          <p>Manage your restaurant's customer information.</p>
        </div>
        <button
          className="primary-button"
          onClick={() => setShowForm(!showForm)}
        >
          {showForm ? <X size={17} /> : <Plus size={17} />}
          {showForm ? "Close" : "Add Customer"}
        </button>
      </div>

      {error && <div className="customer-error">{error}</div>}

      {showForm && (
        <form className="customer-form" onSubmit={handleSubmit}>
          <h3>New Customer</h3>

          <div className="customer-form-grid">
            <input
              placeholder="Customer name *"
              value={form.name}
              required
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
            <input
              placeholder="Phone number *"
              value={form.phone}
              required
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
            />
            <input
              type="email"
              placeholder="Email address"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
            />
            <input
              placeholder="Address"
              value={form.address}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
            />
          </div>

          <button className="primary-button" disabled={saving}>
            {saving ? "Saving..." : "Save Customer"}
          </button>
        </form>
      )}

      <div className="customer-toolbar">
        <div className="customer-count">
          <Users size={20} />
          <div>
            <strong>{customers.length}</strong>
            <span>Total customers</span>
          </div>
        </div>

        <div className="search-box">
          <Search size={17} />
          <input
            placeholder="Search customers..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </div>

      <div className="panel customers-table-panel">
        {loading ? (
          <p>Loading customers...</p>
        ) : filteredCustomers.length === 0 ? (
          <p>No customers found.</p>
        ) : (
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>CUSTOMER</th>
                  <th>PHONE</th>
                  <th>EMAIL</th>
                  <th>ADDRESS</th>
                </tr>
              </thead>
              <tbody>
                {filteredCustomers.map((customer) => (
                  <tr key={customer.id}>
                    <td className="order-id">{customer.name}</td>
                    <td>{customer.phone}</td>
                    <td className="muted-cell">{customer.email || "—"}</td>
                    <td className="muted-cell">{customer.address || "—"}</td>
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

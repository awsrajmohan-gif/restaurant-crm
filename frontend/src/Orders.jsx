import { useEffect, useState } from "react";
import { apiRequest } from "./api";

const statusOptions = {
  PENDING: ["PREPARING", "CANCELLED"],
  PREPARING: ["READY", "CANCELLED"],
  READY: ["COMPLETED", "CANCELLED"],
  COMPLETED: [],
  CANCELLED: [],
};

function Orders() {
  const [orders, setOrders] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [menuItems, setMenuItems] = useState([]);
  const [customer, setCustomer] = useState("");
  const [notes, setNotes] = useState("");
  const [items, setItems] = useState([{ menu_item: "", quantity: 1 }]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function loadData() {
    setLoading(true);
    setError("");

    try {
      const [orderData, customerData, menuData] = await Promise.all([
        apiRequest("/orders/"),
        apiRequest("/customers/"),
        apiRequest("/menu-items/"),
      ]);

      setOrders(orderData.results || orderData);
      setCustomers(customerData.results || customerData);
      setMenuItems(menuData.results || menuData);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  function updateItem(index, field, value) {
    setItems((current) =>
      current.map((item, i) =>
        i === index ? { ...item, [field]: value } : item
      )
    );
  }

  async function createOrder(event) {
    event.preventDefault();
    setError("");

    const validItems = items.filter(
      (item) => item.menu_item && Number(item.quantity) >= 1
    );

    if (!validItems.length) {
      setError("Add at least one menu item.");
      return;
    }

    setSaving(true);

    try {
      await apiRequest("/orders/", {
        method: "POST",
        body: JSON.stringify({
          customer: customer || null,
          notes,
          items: validItems.map((item) => ({
            menu_item: Number(item.menu_item),
            quantity: Number(item.quantity),
          })),
        }),
      });

      setCustomer("");
      setNotes("");
      setItems([{ menu_item: "", quantity: 1 }]);
      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function updateStatus(orderId, status) {
    setError("");

    try {
      await apiRequest(`/orders/${orderId}/`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  }

  function customerName(customerId) {
    const found = customers.find((item) => item.id === customerId);
    return found ? found.name : "Walk-in customer";
  }

  const availableMenuItems = menuItems.filter(
    (item) => item.is_available
  );

  return (
    <div className="customers-page">
      <div className="customers-heading">
        <div>
          <h1>Orders</h1>
          <p>Manage restaurant orders and their status</p>
        </div>
      </div>

      {error && <p className="form-error">{error}</p>}

      <section className="customer-form">
        <h2>Create Order</h2>

        <form onSubmit={createOrder}>
          <label>Customer (optional)</label>
          <select
            value={customer}
            onChange={(e) => setCustomer(e.target.value)}
          >
            <option value="">Walk-in customer</option>
            {customers.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>

          <label>Order Items</label>
          {items.map((item, index) => (
            <div className="order-item-row" key={index}>
              <select
                value={item.menu_item}
                onChange={(e) =>
                  updateItem(index, "menu_item", e.target.value)
                }
                required
              >
                <option value="">Select menu item</option>
                {availableMenuItems.map((menu) => (
                  <option key={menu.id} value={menu.id}>
                    {menu.name} — ₹{menu.price}
                  </option>
                ))}
              </select>

              <input
                type="number"
                min="1"
                value={item.quantity}
                onChange={(e) =>
                  updateItem(index, "quantity", e.target.value)
                }
                required
              />

              {items.length > 1 && (
                <button
                  type="button"
                  onClick={() =>
                    setItems((current) =>
                      current.filter((_, i) => i !== index)
                    )
                  }
                >
                  Remove
                </button>
              )}
            </div>
          ))}

          <button
            type="button"
            onClick={() =>
              setItems((current) => [
                ...current,
                { menu_item: "", quantity: 1 },
              ])
            }
          >
            + Add Item
          </button>

          <label>Notes</label>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Special instructions..."
          />

          <button type="submit" disabled={saving}>
            {saving ? "Creating..." : "Create Order"}
          </button>
        </form>
      </section>

      <section className="orders-list">
        <h2>Recent Orders</h2>

        {loading ? (
          <p>Loading orders...</p>
        ) : orders.length === 0 ? (
          <p>No orders found.</p>
        ) : (
          <div className="orders-table-wrapper">
            <table className="orders-table">
              <thead>
                <tr>
                  <th>Order</th>
                  <th>Customer</th>
                  <th>Items</th>
                  <th>Total</th>
                  <th>Status</th>
                  <th>Update Status</th>
                </tr>
              </thead>
              <tbody>
                {orders.map((order) => (
                  <tr key={order.id}>
                    <td>{order.order_number}</td>
                    <td>{customerName(order.customer)}</td>
                    <td>
                      {order.items.map((item) => (
                        <div key={item.id}>
                          {item.menu_item_name} × {item.quantity}
                        </div>
                      ))}
                    </td>
                    <td>₹{Number(order.total_amount).toFixed(2)}</td>
                    <td>{order.status}</td>
                    <td>
                      {statusOptions[order.status]?.length > 0 ? (
                        <select
                          value=""
                          onChange={(e) =>
                            updateStatus(order.id, e.target.value)
                          }
                        >
                          <option value="">Change status</option>
                          {statusOptions[order.status].map((status) => (
                            <option key={status} value={status}>
                              {status}
                            </option>
                          ))}
                        </select>
                      ) : (
                        "—"
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

export default Orders;

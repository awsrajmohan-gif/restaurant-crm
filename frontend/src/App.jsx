import { useState, useEffect } from "react";
import Login from "./Login";
import Customers from "./Customers";
import Reservations from "./Reservations";
import Orders from "./Orders";
import Menu from "./Menu";
import { apiRequest } from "./api";
import {
  LayoutDashboard,
  Users,
  CalendarDays,
  ShoppingBag,
  Utensils,
  Settings,
  Search,
  Bell,
  Plus,
  TrendingUp,
  Clock,
  CheckCircle,
  IndianRupee,
  MoreHorizontal,
} from "lucide-react";

import "./App.css";

const stats = [
  {
    title: "Total Customers",
    value: "1,248",
    change: "+12.5%",
    icon: Users,
    color: "purple",
  },
  {
    title: "Today's Orders",
    value: "86",
    change: "+8.2%",
    icon: ShoppingBag,
    color: "blue",
  },
  {
    title: "Reservations",
    value: "24",
    change: "+5.4%",
    icon: CalendarDays,
    color: "orange",
  },
  {
    title: "Today's Sales",
    value: "₹42,850",
    change: "+14.8%",
    icon: IndianRupee,
    color: "green",
  },
];

const orders = [
  { id: "#ORD-001", customer: "Arun Kumar", items: "Chicken 65, Biryani", amount: "₹360", status: "Preparing", time: "10:25 AM" },
  { id: "#ORD-002", customer: "Priya S", items: "Paneer Butter Masala", amount: "₹280", status: "Completed", time: "10:18 AM" },
  { id: "#ORD-003", customer: "Karthik R", items: "Chicken Biryani", amount: "₹220", status: "Pending", time: "10:10 AM" },
  { id: "#ORD-004", customer: "Divya M", items: "Veg Meals", amount: "₹150", status: "Completed", time: "09:55 AM" },
];

function App() {
  const [activePage, setActivePage] = useState("dashboard");
  const [isAuthenticated, setIsAuthenticated] = useState(
    Boolean(localStorage.getItem("access_token"))
  );

  const [dashboardData, setDashboardData] = useState(null);
  const [dashboardError, setDashboardError] = useState("");

  useEffect(() => {
    if (!isAuthenticated) return;

    apiRequest("/dashboard/")
      .then(setDashboardData)
      .catch((error) => setDashboardError(error.message));
  }, [isAuthenticated]);

  const liveValues = [
    dashboardData?.total_customers ?? "—",
    dashboardData?.todays_orders ?? "—",
    dashboardData?.todays_reservations ?? "—",
    dashboardData?.todays_sales != null
      ? `₹${Number(dashboardData.todays_sales).toLocaleString("en-IN")}`
      : "—",
  ];

  if (!isAuthenticated) {
    return <Login onLogin={() => setIsAuthenticated(true)} />;
  }

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon"><Utensils size={23} /></div>
          <div>
            <h2>TableFlow</h2>
            <span>Restaurant CRM</span>
          </div>
        </div>

        <div className="nav-section">
          <p className="nav-heading">WORKSPACE</p>
          <a className={`nav-item ${activePage === "dashboard" ? "active" : ""}`} href="#" onClick={(e) => { e.preventDefault(); setActivePage("dashboard"); }}><LayoutDashboard size={19} /> Dashboard</a>
          <a className={`nav-item ${activePage === "customers" ? "active" : ""}`} href="#" onClick={(e) => { e.preventDefault(); setActivePage("customers"); }}><Users size={19} /> Customers</a>
          <a
            className={`nav-item ${activePage === "reservations" ? "active" : ""}`}
            href="#"
            onClick={(e) => {
              e.preventDefault();
              setActivePage("reservations");
            }}
          >
            <CalendarDays size={19} /> Reservations
          </a>
          <a className={`nav-item ${activePage === "orders" ? "active" : ""}`} href="#" onClick={(e) => { e.preventDefault(); setActivePage("orders"); }}><ShoppingBag size={19} /> Orders</a>
          <a className={`nav-item ${activePage === "menu" ? "active" : ""}`} href="#" onClick={(e) => { e.preventDefault(); setActivePage("menu"); }}><Utensils size={19} /> Menu</a>
        </div>

        <div className="sidebar-bottom">
          <a className="nav-item" href="#"><Settings size={19} /> Settings</a>
          <div className="profile">
            <div className="avatar">RM</div>
            <div className="profile-info">
              <strong>Restaurant Manager</strong>
              <span>Administrator</span>
            </div>
            <MoreHorizontal size={20} />
          </div>
        </div>
      </aside>

      <main className="main-content">
        {activePage === "dashboard" ? (
          <>
        <header className="topbar">
          <div>
            <h1>Dashboard</h1>
            <p>Welcome back! Here's what's happening today.</p>
          </div>
          <div className="topbar-actions">
            <div className="search-box">
              <Search size={17} />
              <input placeholder="Search anything..." />
            </div>
            <button className="icon-button"><Bell size={19} /></button>
            <div className="top-avatar">RM</div>
          </div>
        </header>

        <section className="welcome-row">
          <div>
            <h2>Good morning! 👋</h2>
            <p>Here's your restaurant's overview for today.</p>
          </div>
          <button className="primary-button"><Plus size={18} /> New Order</button>
        </section>

        {dashboardError && (
          <p style={{ color: "red" }}>Dashboard API: {dashboardError}</p>
        )}

        <section className="stats-grid">
          {stats.map((stat, index) => {
            const Icon = stat.icon;
            return (
              <div className="stat-card" key={stat.title}>
                <div className="stat-top">
                  <span>{stat.title}</span>
                  <div className={`stat-icon ${stat.color}`}><Icon size={20} /></div>
                </div>
                <h2>{liveValues[index]}</h2>
                <div className="stat-change">
                  <TrendingUp size={15} />
                  <strong>{stat.change}</strong>
                  <span>vs last week</span>
                </div>
              </div>
            );
          })}
        </section>

        <section className="content-grid">
          <div className="panel orders-panel">
            <div className="panel-header">
              <div>
                <h3>Recent Orders</h3>
                <p>Latest customer orders</p>
              </div>
              <button className="text-button">View all</button>
            </div>

            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>ORDER ID</th>
                    <th>CUSTOMER</th>
                    <th>ITEMS</th>
                    <th>AMOUNT</th>
                    <th>STATUS</th>
                    <th>TIME</th>
                  </tr>
                </thead>
                <tbody>
                  {orders.map((order) => (
                    <tr key={order.id}>
                      <td className="order-id">{order.id}</td>
                      <td>{order.customer}</td>
                      <td className="muted-cell">{order.items}</td>
                      <td className="amount">{order.amount}</td>
                      <td>
                        <span className={`status ${order.status.toLowerCase()}`}>
                          {order.status}
                        </span>
                      </td>
                      <td className="muted-cell">{order.time}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="panel activity-panel">
            <div className="panel-header">
              <div>
                <h3>Today's Overview</h3>
                <p>Live operational snapshot</p>
              </div>
            </div>

            <div className="activity-item">
              <div className="activity-icon orange"><Clock size={19} /></div>
              <div><strong>Pending Orders</strong><span>Waiting for preparation</span></div>
              <b>12</b>
            </div>
            <div className="activity-item">
              <div className="activity-icon blue"><ShoppingBag size={19} /></div>
              <div><strong>Preparing Orders</strong><span>Currently in kitchen</span></div>
              <b>18</b>
            </div>
            <div className="activity-item">
              <div className="activity-icon green"><CheckCircle size={19} /></div>
              <div><strong>Completed Orders</strong><span>Successfully served</span></div>
              <b>56</b>
            </div>

            <div className="overview-footer">
              <span>Restaurant activity</span>
              <strong>Updated just now</strong>
            </div>
          </div>
        </section>

        <footer className="footer">
          TableFlow CRM <span>•</span> Restaurant management made simple
        </footer>
          </>
        ) : activePage === "customers" ? (
          <Customers />
        ) : activePage === "reservations" ? (
          <Reservations />
        ) : activePage === "orders" ? (
          <Orders />
        ) : activePage === "menu" ? (
          <Menu />
        ) : null}
      </main>
    </div>
  );
}

export default App;

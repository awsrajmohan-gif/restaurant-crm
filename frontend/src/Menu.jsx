import { useEffect, useState } from "react";
import { apiRequest } from "./api";

function Menu() {
  const [menuItems, setMenuItems] = useState([]);
  const [categories, setCategories] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadMenu() {
      try {
        const [itemsData, categoriesData] = await Promise.all([
          apiRequest("/menu-items/"),
          apiRequest("/categories/"),
        ]);

        setMenuItems(itemsData.results || itemsData);
        setCategories(categoriesData.results || categoriesData);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    loadMenu();
  }, []);

  const filteredItems =
    selectedCategory === "all"
      ? menuItems
      : menuItems.filter(
          (item) => String(item.category) === selectedCategory
        );

  return (
    <div className="customers-page">
      <div className="customers-heading">
        <div>
          <h1>Menu</h1>
          <p>View restaurant menu items and availability</p>
        </div>
      </div>

      {error && <p className="form-error">{error}</p>}

      <section className="menu-toolbar">
        <div>
          <strong>{filteredItems.length}</strong>
          <span> Menu Items</span>
        </div>

        <select
          value={selectedCategory}
          onChange={(e) => setSelectedCategory(e.target.value)}
        >
          <option value="all">All Categories</option>
          {categories.map((category) => (
            <option key={category.id} value={String(category.id)}>
              {category.name}
            </option>
          ))}
        </select>
      </section>

      <section className="menu-grid">
        {loading ? (
          <p>Loading menu...</p>
        ) : filteredItems.length === 0 ? (
          <p>No menu items found.</p>
        ) : (
          filteredItems.map((item) => (
            <article className="menu-card" key={item.id}>
              {item.image_url ? (
                <img src={item.image_url} alt={item.name} />
              ) : (
                <div className="menu-image-placeholder">🍽️</div>
              )}

              <div className="menu-card-content">
                <span className="menu-category">
                  {item.category_name || "Uncategorized"}
                </span>

                <h3>{item.name}</h3>
                <p>{item.description || "No description available"}</p>

                <div className="menu-card-footer">
                  <strong>₹{Number(item.price).toFixed(2)}</strong>
                  <span className={item.is_available ? "menu-available" : "menu-unavailable"}>
                    {item.is_available ? "Available" : "Unavailable"}
                  </span>
                </div>
              </div>
            </article>
          ))
        )}
      </section>
    </div>
  );
}

export default Menu;

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function CartPage() {
  const { API_BASE, updateCartCount, apiFetch } = useAuth();
  const [items, setItems] = useState([]);

  const loadCart = async () => {
    const res = await apiFetch("/api/cart");
    const data = await res.json();
    setItems(data.items || []);
    updateCartCount(data.cart_count || 0);
  };

  useEffect(() => {
    loadCart();
  }, [API_BASE]);

  const removeItem = async (breed) => {
    const res = await apiFetch("/remove_from_cart", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ breed }),
    });
    const data = await res.json();
    if (data.success) {
      await loadCart();
    }
  };

  const clearCart = async () => {
    const ok = window.confirm("Clear cart?");
    if (!ok) return;

    const res = await apiFetch("/clear_cart", {
      method: "POST",
    });
    const data = await res.json();
    if (data.success) {
      setItems([]);
      updateCartCount(0);
    }
  };

  return (
    <div className="container">
      <div className="simple-card">
        <h1>Your Cart</h1>
        <div>
          {items.length > 0 ? (
            items.map((it, idx) => (
              <div className="item" key={`${it.breed}-${idx}`}>
                <img src={`${API_BASE}/static/placeholder_dog.svg`} alt={it.breed} />
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 700 }}>{it.breed}</div>
                  <div style={{ color: "#10b981" }}>{it.price || "Contact for price"}</div>
                </div>
                <button className="btn btn-buy" onClick={() => removeItem(it.breed)}>
                  Remove
                </button>
              </div>
            ))
          ) : (
            <p>Your cart is empty.</p>
          )}
        </div>

        <div style={{ marginTop: 18, display: "flex", gap: 16, alignItems: "center" }}>
          <button className="btn btn-add" style={{ maxWidth: 160 }} onClick={clearCart}>Clear Cart</button>
          <Link to="/" className="btn btn-buy" style={{ marginLeft: "auto", maxWidth: 180, textAlign: "center" }}>
            Continue shopping
          </Link>
          <button className="btn btn-add" style={{ maxWidth: 200 }}>Proceed to Checkout</button>
        </div>
      </div>
    </div>
  );
}

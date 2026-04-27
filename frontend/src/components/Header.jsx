import { Link, useNavigate } from "react-router-dom";
import { useEffect, useRef, useState } from "react";
import { useAuth } from "../context/AuthContext";

export default function Header() {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const profileRef = useRef(null);

  const username = user?.username || "User";
  const fullName = user?.full_name || username;
  const email = user?.email || `${username}@example.com`;
  const cartCount = user?.cart_count || 0;

  const onLogout = async () => {
    setOpen(false);
    await logout();
    navigate("/login", { replace: true });
  };

  useEffect(() => {
    const handlePointerDown = (event) => {
      if (profileRef.current && !profileRef.current.contains(event.target)) {
        setOpen(false);
      }
    };

    const handleEscape = (event) => {
      if (event.key === "Escape") {
        setOpen(false);
      }
    };

    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleEscape);

    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleEscape);
    };
  }, []);

  return (
    <div className="header">
      <div className="header-content">
        <Link to="/" className="logo">
          <span className="logo-icon">🐾</span>
          <span>PawFinder</span>
        </Link>

        <ul className="nav-links">
          <li>
            <Link to="/">Home</Link>
          </li>
          <li>
            <Link to="/predict">Predict</Link>
          </li>
          <li>
            <Link to="/chat">Chat</Link>
          </li>
          <li>
            <Link to="/marketplace">Marketplace</Link>
          </li>
          <li>
            <Link to="/about">About</Link>
          </li>
          <li>
            <Link to="/contact">Contact</Link>
          </li>
        </ul>

        <div className="header-right">
          <Link to="/cart" className="cart-icon" title="Cart">
            🛒
            <span className="cart-badge" id="cartCount">
              {cartCount}
            </span>
          </Link>

          <div
            ref={profileRef}
            className="user-profile"
            tabIndex={0}
            role="button"
            aria-haspopup="true"
            aria-expanded={open}
            onClick={() => setOpen((prev) => !prev)}
          >
            <div className="profile-avatar">{username.charAt(0).toUpperCase()}</div>
            <span className="profile-name">{username}</span>

            <div className={`profile-dropdown ${open ? "show" : ""}`}>
              <div className="dropdown-header">
                <div className="dropdown-name">{fullName}</div>
                <div className="dropdown-email">{email}</div>
              </div>
              <ul className="dropdown-list">
                <li>
                  <Link to="/profile" onClick={() => setOpen(false)}>
                    View Profile
                  </Link>
                </li>
                <li>
                  <Link to="/edit-profile" onClick={() => setOpen(false)}>
                    Edit Profile
                  </Link>
                </li>
                <li>
                  <Link to="/orders" onClick={() => setOpen(false)}>
                    Orders
                  </Link>
                </li>
                <li>
                  <Link to="/history" onClick={() => setOpen(false)}>
                    History
                  </Link>
                </li>
                <li>
                  <Link to="/cart" onClick={() => setOpen(false)}>
                    Cart <span className="cart-count">{cartCount}</span>
                  </Link>
                </li>
              </ul>
              <div className="dropdown-footer">
                <button type="button" className="dropdown-link" onClick={onLogout}>
                  Sign out
                </button>
                <button type="button" className="dropdown-link danger" disabled>
                  Delete account
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

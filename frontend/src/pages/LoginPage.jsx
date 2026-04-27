import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function LoginPage() {
  const navigate = useNavigate();
  const { login, register } = useAuth();
  const [active, setActive] = useState("login");
  const [loginError, setLoginError] = useState("");
  const [loginSuccess, setLoginSuccess] = useState("");
  const [registerError, setRegisterError] = useState("");
  const [registerSuccess, setRegisterSuccess] = useState("");
  const [loginLoading, setLoginLoading] = useState(false);
  const [registerLoading, setRegisterLoading] = useState(false);

  const handleLogin = async (e) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setLoginError("");
    setLoginSuccess("");
    setLoginLoading(true);

    try {
      await login(form.get("username"), form.get("password"));
      setLoginSuccess("Login successful! Redirecting...");
      setTimeout(() => navigate("/"), 700);
    } catch (error) {
      setLoginError(error.message || "Login failed. Please try again.");
    } finally {
      setLoginLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);

    const payload = {
      username: form.get("username"),
      email: form.get("email"),
      full_name: form.get("full_name"),
      password: form.get("password"),
      confirm_password: form.get("confirm_password"),
    };

    setRegisterError("");
    setRegisterSuccess("");

    if (payload.password !== payload.confirm_password) {
      setRegisterError("Passwords do not match!");
      return;
    }

    if ((payload.password || "").length < 6) {
      setRegisterError("Password must be at least 6 characters long!");
      return;
    }

    setRegisterLoading(true);

    try {
      await register(payload);
      setRegisterSuccess("Account created successfully! You can now sign in.");
      setTimeout(() => setActive("login"), 1200);
    } catch (error) {
      setRegisterError(error.message || "Registration failed. Please try again.");
    } finally {
      setRegisterLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="shapes">
        <div className="shape" />
        <div className="shape" />
        <div className="shape" />
        <div className="shape" />
      </div>

      <div className="login-orbit login-orbit-1" />
      <div className="login-orbit login-orbit-2" />

      <div className="login-container">
        <div className="login-left">
          <div className="brand-content">
            <div className="brand-chip">AI Dog App</div>
            <div className="brand-logo">🐾</div>
            <h1 className="brand-title">PawFinder</h1>
            <p className="brand-subtitle">
              Discover, identify, and care for every dog with a polished AI-powered experience built for modern pet lovers.
            </p>

            <div className="hero-stats">
              <div className="hero-stat">
                <strong>120+</strong>
                <span>Breeds</span>
              </div>
              <div className="hero-stat">
                <strong>24/7</strong>
                <span>Support</span>
              </div>
              <div className="hero-stat">
                <strong>AI</strong>
                <span>Driven</span>
              </div>
            </div>

            <div className="login-preview-card">
              <div className="preview-row">
                <span>Breed scan</span>
                <strong>Fast &amp; accurate</strong>
              </div>
              <div className="preview-row">
                <span>Care tips</span>
                <strong>Instant recommendations</strong>
              </div>
              <div className="preview-row">
                <span>Marketplace</span>
                <strong>Favorites, ratings, buy now</strong>
              </div>
            </div>

            <div className="features-grid login-features-grid">
              <div className="feature-item login-feature-card">
                <div className="feature-icon">🔍</div>
                <div className="feature-text">
                  <strong>AI Breed Detection</strong>
                  <span>Instant, accurate identification from photos</span>
                </div>
              </div>
              <div className="feature-item login-feature-card">
                <div className="feature-icon">💬</div>
                <div className="feature-text">
                  <strong>Smart Assistant</strong>
                  <span>Ask questions about care, health, and training</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="login-right">
          <div className="auth-badge">Secure Login</div>
          <div className="welcome-header">
            <h2 className="welcome-title">Welcome back</h2>
            <p className="welcome-subtitle">
              Sign in to your PawFinder account or create a new one in seconds.
            </p>
          </div>

          <div className="form-toggle" data-active={active}>
            <button
              className={`toggle-btn ${active === "login" ? "active" : ""}`}
              onClick={() => setActive("login")}
              type="button"
            >
              Sign In
            </button>
            <button
              className={`toggle-btn ${active === "register" ? "active" : ""}`}
              onClick={() => setActive("register")}
              type="button"
            >
              Sign Up
            </button>
          </div>

          <form className={`auth-form ${active === "login" ? "active" : ""}`} onSubmit={handleLogin}>
            {loginError && <div className="alert alert-error">{loginError}</div>}
            {loginSuccess && <div className="alert alert-success">{loginSuccess}</div>}

            <div className="form-group">
              <label className="form-label">Username</label>
              <input className="form-input" name="username" placeholder="Enter your username" required />
            </div>
            <div className="form-group">
              <label className="form-label">Password</label>
              <input className="form-input" type="password" name="password" placeholder="Enter your password" required />
            </div>
            <button className="btn-primary" type="submit" disabled={loginLoading}>
              {loginLoading ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <form className={`auth-form ${active === "register" ? "active" : ""}`} onSubmit={handleRegister}>
            {registerError && <div className="alert alert-error">{registerError}</div>}
            {registerSuccess && <div className="alert alert-success">{registerSuccess}</div>}

            <div className="form-group">
              <label className="form-label">Username</label>
              <input className="form-input" name="username" placeholder="Choose a username" required />
            </div>
            <div className="form-group">
              <label className="form-label">Email</label>
              <input className="form-input" type="email" name="email" placeholder="your@email.com" required />
            </div>
            <div className="form-group">
              <label className="form-label">Full Name</label>
              <input className="form-input" name="full_name" placeholder="Your full name" required />
            </div>
            <div className="form-group">
              <label className="form-label">Password</label>
              <input className="form-input" type="password" name="password" placeholder="Create a password" required minLength={6} />
            </div>
            <div className="form-group">
              <label className="form-label">Confirm Password</label>
              <input className="form-input" type="password" name="confirm_password" placeholder="Confirm your password" required minLength={6} />
            </div>
            <button className="btn-primary" type="submit" disabled={registerLoading}>
              {registerLoading ? "Creating account..." : "Create Account"}
            </button>
          </form>

          <div className="divider"><span>Demo Credentials</span></div>
          <div className="demo-credentials">
            <div className="demo-title">Try these demo accounts:</div>
            <div className="demo-grid">
              <div className="demo-item"><strong>Admin</strong><span>admin / admin123</span></div>
              <div className="demo-item"><strong>User</strong><span>user / user123</span></div>
              <div className="demo-item"><strong>Demo</strong><span>demo / demo123</span></div>
            </div>
          </div>

          <div className="login-note">
            <strong>Tip:</strong> Use the Sign Up tab to create a profile, then you can browse predictions, chat, and the marketplace.
          </div>
        </div>
      </div>
    </div>
  );
}

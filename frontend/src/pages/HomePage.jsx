import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function HomePage() {
  const { API_BASE } = useAuth();

  return (
    <div className="main-container">
      <div className="hero-section">
        <div className="hero-content">
          <h1 className="hero-title">Welcome to PawFinder</h1>
          <p className="hero-subtitle">
            Your ultimate companion for dog breed identification, care tips, and
            everything canine. Discover, learn, and connect with the perfect dog
            information at your fingertips.
          </p>

          <div className="hero-features">
            <div className="feature-item">
              <div className="feature-icon">🔍</div>
              <h3>AI Breed Detection</h3>
              <p>
                Upload a photo and get instant, accurate breed identification with
                detailed information
              </p>
            </div>
            <div className="feature-item">
              <div className="feature-icon">💬</div>
              <h3>Smart Chat Assistant</h3>
              <p>
                Get personalized advice and answers to all your dog-related
                questions
              </p>
            </div>
            <div className="feature-item">
              <div className="feature-icon">🛒</div>
              <h3>Dog Marketplace</h3>
              <p>
                Find trusted products and services for your furry friend
              </p>
            </div>
          </div>

          <div className="hero-actions">
            <Link to="/predict" className="cta-btn primary">
              <span className="btn-icon">📷</span>
              Start Predicting
            </Link>
            <Link to="/chat" className="cta-btn secondary">
              <span className="btn-icon">💬</span>
              Ask Questions
            </Link>
          </div>
        </div>

        <div className="hero-visual">
          <div className="hero-image-container">
            <img
              src={`${API_BASE}/static/images/dog_background.jpg`}
              alt="Happy Dog"
              className="hero-dog-image"
            />
            <div className="image-overlay">
              <div className="overlay-text">Powered by AI</div>
            </div>
          </div>
        </div>
      </div>

      <div className="stats-section">
        <div className="stats-container">
          <div className="stat-item">
            <div className="stat-number">120+</div>
            <div className="stat-label">Dog Breeds</div>
          </div>
          <div className="stat-item">
            <div className="stat-number">99%</div>
            <div className="stat-label">Accuracy</div>
          </div>
          <div className="stat-item">
            <div className="stat-number">24/7</div>
            <div className="stat-label">AI Support</div>
          </div>
        </div>
      </div>
    </div>
  );
}

import { useAuth } from "../context/AuthContext";

export default function AboutPage() {
  const { API_BASE } = useAuth();
  const aboutHeroImage = "/images/about-owner-dog.jpg";

  return (
    <div className="main-container">
      <div className="page-header">
        <h1 className="page-title">About PawFinder</h1>
        <p className="page-subtitle">
          Learn more about our AI-powered dog breed classification project
        </p>
      </div>

      <div className="about-content">
        <div className="about-hero">
          <div className="about-image-container">
            <img
              src={aboutHeroImage}
              onError={(event) => {
                event.currentTarget.onerror = null;
                event.currentTarget.src = `${API_BASE}/static/images/dog_background.jpg`;
              }}
              alt="PawFinder Project"
              className="about-project-image"
            />
            <div className="image-caption">
              AI-Powered Dog Breed Classification System
            </div>
          </div>
          <div className="about-intro">
            <h2>Revolutionizing Dog Breed Identification</h2>
            <p>
              PawFinder is an advanced machine learning project that combines
              computer vision, deep learning, and web technologies to create an
              intelligent dog breed classification system. Our AI model can
              accurately identify 120 different dog breeds from uploaded images.
            </p>
          </div>
        </div>

        <div className="about-features">
          <div className="feature-section">
            <div className="feature-icon-large">🤖</div>
            <h3>Advanced AI Technology</h3>
            <p>
              Built using state-of-the-art deep learning models including ResNet50
              and TensorFlow, trained on thousands of dog images for accurate
              breed identification.
            </p>
          </div>

          <div className="feature-section">
            <div className="feature-icon-large">📊</div>
            <h3>High Accuracy Results</h3>
            <p>
              Our confidence calibration system ensures predictions above 70%
              accuracy, with detailed breed information and care tips for each
              identified breed.
            </p>
          </div>

          <div className="feature-section">
            <div className="feature-icon-large">🌐</div>
            <h3>Web-Based Interface</h3>
            <p>
              Modern web application with responsive design, drag-and-drop uploads,
              and real-time prediction results with beautiful visualizations.
            </p>
          </div>

          <div className="feature-section">
            <div className="feature-icon-large">💬</div>
            <h3>Interactive Chat System</h3>
            <p>
              Integrated chatbot powered by advanced language models to answer
              questions about dog breeds, care, and provide personalized
              recommendations.
            </p>
          </div>
        </div>

        <div className="project-details">
          <h2>Project Technical Details</h2>
          <div className="tech-grid">
            <div className="tech-item"><h4>Backend Framework</h4><p>Flask (Python)</p></div>
            <div className="tech-item"><h4>AI/ML Frameworks</h4><p>PyTorch, TensorFlow</p></div>
            <div className="tech-item"><h4>Frontend Technologies</h4><p>React, CSS3, JavaScript</p></div>
            <div className="tech-item"><h4>Image Processing</h4><p>OpenCV, PIL</p></div>
            <div className="tech-item"><h4>Database</h4><p>JSON-based breed information</p></div>
            <div className="tech-item"><h4>Deployment</h4><p>Docker, Local Development</p></div>
          </div>
        </div>

        <div className="mission-section">
          <h2>Our Mission</h2>
          <p>
            At PawFinder, we believe that technology should make pet ownership more
            informed and enjoyable. Our mission is to democratize access to
            accurate dog breed information, helping pet owners, breeders, and
            enthusiasts make better decisions about their furry companions.
          </p>
          <p>
            Whether you are trying to identify a mystery dog, learn about breed
            characteristics, or find care tips, PawFinder provides reliable,
            AI-powered insights to support your journey.
          </p>
        </div>
      </div>
    </div>
  );
}

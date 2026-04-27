import { useState } from "react";
import { useAuth } from "../context/AuthContext";

export default function ContactPage() {
  const { apiFetch } = useAuth();
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState(null);

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMessage(null);

    try {
      const formData = new FormData(e.currentTarget);
      const response = await apiFetch("/contact", {
        method: "POST",
        body: formData,
      });
      const data = await response.json();

      if (data.success) {
        setMessage({ type: "success", text: data.message });
        e.currentTarget.reset();
      } else {
        setMessage({ type: "error", text: data.message || "Failed to send message." });
      }
    } catch (error) {
      setMessage({ type: "error", text: "Failed to send message. Please try again." });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="main-container">
      <div className="page-header">
        <h1 className="page-title">Contact Us</h1>
        <p className="page-subtitle">Get in touch with us for questions, feedback, or support</p>
      </div>

      <div className="contact-content">
        <div className="contact-grid">
          <div className="contact-form-section">
            <div className="contact-card">
              <h2>Send us a Message</h2>
              <p>We would love to hear from you. Fill out the form below and we will get back to you as soon as possible.</p>

              <form className="contact-form" onSubmit={submit}>
                <div className="form-group"><label>Full Name</label><input name="name" required /></div>
                <div className="form-group"><label>Email Address</label><input name="email" type="email" required /></div>
                <div className="form-group">
                  <label>Subject</label>
                  <select name="subject" required>
                    <option value="">Select a subject</option>
                    <option value="general">General Inquiry</option>
                    <option value="technical">Technical Support</option>
                    <option value="feedback">Feedback</option>
                    <option value="partnership">Partnership</option>
                    <option value="other">Other</option>
                  </select>
                </div>
                <div className="form-group"><label>Message</label><textarea name="message" rows={6} required placeholder="Tell us how we can help you..." /></div>
                <button type="submit" className="submit-btn" disabled={loading}><span>{loading ? "Sending..." : "Send Message"}</span><span>📤</span></button>
              </form>
              {message && <div className={`message ${message.type}`}>{message.text}</div>}
            </div>
          </div>

          <div className="contact-info-section">
            <div className="contact-info-card">
              <h2>Get in Touch</h2>
              <div className="contact-info-item"><div className="info-icon">📧</div><div className="info-content"><h3>Email</h3><p>support@pawfinder.ai</p><p>business@pawfinder.ai</p></div></div>
              <div className="contact-info-item"><div className="info-icon">📍</div><div className="info-content"><h3>Address</h3><p>Infosys Campus<br/>Electronic City, Bangalore<br/>Karnataka, India</p></div></div>
              <div className="contact-info-item"><div className="info-icon">⏰</div><div className="info-content"><h3>Response Time</h3><p>We typically respond within<br/>24-48 hours during business days</p></div></div>
              <div className="contact-info-item"><div className="info-icon">🐾</div><div className="info-content"><h3>Follow Us</h3><div className="social-links"><a href="#" className="social-link">🐦 Twitter</a><a href="#" className="social-link">📘 Facebook</a><a href="#" className="social-link">📷 Instagram</a></div></div></div>
            </div>

            <div className="faq-preview">
              <h3>Frequently Asked Questions</h3>
              <div className="faq-item"><h4>How accurate is the breed identification?</h4><p>Our AI model achieves 70%+ confidence on most images with proper lighting and clear dog features.</p></div>
              <div className="faq-item"><h4>Can I upload multiple images?</h4><p>Currently, we process one image at a time for the best accuracy and user experience.</p></div>
              <div className="faq-item"><h4>Is my data secure?</h4><p>Yes, all uploaded images are processed securely and not stored permanently on our servers.</p></div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

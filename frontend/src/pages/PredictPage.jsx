import { useState } from "react";
import { useAuth } from "../context/AuthContext";

function formatField(value, fallback) {
  if (value === null || value === undefined || value === "") return fallback;

  if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }

  if (Array.isArray(value)) {
    return value.map((item) => (typeof item === "string" ? item : JSON.stringify(item))).join(", ");
  }

  if (typeof value === "object") {
    return Object.entries(value)
      .map(([key, val]) => {
        const normalizedKey = key.replace(/_/g, " ");
        if (Array.isArray(val)) {
          return `${normalizedKey}: ${val.join(", ")}`;
        }
        if (typeof val === "object" && val !== null) {
          return `${normalizedKey}: ${JSON.stringify(val)}`;
        }
        return `${normalizedKey}: ${String(val)}`;
      })
      .join(" | ");
  }

  return fallback;
}

function renderNestedValue(value) {
  if (value === null || value === undefined || value === "") {
    return null;
  }

  if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
    return <p className="detail-value">{String(value)}</p>;
  }

  if (Array.isArray(value)) {
    return (
      <ul className="detail-list">
        {value.map((item, index) => (
          <li key={`${index}-${typeof item === "object" ? "obj" : item}`}>
            {typeof item === "object" ? renderNestedValue(item) : String(item)}
          </li>
        ))}
      </ul>
    );
  }

  if (typeof value === "object") {
    return (
      <div className="detail-object">
        {Object.entries(value).map(([key, item]) => (
          <div className="detail-row" key={key}>
            <div className="detail-key">{key.replace(/_/g, " ")}</div>
            <div className="detail-item">{renderNestedValue(item)}</div>
          </div>
        ))}
      </div>
    );
  }

  return null;
}

export default function PredictPage() {
  const { API_BASE, apiFetch } = useAuth();
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState(null);
  const [dragOver, setDragOver] = useState(false);

  const onFile = (selected) => {
    if (!selected) return;
    setFile(selected);
    setPreview(URL.createObjectURL(selected));
  };

  const showErrorMessage = (message) => {
    setData({
      top_prediction: {
        breed: "Error",
        confidence: "Failed",
        overview: message,
        temperament: "Please try uploading a different image.",
        price_range: "",
        care_tips: "",
      },
      predictions: [],
    });
  };

  const analyze = async () => {
    if (!file) return;
    setLoading(true);

    try {
      const formData = new FormData();
      formData.append("image", file);

      const response = await apiFetch("/predict", {
        method: "POST",
        body: formData,
      });
      const result = await response.json();

      if (result.success) {
        const normalized = { ...result };
        if (normalized.result_image_url && normalized.result_image_url.startsWith("/")) {
          normalized.result_image_url = `${API_BASE}${normalized.result_image_url}`;
        }
        setData(normalized);
      } else {
        showErrorMessage(result.error || "Failed to process image");
      }
    } catch (error) {
      console.error(error);
      showErrorMessage("Error uploading image. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const topPrediction = data?.top_prediction;
  const topDetails = topPrediction?.details || {};

  return (
    <div className="main-container">
      <div className="page-header">
        <h1 className="page-title">Dog Breed Prediction</h1>
        <p className="page-subtitle">
          Upload a photo of your dog and let our AI identify the breed with
          detailed information
        </p>
      </div>

      <div className="upload-section">
        <div className="upload-card">
          {!preview ? (
            <div
              className={`upload-area ${dragOver ? "dragover" : ""}`}
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(true);
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragOver(false);
                onFile(e.dataTransfer.files?.[0]);
              }}
            >
              <div className="upload-icon">📷</div>
              <h3>Upload Dog Image</h3>
              <p>Drag &amp; drop or click to select an image</p>
              <input
                type="file"
                id="imageInput"
                accept="image/*"
                style={{ display: "none" }}
                onChange={(e) => onFile(e.target.files?.[0])}
              />
              <button className="upload-btn" onClick={() => document.getElementById("imageInput").click()}>
                Choose Image
              </button>
            </div>
          ) : (
            <div className="preview-area">
              <img src={preview} alt="preview" />
              <div>
                <button className="analyze-btn" onClick={analyze}>
                  Analyze Image
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      <div className={`loading ${loading ? "show" : ""}`}>
        <div className="spinner" />
        <p className="loading-text">Analyzing your dog's image...</p>
      </div>

      <div className={`results-section ${topPrediction ? "show" : ""}`}>
        {topPrediction && (
          <div className="prediction-result">
            <div className="result-header">
              <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
                <img
                  src={data.result_image_url || preview || `${API_BASE}/static/placeholder_dog.svg`}
                  alt="uploaded"
                  style={{
                    height: 72,
                    width: 72,
                    borderRadius: 10,
                    objectFit: "cover",
                    boxShadow: "0 6px 18px rgba(2,6,23,0.08)",
                  }}
                />
                <div>
                  <div className="result-breed-name">{topPrediction.breed}</div>
                  <div className="result-confidence">🔍 Confidence: {topPrediction.confidence}</div>
                </div>
              </div>
            </div>

            <div className="breed-info-container">
              <div className="info-section"><div className="info-icon">ℹ️</div><div className="info-content"><h3>Description</h3><p>{formatField(topPrediction.overview, "No description available")}</p></div></div>
              <div className="info-section"><div className="info-icon">❤️</div><div className="info-content"><h3>Temperament</h3><p>{formatField(topPrediction.temperament, "Information not available")}</p></div></div>
              <div className="info-section"><div className="info-icon">💰</div><div className="info-content"><h3>Average Price</h3><p>{formatField(topPrediction.price_range, "Price range not available")}</p></div></div>
              <div className="info-section"><div className="info-icon">💡</div><div className="info-content"><h3>Care Tips</h3><p>{formatField(topPrediction.care_tips, "Care information not available")}</p></div></div>
            </div>

            {Object.keys(topDetails).length > 0 && (
              <div style={{ padding: "0 30px 30px" }}>
                <h3 style={{ marginTop: 10, marginBottom: 20, color: "#374151", fontWeight: 600, borderTop: "1px solid #e5e7eb", paddingTop: 24 }}>
                  Full Breed Details
                </h3>

                <div className="breed-details-grid">
                  {Object.entries(topDetails).map(([key, value]) => (
                    <div className="breed-detail-card" key={key}>
                      <h4>{key.replace(/_/g, " ")}</h4>
                      {renderNestedValue(value) || <p className="detail-value">Not available</p>}
                    </div>
                  ))}
                </div>
              </div>
            )}

            <h3 style={{ marginTop: 40, marginBottom: 20, color: "#374151", fontWeight: 600, borderTop: "1px solid #e5e7eb", paddingTop: 30, paddingLeft: 30 }}>
              Top Predictions:
            </h3>
            <ul className="prediction-list">
              {(data.predictions || []).map((pred, index) => {
                const confidence = parseInt(pred.confidence, 10) || 0;
                return (
                  <li className="prediction-item" key={`${pred.breed}-${index}`}>
                    <span className="breed-label">{index + 1}. {pred.breed}</span>
                    <div className="confidence-bar"><div className="confidence-fill" style={{ width: `${confidence}%` }} /></div>
                    <span className="confidence-value">{pred.confidence}</span>
                  </li>
                );
              })}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}

import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function EditProfilePage() {
  const navigate = useNavigate();
  const { apiFetch, checkSession } = useAuth();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    const loadProfile = async () => {
      const res = await apiFetch("/api/profile");
      const data = await res.json();
      setFullName(data.full_name || "");
      setEmail(data.email || "");
    };
    loadProfile();
  }, [apiFetch]);

  const onSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await apiFetch("/api/profile", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ full_name: fullName, email }),
      });
      await checkSession();
      navigate("/profile");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="simple-card">
      <h1>Edit Profile</h1>
      <form onSubmit={onSubmit}>
        <div className="form-group">
          <label>Full name</label>
          <input value={fullName} onChange={(e) => setFullName(e.target.value)} />
        </div>
        <div className="form-group">
          <label>Email</label>
          <input value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div style={{ marginTop: 16 }}>
          <button className="upload-btn" type="submit" disabled={saving}>
            {saving ? "Saving..." : "Save"}
          </button>
          <button type="button" className="btn btn-buy" style={{ marginLeft: 12 }} onClick={() => navigate("/profile")}>
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
}

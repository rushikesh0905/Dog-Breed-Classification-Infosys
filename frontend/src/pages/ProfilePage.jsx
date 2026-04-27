import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function ProfilePage() {
  const { apiFetch } = useAuth();
  const [profile, setProfile] = useState(null);

  useEffect(() => {
    const loadProfile = async () => {
      const res = await apiFetch("/api/profile");
      const data = await res.json();
      setProfile(data);
    };
    loadProfile();
  }, [apiFetch]);

  return (
    <div className="simple-card">
      <h1>Profile</h1>
      <p><strong>Username:</strong> {profile?.username || "-"}</p>
      <p><strong>Full name:</strong> {profile?.full_name || "N/A"}</p>
      <p><strong>Email:</strong> {profile?.email || "N/A"}</p>
      <p><Link to="/edit-profile">Edit profile</Link></p>
    </div>
  );
}

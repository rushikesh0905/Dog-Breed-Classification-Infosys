import { Link } from "react-router-dom";

export default function HistoryPage() {
  return (
    <div className="simple-card">
      <h1>History</h1>
      <p>No history available in demo.</p>
      <p>
        <Link to="/">Back to home</Link>
      </p>
    </div>
  );
}

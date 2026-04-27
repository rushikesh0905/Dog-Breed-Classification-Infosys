import { Link } from "react-router-dom";

export default function OrdersPage() {
  return (
    <div className="simple-card">
      <h1>Orders</h1>
      <p>No orders in this demo.</p>
      <p>
        <Link to="/">Back to home</Link>
      </p>
    </div>
  );
}

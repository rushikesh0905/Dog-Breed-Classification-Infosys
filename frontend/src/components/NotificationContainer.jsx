import { useEffect, useState } from "react";

export function notify(message, type = "info") {
  window.dispatchEvent(
    new CustomEvent("pawfinder:notify", { detail: { message, type } })
  );
}

export default function NotificationContainer() {
  const [notifications, setNotifications] = useState([]);

  const addNotification = (message, type = "info") => {
    const id = `${Date.now()}-${Math.random()}`;
    const item = { id, message, type };
    setNotifications((prev) => [...prev, item]);

    setTimeout(() => {
      setNotifications((prev) => prev.filter((n) => n.id !== id));
    }, 5000);
  };

  useEffect(() => {
    const handler = (event) => {
      const { message, type } = event.detail || {};
      if (message) addNotification(message, type);
    };

    window.addEventListener("pawfinder:notify", handler);
    window.showNotification = addNotification;

    return () => {
      window.removeEventListener("pawfinder:notify", handler);
      delete window.showNotification;
    };
  }, []);

  return (
    <div className="notification-container" id="notificationContainer">
      {notifications.map((notification) => (
        <div
          key={notification.id}
          className={`notification ${notification.type} show`}
          role="alert"
        >
          <span
            className="notification-close"
            onClick={() =>
              setNotifications((prev) =>
                prev.filter((n) => n.id !== notification.id)
              )
            }
          >
            x
          </span>
          <div className="notification-message">{notification.message}</div>
        </div>
      ))}
    </div>
  );
}

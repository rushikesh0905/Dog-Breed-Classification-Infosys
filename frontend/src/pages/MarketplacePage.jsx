import { useEffect, useMemo, useState } from "react";
import { notify } from "../components/NotificationContainer";
import { useAuth } from "../context/AuthContext";

const FALLBACK_CATALOG = [
  {
    breed: "Golden Retriever",
    price: "$950",
    age: "8 months",
    breed_type: "Family Companion",
    rating: 4.9,
    reviews: 184,
    image_url:
      "https://imgs.search.brave.com/wu8igI-F8k5_2Rw5wYqdVL99wOMa1lqnL1pXHIsSZcU/rs:fit:500:0:1:0/g:ce/aHR0cHM6Ly9jZG4u/cGl4YWJheS5jb20v/cGhvdG8vMjAyMi8w/Mi8xNy8yMC8zNy9k/b2ctNzAxOTQxOF82/NDAuanBn",
    short_note: "Friendly, patient, and great with children.",
    description:
      "Golden Retrievers are affectionate, intelligent dogs that thrive in active homes and love being part of family life.",
    temperament: ["Friendly", "Loyal", "Outgoing", "Patient"],
    care: ["Daily exercise", "Regular brushing", "Positive training"],
    highlights: ["Excellent with kids", "Easy to train", "Loves water"],
    origin: "Scotland",
    availability: "Available now",
    color: "Golden",
  },
  {
    breed: "Labrador Retriever",
    price: "$890",
    age: "10 months",
    breed_type: "Active Companion",
    rating: 4.8,
    reviews: 241,
    image_url:
      "https://imgs.search.brave.com/74oJG365P8PYHRH4duh2fqkIZVROdBDsbjmzWIdFxaE/rs:fit:500:0:1:0/g:ce/aHR0cHM6Ly90My5m/dGNkbi5uZXQvanBn/LzE5LzI0LzEyLzU4/LzM2MF9GXzE5MjQx/MjU4OTFfMFZHQk1B/cmNCbzdmTmhvRU9W/SXQ2RXNxUTRuWE9Y/QTIuanBn",
    short_note: "Outgoing, energetic and highly trainable.",
    description:
      "Labradors are versatile family dogs known for their intelligence, enthusiasm, and love for outdoor adventures.",
    temperament: ["Gentle", "Energetic", "Smart", "Sociable"],
    care: ["Long walks", "Fetch games", "Routine grooming"],
    highlights: ["Great for active families", "Highly trainable", "Friendly nature"],
    origin: "Newfoundland",
    availability: "Limited stock",
    color: "Yellow / Black / Chocolate",
  },
  {
    breed: "Shiba Inu",
    price: "$780",
    age: "6 months",
    breed_type: "Toy Breed",
    rating: 4.7,
    reviews: 156,
    image_url:
      "https://imgs.search.brave.com/GqzlC3atthGE6xeWPPMEcBm6XIG0Nv78gqpWhRu73W0/rs:fit:500:0:1:0/g:ce/aHR0cHM6Ly9wZXQt/aGVhbHRoLWNvbnRl/bnQtbWVkaWEuY2hl/d3kuY29tL3dwLWNv/bnRlbnQvdXBsb2Fk/cy8yMDI1LzA5LzA0/MDk0MTA3L2luZGVw/ZW5kZW50LWRvZy1i/cmVlZHMtc2hpYmEt/aW51LmpwZw",
    short_note: "Alert, agile, and famously fox-like in appearance.",
    description:
      "Shiba Inus are spirited, independent dogs with cat-like cleanliness and a confident personality.",
    temperament: ["Alert", "Independent", "Agile", "Confident"],
    care: ["Daily walks", "Consistent training", "Moderate brushing"],
    highlights: ["Distinctive look", "Clean habits", "Strong personality"],
    origin: "Japan",
    availability: "Available now",
    color: "White / Gold / Brindle",
  },
  {
    breed: "Pomeranian",
    price: "$1100",
    age: "5 months",
    breed_type: "Toy Breed",
    rating: 4.8,
    reviews: 132,
    image_url:
      "https://imgs.search.brave.com/7Ow9Gv-H5yfbSszXoCK8oARUaIkFf3cX-w7fMLsFRIY/rs:fit:860:0:0:0/g:ce/aHR0cHM6Ly91cGxv/YWQud2lraW1lZGlh/Lm9yZy93aWtpcGVk/aWEvY29tbW9ucy90/aHVtYi9jL2NhL1Bv/bWVyYW5pYW4uSlBH/LzUxMnB4LVBvbWVy/YW5pYW4uSlBH",
    short_note: "Fluffy, lively, and full of personality.",
    description:
      "Pomeranians are bright, confident little dogs with a big-dog attitude wrapped in a compact, fluffy frame.",
    temperament: ["Curious", "Spirited", "Friendly", "Alert"],
    care: ["Regular brushing", "Indoor play", "Attention and socialization"],
    highlights: ["Highly photogenic", "Great watchdog", "Portable size"],
    origin: "Germany / Poland",
    availability: "Premium choice",
    color: "Orange / Cream / Black",
  },
  {
    breed: "German Shepherd",
    price: "$1300",
    age: "9 months",
    breed_type: "Working Breed",
    rating: 4.9,
    reviews: 203,
    image_url:
      "https://imgs.search.brave.com/re4uuwYfxWI8wI-lRC4N9YmsiV_B5zTFXDyDE-AJewQ/rs:fit:500:0:1:0/g:ce/aHR0cHM6Ly93b3Js/ZGFuaW1hbGZvdW5k/YXRpb24ub3JnL3dw/LWNvbnRlbnQvdXBs/b2Fkcy8yMDI0LzAy/L2dlcm1hbi1zaGVw/aGVyZC1jYXJlLTEw/MjR4Njg1LmpwZw",
    short_note: "Confident, loyal, and highly intelligent.",
    description:
      "German Shepherds are powerful working dogs that excel in training, protection, and active family environments.",
    temperament: ["Loyal", "Courageous", "Smart", "Protective"],
    care: ["Mental stimulation", "Daily exercise", "Structured training"],
    highlights: ["Top working breed", "Excellent protection", "Very trainable"],
    origin: "Germany",
    availability: "Limited stock",
    color: "Black / Tan / Sable",
  },
  {
    breed: "Boxer",
    price: "$1180",
    age: "7 months",
    breed_type: "Hypoallergenic",
    rating: 4.9,
    reviews: 167,
    image_url:
      "https://imgs.search.brave.com/68AppW8EM4IQ6xgoqHCoN1PB8P4FvE8wu6OPup69yZ8/rs:fit:500:0:1:0/g:ce/aHR0cHM6Ly93d3cu/ZG9nYnJlZWRzbGlz/dC5pbmZvL3VwbG9h/ZHMvZG9nLXBpY3R1/cmVzL2JveGVyLTEu/anBn",
    short_note: "Playful, energetic, and loyal family protector.",
    description:
      "Boxers are muscular and affectionate dogs that thrive on activity and close family interaction.",
    temperament: ["Energetic", "Loyal", "Affectionate", "Protective"],
    care: ["Daily exercise", "Short coat care", "Structured play"],
    highlights: ["Great family dog", "Protective instincts", "Athletic build"],
    origin: "Germany",
    availability: "Available now",
    color: "White / Black / Apricot",
  },
];

function resolveImageSrc(imageUrl, API_BASE) {
  if (!imageUrl) return `${API_BASE}/static/placeholder_dog.svg`;
  if (imageUrl.startsWith("http")) return imageUrl;
  if (imageUrl.startsWith("/dogs/")) return imageUrl;
  if (imageUrl.startsWith("/static/")) return `${API_BASE}${imageUrl}`;
  return imageUrl;
}

function Stars({ rating }) {
  const fullStars = Math.floor(rating);
  const hasHalf = rating - fullStars >= 0.5;

  return (
    <div className="rating-row" aria-label={`Rated ${rating} out of 5`}>
      {Array.from({ length: 5 }).map((_, index) => {
        const filled = index < fullStars || (index === fullStars && hasHalf);
        return (
          <span key={index} className={filled ? "star filled" : "star"}>
            ★
          </span>
        );
      })}
      <span className="rating-score">{rating.toFixed(1)}</span>
    </div>
  );
}

export default function MarketplacePage() {
  const { API_BASE, updateCartCount, apiFetch } = useAuth();
  const [items, setItems] = useState([]);
  const [favorites, setFavorites] = useState({});
  const [selectedItem, setSelectedItem] = useState(null);
  const [loadingAction, setLoadingAction] = useState("");

  const catalog = useMemo(() => {
    const backendItems = items.length > 0 ? items : [];
    const merged = FALLBACK_CATALOG.map((fallback) => {
      const backendMatch = backendItems.find((entry) => entry.breed?.toLowerCase() === fallback.breed.toLowerCase());
      return backendMatch ? { ...fallback, ...backendMatch } : fallback;
    });

    if (backendItems.length > 0) {
      return [
        ...merged,
        ...backendItems.filter((entry) => !merged.some((item) => item.breed?.toLowerCase() === entry.breed?.toLowerCase())),
      ];
    }

    return merged;
  }, [items]);

  useEffect(() => {
    const loadItems = async () => {
      try {
        const res = await apiFetch("/marketplace_items");
        const data = await res.json();
        setItems(data.items || []);
      } catch (error) {
        console.error("marketplace load error", error);
      }
    };

    loadItems();
  }, [apiFetch]);

  const postAddToCart = async (breed, price) => {
    const res = await apiFetch("/add_to_cart", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ breed, price }),
    });
    return res.json();
  };

  const toggleFavorite = (breed) => {
    setFavorites((prev) => ({ ...prev, [breed]: !prev[breed] }));
    notify(favorites[breed] ? `${breed} removed from favorites` : `${breed} added to favorites`, "info");
  };

  const handleBuy = async (item) => {
    setLoadingAction(item.breed);
    try {
      const data = await postAddToCart(item.breed, item.price);
      if (data.success) {
        updateCartCount(data.cart_count);
        setSelectedItem(item);
        notify(`Added ${item.breed} to cart!`, "success");
      } else {
        notify("Could not proceed to buy. Please log in.", "error");
      }
    } finally {
      setLoadingAction("");
    }
  };

  return (
    <div className="container marketplace-page">
      <header className="page-head marketplace-head">
        <div>
          <p className="eyebrow">Premium Dog Marketplace</p>
          <h1>Dog Marketplace</h1>
          <p>Curated dog listings with ratings, favorites, and full buy details.</p>
        </div>
      </header>

      <div className="grid marketplace-grid">
        {catalog.map((item, index) => {
          const isFavorite = Boolean(favorites[item.breed]);

          return (
            <div className="card marketplace-card" key={`${item.breed}-${index}`} aria-label={`${item.breed} card`}>
              <div className="card-thumb marketplace-thumb">
                <img src={resolveImageSrc(item.image_url, API_BASE)} alt={item.breed} />
                <button
                  className={`favorite-btn ${isFavorite ? "active" : ""}`}
                  onClick={() => toggleFavorite(item.breed)}
                  aria-label={`Toggle favorite for ${item.breed}`}
                >
                  {isFavorite ? "♥" : "♡"}
                </button>
                <div className="pill-available">{item.availability || "Available"}</div>
              </div>

              <div className="card-body marketplace-body">
                <div>
                  <div className="marketplace-topline">
                    <h3 className="card-title">{item.breed}</h3>
                    <div className="marketplace-price">{item.price_display || item.price || "Contact for price"}</div>
                  </div>
                  <Stars rating={item.rating || 4.8} />
                  <div className="small-tags marketplace-tags">
                    <div className="tag">{item.age || "6 months"}</div>
                    <div className="tag">{item.breed_type || "Pure Breed"}</div>
                    <div className="tag">{item.origin || "Unknown origin"}</div>
                  </div>
                  <p className="desc">{item.short_note || item.overview || "No description available"}</p>
                </div>

                <div className="marketplace-footer">
                  <div className="meta-line">{item.reviews || 120} reviews</div>
                  <div className="card-actions marketplace-actions">
                    <button className="btn btn-add" onClick={() => setSelectedItem(item)}>
                      View Details
                    </button>
                    <button className="btn btn-buy" onClick={() => handleBuy(item)} disabled={loadingAction === item.breed}>
                      {loadingAction === item.breed ? "Processing..." : "Buy Now"}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {selectedItem && (
        <div className="modal-backdrop" onClick={() => setSelectedItem(null)}>
          <div className="dog-modal" onClick={(e) => e.stopPropagation()}>
            <button className="modal-close" onClick={() => setSelectedItem(null)}>
              ×
            </button>

            <div className="modal-hero">
              <img src={resolveImageSrc(selectedItem.image_url, API_BASE)} alt={selectedItem.breed} />
              <div>
                <p className="eyebrow">{selectedItem.breed_type || "Dog Profile"}</p>
                <h2>{selectedItem.breed}</h2>
                <Stars rating={selectedItem.rating || 4.8} />
                <div className="marketplace-price modal-price">{selectedItem.price || selectedItem.price_display || "Contact for price"}</div>
                <p className="modal-note">{selectedItem.description}</p>
              </div>
            </div>

            <div className="modal-grid">
              <div className="modal-section">
                <h3>Temperament</h3>
                <ul>{(selectedItem.temperament || []).map((entry) => <li key={entry}>{entry}</li>)}</ul>
              </div>
              <div className="modal-section">
                <h3>Care Needs</h3>
                <ul>{(selectedItem.care || []).map((entry) => <li key={entry}>{entry}</li>)}</ul>
              </div>
              <div className="modal-section">
                <h3>Highlights</h3>
                <ul>{(selectedItem.highlights || []).map((entry) => <li key={entry}>{entry}</li>)}</ul>
              </div>
              <div className="modal-section">
                <h3>Quick Facts</h3>
                <p><strong>Age:</strong> {selectedItem.age}</p>
                <p><strong>Origin:</strong> {selectedItem.origin}</p>
                <p><strong>Color:</strong> {selectedItem.color}</p>
                <p><strong>Reviews:</strong> {selectedItem.reviews}</p>
              </div>
            </div>

            <div className="modal-actions">
              <button className="btn btn-add" onClick={() => toggleFavorite(selectedItem.breed)}>
                {favorites[selectedItem.breed] ? "Remove Favorite" : "Add to Favorites"}
              </button>
              <button className="btn btn-buy" onClick={() => handleBuy(selectedItem)} disabled={loadingAction === selectedItem.breed}>
                {loadingAction === selectedItem.breed ? "Adding..." : "Buy This Dog"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

"""Generate a sample e-commerce sales dataset for demo purposes."""

import pandas as pd
import numpy as np
from pathlib import Path

np.random.seed(42)
n = 2000

categories = ["Electronics", "Clothing", "Books", "Home & Garden", "Sports", "Beauty", "Toys"]
regions = ["North America", "Europe", "Asia Pacific", "Latin America", "Middle East"]
channels = ["Online", "In-Store", "Mobile App", "Marketplace"]
payment = ["Credit Card", "Debit Card", "PayPal", "Crypto", "Bank Transfer"]
segments = ["Consumer", "Corporate", "Home Office", "Small Business"]

dates = pd.date_range("2023-01-01", "2024-12-31", periods=n)

df = pd.DataFrame({
    "order_date": dates,
    "category": np.random.choice(categories, n, p=[0.25, 0.20, 0.10, 0.15, 0.12, 0.10, 0.08]),
    "region": np.random.choice(regions, n, p=[0.35, 0.28, 0.20, 0.10, 0.07]),
    "channel": np.random.choice(channels, n, p=[0.40, 0.30, 0.20, 0.10]),
    "payment_method": np.random.choice(payment, n, p=[0.40, 0.25, 0.20, 0.05, 0.10]),
    "customer_segment": np.random.choice(segments, n, p=[0.45, 0.25, 0.15, 0.15]),
    "quantity": np.random.randint(1, 15, n),
    "unit_price": np.round(np.random.lognormal(3.5, 1.0, n), 2),
    "discount_pct": np.round(np.random.choice([0, 5, 10, 15, 20, 25], n,
                                               p=[0.4, 0.2, 0.15, 0.1, 0.1, 0.05]), 1),
    "customer_age": np.random.randint(18, 70, n),
    "customer_rating": np.round(np.random.normal(4.1, 0.6, n).clip(1, 5), 1),
    "return_flag": np.random.choice([0, 1], n, p=[0.85, 0.15]),
    "shipping_days": np.random.randint(1, 14, n),
})

df["revenue"] = np.round(df["quantity"] * df["unit_price"] * (1 - df["discount_pct"] / 100), 2)
df["profit_margin"] = np.round(np.random.uniform(0.05, 0.45, n), 3)
df["profit"] = np.round(df["revenue"] * df["profit_margin"], 2)

# Seasonal effect
month = df["order_date"].dt.month
seasonal = 1 + 0.3 * np.sin((month - 6) * np.pi / 6)
df["revenue"] = np.round(df["revenue"] * seasonal, 2)

out_path = Path(__file__).parent / "ecommerce_sales.csv"
df.to_csv(out_path, index=False)
print(f"Sample dataset written to {out_path} ({len(df)} rows)")

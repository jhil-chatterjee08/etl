# food_delivery_dashboard.py

# Libraries
import pandas as pd
import sqlite3
import streamlit as st
import plotly.express as px # type: ignore

# 1. EXTRACT
df = pd.read_csv("food_delivery_time_estimation.csv")

# 2. TRANSFORM
# Standardize column names
df.columns = [col.strip().replace(" ", "_").lower() for col in df.columns]

# Convert delivery_time to datetime
df['delivery_time'] = pd.to_datetime(df['delivery_time'], errors='coerce')

# Drop missing rows
df = df.dropna(subset=['delivery_time', 'distance_km', 'rider_speed'])

# Simulate order_time = delivery_time - (distance / speed) hours
df['order_time'] = df['delivery_time'] - pd.to_timedelta(df['distance_km'] / df['rider_speed'], unit="h")

# Calculate delivery duration in minutes
df['delivery_duration'] = (df['delivery_time'] - df['order_time']).dt.total_seconds() / 60

# Extract useful features
df['order_day'] = df['order_time'].dt.day_name()
df['hour'] = df['order_time'].dt.hour
df['peak_hour'] = df['hour'].apply(lambda h: 'Yes' if (12 <= h <= 14 or 19 <= h <= 21) else 'No')


# 3. LOAD into SQLite
conn = sqlite3.connect("food_delivery.db")
df.to_sql("orders", conn, if_exists="replace", index=False)

# 4. STREAMLIT DASHBOARD
st.set_page_config(page_title="Food Delivery Analysis", layout="wide")

st.title("🚴 Food Delivery Time Estimation Dashboard")
st.markdown("This dashboard shows insights from online food delivery orders dataset.")

# Sidebar filters
st.sidebar.header("Filters")
weather_filter = st.sidebar.multiselect("Select Weather Conditions", df['weather'].unique(), default=df['weather'].unique())
day_filter = st.sidebar.multiselect("Select Day of Week", df['order_day'].unique(), default=df['order_day'].unique())

filtered_df = df[(df['weather'].isin(weather_filter)) & (df['order_day'].isin(day_filter))]

# KPI Section
st.subheader("📊 Key Metrics")
col1, col2, col3 = st.columns(3)
col1.metric("Average Delivery Duration (min)", f"{filtered_df['delivery_duration'].mean():.2f}")
col2.metric("Average Distance (km)", f"{filtered_df['distance_km'].mean():.2f}")
col3.metric("Rider Avg Speed (km/h)", f"{filtered_df['rider_speed'].mean():.2f}")

# Charts Section
st.subheader("📈 Insights")

# Delivery Duration by Day
fig1 = px.bar(filtered_df.groupby("order_day")["delivery_duration"].mean().reset_index(),
              x="order_day", y="delivery_duration", title="Avg Delivery Duration by Day")
st.plotly_chart(fig1, use_container_width=True)

# Impact of Weather
fig2 = px.box(filtered_df, x="weather", y="delivery_duration", title="Impact of Weather on Delivery Time")
st.plotly_chart(fig2, use_container_width=True)

# Peak vs Non-Peak Hours
fig3 = px.bar(filtered_df.groupby("peak_hour")["delivery_duration"].mean().reset_index(),
              x="peak_hour", y="delivery_duration", title="Peak vs Non-Peak Hour Delivery Duration",
              color="peak_hour")
st.plotly_chart(fig3, use_container_width=True)

# Delivery Duration vs Distance
fig4 = px.scatter(filtered_df, x="distance_km", y="delivery_duration", color="weather",
                  title="Delivery Duration vs Distance", trendline="ols")
st.plotly_chart(fig4, use_container_width=True)

st.markdown("✅ Data pipeline complete: Extract → Transform → Load → Dashboard.")

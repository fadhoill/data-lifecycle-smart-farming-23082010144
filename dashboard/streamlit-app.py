import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import folium
from streamlit_folium import folium_static
from datetime import datetime

# Set page config
st.set_page_config(
    page_title="Farm Analytics Dashboard",
    page_icon="🌾",
    layout="wide"
)

# Title
st.title("🌾 Farm Analytics Dashboard")
st.markdown("---")

# Load data
@st.cache_data
def load_data():
  
    
    df = pd.read_csv('cleaned_data.csv')
    return df

# Load data
df = load_data()

# Convert date columns to datetime
df['sowing_date'] = pd.to_datetime(df['sowing_date'])
df['harvest_date'] = pd.to_datetime(df['harvest_date'])
df['timestamp'] = pd.to_datetime(df['timestamp'])

# Sidebar Filters
with st.sidebar:
    st.header("🔍 Filters")
    
    # Region filter
    regions = ['All'] + sorted(df['region'].unique().tolist())
    selected_region = st.selectbox("Select Region", regions)
    
    # Crop type filter
    crop_types = ['All'] + sorted(df['crop_type'].unique().tolist())
    selected_crop = st.selectbox("Select Crop Type", crop_types)
    
    # Date range filter
    st.subheader("Date Range")
    min_date = df['timestamp'].min().date()
    max_date = df['timestamp'].max().date()
    start_date = st.date_input("Start Date", min_date)
    end_date = st.date_input("End Date", max_date)
    
    # Additional filters
    st.subheader("Additional Filters")
    
    # Soil moisture range
    soil_moisture_range = st.slider(
        "Soil Moisture (%)",
        float(df['soil_moisture_%'].min()),
        float(df['soil_moisture_%'].max()),
        (float(df['soil_moisture_%'].min()), float(df['soil_moisture_%'].max()))
    )
    
    # Temperature range
    temp_range = st.slider(
        "Temperature (°C)",
        float(df['temperature_C'].min()),
        float(df['temperature_C'].max()),
        (float(df['temperature_C'].min()), float(df['temperature_C'].max()))
    )
    
    # Disease status filter
    disease_status = ['All'] + sorted(df['crop_disease_status'].dropna().unique().tolist())
    selected_disease = st.selectbox("Disease Status", disease_status)

# Apply filters
filtered_df = df.copy()

if selected_region != 'All':
    filtered_df = filtered_df[filtered_df['region'] == selected_region]

if selected_crop != 'All':
    filtered_df = filtered_df[filtered_df['crop_type'] == selected_crop]

if selected_disease != 'All':
    filtered_df = filtered_df[filtered_df['crop_disease_status'] == selected_disease]

filtered_df = filtered_df[
    (filtered_df['timestamp'].dt.date >= start_date) &
    (filtered_df['timestamp'].dt.date <= end_date) &
    (filtered_df['soil_moisture_%'].between(soil_moisture_range[0], soil_moisture_range[1])) &
    (filtered_df['temperature_C'].between(temp_range[0], temp_range[1]))
]

# KPI Cards
st.header("📊 Key Performance Indicators")

# Create columns for KPI cards
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    avg_yield = filtered_df['yield_kg_per_hectare'].mean()
    st.metric(
        "Average Yield",
        f"{avg_yield:.0f} kg/ha",
        delta=f"{(avg_yield - df['yield_kg_per_hectare'].mean()):.0f}"
    )

with col2:
    total_farms = filtered_df['farm_id'].nunique()
    st.metric(
        "Total Farms",
        f"{total_farms}",
        delta=f"{total_farms - df['farm_id'].nunique()}"
    )

with col3:
    avg_ndvi = filtered_df['NDVI_index'].mean()
    st.metric(
        "Avg NDVI",
        f"{avg_ndvi:.2f}",
        delta=f"{(avg_ndvi - df['NDVI_index'].mean()):.2f}"
    )

with col4:
    disease_rate = (filtered_df['crop_disease_status'] == 'Infected').mean() * 100
    st.metric(
        "Disease Rate",
        f"{disease_rate:.1f}%",
        delta=f"{(disease_rate - (df['crop_disease_status'] == 'Infected').mean() * 100):.1f}%"
    )

with col5:
    avg_moisture = filtered_df['soil_moisture_%'].mean()
    st.metric(
        "Soil Moisture",
        f"{avg_moisture:.1f}%",
        delta=f"{(avg_moisture - df['soil_moisture_%'].mean()):.1f}%"
    )

st.markdown("---")

# Yield Analysis Section
st.header("📈 Yield Analysis")

col1, col2 = st.columns(2)

with col1:
    # Yield by crop type
    fig_yield_crop = px.bar(
        filtered_df.groupby('crop_type')['yield_kg_per_hectare'].mean().reset_index(),
        x='crop_type',
        y='yield_kg_per_hectare',
        title='Average Yield by Crop Type',
        color='crop_type',
        color_discrete_sequence=px.colors.qualitative.Set3
    )
    fig_yield_crop.update_layout(showlegend=False)
    st.plotly_chart(fig_yield_crop, use_container_width=True)

with col2:
    # Yield distribution
    fig_yield_dist = px.histogram(
        filtered_df,
        x='yield_kg_per_hectare',
        nbins=30,
        title='Yield Distribution',
        color_discrete_sequence=['#2E86AB']
    )
    st.plotly_chart(fig_yield_dist, use_container_width=True)

# Yield vs Environmental Factors
fig_yield_factors = make_subplots(
    rows=1, cols=3,
    subplot_titles=('Yield vs Temperature', 'Yield vs Rainfall', 'Yield vs Soil Moisture')
)

fig_yield_factors.add_trace(
    go.Scatter(x=filtered_df['temperature_C'], y=filtered_df['yield_kg_per_hectare'],
               mode='markers', marker=dict(color='red', opacity=0.6)),
    row=1, col=1
)

fig_yield_factors.add_trace(
    go.Scatter(x=filtered_df['rainfall_mm'], y=filtered_df['yield_kg_per_hectare'],
               mode='markers', marker=dict(color='blue', opacity=0.6)),
    row=1, col=2
)

fig_yield_factors.add_trace(
    go.Scatter(x=filtered_df['soil_moisture_%'], y=filtered_df['yield_kg_per_hectare'],
               mode='markers', marker=dict(color='green', opacity=0.6)),
    row=1, col=3
)

fig_yield_factors.update_layout(height=400, showlegend=False)
st.plotly_chart(fig_yield_factors, use_container_width=True)

st.markdown("---")

# Disease Impact Section
st.header("🦠 Disease Impact Analysis")

col1, col2 = st.columns(2)

with col1:
    # Disease distribution
    disease_counts = filtered_df['crop_disease_status'].value_counts().reset_index()
    disease_counts.columns = ['Status', 'Count']
    
    fig_disease_pie = px.pie(
        disease_counts,
        values='Count',
        names='Status',
        title='Disease Status Distribution',
        color_discrete_sequence=px.colors.qualitative.Set2
    )
    st.plotly_chart(fig_disease_pie, use_container_width=True)

with col2:
    # Yield by disease status
    disease_yield = filtered_df.groupby('crop_disease_status')['yield_kg_per_hectare'].agg(['mean', 'std']).reset_index()
    
    fig_disease_yield = px.bar(
        disease_yield,
        x='crop_disease_status',
        y='mean',
        error_y='std',
        title='Average Yield by Disease Status',
        color='crop_disease_status',
        color_discrete_sequence=px.colors.qualitative.Set2
    )
    st.plotly_chart(fig_disease_yield, use_container_width=True)

# Disease correlation with environmental factors
disease_env = filtered_df.groupby('crop_disease_status')[['temperature_C', 'humidity_%', 'rainfall_mm']].mean().reset_index()
disease_env_melted = disease_env.melt(id_vars=['crop_disease_status'], var_name='Factor', value_name='Average Value')

fig_disease_env = px.bar(
    disease_env_melted,
    x='crop_disease_status',
    y='Average Value',
    color='Factor',
    title='Environmental Factors by Disease Status',
    barmode='group',
    color_discrete_sequence=px.colors.qualitative.Set1
)
st.plotly_chart(fig_disease_env, use_container_width=True)

st.markdown("---")

# Environmental Factors Section
st.header("🌍 Environmental Factors Analysis")

col1, col2 = st.columns(2)

with col1:
    # Soil moisture and pH relationship
    fig_soil = px.scatter(
        filtered_df,
        x='soil_moisture_%',
        y='soil_pH',
        color='crop_type',
        size='yield_kg_per_hectare',
        hover_data=['farm_id'],
        title='Soil Moisture vs pH by Crop Type',
        color_discrete_sequence=px.colors.qualitative.Set1
    )
    st.plotly_chart(fig_soil, use_container_width=True)

with col2:
    # Temperature and humidity over time (if timestamp is available)
    if len(filtered_df) > 0:
        env_over_time = filtered_df.sort_values('timestamp').head(100)  # Limit for better visualization
        fig_env_time = make_subplots(specs=[[{"secondary_y": True}]])
        
        fig_env_time.add_trace(
            go.Scatter(x=env_over_time['timestamp'], y=env_over_time['temperature_C'],
                      name='Temperature', line=dict(color='red')),
            secondary_y=False
        )
        
        fig_env_time.add_trace(
            go.Scatter(x=env_over_time['timestamp'], y=env_over_time['humidity_%'],
                      name='Humidity', line=dict(color='blue')),
            secondary_y=True
        )
        
        fig_env_time.update_layout(title='Temperature and Humidity Over Time')
        fig_env_time.update_xaxes(title_text="Timestamp")
        fig_env_time.update_yaxes(title_text="Temperature (°C)", secondary_y=False)
        fig_env_time.update_yaxes(title_text="Humidity (%)", secondary_y=True)
        
        st.plotly_chart(fig_env_time, use_container_width=True)

# Environmental correlation matrix
env_factors = ['soil_moisture_%', 'soil_pH', 'temperature_C', 'rainfall_mm', 'humidity_%', 'sunlight_hours', 'NDVI_index', 'yield_kg_per_hectare']
correlation_matrix = filtered_df[env_factors].corr()

fig_corr = px.imshow(
    correlation_matrix,
    text_auto=True,
    aspect="auto",
    title='Environmental Factors Correlation Matrix',
    color_continuous_scale='RdBu_r'
)
st.plotly_chart(fig_corr, use_container_width=True)

st.markdown("---")

# Map Section
st.header("🗺️ Farm Locations Map")

# Create a sample map
col1, col2 = st.columns([2, 1])

with col2:
    st.subheader("Map Controls")
    
    # Color by option
    color_by = st.selectbox(
        "Color markers by",
        ['yield_kg_per_hectare', 'NDVI_index', 'crop_disease_status', 'crop_type', 'region']
    )
    
    # Size by option
    size_by = st.selectbox(
        "Size markers by",
        ['yield_kg_per_hectare', 'NDVI_index', 'soil_moisture_%', 'None']
    )
    
    # Number of farms to display
    n_farms = st.slider("Number of farms to display", 10, min(100, len(filtered_df)), 50)

with col1:
    # Create map
    map_df = filtered_df.head(n_farms).copy()
    
    # Calculate center of map
    center_lat = map_df['latitude'].mean()
    center_lon = map_df['longitude'].mean()
    
    # Create base map
    m = folium.Map(location=[center_lat, center_lon], zoom_start=5)
    
    # Add markers
    for idx, row in map_df.iterrows():
        # Determine color based on selection
        if color_by == 'yield_kg_per_hectare':
            color = 'green' if row[color_by] > map_df[color_by].mean() else 'red'
        elif color_by == 'NDVI_index':
            color = 'green' if row[color_by] > 0.5 else 'orange'
        elif color_by == 'crop_disease_status':
            color_map = {'Healthy': 'green', 'Infected': 'red', 'At Risk': 'orange'}
            color = color_map.get(row[color_by], 'blue')
        elif color_by == 'crop_type':
            crop_colors = {'Wheat': 'gold', 'Corn': 'darkgreen', 'Rice': 'lightblue', 
                          'Soybean': 'purple', 'Barley': 'brown'}
            color = crop_colors.get(row[color_by], 'blue')
        else:  # region
            region_colors = {'North': 'blue', 'South': 'red', 'East': 'green', 
                            'West': 'orange', 'Central': 'purple'}
            color = region_colors.get(row[color_by], 'gray')
        
        # Determine size
        if size_by != 'None':
            size = max(5, min(20, row[size_by] / 100))
        else:
            size = 8
        
        # Create popup text
        popup_text = f"""
        <b>Farm ID:</b> {row['farm_id']}<br>
        <b>Crop:</b> {row['crop_type']}<br>
        <b>Yield:</b> {row['yield_kg_per_hectare']:.0f} kg/ha<br>
        <b>NDVI:</b> {row['NDVI_index']:.2f}<br>
        <b>Disease:</b> {row['crop_disease_status']}<br>
        <b>Region:</b> {row['region']}
        """
        
        folium.CircleMarker(
            location=[row['latitude'], row['longitude']],
            radius=size,
            popup=folium.Popup(popup_text, max_width=300),
            color=color,
            fill=True,
            fillOpacity=0.7
        ).add_to(m)
    
    # Display map
    folium_static(m, width=800, height=500)

# Data table
st.markdown("---")
st.header("📋 Data Preview")

if st.checkbox("Show raw data"):
    st.dataframe(filtered_df.head(100), use_container_width=True)

# Download button
csv = filtered_df.to_csv(index=False)
st.download_button(
    label="📥 Download filtered data as CSV",
    data=csv,
    file_name=f"farm_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
    mime="text/csv"
)
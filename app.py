import streamlit as st
import pandas as pd
import numpy as np
import time
import matplotlib.pyplot as plt
from datetime import datetime
import json
import threading
from queue import Queue

# -------------------------------
# 🖌 Page Config
# -------------------------------
st.set_page_config(page_title="Blink Glucose Simulation", layout="wide")

# Custom CSS (same as before)
st.markdown("""<style>...</style>""", unsafe_allow_html=True)

# -------------------------------
# Title
# -------------------------------
st.markdown(
    "<h1 style='font-family: \"Archivo Black\", sans-serif; font-size: 30px; text-align:left;'>BLINKBand Simulation (Continuous Glucose Monitoring)</h1>",
    unsafe_allow_html=True
)

st.markdown("""
<p style='text-align: left; font-family: "Roboto", sans-serif; font-size: 14px; color: #767676;'>
    made by <b>Dhimas Adjie Pradayan,</b> powered by <b>Python</b> via <b>Streamlit</b>
</p>
""", unsafe_allow_html=True)

# -------------------------------
# WebSocket/HTTP Server Setup
# -------------------------------
# Streamlit has a built-in WebSocket server at /_stcore/stream
# We'll use it to receive data from ESP32

# Initialize session state for data storage
if "sensor_data" not in st.session_state:
    st.session_state.sensor_data = {
        "red_signal": 0.6,
        "ir_signal": 0.7,
        "temperature": 36.5,
        "motion": 0.3,
        "last_update": None,
        "device_connected": False
    }

if "glucose_history" not in st.session_state:
    st.session_state.glucose_history = pd.DataFrame(columns=["Time", "Glucose"])

if "running" not in st.session_state:
    st.session_state.running = False

# -------------------------------
# Data Processing Queue
# -------------------------------
data_queue = Queue()

def process_incoming_data():
    """Process data received from ESP32"""
    try:
        # Streamlit automatically handles WebSocket connections
        # Data comes via st.experimental_get_query_params or we can use a different approach
        
        # For now, we'll use a simpler approach
        pass
    except Exception as e:
        st.error(f"Error processing data: {e}")

# -------------------------------
# Sidebar Configuration
# -------------------------------
st.sidebar.header("Configuration")

# Data source selection
data_source = st.sidebar.radio(
    "Data Source:",
    ["Live ESP32 Data", "Simulated Data"]
)

# Device status
st.sidebar.markdown("### Device Status")
if st.session_state.sensor_data["device_connected"]:
    st.sidebar.success("✅ ESP32 Connected")
    if st.session_state.sensor_data["last_update"]:
        time_diff = time.time() - st.session_state.sensor_data["last_update"]
        if time_diff < 10:
            st.sidebar.info(f"Last update: {int(time_diff)}s ago")
        else:
            st.sidebar.warning(f"Last update: {int(time_diff)}s ago")
else:
    st.sidebar.warning("⚠️ Waiting for ESP32 connection...")

# Manual override if no ESP32 data
if data_source == "Simulated Data" or not st.session_state.sensor_data["device_connected"]:
    st.sidebar.markdown("### Manual Sensor Input")
    red_signal = st.sidebar.slider("Red Signal", 0.0, 1.0, 
                                   st.session_state.sensor_data["red_signal"], 0.01)
    ir_signal = st.sidebar.slider("IR Signal", 0.0, 1.0, 
                                  st.session_state.sensor_data["ir_signal"], 0.01)
    temperature = st.sidebar.slider("Temperature (°C)", 30.0, 40.0, 
                                    st.session_state.sensor_data["temperature"], 0.1)
    motion = st.sidebar.slider("Motion Activity", 0.0, 1.0, 
                               st.session_state.sensor_data["motion"], 0.01)
    
    st.session_state.sensor_data.update({
        "red_signal": red_signal,
        "ir_signal": ir_signal,
        "temperature": temperature,
        "motion": motion
    })
else:
    # Display live data from ESP32
    st.sidebar.markdown("### Live Sensor Readings")
    st.sidebar.markdown(f"""
    <div style='background-color: white; padding: 15px; border-radius: 10px; border-left: 5px solid #ac0000;'>
    <b>Red Signal:</b> {st.session_state.sensor_data['red_signal']:.2f}<br>
    <b>IR Signal:</b> {st.session_state.sensor_data['ir_signal']:.2f}<br>
    <b>Temperature:</b> {st.session_state.sensor_data['temperature']:.1f}°C<br>
    <b>Motion:</b> {st.session_state.sensor_data['motion']:.2f}
    </div>
    """, unsafe_allow_html=True)

# Simulation controls
st.sidebar.markdown("---")
st.sidebar.markdown("### Simulation Controls")
duration = st.sidebar.number_input("Duration (seconds)", 10, 600, 60, step=10)

col1, col2 = st.sidebar.columns(2)
with col1:
    if st.button("▶️ Start", type="primary", use_container_width=True):
        st.session_state.running = True
        st.session_state.glucose_history = pd.DataFrame(columns=["Time", "Glucose"])
with col2:
    if st.button("⏹️ Stop", use_container_width=True):
        st.session_state.running = False

# -------------------------------
# Data Display Area
# -------------------------------
# Current sensor values display
st.markdown("### Current Sensor Values")
cols = st.columns(4)
with cols[0]:
    st.metric("Red Signal", f"{st.session_state.sensor_data['red_signal']:.3f}")
with cols[1]:
    st.metric("IR Signal", f"{st.session_state.sensor_data['ir_signal']:.3f}")
with cols[2]:
    st.metric("Temperature", f"{st.session_state.sensor_data['temperature']:.1f}°C")
with cols[3]:
    st.metric("Motion", f"{st.session_state.sensor_data['motion']:.3f}")

# -------------------------------
# Glucose Calculation Function
# -------------------------------
def calculate_glucose(red, ir, temp, motion, prev_glucose=None, t=0):
    """Calculate glucose level from sensor data"""
    # Optical effect
    optical_effect = (2 - (red + ir)) * 90
    
    # Temperature effect
    temp_effect = (temp - 36.5) * 3
    
    # Motion effect
    motion_effect = -motion * 40
    
    # Circadian rhythm
    circadian_effect = 5 * np.sin(t / 15) if t > 0 else 0
    
    # Random noise
    noise = np.random.normal(0, 2)
    
    glucose = optical_effect + temp_effect + motion_effect + circadian_effect + noise
    
    # Smooth with previous value if available
    if prev_glucose is not None:
        glucose = 0.7 * prev_glucose + 0.3 * glucose
    
    # Clip to realistic range
    return np.clip(glucose, 20, 200)

# -------------------------------
# Main Display Area
# -------------------------------
# Placeholders for dynamic content
glucose_display = st.empty()
chart_placeholder = st.empty()
status_display = st.empty()

# Initial chart
fig, ax = plt.subplots(figsize=(10, 4))
ax.set_xlabel("Time")
ax.set_ylabel("Glucose (mg/dL)")
ax.set_title("Real-Time Glucose Monitoring")
ax.set_ylim(20, 200)
ax.grid(True, alpha=0.3)
chart_placeholder.pyplot(fig)

# -------------------------------
# Main Loop Simulation
# -------------------------------
if st.session_state.running:
    status_display.success("*Status:* Simulation Running...")
    
    # Initialize variables
    start_time = time.time()
    glucose_values = []
    time_labels = []
    prev_glucose = None
    
    # Create a progress bar
    progress_bar = st.progress(0)
    
    for i in range(duration):
        if not st.session_state.running:
            break
            
        # Update progress
        progress_bar.progress((i + 1) / duration)
        
        # Calculate current glucose
        current_time = int(time.time() - start_time)
        glucose = calculate_glucose(
            st.session_state.sensor_data["red_signal"],
            st.session_state.sensor_data["ir_signal"],
            st.session_state.sensor_data["temperature"],
            st.session_state.sensor_data["motion"],
            prev_glucose,
            current_time
        )
        prev_glucose = glucose
        
        # Store data
        timestamp = time.strftime("%H:%M:%S")
        glucose_values.append(glucose)
        time_labels.append(timestamp)
        
        # Update display
        glucose_display.markdown(
            f"<div style='text-align: center; padding: 20px; background-color: #f8f9fa; border-radius: 10px;'>"
            f"<h2 style='color: #d62828;'>Current Glucose Level</h2>"
            f"<h1 style='color: #ac0000; font-size: 48px;'>{glucose:.1f} mg/dL</h1>"
            f"<p>Time: {timestamp} | Duration: {current_time}s</p>"
            f"</div>",
            unsafe_allow_html=True
        )
        
        # Update chart
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot(time_labels, glucose_values, color="#ac0000", linewidth=2, marker='o', markersize=4)
        ax.set_xlabel("Time")
        ax.set_ylabel("Glucose (mg/dL)")
        ax.set_title(f"Real-Time Glucose Monitoring - {timestamp}")
        ax.set_ylim(20, 200)
        ax.grid(True, alpha=0.3)
        
        # Rotate x-axis labels for better readability
        if len(time_labels) > 5:
            plt.xticks(rotation=45)
        
        plt.tight_layout()
        chart_placeholder.pyplot(fig)
        
        # Store in history
        new_row = pd.DataFrame({
            "Time": [timestamp],
            "Glucose": [glucose],
            "Red": [st.session_state.sensor_data["red_signal"]],
            "IR": [st.session_state.sensor_data["ir_signal"]],
            "Temperature": [st.session_state.sensor_data["temperature"]],
            "Motion": [st.session_state.sensor_data["motion"]]
        })
        st.session_state.glucose_history = pd.concat([st.session_state.glucose_history, new_row], ignore_index=True)
        
        time.sleep(1)
    
    status_display.info("*Status:* Simulation Completed")
    progress_bar.empty()
    
else:
    if not st.session_state.glucose_history.empty:
        status_display.info("*Status:* Ready")
        last_glucose = st.session_state.glucose_history["Glucose"].iloc[-1]
        glucose_display.markdown(
            f"<div style='text-align: center; padding: 20px; background-color: #f8f9fa; border-radius: 10px;'>"
            f"<h2 style='color: #d62828;'>Last Glucose Reading</h2>"
            f"<h1 style='color: #ac0000; font-size: 48px;'>{last_glucose:.1f} mg/dL</h1>"
            f"</div>",
            unsafe_allow_html=True
        )
        
        # Show history chart
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot(st.session_state.glucose_history["Time"], 
                st.session_state.glucose_history["Glucose"], 
                color="#ac0000", linewidth=2)
        ax.set_xlabel("Time")
        ax.set_ylabel("Glucose (mg/dL)")
        ax.set_title("Glucose History")
        ax.set_ylim(20, 200)
        ax.grid(True, alpha=0.3)
        
        if len(st.session_state.glucose_history) > 5:
            plt.xticks(rotation=45)
        
        plt.tight_layout()
        chart_placeholder.pyplot(fig)
    else:
        glucose_display.info("Click 'Start' to begin simulation")

# -------------------------------
# Data Export
# -------------------------------
if not st.session_state.glucose_history.empty:
    st.sidebar.markdown("---")
    st.sidebar.markdown("### Data Export")
    
    csv_data = st.session_state.glucose_history.to_csv(index=False)
    
    st.sidebar.download_button(
        label="📥 Download CSV",
        data=csv_data,
        file_name=f"glucose_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv",
        use_container_width=True
    )
    
    # Show data preview
    if st.sidebar.checkbox("Show Data Preview"):
        st.sidebar.dataframe(st.session_state.glucose_history.tail(5))

# -------------------------------
# API Endpoint for ESP32 (Important!)
# -------------------------------
# Streamlit doesn't easily expose API endpoints, but we can use a workaround
# We'll use st.experimental_get_query_params to receive data

# Check for incoming data from ESP32
query_params = st.query_params

if query_params:
    try:
        # ESP32 can send data via URL parameters
        if 'red' in query_params:
            st.session_state.sensor_data.update({
                "red_signal": float(query_params['red'][0]),
                "ir_signal": float(query_params['ir'][0]) if 'ir' in query_params else 0.7,
                "temperature": float(query_params['temp'][0]) if 'temp' in query_params else 36.5,
                "motion": float(query_params['motion'][0]) if 'motion' in query_params else 0.3,
                "last_update": time.time(),
                "device_connected": True
            })
            st.rerun()  # Refresh to show new data
    except Exception as e:
        st.error(f"Error processing incoming data: {e}")

# -------------------------------
# Instructions for ESP32
# -------------------------------
with st.expander("📡 ESP32 Connection Instructions"):
    st.markdown("""
    ### How to Connect ESP32 to This Dashboard:
    
    1. *ESP32 Code:* Use the provided Arduino code
    2. *WiFi Setup:* Configure your WiFi credentials in the ESP32 code
    3. *Send Data:* ESP32 will send POST requests to this Streamlit app
    4. *Alternative Method:* ESP32 can send data via URL parameters:
    
    
    https://blink-simulation-mark2-uwu8shbxjbnmxk2jc7emty.streamlit.app/?red=0.65&ir=0.72&temp=36.8&motion=0.25
    
    
    ### Testing Connection:
    """)
    
    # Test URL generator
    test_red = st.number_input("Test Red Signal", 0.0, 1.0, 0.65, 0.01)
    test_ir = st.number_input("Test IR Signal", 0.0, 1.0, 0.72, 0.01)
    test_temp = st.number_input("Test Temperature", 30.0, 40.0, 36.8, 0.1)
    test_motion = st.number_input("Test Motion", 0.0, 1.0, 0.25, 0.01)
    
    test_url = f"?red={test_red}&ir={test_ir}&temp={test_temp}&motion={test_motion}"
    st.code(f"https://blink-simulation-mark2-uwu8shbxjbnmxk2jc7emty.streamlit.app/{test_url}")
    
    if st.button("Test Connection"):
        st.session_state.sensor_data.update({
            "red_signal": test_red,
            "ir_signal": test_ir,
            "temperature": test_temp,
            "motion": test_motion,
            "last_update": time.time(),
            "device_connected": True
        })
        st.success("Test data applied! Check sensor readings above.")
        st.rerun()
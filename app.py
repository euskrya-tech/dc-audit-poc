import streamlit as st
from google.cloud import vision
from google.oauth2 import service_account
import gspread
from datetime import datetime

# --- CONFIGURATION ---
SHEET_NAME = 'Datacenter Audit' 
TARGET_LABELS = ["Computer hardware", "Server", "Electronic device", "Computer box"]

# Load credentials securely from Streamlit Secrets
creds_dict = st.secrets["gcp_service_account"]
credentials = service_account.Credentials.from_service_account_info(creds_dict)

def analyze_image_with_vision(image_bytes):
    # Initialize Vision client using the secure credentials
    client = vision.ImageAnnotatorClient(credentials=credentials)
    image = vision.Image(content=image_bytes)
    
    response = client.object_localization(image=image)
    objects = response.localized_object_annotations
    
    server_count = 0
    detected_items = []
    
    for obj in objects:
        if obj.name in TARGET_LABELS:
            server_count += 1
            detected_items.append(obj.name)
            
    return server_count, detected_items

def update_google_sheet(count):
    # Authenticate gspread using the secure credentials
    gc = gspread.service_account_from_dict(creds_dict)
    
    try:
        sh = gc.open(SHEET_NAME)
        worksheet = sh.sheet1
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        worksheet.append_row([timestamp, "Uploaded via Mobile Streamlit", count])
        return True
    except Exception as e:
        st.error(f"Error updating Google Sheet: {e}")
        return False

# --- STREAMLIT UI ---
st.title("Server Rack Counter POC")
st.write("Upload an image of a compute rack to estimate the number of servers and log it to Google Sheets.")

# File uploader widget
uploaded_file = st.file_uploader("Choose an image...", type=["jpg", "jpeg", "png"])

if uploaded_file is not None:
    # Display the uploaded image
    st.image(uploaded_file, caption="Uploaded Image", use_container_width=True)
    
    # Add a button to trigger the analysis
    if st.button("Count Servers & Log to Sheets"):
        with st.spinner("Analyzing image..."):
            
            # 1. Read the image bytes
            image_bytes = uploaded_file.getvalue()
            
            # 2. Analyze with Vision API
            count, items = analyze_image_with_vision(image_bytes)
            
            # 3. Display Results
            st.subheader(f"Detected Servers: **{count}**")
            with st.expander("See raw detection labels"):
                st.write(items)
            
            # 4. Push to Sheets
            if update_google_sheet(count):
                st.success("✅ Successfully logged to Google Sheets!")
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import serial
import serial.tools.list_ports
import threading
import time
import json
import requests

app = Flask(__name__)
app.secret_key = 'secretkey'

# Globals for soil moisture readings
moisture_readings = []
moisture_lock = threading.Lock()

# Replace with your real API key
WEATHER_API_KEY = '55d15e3e34534805a9163159251407'
WEATHER_API_URL = 'http://api.weatherapi.com/v1/current.json'

# Load crops from JSON once
with open('crops.json') as f:
    crops = json.load(f)

def get_ports():
    ports = [port.device for port in serial.tools.list_ports.comports()]
    return ports

def read_soil_moisture(serial_port):
    """Thread function: read moisture from Arduino continuously"""
    try:
        ser = serial.Serial(serial_port, 9600, timeout=1)
    except Exception as e:
        print(f"Error opening serial port {serial_port}: {e}")
        return
    while True:
        try:
            line = ser.readline().decode().strip()
            if line:
                # Expect Arduino sends single number (avg moisture)
                moisture = float(line)
                with moisture_lock:
                    moisture_readings.append(moisture)
                    if len(moisture_readings) > 3:
                        moisture_readings.pop(0)
                print(f"Read moisture: {moisture}")
        except Exception as e:
            print(f"Error reading moisture: {e}")
        time.sleep(1)

def calculate_water_requirement(land_area, unit, ideal_moisture, current_moisture, root_depth=200, irrigation_efficiency=0.75):
    # Convert acres to sqm
    if unit == 'acres':
        land_area_sqm = land_area * 4046.86
    else:
        land_area_sqm = land_area

    moisture_deficit = ideal_moisture - current_moisture
    if moisture_deficit < 0:
        moisture_deficit = 0

    # Water needed in liters
    water_needed = moisture_deficit * land_area_sqm * (root_depth / 1000) / irrigation_efficiency
    return round(water_needed, 2)

def get_weather(location):
    params = {'key': WEATHER_API_KEY, 'q': location}
    try:
        r = requests.get(WEATHER_API_URL, params=params, timeout=5)
        data = r.json()
        temp_c = data['current']['temp_c']
        humidity = data['current']['humidity']
        will_rain = "Yes" if any([x in data['current']['condition']['text'].lower() for x in ['rain', 'drizzle', 'showers']]) else "No"
        return temp_c, humidity, will_rain
    except Exception as e:
        print(f"Weather API error: {e}")
        return None, None, "Unknown"

@app.route("/", methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        crop_name = request.form['crop']
        land_area = float(request.form['land_area'])
        unit = request.form['unit']
        port = request.form['port']
        location = request.form['location']

        # Find crop details
        crop = next((c for c in crops if c['common_name'] == crop_name), None)
        if not crop:
            return "Crop not found", 400

        # Start serial reading thread if not started
        if 'serial_thread' not in session:
            thread = threading.Thread(target=read_soil_moisture, args=(port,), daemon=True)
            thread.start()
            session['serial_thread'] = True  # simple flag

        # Store form data in session
        session['crop'] = crop
        session['land_area'] = land_area
        session['unit'] = unit
        session['port'] = port
        session['location'] = location

        return redirect(url_for('dashboard'))

    ports = get_ports()
    locations = ['Dehradun', 'New York', 'London', 'Tokyo']  # Example locations
    return render_template('index.html', crops=crops, ports=ports, locations=locations)

@app.route("/dashboard")
def dashboard():
    # Read latest 3 moisture readings
    with moisture_lock:
        if len(moisture_readings) == 0:
            avg_moisture = 0
        else:
            avg_moisture = sum(moisture_readings[-3:]) / min(3, len(moisture_readings))

    crop = session.get('crop')
    land_area = session.get('land_area')
    unit = session.get('unit')
    port = session.get('port')
    location = session.get('location')

    if not all([crop, land_area, unit, port, location]):
        return redirect(url_for('index'))

    ideal_moisture = crop.get('ideal_moisture', 300)  # fallback
    watering_req = crop.get('watering', 'medium')

    water_needed = calculate_water_requirement(land_area, unit, ideal_moisture, avg_moisture)

    temp_c, humidity, will_rain = get_weather(location)
    irrigate_now = "Yes" if water_needed > 0 else "No"

    results = {
        'crop_name': crop['common_name'],
        'land_area': land_area,
        'unit': unit,
        'port': port,
        'avg_moisture': avg_moisture,
        'ideal_moisture': ideal_moisture,
        'watering_req': watering_req,
        'water_needed': water_needed,
        'temp_c': temp_c,
        'humidity': humidity,
        'will_rain': will_rain,
        'irrigate_now': irrigate_now,
        'location': location
    }

    return render_template('dashboard.html', results=results)

if __name__ == "__main__":
    app.run(debug=True)

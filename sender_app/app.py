from flask import Flask, render_template, request, jsonify
import time
import numpy as np
import requests

app = Flask(__name__)

# Configurable values
SEND_INTERVAL = 0.2
data_neutral = np.load("waveforms/SSVEP_neutral.npy")
data_8Hz = np.load("waveforms/SSVEP_8Hz.npy")
data_9Hz = np.load("waveforms/SSVEP_9Hz.npy")
data_10Hz = np.load("waveforms/SSVEP_10Hz.npy")
data_11Hz = np.load("waveforms/SSVEP_11Hz.npy")
data_12Hz = np.load("waveforms/SSVEP_12Hz.npy")
data_13Hz = np.load("waveforms/SSVEP_13Hz.npy")
data_14Hz = np.load("waveforms/SSVEP_14Hz.npy")
data_15Hz = np.load("waveforms/SSVEP_15Hz.npy")

SSVEP_data = [data_neutral, data_8Hz, data_13Hz, data_10Hz, data_11Hz, data_15Hz, data_12Hz, data_14Hz, data_9Hz]
SSVEP_data_progress = [0, 0, 0, 0, 0, 0, 0, 0, 0]
SSVEP_labels = ["neutral", "8Hz", "13Hz", "10Hz", "11Hz", "15Hz", "12Hz", "14Hz", "9Hz"]

current_data_index = 0

def get_ssvep_data():
    global current_data_index
    relevant_data = SSVEP_data[current_data_index]
    start = SSVEP_data_progress[current_data_index]
    data = relevant_data[start:start + 50]

    SSVEP_data_progress[current_data_index] += 50
    if SSVEP_data_progress[current_data_index] >= len(relevant_data):
        SSVEP_data_progress[current_data_index] = 0

    return {"data": data.tolist()}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/get_data')
def get_data():
    global current_data_index
    return jsonify(get_ssvep_data())

@app.route('/set_data', methods=['POST'])
def set_data():
    global current_data_index
    data = request.json
    print(f"Received data: {data}")
    current_data_index = int(data.get("mode", 0))
    print(f"Data index set to {current_data_index}")
    return jsonify(status="ok")

@app.route('/send_data', methods=['POST'])
def send_data():
    data = request.json
    try:
        requests.post("http://localhost:5001/receive", json=data, timeout=0.1)
        return jsonify(status="sent")
    except Exception as e:
        return jsonify(status="error", detail=str(e)), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)


from flask import Flask, request, jsonify
import logging
import threading

class Receiver:
    def __init__(self, port=5001, on_receive_data=None):
        self.app = Flask(__name__)
        self.on_receive_data = on_receive_data
        self.data_log = []
        self.thread_started = False
        self.is_active = False

        log = logging.getLogger('werkzeug')
        log.setLevel(logging.ERROR)  # Suppress Flask's default logging
        
        @self.app.route('/receive', methods=['POST'])
        def receive():
            if not self.is_active:
                return jsonify(status="inactive"), 503
            data = request.json
            self.data_log.append(data)
            if self.on_receive_data:
                self.on_receive_data(data)
            else:
                print("Received:", data)
            return jsonify(status="received")
        
        self.thread = threading.Thread(target=self.app.run, kwargs={'port': port})
        self.thread.daemon = True

    def start(self):
        if not self.thread_started:
            self.thread.start()
            self.thread_started = True
        self.is_active = True

    def stop(self):
        self.is_active = False

    def get_log(self):
        return self.data_log

if __name__ == '__main__':
    receiver = Receiver()
    receiver.start()
    print("Receiver started on port 5001")
    
    # Keep the main thread alive to allow the Flask app to run
    try:
        while True:
            pass
    except KeyboardInterrupt:
        print("Receiver stopped.")
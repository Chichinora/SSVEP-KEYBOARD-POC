from keyboard_GUI import MainWindow # MainWindow is the primary interface now
from analyze_module import AnalyzeModule # Assuming these are your existing modules
from receiver import Receiver       # Assuming these are your existing modules
from PyQt5.QtWidgets import QApplication
import sys

pred_to_key = {
    0: 0,  # Neutral state
    # Mapping predictions to keys, assuming 1-8 correspond to keys 1-8
    1: 1,
    2: 8,
    3: 3,
    4: 4,
    5: 6,
    6: 2,
    7: 7,
    8: 5
}

class SSVEPKeyboardApp:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.main_window = MainWindow() # MainWindow now sets up its own UI elements

        self.analyze_module = AnalyzeModule()
        self.receiver = Receiver(on_receive_data=self.on_receive_data)

        # Connect the MainWindow's start/stop button to control the Receiver
        self.main_window.start_stop_button.clicked.connect(self.handle_gui_start_stop)
        
        self.is_typing_active = False # Tracks the state of receiver/processing

        self.main_window.show()
        sys.exit(self.app.exec_())
    
    def handle_gui_start_stop(self):
        """
        This method is called when the Start/Stop button in the MainWindow is clicked.
        MainWindow's internal toggle_blinking_and_processing method will also be
        triggered by the same button click, handling GUI aspects like blinking and
        the typer timer.
        """
        # The main_window.blinking_active flag is toggled by its own internal method.
        # We use this flag to decide whether to start or stop the data receiver.
        if self.main_window.blinking_active:
            if not self.is_typing_active:
                print("Starting receiver...")
                self.receiver.start()
                self.is_typing_active = True
        else:
            if self.is_typing_active:
                print("Stopping receiver...")
                self.receiver.stop()
                self.is_typing_active = False

    def on_receive_data(self, data_packet): # Assuming data_packet is the raw dict from receiver
        # The original code was data_packet['data'], ensure this matches receiver output
        # If receiver directly sends the numerical data array, then use data_packet directly.
        # For this example, I'll assume data_packet is the numerical array itself as per
        # `self.main_window.put_new_plot_data(data, pred, prob, entropy)` which expects `data` to be the array.
        # If data_packet is {'data': actual_eeg_data_array}, then:
        # actual_eeg_data = data_packet['data']
        
        actual_eeg_data = data_packet # Assuming data_packet is the EEG data array
        if isinstance(data_packet, dict) and 'data' in data_packet: # More robust check
            actual_eeg_data = data_packet['data']

        pred, is_new_input, prob, entropy = self.analyze_module.process_data(actual_eeg_data)
        key = pred_to_key[pred]
        self.main_window.put_new_plot_data(actual_eeg_data, key, prob, entropy)
        if is_new_input:
            print(f"New input detected: {key}")
            self.main_window.new_typer_input(key)  # This will update the GUI with the new input

    # The define_layout method is no longer needed as MainWindow handles its layout.
    # connect_events, start_stop_button_clicked, start_typing, stop_typing are
    # effectively replaced or integrated into handle_gui_start_stop and MainWindow's internal logic.

if __name__ == "__main__":
    ssvep_keyboard = SSVEPKeyboardApp()
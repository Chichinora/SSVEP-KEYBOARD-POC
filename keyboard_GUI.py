import sys
import pandas as pd
import stroke_typer as typer # Assuming stroke_typer.py is in the same directory or PYTHONPATH

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QLabel, QPushButton, QErrorMessage,
    QTextEdit, QFileDialog, QGraphicsView, QGraphicsScene
)
from PyQt5.QtGui import QPainter, QBrush, QColor, QFont
from PyQt5.QtCore import Qt, QTimer, QRect, QPoint, QSize
import queue
import numpy as np

import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

# Initial file path (can be changed or loaded differently if needed)
# Ensure this file exists or handle FileNotFoundError appropriately
DEFAULT_FILE_PATH = r"aa.txt"


class BlinkingBlock(QWidget):
    def __init__(self, frequency, text="", color0=QColor(255, 255, 255), color1=QColor(0, 0, 0), parent=None):
        super().__init__(parent)

        self.frequency = frequency
        self.state = 0
        self.color0 = color0
        self.color1 = color1
        self.current_color = self.color0

        self.text = text
        self.font_size = 10  # Default, will be updated by MainWindow
        self.font_color = QColor(150, 200, 200)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.toggle_color)

        self.blinking_enabled = False
        self.setAutoFillBackground(False)

    def set_text(self, text, font_size=None, font_color=None):
        self.text = text
        if font_size is not None:
            self.font_size = font_size
        if font_color is not None:
            self.font_color = font_color
        self.update()

    def reset(self):
        self.state = 0
        self.current_color = self.color0
        self.update()

    def toggle_color(self):
        if not self.blinking_enabled:
            # Ensure it rests on color0 or a specific inactive color if blinking stops
            # If set to inactive by text, that color will persist until text changes
            if self.text != "": # only revert to color0 if it has text
                 self.current_color = self.color0
            self.update()
            return
        self.state = 1 - self.state
        self.current_color = self.color0 if self.state == 0 else self.color1
        self.update()

    def start_blinking(self):
        if self.frequency > 0 and self.text != "": # Only blink if there's text and frequency is positive
            if not self.blinking_enabled:
                self.blinking_enabled = True
                self.timer.start(round(1000 / self.frequency))
                # self.toggle_color() # Optional: to make it change color immediately on start
            # Ensure it's not on the dim color if it was previously empty
            if self.current_color == QColor(64,64,64):
                self.current_color = self.color0
            self.update()

    def stop_blinking(self):
        self.blinking_enabled = False
        if self.timer.isActive():
            self.timer.stop()
        self.reset() # Resets to color0

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QBrush(self.current_color, Qt.SolidPattern))
        painter.setPen(Qt.NoPen)

        rect_width = self.width()
        rect_height = self.height()

        painter.drawRoundedRect(0, 0, rect_width, rect_height, 20, 20)

        painter.setPen(self.font_color)
        painter.setFont(QFont("Segoe UI", self.font_size))
        painter.drawText(0, 0, rect_width, rect_height, Qt.AlignCenter, self.text)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        # Typer related variables
        self.df = typer.load_dataset()
        self.current_input = ''
        self.matched_candidates = pd.DataFrame()
        self.selecting_match = False
        self.last_index = 0
        self.output_string = ""
        self.file_path = DEFAULT_FILE_PATH


        self.is_fullscreen = False
        self.layout_rect_view = QRect() # Stores the current position and size of the 50:30 layout space
        self.section_width = 0
        self.section_height = 0

        self.setWindowTitle("SSVEP Keyboard Interface – Developed by 蘇以恩、陳毅翔、顏辰旭、劉宛騏")
        
        # Initial window size based on screen
        screen_geometry = QApplication.primaryScreen().geometry()
        initial_width = int(screen_geometry.width() * 0.8)
        initial_height = int(screen_geometry.height() * 0.8)
        # Center the initial window
        initial_x = (screen_geometry.width() - initial_width) // 2
        initial_y = (screen_geometry.height() - initial_height) // 2
        self.setGeometry(initial_x, initial_y, initial_width, initial_height)


        # Main widget to hold all custom-placed elements
        # This widget itself will have its background painted in paintEvent
        self.main_container_widget = QWidget()
        self.setCentralWidget(self.main_container_widget)

        self._create_blinking_blocks()
        self._create_text_displays()
        self._create_plot_canvas()
        self._create_start_stop_button()

        self.blinking_active = False
        self.start_stop_button.clicked.connect(self.toggle_blinking_and_processing)

        self.plot_data_queue = queue.Queue()
        self.new_input_queue = queue.Queue()

        self.update_timer = QTimer(self)
        self.update_timer.setInterval(100) #ms
        self.update_timer.timeout.connect(self.update_all)
        self.update_timer.start()

        # Timer for reading file and updating typer
        #self.typer_update_timer = QTimer(self)
        #self.typer_update_timer.timeout.connect(self.run_typer_update)
        # Typer update will be started/stopped by the main start/stop button

        self.setStyleSheet("""
            QMainWindow {
                background-color: #101010; /* Margin color */
            }
            QWidget {
                background-color: #1e1e1e; /* Default background for widgets if not styled otherwise */
                color: #ffffff;
                font-family: 'Segoe UI', sans-serif;
            }
            QTextEdit {
                background-color: #2e2e2e;
                border: 1px solid #444;
                border-radius: 8px;
                padding: 8px;
                color: #00ffcc; /* Default text color for QTextEdit */
            }
            QPushButton {
                background-color: #3a3a3a;
                border: 1px solid #555;
                border-radius: 8px;
                padding: 5px; /* Adjusted padding */
                font-size: 14px; /* Base font size, will be adjusted */
                color: white;
            }
            QPushButton:hover {
                background-color: #505050;
            }
            QLabel { /* Though not explicitly used as standalone, good to have */
                color: #ffffff;
                font-size: 16px;
            }
        """)
        self.resize_elements() # Initial layout calculation based on window size

    def _calculate_layout_geometry(self, window_width, window_height):
        layout_aspect_ratio = 50.0 / 30.0

        potential_layout_width_w = window_width
        potential_layout_height_w = window_width / layout_aspect_ratio

        potential_layout_height_h = window_height
        potential_layout_width_h = window_height * layout_aspect_ratio

        if potential_layout_height_w <= window_height:
            self.layout_width = int(potential_layout_width_w)
            self.layout_height = int(potential_layout_height_w)
        else:
            self.layout_width = int(potential_layout_width_h)
            self.layout_height = int(potential_layout_height_h)

        margin_x = (window_width - self.layout_width) // 2
        margin_y = (window_height - self.layout_height) // 2

        self.layout_rect_view = QRect(margin_x, margin_y, self.layout_width, self.layout_height)

        if self.layout_width > 0 and self.layout_height > 0:
            self.section_width = self.layout_width / 50.0
            self.section_height = self.layout_height / 30.0 # Should be same as section_width
        else:
            self.section_width = 0
            self.section_height = 0

    def _get_widget_rect_from_grid(self, col_start, row_start, col_end, row_end):
        # Grid coords are 1-indexed
        x = self.layout_rect_view.x() + (col_start - 1) * self.section_width
        y = self.layout_rect_view.y() + (row_start - 1) * self.section_height
        width = (col_end - col_start + 1) * self.section_width
        height = (row_end - row_start + 1) * self.section_height
        return QRect(int(x), int(y), int(width), int(height))

    def _create_blinking_blocks(self):
        self.blinking_blocks_config = [
            # ㇐㇑㇓㇔㇕  ↵←
            (2, 2, 9, 9, 8, "㇐"), (12, 2, 19, 9, 13, "㇑"), (22, 2, 29, 9, 10, "㇓"),
            (2, 12, 9, 19, 11, "㇔"), (12, 12, 19, 19, 15, "㇕"), (22, 12, 29, 19, 12, ""),
            (2, 22, 9, 29, 14, "↵"), (12, 22, 19, 29, 9, "←"),
        ]
        self.blinking_blocks_widgets = []
        for config in self.blinking_blocks_config:
            block = BlinkingBlock(
                frequency=config[4], text=config[5], parent=self.main_container_widget
            )
            self.blinking_blocks_widgets.append(block)

    def _create_text_displays(self):
        self.top_text_display = QTextEdit(self.main_container_widget)
        self.top_text_display.setReadOnly(True)
        self.top_text_display.setFont(QFont("Segoe UI", 10)) # Base size
        self.top_text_display.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.top_text_display.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        self.text_display = QTextEdit(self.main_container_widget)
        self.text_display.setReadOnly(True)
        self.text_display.setFont(QFont("Segoe UI", 12)) # Base size

    def _create_plot_canvas(self):
        # FigureCanvas takes care of its own background by default
        self.canvas = FigureCanvas(plt.Figure(facecolor='#2e2e2e')) # Match QTextEdit bg
        self.canvas.setParent(self.main_container_widget)
        
        self.ax = self.canvas.figure.add_subplot(121)
        self.ax.set_facecolor('#2e2e2e') # Plot area background
        self.ax.tick_params(axis='x', colors='white')
        self.ax.tick_params(axis='y', colors='white')
        self.ax.spines['bottom'].set_color('white')
        self.ax.spines['top'].set_color('white')
        self.ax.spines['left'].set_color('white')
        self.ax.spines['right'].set_color('white')


        self.current_datapoint = 0
        self.datapoints = np.array([])
        self.x_data = np.array([])
        self.y_data = np.array([])
        self.line, = self.ax.plot(self.x_data, self.y_data, color='#00ffcc')

        self.prob = np.zeros(8)
        self.entropy = 0
        self.pred = 0
        self.prob_n_ent = self.canvas.figure.add_subplot(122)
        self.prob_n_ent.set_facecolor('#2e2e2e')
        self.prob_n_ent.tick_params(axis='x', colors='white')
        self.prob_n_ent.tick_params(axis='y', colors='white')
        self.prob_n_ent.spines['bottom'].set_color('white')
        self.prob_n_ent.spines['top'].set_color('white')
        self.prob_n_ent.spines['left'].set_color('white')
        self.prob_n_ent.spines['right'].set_color('white')


        self.prob_n_ent_data = np.zeros(9)
        self.bar_container = self.prob_n_ent.bar(np.arange(9), self.prob_n_ent_data, color='cyan')
        self.prob_n_ent.set_ylim(0, 1)
        self.prob_n_ent.set_xlim(-1, 9)
        self.prob_n_ent.set_xticks(np.arange(9))
        self.prob_n_ent.set_xticklabels(['8', '9', '10', '11', '12', '13', '14', '15', 'E'], color='white')
        self.canvas.figure.tight_layout()

    def _create_start_stop_button(self):
        self.start_stop_button = QPushButton("Start", self.main_container_widget)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.resize_elements()

    def paintEvent(self, event):
        # This QMainWindow's paintEvent is for the margins.
        # The central widget (main_container_widget) will have its own background,
        # and layout_rect_view is drawn on main_container_widget.
        painter = QPainter(self)
        # Fill entire window with margin color (e.g. very dark gray)
        painter.fillRect(self.rect(), QColor(10, 10, 10))
        
        # Then draw the layout_space background on top of the margin color
        # This layout_rect_view is in coordinates relative to the QMainWindow
        painter.fillRect(self.layout_rect_view, QColor(30, 30, 30)) # Layout area background
        # Child widgets are parented to main_container_widget, which IS the QMainWindow's central widget.
        # So their geometry should be relative to QMainWindow.

    def resize_elements(self):
        window_size = self.size()
        self._calculate_layout_geometry(window_size.width(), window_size.height())

        if self.section_width <= 0 or self.section_height <= 0: return

        for i, block_widget in enumerate(self.blinking_blocks_widgets):
            config = self.blinking_blocks_config[i]
            grid_rect = self._get_widget_rect_from_grid(config[0], config[1], config[2], config[3])
            block_widget.setGeometry(grid_rect)
            font_size = max(8, int(min(grid_rect.width(), grid_rect.height()) / 8)) # Adjust divisor for text fit
            block_widget.set_text(block_widget.text, font_size=font_size) # Update text and font
            block_widget.update()

        rect_top_text = self._get_widget_rect_from_grid(31, 2, 49, 4)
        self.top_text_display.setGeometry(rect_top_text)
        font_size_top_text = int(rect_top_text.height() * 0.2) # Adjust factor for readability
        self.top_text_display.setFont(QFont("Segoe UI", font_size_top_text))

        rect_text_display = self._get_widget_rect_from_grid(31, 6, 49, 19)
        self.text_display.setGeometry(rect_text_display)
        font_size_text_display = max(8, int(rect_text_display.height() * 0.05)) # Adjust factor
        self.text_display.setFont(QFont("Segoe UI", font_size_text_display))

        rect_canvas = self._get_widget_rect_from_grid(21, 21, 49, 29)
        self.canvas.setGeometry(rect_canvas)
        try:
            self.canvas.figure.tight_layout() # Adjust plot layout
        except Exception: # Sometimes tight_layout fails on very small sizes
            pass
        self.canvas.draw_idle()


        # Start/Stop Button: Sections (24-26, 30) (last row of 30-row grid)
        rect_button = self._get_widget_rect_from_grid(24, 30, 26, 30)
        self.start_stop_button.setGeometry(rect_button)
        font_size_button = max(8, int(rect_button.height() * 0.35))
        self.start_stop_button.setFont(QFont("Segoe UI", font_size_button))

        self.main_container_widget.update() # Redraw the background of layout space if needed
        self.update() # Redraw main window (margins)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_F11:
            if self.is_fullscreen:
                self.showNormal()
            else:
                self.showFullScreen()
            self.is_fullscreen = not self.is_fullscreen
        super().keyPressEvent(event)

    def toggle_blinking_and_processing(self):
        self.blinking_active = not self.blinking_active
        if self.blinking_active:
            self.start_stop_button.setText("Stop")
            #self.typer_update_timer.start(500) # Start file reading timer
            for block_widget in self.blinking_blocks_widgets:
                if block_widget.text != '':
                    block_widget.start_blinking()
        else:
            self.start_stop_button.setText("Start")
            #self.typer_update_timer.stop() # Stop file reading timer
            for block_widget in self.blinking_blocks_widgets:
                block_widget.stop_blinking()
        self.main_container_widget.update()

    def change_blinking_block_texts(self, new_texts):
        # new_texts should be a list of 8 strings
        for i, block_widget in enumerate(self.blinking_blocks_widgets):
            if i < len(new_texts):
                current_text = new_texts[i]
                # Font size is handled by resize_elements, just update text
                block_widget.set_text(current_text, font_size=block_widget.font_size)

                if current_text == '':
                    block_widget.stop_blinking() # Stops timer, resets to color0
                    block_widget.current_color = QColor(64, 64, 64) # Override to dim
                    block_widget.blinking_enabled = False # Explicitly mark as not to blink
                else:
                    # If it's supposed to be blinking now (globally)
                    if self.blinking_active:
                        block_widget.start_blinking()
                    else: # Globally not blinking, ensure block is also stopped and on color0
                        block_widget.stop_blinking() # This resets color to color0
            block_widget.update()

    def update_all(self):
        self.update_plot()
        self.update_typer()

    # A function only for demonstration purposes, to show how typer updates, no longer used
    # Instead, new_typer_input is called by main when a new input is detected via analyze module
    def run_typer_update(self):
        try:
            with open(self.file_path, "r", encoding="utf-8") as file:
                content = file.read()
            
            advance = 1 # Or determine dynamically if needed
            if self.last_index + advance <= len(content):
                input_key = content[self.last_index : self.last_index + advance]
                
                result, block_texts, self.current_input, self.matched_candidates, self.selecting_match = \
                    typer.Typer(input_key, self.current_input, self.matched_candidates, 
                                self.selecting_match)
                
                if result == "delete_command":
                    self.output_string = self.output_string[:-1]
                elif result is None: # No valid input/char from typer
                    pass
                elif result.startswith("error"): # typer uses "error1", "error2", etc.
                    self.output_string += f" <{result}> " # Show error in output
                else: # A character was typed
                    self.output_string += result
                
                self.text_display.setText(self.output_string)
                # convert numbers to strokes for display
                stroke_map = {
                    '1': '㇐',
                    '2': '㇑',
                    '3': '㇓',
                    '4': '㇔',
                    '5': '㇕',
                    '6': 'X',
                    '7': '↵',
                    '8': '←',
                }
                converted_current_input = ''.join(stroke_map.get(ch, ch) for ch in self.current_input)
                self.top_text_display.setText(converted_current_input)
                print(f"Current Input: {converted_current_input}")
                converted_block_texts = [
                    ''.join(stroke_map.get(ch, ch) for ch in text)
                    for text in block_texts
                ]
                print(f"Block Texts: {converted_block_texts}")
                self.change_blinking_block_texts(converted_block_texts)
                self.last_index += advance
            # else: No more content to read, or end of content reached.
            #     self.text_display.setText(self.output_string) # Ensure final output is displayed

        except FileNotFoundError:
            self.text_display.setText(f"File not found: {self.file_path}")
            self.typer_update_timer.stop() # Stop if file not found
            self.start_stop_button.setText("Start")
            self.blinking_active = False
        except Exception as e:
            self.text_display.setText(f"Error during typer update: {str(e)}")
            # Optionally stop the timer on other critical errors
            # self.typer_update_timer.stop()

    def update_typer(self):
        new_input_processed = False
        while not self.new_input_queue.empty():
            input_key = self.new_input_queue.get_nowait()
            result, block_texts, self.current_input, self.matched_candidates, self.selecting_match = \
                typer.Typer(input_key, self.current_input, self.matched_candidates,
                            self.selecting_match)
            if result == "delete_command":
                self.output_string = self.output_string[:-1]
            elif result is None: # No valid input/char from typer
                pass
            elif result.startswith("error"): # typer uses "error1", "error2", etc.
                self.output_string += f" <{result}> " # Show error in output
            else: # A character was typed
                self.output_string += result
            self.text_display.setText(self.output_string)
            stroke_map = {
                '1': '㇐',
                '2': '㇑',
                '3': '㇓',
                '4': '㇔',
                '5': '㇕',
                '6': 'X',
                '7': '↵',
                '8': '←',
            }
            converted_current_input = ''.join(stroke_map.get(ch, ch) for ch in self.current_input)
            self.top_text_display.setText(converted_current_input)
            print(f"Current Input: {converted_current_input}")
            converted_block_texts = [
                ''.join(stroke_map.get(ch, ch) for ch in text)
                for text in block_texts
            ]
            print(f"Block Texts: {converted_block_texts}")
            self.change_blinking_block_texts(converted_block_texts)
            new_input_processed = True
        if new_input_processed:
            # If new input was processed, update the text displays
            self.text_display.update()
            self.top_text_display.update()

    def new_typer_input(self, input_key):
        self.new_input_queue.put(str(input_key))

    def update_plot(self):
        new_data_processed = False
        while not self.plot_data_queue.empty():
            all_data = self.plot_data_queue.get_nowait() # Use get_nowait or handle Empty exception
            data = all_data['data']
            self.pred = all_data['pred']
            self.prob = np.array(all_data['prob']) # Ensure it's a numpy array
            self.entropy = all_data['entropy']

            new_datapoints = np.arange(self.current_datapoint, self.current_datapoint + len(data))
            self.current_datapoint += len(data)
            self.datapoints = np.concatenate((self.datapoints, new_datapoints))
            self.x_data = self.datapoints / 250.0
            self.y_data = np.concatenate((self.y_data, np.array(data)))

            if len(self.x_data) > 750: # Keep last 750 points (3 seconds of data at 250Hz)
                self.datapoints = self.datapoints[-750:]
                self.x_data = self.x_data[-750:]
                self.y_data = self.y_data[-750:]
            new_data_processed = True

        if new_data_processed: # Only update plot arrays if new data was processed
            if self.prob.ndim == 0 or self.prob.size == 0: # Handle case where prob might be empty/scalar
                 current_probs = np.zeros(8)
            else:
                 current_probs = self.prob[:8] if self.prob.size >=8 else np.pad(self.prob, (0,8-self.prob.size))


            self.prob_n_ent_data = np.concatenate((current_probs, np.array([self.entropy])))
            
            self.line.set_data(self.x_data, self.y_data)
            for i, patch_bar in enumerate(self.bar_container.patches):
                if i < len(self.prob_n_ent_data):
                    patch_bar.set_height(self.prob_n_ent_data[i])
                    patch_bar.set_color('cyan' if i < 8 else '#ff6347') # Tomato red for entropy

            self.ax.relim()
            self.ax.autoscale_view()
            # self.prob_n_ent.relim() # Ylim is fixed, Xlim is fixed
            # self.prob_n_ent.autoscale_view()
            self.canvas.draw_idle()

    def put_new_plot_data(self, data, pred, prob, entropy):
        self.plot_data_queue.put({'data': data, 'pred': pred, 'prob': prob, 'entropy': entropy})

    def closeEvent(self, event):
        # Clean up timers explicitly if they might cause issues
        self.update_timer.stop()
        #self.typer_update_timer.stop()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    # Ensure stroke_typer module is available
    try:
        typer.load_dataset() # Test if typer can load its data
    except Exception as e:
        print(f"Error initializing typer: {e}")
        # Show an error message to the user
        error_dialog = QErrorMessage()
        error_dialog.showMessage(f"Could not initialize the typing module: {e}. Please ensure 'stroke_typer.py' and its data are accessible.")
        error_dialog.exec_()
        sys.exit(1) # Exit if essential component fails

    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
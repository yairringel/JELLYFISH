#!/usr/bin/env python3
"""
Jellyfish Motor Controller GUI - PyQt5 Application
Controls Arduino-based stepper motor parameters and motion sequences
"""

import sys
import serial
import serial.tools.list_ports
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGroupBox, QLabel, QSpinBox, QSlider, QPushButton, QComboBox,
    QTextEdit, QSplitter, QFormLayout
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QObject
from PyQt5.QtGui import QFont, QColor

class SerialReader(QObject):
    """Thread worker to read serial data without blocking UI"""
    data_received = pyqtSignal(str)
    
    def __init__(self, serial_port):
        super().__init__()
        self.serial_port = serial_port
        self.running = True
        self.timer = QTimer()
        self.timer.timeout.connect(self.readData)
    
    def run(self):
        self.timer.start(100)  # Check every 100ms
    
    def readData(self):
        try:
            if self.serial_port and self.serial_port.is_open and self.serial_port.in_waiting:
                data = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                if data:
                    self.data_received.emit(data)
        except Exception as e:
            pass
    
    def stop(self):
        self.timer.stop()
        self.running = False

class JellyfishController(QMainWindow):
    def __init__(self):
        super().__init__()
        self.serial_port = None
        self.reader_worker = None
        self.initUI()
        self.loadPorts()
    
    def initUI(self):
        self.setWindowTitle("Jellyfish Motor Controller")
        self.setGeometry(100, 100, 1200, 700)
        
        # Main widget
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout()
        
        # Left panel - Controls
        left_panel = QWidget()
        left_layout = QVBoxLayout()
        
        # Serial connection group
        serial_group = QGroupBox("Serial Connection")
        serial_layout = QHBoxLayout()
        self.port_combo = QComboBox()
        self.port_combo.setMinimumWidth(150)
        serial_layout.addWidget(QLabel("Port:"))
        serial_layout.addWidget(self.port_combo)
        self.connect_btn = QPushButton("Connect")
        self.connect_btn.clicked.connect(self.toggleConnection)
        serial_layout.addWidget(self.connect_btn)
        self.status_label = QLabel("Disconnected")
        self.status_label.setStyleSheet("color: red;")
        serial_layout.addWidget(self.status_label)
        serial_group.setLayout(serial_layout)
        left_layout.addWidget(serial_group)
        
        # Parameters group
        params_group = QGroupBox("Motion Parameters")
        params_layout = QFormLayout()
        
        # Create spinbox + slider pairs for each parameter
        self.params = {}
        param_ranges = {
            'DIP Position': ('DIP', -1000, 0, -800),
            'High Position': ('HIGH', 0, 10000, 4000),
            'Fast Accel': ('FACCEL', 1000, 20000, 10000),
            'Slow Decel': ('SDEC', 100, 5000, 1250),
            'Return Speed': ('RSPD', 100, 2000, 800),
            'Max Speed': ('MAXSPD', 1000, 10000, 6000),
            'Jog Steps': ('JSTEP', 10, 500, 100),
            'Jog Speed': ('JSPD', 100, 3000, 1000),
            'Jog Accel': ('JACC', 100, 5000, 2000),
        }
        
        for label, (key, min_val, max_val, default) in param_ranges.items():
            spinbox = QSpinBox()
            spinbox.setRange(min_val, max_val)
            spinbox.setValue(default)
            spinbox.setMinimumWidth(100)
            
            slider = QSlider(Qt.Horizontal)
            slider.setRange(min_val, max_val)
            slider.setValue(default)
            
            # Connect spinbox and slider
            spinbox.valueChanged.connect(slider.setValue)
            slider.valueChanged.connect(spinbox.setValue)
            spinbox.valueChanged.connect(lambda val, k=key: self.onParameterChanged(k, val))
            
            param_row = QHBoxLayout()
            param_row.addWidget(spinbox)
            param_row.addWidget(slider)
            
            params_layout.addRow(QLabel(label), param_row)
            self.params[key] = {'spinbox': spinbox, 'slider': slider}
        
        params_group.setLayout(params_layout)
        left_layout.addWidget(params_group)
        
        # Motion control group
        motion_group = QGroupBox("Motion Control")
        motion_layout = QVBoxLayout()
        
        cycles_layout = QHBoxLayout()
        cycles_layout.addWidget(QLabel("Cycles:"))
        self.cycles_spinbox = QSpinBox()
        self.cycles_spinbox.setRange(1, 100)
        self.cycles_spinbox.setValue(1)
        self.cycles_spinbox.setMinimumWidth(100)
        cycles_layout.addWidget(self.cycles_spinbox)
        cycles_layout.addStretch()
        motion_layout.addLayout(cycles_layout)
        
        # Buttons
        button_layout = QHBoxLayout()
        self.go_btn = QPushButton("▶ GO")
        self.go_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 8px;")
        self.go_btn.clicked.connect(self.sendGo)
        self.go_btn.setEnabled(False)
        button_layout.addWidget(self.go_btn)
        
        self.jog_btn = QPushButton("↗ JOG")
        self.jog_btn.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold; padding: 8px;")
        self.jog_btn.clicked.connect(self.sendJog)
        self.jog_btn.setEnabled(False)
        button_layout.addWidget(self.jog_btn)
        
        self.stop_btn = QPushButton("⏹ STOP")
        self.stop_btn.setStyleSheet("background-color: #f44336; color: white; font-weight: bold; padding: 8px;")
        self.stop_btn.clicked.connect(self.sendStop)
        self.stop_btn.setEnabled(False)
        button_layout.addWidget(self.stop_btn)
        
        motion_layout.addLayout(button_layout)
        motion_group.setLayout(motion_layout)
        left_layout.addWidget(motion_group)
        
        left_layout.addStretch()
        left_panel.setLayout(left_layout)
        
        # Right panel - Feedback
        right_panel = QWidget()
        right_layout = QVBoxLayout()
        
        feedback_group = QGroupBox("Serial Feedback")
        feedback_layout = QVBoxLayout()
        self.feedback_text = QTextEdit()
        self.feedback_text.setReadOnly(True)
        self.feedback_text.setFont(QFont("Courier", 9))
        feedback_layout.addWidget(self.feedback_text)
        feedback_group.setLayout(feedback_layout)
        right_layout.addWidget(feedback_group)
        
        right_panel.setLayout(right_layout)
        
        # Splitter
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([500, 300])
        
        main_layout.addWidget(splitter)
        main_widget.setLayout(main_layout)
    
    def loadPorts(self):
        """Load available COM ports"""
        ports = [port.device for port in serial.tools.list_ports.comports()]
        self.port_combo.clear()
        if ports:
            self.port_combo.addItems(ports)
            # Try to select COM3 if available
            if 'COM3' in ports:
                self.port_combo.setCurrentText('COM3')
        else:
            self.port_combo.addItem("No ports found")
    
    def toggleConnection(self):
        """Connect or disconnect from serial port"""
        if not self.serial_port or not self.serial_port.is_open:
            self.connectSerial()
        else:
            self.disconnectSerial()
    
    def connectSerial(self):
        """Open serial connection"""
        port = self.port_combo.currentText()
        if port == "No ports found":
            self.log("No serial ports available!")
            return
        
        try:
            self.serial_port = serial.Serial(port, 9600, timeout=1)
            self.status_label.setText("Connected")
            self.status_label.setStyleSheet("color: green;")
            self.connect_btn.setText("Disconnect")
            self.go_btn.setEnabled(True)
            self.jog_btn.setEnabled(True)
            self.stop_btn.setEnabled(True)
            self.log(f"Connected to {port}")
            
            # Start reader with timer
            self.reader_worker = SerialReader(self.serial_port)
            self.reader_worker.data_received.connect(self.onDataReceived)
            self.reader_worker.run()
            
            # Request current parameters
            self.sendRaw("?")
        except Exception as e:
            self.log(f"Connection failed: {e}")
    
    def disconnectSerial(self):
        """Close serial connection"""
        if self.reader_worker:
            self.reader_worker.stop()
        
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
        
        self.status_label.setText("Disconnected")
        self.status_label.setStyleSheet("color: red;")
        self.connect_btn.setText("Connect")
        self.go_btn.setEnabled(False)
        self.jog_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        self.log("Disconnected")
    
    def onParameterChanged(self, param, value):
        """Send parameter change to Arduino"""
        if self.serial_port and self.serial_port.is_open:
            cmd = f"P:{param}:{value}\n"
            self.serial_port.write(cmd.encode())
    
    def sendGo(self):
        """Send GO command"""
        cycles = self.cycles_spinbox.value()
        self.sendRaw(f"G{cycles}")
    
    def sendJog(self):
        """Send JOG command"""
        steps = self.params['JSTEP']['spinbox'].value()
        self.sendRaw(f"JOG{steps}")
    
    def sendStop(self):
        """Send STOP command"""
        self.sendRaw("S")
    
    def sendRaw(self, cmd):
        """Send raw command to Arduino"""
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.write((cmd + "\n").encode())
            self.log(f">> {cmd}")
    
    def onDataReceived(self, data):
        """Handle data received from Arduino"""
        self.log(f"<< {data}")
        
        # Parse parameter feedback
        if data.startswith("PARAMS|"):
            self.parseParameters(data)
    
    def parseParameters(self, data):
        """Parse parameter string from Arduino"""
        # Format: PARAMS|DIP:-800|HIGH:4000|...
        parts = data.split('|')
        for part in parts[1:]:
            if ':' in part:
                key, value = part.split(':')
                if key in self.params:
                    try:
                        val = int(value)
                        self.params[key]['spinbox'].blockSignals(True)
                        self.params[key]['spinbox'].setValue(val)
                        self.params[key]['spinbox'].blockSignals(False)
                    except:
                        pass
    
    def log(self, message):
        """Add message to feedback text"""
        self.feedback_text.append(message)
        # Auto-scroll to bottom
        self.feedback_text.verticalScrollBar().setValue(
            self.feedback_text.verticalScrollBar().maximum()
        )
    
    def closeEvent(self, event):
        """Clean up on close"""
        self.disconnectSerial()
        event.accept()

def main():
    app = QApplication(sys.argv)
    controller = JellyfishController()
    controller.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()

import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QTextEdit, QLabel
import numpy as np

class GraphPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        
        # Set up Matplotlib Canvas
        self.fig = Figure(figsize=(5, 6), dpi=100)
        self.canvas = FigureCanvas(self.fig)
        self.layout.addWidget(self.canvas)
        
        self.ax1 = self.fig.add_subplot(211)
        self.ax2 = self.fig.add_subplot(212)
        
        self.fig.tight_layout(pad=3.0)
        
        # History data
        self.vel_history = []
        self.drag_history = []
        self.lift_history = []
        self.load_history = []
        
        # Diagnostics
        self.layout.addWidget(QLabel("Aerodynamic Diagnostics:"))
        self.text_diagnostics = QTextEdit()
        self.text_diagnostics.setReadOnly(True)
        self.text_diagnostics.setStyleSheet("QTextEdit { background-color: #1e1e1e; color: #dcdcdc; }")
        self.layout.addWidget(self.text_diagnostics)

    def update_data(self, aero_data):
        vel = aero_data["velocity"]
        drag = aero_data["drag"]
        lift = aero_data["lift"]
        load = aero_data["cornering_load"]
        
        # Store data up to 50 points
        self.vel_history.append(vel)
        self.drag_history.append(drag)
        self.lift_history.append(lift)
        self.load_history.append(load)
        
        if len(self.vel_history) > 50:
            self.vel_history.pop(0)
            self.drag_history.pop(0)
            self.lift_history.pop(0)
            self.load_history.pop(0)
            
        self.ax1.clear()
        self.ax2.clear()
        
        # We plot against time/index since velocity can go up and down
        x = range(len(self.vel_history))
        
        self.ax1.plot(x, self.drag_history, 'r-', label="Drag (N)")
        self.ax1.plot(x, self.lift_history, 'b-', label="Lift (N)")
        self.ax1.set_title("Lift & Drag Over Time")
        self.ax1.legend()
        self.ax1.grid(True)
        
        self.ax2.plot(x, self.load_history, 'g-', label="Aero Load (N)")
        self.ax2.set_title("Cornering Load")
        self.ax2.legend()
        self.ax2.grid(True)
        
        self.canvas.draw()

    def update_diagnostics(self, issues):
        if not issues:
            self.text_diagnostics.setHtml("<span style='color: green;'>No aerodynamic issues detected.</span>")
            return
            
        html = "<ul>"
        for issue in issues:
            html += f"<li><b>Warning:</b> {issue['issue']}<br><span style='color: #4CAF50;'>{issue['fix']}</span></li><br>"
        html += "</ul>"
        self.text_diagnostics.setHtml(html)

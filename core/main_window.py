import os
import csv
from PyQt5.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QMessageBox, QFileDialog
from core.control_panel import ControlPanel
from core.viewport import Viewport
from core.graph_panel import GraphPanel
from core.aero_engine import AeroEngine
from PyQt5.QtCore import QTimer

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AeroSim Pro")
        self.resize(1600, 900)
        
        self.engine = AeroEngine()
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QHBoxLayout(central_widget)
        
        self.control_panel = ControlPanel()
        self.viewport = Viewport()
        self.graph_panel = GraphPanel()
        
        # Adjust panel widths via stretch factors (Left 1, Middle 3, Right 1)
        layout.addWidget(self.control_panel, 1)
        layout.addWidget(self.viewport, 3)
        layout.addWidget(self.graph_panel, 1)
        
        # Connect signals
        self.control_panel.load_model_signal.connect(self.load_model)
        self.control_panel.export_data_signal.connect(self.export_data)
        self.control_panel.export_model_signal.connect(self.export_model)
        self.control_panel.parameters_changed_signal.connect(self.on_parameters_changed)
        self.control_panel.streamlines_toggled_signal.connect(self.viewport.set_show_streamlines)
        self.control_panel.transform_apply_signal.connect(self.apply_transform)
        
        self.viewport.set_part_selected_callback(self.control_panel.update_selected_part)
        
        # Timer for continuous simulation updates
        self.sim_timer = QTimer()
        self.sim_timer.timeout.connect(self.simulation_step)
        self.sim_timer.start(100) # 10 Hz updates for the graphs

    def load_model(self, filepath):
        try:
            parts = self.engine.load_geometry(filepath)
            self.viewport.load_parts(parts)
            self.statusBar().showMessage(f"Loaded {os.path.basename(filepath)} with {len(parts)} parts.")
        except Exception as e:
            QMessageBox.critical(self, "Error Loading Model", str(e))

    def on_parameters_changed(self, vel, density, angle, ctype, cmode):
        self.engine.update_parameters(vel, density, angle, ctype, cmode)
        self.viewport.set_velocity(vel)

    def apply_transform(self, tx, ty, tz, rx, ry, rz, scale):
        idx = self.viewport.selected_part_index
        if idx >= 0:
            self.viewport.apply_transform(idx, tx, ty, tz, rx, ry, rz, scale)
            self.statusBar().showMessage(f"Applied transform to part {idx}")
            # Refresh streamlines if geometry moved
            self.viewport.generate_streamlines()

    def simulation_step(self):
        if not self.engine.parts:
            return
            
        # Calculate aero data
        data = self.engine.calculate_aerodynamics()
        self.graph_panel.update_data(data)
        
        # Run diagnostics
        issues = self.engine.run_diagnostics()
        self.graph_panel.update_diagnostics(issues)
        
        # Extract indices of parts with issues to highlight them
        warning_indices = [issue["part_index"] for issue in issues if issue["part_index"] >= 0]
        self.viewport.update_highlight(warning_indices)

    def export_data(self):
        if not self.graph_panel.vel_history:
            QMessageBox.warning(self, "Export", "No data to export.")
            return
            
        filepath, _ = QFileDialog.getSaveFileName(self, "Save CSV", "", "CSV Files (*.csv)")
        if filepath:
            with open(filepath, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["Velocity(km/h)", "Drag(N)", "Lift(N)", "CorneringLoad(N)"])
                for i in range(len(self.graph_panel.vel_history)):
                    writer.writerow([
                        self.graph_panel.vel_history[i],
                        self.graph_panel.drag_history[i],
                        self.graph_panel.lift_history[i],
                        self.graph_panel.load_history[i]
                    ])
            self.statusBar().showMessage("Data exported successfully.")

    def export_model(self):
        if not self.engine.parts:
            QMessageBox.warning(self, "Export", "No model loaded.")
            return
            
        filepath, _ = QFileDialog.getSaveFileName(self, "Save STL", "", "STL Files (*.stl)")
        if filepath:
            # Merge all current parts and export
            import pyvista as pv
            combined = pv.PolyData()
            for part in self.engine.parts:
                combined = combined.merge(part)
            combined.save(filepath)
            self.statusBar().showMessage("Model exported successfully.")

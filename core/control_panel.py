from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QPushButton, QComboBox, 
                             QLabel, QSlider, QDoubleSpinBox, QCheckBox, 
                             QGroupBox, QFormLayout, QHBoxLayout, QFileDialog)
from PyQt5.QtCore import Qt, pyqtSignal

class ControlPanel(QWidget):
    # Signals to communicate with MainWindow
    load_model_signal = pyqtSignal(str)
    export_data_signal = pyqtSignal()
    export_model_signal = pyqtSignal()
    
    parameters_changed_signal = pyqtSignal(float, float, float, str, str) # vel, density, angle, type, mode
    streamlines_toggled_signal = pyqtSignal(bool)
    transform_apply_signal = pyqtSignal(float, float, float, float, float, float, float) # tx,ty,tz, rx,ry,rz, scale

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        
        # Load/Export Section
        self.btn_load = QPushButton("Load 3D Model (.stl, .stp)")
        self.btn_export_csv = QPushButton("Export Results (CSV)")
        self.btn_export_model = QPushButton("Export 3D Model")
        
        self.btn_load.clicked.connect(self.on_load_clicked)
        self.btn_export_csv.clicked.connect(self.export_data_signal.emit)
        self.btn_export_model.clicked.connect(self.export_model_signal.emit)
        
        self.layout.addWidget(self.btn_load)
        self.layout.addWidget(self.btn_export_csv)
        self.layout.addWidget(self.btn_export_model)
        
        # Settings Section
        settings_group = QGroupBox("Simulation Settings")
        settings_layout = QFormLayout()
        
        self.combo_type = QComboBox()
        self.combo_type.addItems(["Road Car", "F1 Car"])
        
        self.combo_mode = QComboBox()
        self.combo_mode.addItems(["Straight Line", "Cornering"])
        
        self.slider_vel = QSlider(Qt.Horizontal)
        self.slider_vel.setRange(0, 400)
        self.slider_vel.setValue(100)
        self.lbl_vel = QLabel("100 km/h")
        self.slider_vel.valueChanged.connect(self.on_vel_changed)
        
        self.spin_density = QDoubleSpinBox()
        self.spin_density.setRange(0.1, 2.0)
        self.spin_density.setValue(1.225)
        self.spin_density.setSingleStep(0.01)
        
        self.slider_angle = QSlider(Qt.Horizontal)
        self.slider_angle.setRange(-10, 45)
        self.slider_angle.setValue(5)
        self.lbl_angle = QLabel("5°")
        self.slider_angle.valueChanged.connect(self.on_angle_changed)
        
        self.check_streamlines = QCheckBox("Show Airflow Streamlines")
        self.check_streamlines.stateChanged.connect(self.on_streamlines_toggled)
        
        settings_layout.addRow("Car Type:", self.combo_type)
        settings_layout.addRow("Motion Mode:", self.combo_mode)
        settings_layout.addRow("Velocity:", self.slider_vel)
        settings_layout.addWidget(self.lbl_vel)
        settings_layout.addRow("Air Density:", self.spin_density)
        settings_layout.addRow("Wing Angle:", self.slider_angle)
        settings_layout.addWidget(self.lbl_angle)
        settings_layout.addWidget(self.check_streamlines)
        
        settings_group.setLayout(settings_layout)
        self.layout.addWidget(settings_group)
        
        # Connect settings changes to common emitter
        self.combo_type.currentTextChanged.connect(self.emit_parameters)
        self.combo_mode.currentTextChanged.connect(self.emit_parameters)
        self.spin_density.valueChanged.connect(self.emit_parameters)
        
        # Transform Section
        transform_group = QGroupBox("Edit Selected Part")
        transform_layout = QFormLayout()
        
        self.lbl_selected_part = QLabel("No part selected")
        transform_layout.addWidget(self.lbl_selected_part)
        
        self.spin_tx = QDoubleSpinBox(); self.spin_tx.setRange(-10, 10); self.spin_tx.setSingleStep(0.1)
        self.spin_ty = QDoubleSpinBox(); self.spin_ty.setRange(-10, 10); self.spin_ty.setSingleStep(0.1)
        self.spin_tz = QDoubleSpinBox(); self.spin_tz.setRange(-10, 10); self.spin_tz.setSingleStep(0.1)
        
        transform_layout.addRow("Translate X:", self.spin_tx)
        transform_layout.addRow("Translate Y:", self.spin_ty)
        transform_layout.addRow("Translate Z:", self.spin_tz)
        
        self.btn_apply_transform = QPushButton("Apply Transform")
        self.btn_apply_transform.clicked.connect(self.on_apply_transform)
        transform_layout.addWidget(self.btn_apply_transform)
        
        transform_group.setLayout(transform_layout)
        self.layout.addWidget(transform_group)
        
        self.layout.addStretch()

    def on_load_clicked(self):
        filepath, _ = QFileDialog.getOpenFileName(self, "Open 3D Model", "", "3D Models (*.stl *.obj *.step *.stp)")
        if filepath:
            self.load_model_signal.emit(filepath)

    def on_vel_changed(self, val):
        self.lbl_vel.setText(f"{val} km/h")
        self.emit_parameters()

    def on_angle_changed(self, val):
        self.lbl_angle.setText(f"{val}°")
        self.emit_parameters()

    def on_streamlines_toggled(self, state):
        self.streamlines_toggled_signal.emit(state == Qt.Checked)

    def emit_parameters(self):
        vel = float(self.slider_vel.value())
        density = self.spin_density.value()
        angle = float(self.slider_angle.value())
        ctype = self.combo_type.currentText()
        cmode = self.combo_mode.currentText()
        self.parameters_changed_signal.emit(vel, density, angle, ctype, cmode)

    def update_selected_part(self, index):
        if index >= 0:
            self.lbl_selected_part.setText(f"Selected Part: {index}")
        else:
            self.lbl_selected_part.setText("No part selected")
            
    def on_apply_transform(self):
        tx = self.spin_tx.value()
        ty = self.spin_ty.value()
        tz = self.spin_tz.value()
        # For simplicity, keeping rx,ry,rz,scale as 0 or 1.
        self.transform_apply_signal.emit(tx, ty, tz, 0.0, 0.0, 0.0, 1.0)

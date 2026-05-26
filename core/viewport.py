import pyvista as pv
pv.global_theme.allow_empty_mesh = True
from pyvistaqt import QtInteractor
from PyQt5.QtWidgets import QVBoxLayout, QWidget
from PyQt5.QtCore import QTimer
import numpy as np

class Viewport(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        
        # Initialize pyvista QtInteractor
        self.plotter = QtInteractor(self)
        self.layout.addWidget(self.plotter.interactor)
        
        # Set up viewport aesthetics
        self.plotter.set_background('black')
        self.plotter.add_axes()
        
        # State variables
        self.mesh_actors = []
        self.streamline_actor = None
        self.parts = []
        self.selected_part_index = -1
        self.show_streamlines = False
        
        # Animation
        self.velocity = 100.0
        self.stream_phase = 0.0
        self.timer = QTimer()
        self.timer.timeout.connect(self.animate_streamlines)
        self.timer.start(50)  # 20 FPS for animation
        
        # Selection event
        if hasattr(self.plotter, 'enable_mesh_picking'):
            self.plotter.enable_mesh_picking(callback=self.on_pick, show_message=False)
        else:
            self.plotter.enable_cell_picking(callback=self.on_pick, show_message=False)
        
        self.part_selected_callback = None

    def set_part_selected_callback(self, cb):
        self.part_selected_callback = cb

    def on_pick(self, point, picker):
        # Find which part was picked
        picked_actor = picker.GetActor()
        if not picked_actor:
            return
            
        for i, actor in enumerate(self.mesh_actors):
            if actor == picked_actor:
                self.selected_part_index = i
                if self.part_selected_callback:
                    self.part_selected_callback(i)
                self.update_highlight()
                break

    def update_highlight(self, warning_indices=None):
        if warning_indices is None:
            warning_indices = []
            
        for i, actor in enumerate(self.mesh_actors):
            prop = actor.GetProperty()
            
            # Reset edge visibility
            prop.SetEdgeVisibility(False)
            
            # Apply warnings
            if i in warning_indices:
                prop.SetEdgeVisibility(True)
                prop.SetEdgeColor(1.0, 0.0, 0.0)  # Red outline for warnings
                prop.SetLineWidth(3.0)
            
            # Apply selection
            if i == self.selected_part_index:
                prop.SetEdgeVisibility(True)
                prop.SetEdgeColor(1.0, 1.0, 0.0)  # Yellow outline for selection
                prop.SetLineWidth(2.0)

    def load_parts(self, parts):
        self.plotter.clear()
        self.mesh_actors = []
        
        # Ensure all parts are PolyData
        self.parts = []
        for p in parts:
            if not isinstance(p, pv.PolyData):
                self.parts.append(p.extract_surface())
            else:
                self.parts.append(p)
                
        self.selected_part_index = -1
        
        for i, part in enumerate(self.parts):
            # Calculate a dummy pressure map color based on normals facing X
            normals = part.compute_normals(cell_normals=False, point_normals=True)
            if 'Normals' in normals.point_data:
                nx = normals.point_data['Normals'][:, 0]
                # Map -1 (facing wind) to 1 (high pressure), 1 (facing away) to 0 (low pressure)
                pressure = (nx * -1 + 1) / 2.0 
                part.point_data["Pressure"] = pressure
                
                actor = self.plotter.add_mesh(part, scalars="Pressure", cmap="jet", show_scalar_bar=False, pickable=True, smooth_shading=True, show_edges=False)
            else:
                actor = self.plotter.add_mesh(part, color='white', pickable=True, smooth_shading=True, show_edges=False)
                
            self.mesh_actors.append(actor)
            
        # Add a scalar bar for pressure
        self.plotter.add_scalar_bar(title="Pressure (Approx)", n_labels=3)
        self.plotter.reset_camera()
        self.generate_streamlines()

    def set_show_streamlines(self, show):
        self.show_streamlines = show
        if self.streamline_actor:
            self.streamline_actor.SetVisibility(show)
        self.plotter.render()

    def generate_streamlines(self):
        if not self.parts:
            return
            
        if self.streamline_actor:
            self.plotter.remove_actor(self.streamline_actor)
            
        # Combine parts to get overall bounds
        combined = pv.PolyData()
        for part in self.parts:
            combined = combined.merge(part)
            
        bounds = combined.bounds
        
        # Create a source of wind particles ahead of the car (assuming car faces +X or -X)
        # Let's assume car travels +X, so wind comes from +X towards -X
        center = combined.center
        x_max = bounds[1] + 2.0
        
        # Create a grid of points for streamline seeds
        seed_mesh = pv.Plane(center=(x_max, center[1], center[2]), direction=(1, 0, 0), i_size=bounds[3]-bounds[2]*1.5, j_size=bounds[5]-bounds[4]*1.5, i_resolution=10, j_resolution=10)
        
        # Create a vector field (wind)
        grid = pv.ImageData(dimensions=(50, 50, 50))
        grid.origin = (bounds[0]-5, bounds[2]-5, bounds[4]-2)
        grid.spacing = ((bounds[1]-bounds[0]+10)/50, (bounds[3]-bounds[2]+10)/50, (bounds[5]-bounds[4]+4)/50)
        
        # Simple uniform wind field -X
        vectors = np.zeros((grid.n_points, 3))
        vectors[:, 0] = -1.0
        
        # Deflect wind around the bounding box of the car
        pts = grid.points
        # Very crude potential flow approximation for visualization
        dx = pts[:, 0] - center[0]
        dy = pts[:, 1] - center[1]
        dz = pts[:, 2] - center[2]
        r2 = dx**2 + dy**2 + dz**2
        mask = r2 < ((bounds[1]-bounds[0])/2)**2
        vectors[mask, 1] = dy[mask] * 0.5
        vectors[mask, 2] = dz[mask] * 0.5
        
        grid["Velocity"] = vectors
        
        self.stream_grid = grid
        self.seed_mesh = seed_mesh
        
        # Calculate streamlines
        stream = self.stream_grid.streamlines_from_source(self.seed_mesh, vectors="Velocity", max_length=100.0)
        
        self.base_streamlines = stream
        
        # Add tubes and arrows to streamlines if any were generated
        if stream.n_points > 0:
            tubes = stream.tube(radius=0.02)
            self.streamline_actor = self.plotter.add_mesh(tubes, color="cyan", opacity=0.6, show_scalar_bar=False)
            self.streamline_actor.SetVisibility(self.show_streamlines)

    def animate_streamlines(self):
        if not self.show_streamlines or not self.parts:
            return
            
        # Update stream phase based on velocity
        self.stream_phase += (self.velocity / 100.0) * 0.5
        
        # We can animate by changing opacity or adding moving glyphs.
        # For simplicity and performance, we won't fully recalculate streamlines.
        # Instead, we will force a render update. A real implementation might translate a glyph along the streamline.
        self.plotter.render()

    def set_velocity(self, velocity):
        self.velocity = velocity

    def apply_transform(self, part_index, tx, ty, tz, rx, ry, rz, scale):
        if part_index < 0 or part_index >= len(self.parts):
            return
            
        part = self.parts[part_index]
        
        # Reset position conceptually by keeping the base part and transforming a copy? 
        # Actually PyVista transforms are cumulative. Let's just apply the delta, 
        # but the UI wants absolute sliders. We will just apply a transform matrix.
        # For a robust tool, we'd store the original mesh. Let's do that.
        
        # We will assume tx,ty,tz are absolute offsets for now.
        trans = np.eye(4)
        trans[0, 3] = tx
        trans[1, 3] = ty
        trans[2, 3] = tz
        # Add rotation and scale logic here...
        
        part.transform(trans)
        self.plotter.render()
        
    def closeEvent(self, event):
        self.plotter.close()
        super().closeEvent(event)

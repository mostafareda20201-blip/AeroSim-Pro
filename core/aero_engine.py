import os
import tempfile
import pyvista as pv
import numpy as np

class AeroEngine:
    def __init__(self):
        self.current_mesh = None
        self.parts = []  # List of pv.PolyData representing individual parts
        self.velocity = 100.0  # km/h
        self.air_density = 1.225  # kg/m^3
        self.wing_angle = 5.0  # degrees
        self.car_type = "Road Car"
        self.motion_mode = "Straight Line"
        
        # Base coefficients
        self.base_cd = 0.3
        self.base_cl = 0.1

    def load_geometry(self, filepath):
        """Loads CAD or mesh file. Uses gmsh for STEP/STP."""
        ext = os.path.splitext(filepath)[1].lower()
        if ext in ['.step', '.stp']:
            mesh = self._load_step_with_gmsh(filepath)
        elif ext in ['.stl', '.obj']:
            mesh = pv.read(filepath)
        else:
            raise ValueError(f"Unsupported file extension: {ext}")
            
        # Attempt to split into parts for individual selection/editing
        # If it's a single fused mesh, split_bodies tries to find disconnected components
        if isinstance(mesh, pv.MultiBlock):
            self.parts = [block for block in mesh if isinstance(block, pv.PolyData)]
        else:
            try:
                bodies = mesh.split_bodies()
                self.parts = [bodies[i] for i in range(bodies.n_blocks)]
            except Exception:
                self.parts = [mesh]

        if not self.parts:
            self.parts = [mesh]

        # Auto Scale: convert from mm to meters if bounds > 100 units
        combined_bounds = mesh.bounds
        max_dim = max(combined_bounds[1]-combined_bounds[0], 
                      combined_bounds[3]-combined_bounds[2], 
                      combined_bounds[5]-combined_bounds[4])
        if max_dim > 100.0:
            for part in self.parts:
                part.points *= 0.001

        return self.parts

    def _load_step_with_gmsh(self, filepath):
        """Uses gmsh to process STEP file, heal, boolean union, and generate surface mesh."""
        import gmsh
        gmsh.initialize()
        gmsh.option.setNumber("General.Terminal", 0)
        try:
            gmsh.model.add("car_model")
            
            # Load the STEP file
            v = gmsh.model.occ.importShapes(filepath)
            
            # Perform boolean union of all imported shapes
            if len(v) > 1:
                # v is a list of tuples: (dim, tag)
                # We fuse the first shape with the rest
                try:
                    gmsh.model.occ.fuse([v[0]], v[1:])
                except Exception as e:
                    print(f"Gmsh Boolean Union failed: {e}. Proceeding without union.")
                    
            # Heal geometry (removeAllDuplicates)
            gmsh.model.occ.removeAllDuplicates()
            gmsh.model.occ.synchronize()
            
            # Generate 2D surface mesh
            gmsh.model.mesh.generate(2)
            
            # Write to a temporary STL file
            temp_stl = tempfile.NamedTemporaryFile(suffix=".stl", delete=False)
            temp_stl.close()
            gmsh.write(temp_stl.name)
            
            # Load with PyVista
            mesh = pv.read(temp_stl.name)
            os.remove(temp_stl.name)
            
            return mesh
            
        finally:
            gmsh.finalize()

    def update_parameters(self, velocity, density, angle, car_type, motion_mode):
        self.velocity = velocity
        self.air_density = density
        self.wing_angle = angle
        self.car_type = car_type
        self.motion_mode = motion_mode

    def calculate_aerodynamics(self):
        """Approximate aero calculations based on current params."""
        # Convert km/h to m/s
        v_ms = self.velocity / 3.6
        
        # Dynamic pressure: q = 0.5 * rho * v^2
        q = 0.5 * self.air_density * (v_ms ** 2)
        
        # Adjust coefficients based on car type and wing angle
        cd = self.base_cd
        cl = self.base_cl
        
        if self.car_type == "F1 Car":
            cd += 0.4  # F1 cars have high drag
            cl -= 1.5  # F1 cars have massive downforce (negative lift)
        
        # Wing angle effect (simple heuristic)
        # Higher angle -> more drag, more downforce (lower lift)
        angle_effect = (self.wing_angle - 5.0) / 10.0
        cd += angle_effect * 0.05
        cl -= angle_effect * 0.1
        
        # Assume generic reference area (frontal area = ~2.0 m^2)
        ref_area = 2.0
        
        drag = q * ref_area * cd
        lift = q * ref_area * cl
        
        # Cornering load approximation (lateral grip affected by downforce)
        # F_lateral_max = mu * (Weight + Downforce). Let's just output downforce + base factor.
        downforce = -lift if lift < 0 else 0
        cornering_load = (1000 * 9.81 + downforce) * 1.2  # Approx 1.2g base grip
        
        return {
            "drag": drag,
            "lift": lift,
            "cornering_load": cornering_load,
            "velocity": self.velocity
        }

    def run_diagnostics(self):
        """Analyzes state for aerodynamic issues."""
        issues = []
        if self.car_type == "Road Car" and self.wing_angle > 10:
            issues.append({
                "part_index": -1, # Global issue, or map to wing part if known
                "issue": f"Wing angle {self.wing_angle}° is too high for Road Car.",
                "fix": "Recommended: 0-5°"
            })
        
        if self.car_type == "F1 Car" and self.wing_angle < 5 and self.velocity > 250:
            issues.append({
                "part_index": -1,
                "issue": f"Wing angle {self.wing_angle}° is dangerously low for {self.velocity} km/h.",
                "fix": "Recommended: 8-15° for high-speed stability."
            })
            
        # Part-specific dummy diagnostics based on scale/position
        for i, part in enumerate(self.parts):
            bounds = part.bounds
            size_z = bounds[5] - bounds[4]
            if size_z > 2.0: # Unreasonably tall part, probably drag issue
                issues.append({
                    "part_index": i,
                    "issue": f"Part {i} is unusually tall ({size_z:.1f}m), creating massive drag.",
                    "fix": "Scale down Z-axis or reduce ride height."
                })
                
        return issues

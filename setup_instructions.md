# AeroSim Pro Setup Instructions

## Prerequisites
- Python 3.9 or newer
- Operating System: Windows, macOS, or Linux

## Installation

1. Open your terminal or command prompt and navigate to the `AeroSimPro` directory:
   ```bash
   cd path/to/AeroSimPro
   ```

2. (Optional but recommended) Create and activate a virtual environment:
   **Windows:**
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```
   **macOS/Linux:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

Once dependencies are installed, you can start AeroSim Pro by running:
```bash
python main.py
```

## Supported File Formats
- **.stl / .obj**: Directly loaded using PyVista and Trimesh.
- **.step / .stp**: Loaded and processed using Gmsh to ensure proper surface meshing and boolean unions before rendering.

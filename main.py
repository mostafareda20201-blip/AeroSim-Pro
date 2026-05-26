import sys
from PyQt5.QtWidgets import QApplication
from core.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("AeroSim Pro")
    app.setStyle("Fusion")  # Good clean cross-platform style
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()

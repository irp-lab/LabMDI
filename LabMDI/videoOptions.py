

from PyQt5.QtCore import Qt,  QStandardPaths, QTimer
from PyQt5.QtWidgets import *

import potentialContrast

############################## Video options dialog #########################

class VideoOptionsDialog(QDialog):
 
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Set video options")
        
        # default buttons
        QBtn = QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        
        self.layout = QGridLayout()
         
        # fields to select an external color image of the object
        self.lblColorImage = QLabel("Select color image:")
        self.txtColorImage = QLineEdit(self)
        self.txtColorImage.resize(500,40)
        self.txtColorImage.setEnabled(False)
        self.btColorImage = QPushButton('Browse...', self)
        self.layout.addWidget(self.lblColorImage, 1, 0, alignment=Qt.AlignTop)
        self.layout.addWidget(self.txtColorImage, 1, 1, alignment=Qt.AlignTop)
        self.layout.addWidget(self.btColorImage, 1, 2, alignment=Qt.AlignTop)
        self.btColorImage.clicked.connect(self.SelectColorImage)
 
        # fields to select output file
        self.lblOutputFile = QLabel("Select output file:")
        self.txtOutputFile = QLineEdit(self)
        self.txtOutputFile.resize(500,40)
        self.txtOutputFile.setEnabled(False)
        self.btOutputFile = QPushButton('Browse...', self)
        self.layout.addWidget(self.lblOutputFile, 2, 0, alignment=Qt.AlignTop)
        self.layout.addWidget(self.txtOutputFile, 2, 1, alignment=Qt.AlignTop)
        self.layout.addWidget(self.btOutputFile, 2, 2, alignment=Qt.AlignTop)
        self.btOutputFile.clicked.connect(self.SelecOutputFile)
 
        # create an additional powerpoint presentation
        self.btPresentation = QCheckBox("Create additional powerpoint presentation")
        self.btPresentation.setChecked(True)
        self.layout.addWidget(self.btPresentation, 3, 0, alignment=Qt.AlignTop)

        # video image processing options
        self.frmVideoOptions = QGroupBox("Video and image Processing Options")
        videoOptions_layout = QGridLayout()
        
        self.lblfps = QLabel("Frames per second:")
        self.spFPS = QSpinBox()
        self.spFPS.setBaseSize(40,40)
        self.spFPS.setRange(3, 15)
        self.spFPS.setValue (3)
        videoOptions_layout.addWidget(self.lblfps, 0, 0, alignment=Qt.AlignTop)
        videoOptions_layout.addWidget(self.spFPS, 0, 1, alignment=Qt.AlignTop)
        
        
        self.btSpectralImage = QCheckBox("Spectral images")
        self.btEqualizeHistogram = QCheckBox("Equalize histograms")
        self.btAutoContrast = QCheckBox("Autocontrast")
        videoOptions_layout.addWidget(self.btSpectralImage, 1, 0, alignment=Qt.AlignTop)
        videoOptions_layout.addWidget(self.btEqualizeHistogram, 2, 0, alignment=Qt.AlignTop)
        videoOptions_layout.addWidget(self.btAutoContrast, 3, 0, alignment=Qt.AlignTop)
        self.frmVideoOptions.setLayout(videoOptions_layout)
        
        self.layout.addWidget(self.frmVideoOptions, 4, 0, 1, 2, alignment=Qt.AlignTop)

        # Measurement options (potential contrast etc)
        self.frmMeasuringOptions = QGroupBox("Measurement Options")
        measuringOptions_layout = QGridLayout()
            
        self.btPotentialContrast = QCheckBox("Potential contrast")
        measuringOptions_layout.addWidget(self.btPotentialContrast, 0, 0, alignment=Qt.AlignTop)
        self.btPotentialContrast.clicked.connect(self.SelecPCMasks)
        
        self.frmMeasuringOptions.setLayout(measuringOptions_layout)
        self.frmMeasuringOptions.setMinimumHeight(120)

        self.layout.addWidget(self.frmMeasuringOptions, 4, 2, alignment=Qt.AlignTop)
    
        # OK and Cancel buttons
        QBtn = QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        self.buttonBox = QDialogButtonBox(QBtn)
        self.buttonBox.accepted.connect(self.accept)
        self.buttonBox.rejected.connect(self.reject)
        self.layout.addWidget(self.buttonBox, 5, 2)
   
        # set dialog layout and size
        self.setLayout(self.layout)
        self.resize(700,100)
        
        self.FGMask = ""
        self.BGMask = ""
        
    # select foreground mask
    def SelectColorImage(self, event):
     
         fileName = QFileDialog.getOpenFileName(self,
                                                "Select image file", 
                                                str(QStandardPaths.standardLocations(QStandardPaths.DesktopLocation)[0]), 
                                                "PNG Files (*.png)")
         
         # open data file an display image
         if fileName[0] != "":           
             self.txtColorImage.setText(fileName[0])
  
     # select foreground mask
    def SelecOutputFile(self, event):
  
         fileName = QFileDialog.getSaveFileName(self,
                                                "Select image file", 
                                                str(QStandardPaths.standardLocations(QStandardPaths.DesktopLocation)[0]), 
                                                "Video Files (*.avi)")
      
         # open data file an display image
         if fileName[0] != "":           
           self.txtlOutputFile.setText(fileName[0])
          
    # get and store potential contrast masks
    def SelecPCMasks(self, event):     
        if self.btPotentialContrast.isChecked() == True:
            dlg = potentialContrast.PotentialContrastDialog()
            if dlg.exec():
                self.FGMask = dlg.txtForegroundMask.text()
                self.BGMask = dlg.txtlBackgroundMask.text()
           
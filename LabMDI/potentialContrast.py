import os
import h5py
import numpy as np
import PIL.Image as PILIM

from PyQt5.QtCore import Qt,  QStandardPaths, QTimer
from PyQt5.QtWidgets import *

############################## Potential Contrast calculation #########################

# copied "as is" from Barak's program 
def StretchTo0_255(arr):
    new_arr = np.zeros_like(arr)
    for b in range(arr.shape[2]):
        cur_band = arr[:,:,b]
        cur_band = cur_band - np.min(cur_band.flatten())
        cur_band = cur_band/np.max(cur_band.flatten())
        cur_band = np.uint8(cur_band*255)
        new_arr[:,:,b] = cur_band
    return new_arr

# copied "as is" from Barak's program 
def PCs(image, startingBand, ForegroundMask, BackgroundMask):
    '''
    im_cube - an array of size n x m x B
    FG_mask - a binary array of size m x n
    BG_mask - a binary array of size m x n
    Example Test Code:
    im_cube = np.uint8(np.random.rand(30,50,20)*255)
    FG_mask = np.random.rand(30,50) > 0.3
    BG_mask = np.random.rand(30,50) < 0.3
    '''
    
    progress = QProgressDialog ("Calculating Potential Contrast", "Cancel", 0, 120, None)
    progress.setWindowTitle("Calculating Potential Contrast")
    progress.setWindowModality(Qt.WindowModal)
    progress.setValue(0)
    progress.setAutoClose(False)
    progress.setMinimumDuration(0)        
    progress.setMaximum(image.shape[0])
    progress.show()

    # Open input image
    im_cube_envi = image.transpose((1, 2, 0))
    im_cube = StretchTo0_255(im_cube_envi)
 
    # open forground mask
    FG_im = PILIM.open(ForegroundMask)
    FG_im = np.array(FG_im.resize((im_cube.shape[1],im_cube.shape[0]),PILIM.LANCZOS))
    FG_mask = FG_im[:,:,2]>0
    
    # open background mask
    BG_im = PILIM.open(BackgroundMask)
    BG_im = np.array(BG_im.resize((im_cube.shape[1],im_cube.shape[0]),PILIM.LANCZOS))
    BG_mask = BG_im[:,:,0]>0
    
    # calculate potential contrast for each band
    FG_voxels = np.uint8(im_cube[FG_mask,:])
    BG_voxels = np.uint8(im_cube[BG_mask,:])
    PCs = np.zeros(im_cube.shape[2])

    for band in range(im_cube.shape[2]):
    
        # notify user
        progress.setValue(band)
        
        if band < startingBand:
            continue
        
        FG_histogram = np.histogram(FG_voxels[:,band], bins=np.arange(-0.5,256.5,1))[0]
        FG_freq= FG_histogram/sum(FG_histogram)
        BG_histogram = np.histogram(BG_voxels[:,band], bins=np.arange(-0.5,256.5,1))[0]
        BG_freq= BG_histogram/sum(BG_histogram)

        # Whats the proportion of correctly classified FG?
        Inkness = sum(FG_freq[FG_voxels[:,band]] < BG_freq[FG_voxels[:,band]])/FG_voxels.shape[0]*255
        # Whats the proportion of correctly classified FG?
        Clayness = sum(FG_freq[BG_voxels[:,band]] < BG_freq[BG_voxels[:,band]])/BG_voxels.shape[0]*255
        PCs[band] = np.abs(Clayness - Inkness)
        
    # close progress dialog
    progress.close()

    return PCs


############################## Customized file selection dialog #########################

class PotentialContrastDialog(QDialog):
 
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Select Mask Files")
        
        # default buttons
        QBtn = QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        
        self.layout = QGridLayout()

        self.verticalSpacer = QSpacerItem(0, 1,QSizePolicy.Minimum, QSizePolicy.Expanding)
        self.layout.addItem(self.verticalSpacer)
         
        # frame and fields to select  forgound mask
        self.lblForegroundMask = QLabel("Select Foreground Mask:")
        self.txtForegroundMask = QLineEdit(self)
        self.txtForegroundMask.resize(500,40)
        self.txtForegroundMask.setEnabled(False)
        self.btForegroundMask = QPushButton('Browse...', self)
        self.layout.addWidget(self.lblForegroundMask, 1, 0, alignment=Qt.AlignTop)
        self.layout.addWidget(self.txtForegroundMask, 1, 1, alignment=Qt.AlignTop)
        self.layout.addWidget(self.btForegroundMask, 1, 3, alignment=Qt.AlignTop)
        self.btForegroundMask.clicked.connect(self.SelectForeground)
 
        # frame and fields to select background mask
        self.lblBackgroundMask = QLabel("Select Background Mask:")
        self.txtlBackgroundMask = QLineEdit(self)
        self.txtlBackgroundMask.resize(500,40)
        self.txtlBackgroundMask.setEnabled(False)
        self.btBackgroundMask = QPushButton('Browse...', self)
        self.layout.addWidget(self.lblBackgroundMask, 2, 0, alignment=Qt.AlignTop)
        self.layout.addWidget(self.txtlBackgroundMask, 2, 1, alignment=Qt.AlignTop)
        self.layout.addWidget(self.btBackgroundMask, 2, 3, alignment=Qt.AlignTop)
        self.btBackgroundMask.clicked.connect(self.SelectBackground)
 
         # Add file selection option for foregournd mask
        QBtn = QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        self.buttonBox = QDialogButtonBox(QBtn)
        self.buttonBox.accepted.connect(self.accept)
        self.buttonBox.rejected.connect(self.reject)
        self.layout.addWidget(self.buttonBox, 3, 3)
   
        # set dialog layout and size
        self.setLayout(self.layout)
        self.resize(700,100)
        
    # select foreground mask
    def SelectForeground(self, event):
     
         fileName = QFileDialog.getOpenFileName(self,
                                                "Select image file", 
                                                str(QStandardPaths.standardLocations(QStandardPaths.DesktopLocation)[0]), 
                                                "PNG Files (*.png)")
         
         # open data file an display image
         if fileName[0] != "":           
             self.txtForegroundMask.setText(fileName[0])
             self.txtlBackgroundMask.setText(fileName[0])

     # select foreground mask
    def SelectBackground(self, event):
  
         fileName = QFileDialog.getOpenFileName(self,
                                                "Select image file", 
                                                str(QStandardPaths.standardLocations(QStandardPaths.DesktopLocation)[0]), 
                                                "PNG Files (*.png)")
      
         # open data file an display image
         if fileName[0] != "":           
           self.txtlBackgroundMask.setText(fileName[0])
          
import sys
import time
import os
import pickle

import numpy as np
from numpy import asarray
from numpy import savetxt
import h5py
import scipy.io
from PyQt5.QtCore import Qt,  QStandardPaths,  QTimer
from PyQt5.QtWidgets import *

from matplotlib.backends.qt_compat import QtWidgets
import matplotlib.backends.backend_pdf
from matplotlib.backends.backend_qtagg import (
    FigureCanvas, NavigationToolbar2QT as NavigationToolbar)

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.widgets import Slider
import matplotlib.patches as patches
from PIL import Image

import envi2avi
import ImageNormalize
import videoOptions
import potentialContrast

from PIL import Image
import cv2
import PCA
import MNF

# spectra of marked pixels
points = []             # selected points
rects  = []             # selected rectangles



class MainView(QWidget):

    # image data
    data = None
    waveLengths = None

    # top level parent window
    topParent = None
    
    # current directory
    cwd = ""
    
############# Defining application windows and controls #######################
    
    # initialize window layout
    def __init__(self, parent):
        
        # initialize qt application
        super().__init__(parent=parent)
        self.main = QtWidgets.QWidget()
        main_layout = QtWidgets.QHBoxLayout(self.main)

        # save top level parent
        self.topParent = parent

        # Add radio buttons for selection mode
        buttons_layout = QtWidgets.QGridLayout()
        self.radiobutton1 = QRadioButton("Plot Points")
        self.radiobutton1.setStyleSheet("font-weight: bold")
        self.radiobutton1.setChecked(True)
        buttons_layout.addWidget(self.radiobutton1, 0, 0, alignment=Qt.AlignTop)

        self.radiobutton2 = QRadioButton("Plot Rectangles")
        self.radiobutton2.setStyleSheet("font-weight: bold")
        buttons_layout.addWidget(self.radiobutton2, 1, 0, alignment=Qt.AlignTop)

        self.radiobutton3 = QRadioButton("Zoom to Rectangle")
        self.radiobutton3.setStyleSheet("font-weight: bold")
        buttons_layout.addWidget(self.radiobutton3, 2, 0, alignment=Qt.AlignTop)

        # add button for clearing all plots
        self.btClear = QPushButton('Clear All Plots', self)      
        self.btClear.clicked.connect(self.onClear)
        buttons_layout.addWidget(self.btClear, 3, 0)
      

        # This circumvents automatic spacing of buttons on entire window height
        verticalSpacer = QSpacerItem(0, 1,QSizePolicy.Minimum, QSizePolicy.Expanding)
        buttons_layout.addItem(verticalSpacer)
        main_layout.addLayout(buttons_layout)

        
        # add figure for displaying image
        image_layout = QtWidgets.QVBoxLayout()
        self.image_canvas = FigureCanvas(Figure(figsize=(5,6)))
        image_layout.addWidget(self.image_canvas)

        # connect figure to mouse events
        self.image_canvas.mpl_connect("button_press_event", self.onPress)
        self.image_canvas.mpl_connect("motion_notify_event", self.onMove)
        self.image_canvas.mpl_connect("button_release_event", self.onRelease)

              
        # add slider for controling wavelength
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setTickPosition(QSlider.TicksBelow)
        self.slider.setTickInterval(50)
        self.slider.valueChanged.connect(self.onChanged)
        image_layout.addWidget(self.slider)
        
        
        main_layout.addLayout(image_layout)
     
         
        # add figure for plotting
        spectrum_canvas = FigureCanvas(Figure(figsize=(5,7)))
        main_layout.addWidget(spectrum_canvas)


        # class variables of axes
        self.image_ax = self.image_canvas.figure.subplots()        
        self.image_ax.set_title("Wavelength: ",y=-1)
        self.image_ax.axis('off')
 
        
        self.spectrum_ax = spectrum_canvas.figure.subplots()
   
        # display an empty image in the image axis
        # in order to initialize the im variable and
        # avoid error messages
        rect = plt.Rectangle((0, 0), 1280, 1024, facecolor='white')
        self.image_ax.add_patch(rect)
     
        # default values for plot and slider
        self.spectrum_ax.set_xlim([400,1000])
        self.slider.setMinimum(int(400))
        self.slider.setMaximum(int(1000))
        self.slider.setValue(int(700))


        self.setLayout(main_layout)
        
        # wait dialog
        self.progress = QProgressDialog ("Task in progress", "Cancel", 0, 120, self)
        self.progress.setWindowTitle("Task in progress")
        self.progress.setWindowModality(Qt.WindowModal)
        self.progress.setValue(0)
        self.progress.setAutoClose(False)
        self.progress.setMinimumDuration(0)        
        self.progress.close()  # otherwise dialog shows on window creation
        
     
###############################################################################

        
########################### action functions for main menu ####################
    
    # load file and show image
    # remeber to clear all plots and
    # initialize slider
    def openFile(self):
       
      
        dlgSelect = QFileDialog(self,"Select file to open")
        dlgSelect.setNameFilter("MAT Files (*.mat)")
        dlgSelect.setViewMode(QFileDialog.Detail)       
        dlgSelect.setDirectory(self.cwd)
        
        # show file dialog
        fileName = dlgSelect.getOpenFileName(directory=self.cwd)


        # open data file and display image
        if fileName[0] != "":           
            
            # read data from file
            MainView.LoadImage(self,fileName[0])
            self.cwd = os.path.dirname(fileName[0])          
            
            # select "best" image
            i = 0
            maxband = 0
            maxi = 0
            
            for band in self.data:
                if band.mean() > maxband:
                    maxband = band.mean()
                    maxi = i
                i = i + 1
                
               
            self.slider.setValue(int(self.waveLengths[maxi]))
        
      
    # save plots for current image in a pdf file            
    def savePlots(self):
        
        # event only works if at least one plot is available
        if len(self.image_ax.patches) == 0:
            return
     
        # suggested output file name
        suggested = os.path.basename(self.windowTitle())
        suggested = suggested[:len(suggested)-4] + ".pdf"
        suggested = str(QStandardPaths.standardLocations(QStandardPaths.DesktopLocation)[0]) + "/" + suggested
        
        # select reference image 
        dlgSelect = QFileDialog(self,"Save plots to PDF file")
        dlgSelect.setNameFilter("PDF Files (*.pdf)")
        dlgSelect.setDirectory(str(QStandardPaths.standardLocations(QStandardPaths.DesktopLocation)[0]))
        dlgSelect.setViewMode(QFileDialog.Detail)
           
        # show file dialog
        fileName = dlgSelect.getSaveFileName(directory=suggested)
         
        # save the image and the plots to pdf
        if fileName != "":
            
            pdf = matplotlib.backends.backend_pdf.PdfPages(fileName[0])
    
            # save image and markers
            current = self.windowTitle()
            self.image_ax.set_title(current)
            pdf.savefig(self.image_ax.figure)
            self.image_ax.set_title("")
                
            # save plots
            title = "Spectral Plots for \n" + current
            self.spectrum_ax.set_title(title)
            pdf.savefig(self.spectrum_ax.figure)           
            self.spectrum_ax.set_title("")
        
            # save each plot as a sample file for further processing
            dirname = os.path.splitext(fileName[0])
            os.mkdir(dirname[0] + "_samples")
    
            # loop on plotted points
            varNo = 0
            for line in self.spectrum_ax.lines:
                
                # output file name
                varNo = varNo + 1
                filename = dirname[0] + "_samples/" + str(varNo) +".pkl"
                    
                # dump current variable to output file
                current = line.get_xydata()
                with open(filename, 'wb') as outfile:
                    pickle.dump(current,outfile)
                    outfile.close()    
                        
            # close pdf file
            pdf.close()
            os.startfile(fileName[0])


    # Save selected frame to image file
    def saveSelectedFrame(self):
        
        # event only works when image is loaded
        if 'data' not in dir(self):
          return
              
        # index of selected band
        frame = self.slider.value()
        frame = (np.abs(self.waveLengths - frame)).argmin()
        
        # image file name
        filename = os.path.basename(self.windowTitle())
        filename = filename[:len(filename)-4] + "_" + str(self.waveLengths[frame]) + ".png"
        filename = str(QStandardPaths.standardLocations(QStandardPaths.DesktopLocation)[0]) + "/" + filename
        
        # get band from data cube
        band = self.data[frame]
        band = band / band.max() 
        
        # convert band to rgb image
        rgb = (band * 255).astype(np.ubyte)
        image = Image.fromarray(rgb)
        
        # save the image
        image.save(filename)
        
        # display the saved image in the system viewer
        os.startfile(filename)

    # Save the first component of PCA analysis
    def savePCA(self):
        
        # event only works when image is loaded
        if 'data' not in dir(self):
          return
              
        
        # image file name
        filename = os.path.basename(self.windowTitle())
        filename = filename[:len(filename)-4] + "_PCA.png"
        filename = str(QStandardPaths.standardLocations(QStandardPaths.DesktopLocation)[0]) + "/" + filename
        
        # perform PCA analysis and get first component
        pca = PCA.computePCA(self.data, 20)
        color_image = cv2.cvtColor(np.float32(pca[1]),cv2.COLOR_GRAY2RGB)
            
        # save the image
        cv2.imwrite(filename, color_image)
        
        # display the saved image in the system viewer
        os.startfile(filename)

    # Save the first component of PAC analysis
    def saveMNF(self):
        
        # event only works when image is loaded
        if 'data' not in dir(self):
          return
              
        
        # image file name
        filename = os.path.basename(self.windowTitle())
        filename = filename[:len(filename)-4] + "_PCA.png"
        filename = str(QStandardPaths.standardLocations(QStandardPaths.DesktopLocation)[0]) + "/" + filename
        
        # perform PCA analysis and get first component
        mnf = MNF.computeMNF(self.data, 20)
        color_image = cv2.cvtColor(np.float32(mnf[1]),cv2.COLOR_GRAY2RGB)
        
        # save the image
        cv2.imwrite(filename, color_image)
        
        # display the saved image in the system viewer
        os.startfile(filename)        
        
    # export data to avi video and
    # to a ppt presentation
    def exportFile(self,filename):
       
     
        # event only works when image is loaded
        if 'data' not in dir(self):
          return

   
        # default output file
        current = self.windowTitle()
        filename = current[:len(current)-4] + ".avi"
        
        # get video creation options
        dlg = videoOptions.VideoOptionsDialog()
        dlg.txtOutputFile.setText(filename)
        if dlg.exec():
                         
            # show save video options dialog
            envi2avi.createAVI(self, 
                               self.data,
                               self.waveLengths,
                               dlg.txtColorImage.text(), 
                               dlg.txtOutputFile.text(), 
                               dlg.spFPS.value(), 
                               dlg.btEqualizeHistogram.isChecked(), 
                               dlg.btAutoContrast.isChecked(), 
                               dlg.btPotentialContrast.isChecked(),
                               dlg.FGMask,
                               dlg.BGMask,
                               dlg.btPresentation.isChecked())
        
            # open video file in system player
            os.startfile(dlg.txtOutputFile.text())

    # normalize image using background image
    def normalizeImage(self,filename):
        
       # event only works when image is loaded
       if 'data' not in dir(self):
         return
   
       # select reference image 
       dlgSelect = QFileDialog(self,"Select reference image")
       dlgSelect.setNameFilter("MAT Files (*.mat)")
       dlgSelect.setFileMode(QFileDialog.ExistingFile)
       dlgSelect.setDirectory(self.cwd)
       dlgSelect.setViewMode(QFileDialog.Detail)
          
       # show file dialog
       if dlgSelect.exec_():
  
          self.progress.setMaximum(self.data.shape[0])
          self.progress.show()

          # get reference file name
          selectedFiles = dlgSelect.selectedFiles()
          fileName = selectedFiles[0]
          
          # read data from reference file
          infile = h5py.File(fileName)
          refImg = np.array(infile['HERA_HSI'])
          refImg = refImg.transpose(0, 2, 1)
          self.refImg = refImg
          infile.close()
          
          # create output array with same shape and size of images
          output = np.zeros_like(self.data)
       
          # loop on bands in input files
          # Assuming that files have the same structure
          # No checks are made for wrong or unequal structure
          bands = self.data.shape[0]
          for i in range(bands):
          
              # get image and reference image from input files
              original_band =  self.data[i]
              reference_band =  self.refImg[i]
             
              # convert band floating point arrays
              original_image_array = np.array(original_band, dtype=float)
              reference_image_array = np.array(reference_band, dtype=float)
              
              # normalize image
              divided_image_array = ImageNormalize.ImDivide(reference_image_array,original_image_array)   
                          
              # save divided image
              divided = np.array(divided_image_array*255, dtype=np.uint8)
     
              # add divided image to output matrix
              output[i] = divided
              
              # update progress dialog
              self.progress.setValue(i)
 
       
          # save normalized image to mat file
          # THIS WORKS but only with transpose
          norm = filename[:len(filename)-4] + "_normalized.mat"
          output = output.transpose(0, 2, 1)
          outfile = h5py.File(norm, 'w')
          outfile.create_dataset("HERA_HSI", data=output)
          outfile.close()
         
          # save waves array
          current = norm[:len(norm)-4] + "_WavelengthAxis.mat"
          scipy.io.savemat(current, {"HERA_WavelengthAxis": self.waveLengths })
    
   
          # close wait dialog
          self.progress.close()
          
          # return value
          return(norm)
    
    # calculate and show graph of potential contrast of each band
    def showPotentialContrast(self,filename):
        
        # event only works when image is loaded
        if 'data' not in dir(self):
          return
      
        # display potential contrast dialog
        dlg = potentialContrast.PotentialContrastDialog()
        if dlg.exec():
            
            # names of mask files
            forgroundMask = dlg.txtForegroundMask.text()
            if forgroundMask == "":
                return
            
            backgroundMask = dlg.txtlBackgroundMask.text()
            if backgroundMask == "":
               return
            
            # calculate potential contast for all bands
            pcs = potentialContrast.PCs(self.data,0,forgroundMask,backgroundMask)
            best = pcs.max()
            
            # plot graph and display data
            self.spectrum_ax.plot(self.waveLengths,pcs,label="Potential Contrast") 
            self.spectrum_ax.figure.canvas.draw()
            
            # save data to csv file
            outfile = filename[:len(filename)-4] + "_PotentialContrast.csv"
            savetxt(outfile, asarray([pcs]), delimiter="\n")
            os.startfile(outfile)
            

###############################################################################

########################### event handlers for controls #######################        
   
    # mouse click event 
    # Saves the coordinates of the initial click       
    # for drawing rectangles
    def onPress(self, event):

        # event only works when image is loaded
        if 'data' not in dir(self):
             return
           
        # event is only active in image area
        if event.inaxes not in [self.image_ax]:
           return
       
        # only in select rectangle mode
        if not self.radiobutton2.isChecked() and not self.radiobutton3.isChecked():
            return
    
           
        # add patch to list of patches
        rect = plt.Rectangle( (event.xdata,event.ydata), 5, 5,
                              linestyle="--", edgecolor='r', facecolor="none")
        
        if self.radiobutton3.isChecked():
            rect.set_edgecolor('b')
            
        self.image_ax.add_patch(rect)

    # mouse move event 
    # draws a selection rectangle at the current position
    def onMove(self, event):

        # event only works when image is loaded
        if 'data' not in dir(self):
             return

        # event is only active in image area
        if event.inaxes not in [self.image_ax]:
           return
    
        # only in select rectangle mode
        if not self.radiobutton2.isChecked() and not self.radiobutton3.isChecked():
           return
                   
        # event only works if mouse button is down
        if event.button != 1:
           return
    
        # update coordinates
        rect = self.image_ax.patches[0]
        for p in self.image_ax.patches:
            p.set_visible(False)
            p.remove()
    
        x = min(rect.get_x(),event.xdata)
        y = min(rect.get_y(),event.ydata)
        width = np.abs(event.xdata-rect.get_x())
        height = np.abs(event.ydata-rect.get_y())
     
        # replace selected patch with an updated one        
        rect = plt.Rectangle( (x,y), width, height,
                              linestyle="--", edgecolor='r', facecolor="none")
        
        if self.radiobutton3.isChecked():
            rect.set_edgecolor('b')
            
        self.image_ax.add_patch(rect)
    
        # redraw the image
        self.image_ax.figure.canvas.draw()

    # Mouse release event
    # Plot the data on the graph and the corresponding marker on the image
    def onRelease(self, event):
    
   
         # event only works when image is loaded
         if 'data' not in dir(self):
             return
      
         # event is only active in image area
         if event.inaxes not in [self.image_ax]:
            return
      
         # event only works if mouse button is down
         if event.button != 1:
            return
    
         # in point mode 
         # do not allow clicking on the same point twice
         if self.radiobutton1.isChecked():
       
            # create new point
            point = np.array([int(event.xdata),int(event.ydata)])
    
            # do not allow clicking same dot twice
            global points
            for pixel in points:
               if ( abs(pixel[0] - point[0]) <= 8 and 
                      abs(pixel[1] - point[1]) <= 8 ):
                  return
           
            # add point to list of marked pixels
            points.append(point)
         
            # plot graph for point
            label = "X=" + str(point[0]) + " Y=" + str(point[1]) 
            line =  self.spectrum_ax.plot(self.waveLengths,self.data[:,point[1],point[0]],label=label) 
            self.spectrum_ax.legend(loc='upper right')
         
            # draw marker on image
            color = line[0].get_color()
            circle = plt.Circle((point[0],point[1]),8,facecolor=color,edgecolor="black",linewidth=1)
            self.image_ax.add_patch(circle)

             # refresh plots on screen
            self.spectrum_ax.figure.canvas.draw()
            self.image_ax.figure.canvas.draw()
                        
         # in rectangle mode
         elif self.radiobutton2.isChecked():

             # update coordinates of selection rectangle
             rect = self.image_ax.patches.pop()
    
             x = min(rect.get_x(),event.xdata)
             y = min(rect.get_y(),event.ydata)
             width = np.abs(event.xdata-rect.get_x())
             height = np.abs(event.ydata-rect.get_y())
    
             rect = plt.Rectangle( (x,y), width, height,
                            linestyle="-", facecolor="none")
             
             
             # add rectangle to current list of rectangles
             rects.append(rect)
    
             # prepare list of means and standard deviations to plot
             i = 0
             means = np.zeros(self.data.shape[0])
             stds   = np.zeros(self.data.shape[0])
    
             for rect in self.data[:,int(rect.get_y()):int(rect.get_y() + rect.get_height()):,int(rect.get_x()):int(rect.get_x() + rect.get_width())]:
                means[i] = rect.mean()
                stds[i] = rect.std()
                i = i + 1
                
             # plot graph for means and standard deviations
             label = "X=" + str(round(x)) + " Y=" + str(round(y)) + " width=" + str(round(width)) + " height=" + str(round(height))
             line = self.spectrum_ax.plot(self.waveLengths,means,ls='--',label=label)
             self.spectrum_ax.fill_between(self.waveLengths,means-stds,means+stds,color=line[0].get_color(),alpha=.1) 
             self.spectrum_ax.legend(loc='upper right')
    
             # draw rectangle on image
             mark = plt.Rectangle( (x,y), width, height,
                                   edgecolor=line[0].get_color(), facecolor="none")
             self.image_ax.add_patch(mark)

             # refresh plots on screen
             self.spectrum_ax.figure.canvas.draw()
             self.image_ax.figure.canvas.draw()

         # in rectangle mode
         elif self.radiobutton3.isChecked():

            
             self.progress.setMaximum(self.data.shape[0])
             self.progress.show()
  
             # update coordinates of selection rectangle
             rect = self.image_ax.patches[0]
             for p in self.image_ax.patches:
                 p.set_visible(False)
                 p.remove()
    
             x = min(rect.get_x(),event.xdata)
             y = min(rect.get_y(),event.ydata)
             width = np.abs(event.xdata-rect.get_x())
             height = np.abs(event.ydata-rect.get_y())
    
      
             # resize all bands of zoomed rectangle
             zoomData = np.array(self.data[ : ,int(y):int(y+height):,int(x):int(x+width)])
             zoomData = np.transpose(zoomData,[0,2,1])
                   
             # save zoomed image
             current = self.windowTitle()
             filename = current[:len(current)-4] + "_zoomed.mat"
             outfile = h5py.File(filename, 'w')
             outfile.create_dataset("HERA_HSI", data=zoomData)
             outfile.close()

             # save waves array
             current = filename[:len(filename)-4] + "_WavelengthAxis.mat"
             scipy.io.savemat(current, {"HERA_WavelengthAxis": self.waveLengths })
         
                  
             # load zoomed image in new MDI child
             waveLength = self.slider.value()
             self.topParent.loadNewFile(filename, waveLength)
   
             self.progress.close()
             
             
    # Clear button clicked
    def onClear(self, event):
    
        # event only works when image is loaded
        if 'data' not in dir(self):
           return
  
        # clear all circles from image
        self.image_ax.patches.clear()   
     
        # clear all points from graph
        self.spectrum_ax.clear()
     
        # initialize global points array
        global points
        global rects
        points = []
        rects = []
        
        # reset the scale of the plot x axis
        self.spectrum_ax.set_xlim([int(self.waveLengths.min()), int(self.waveLengths.max())])
    
        # refresh plots on screen
        self.spectrum_ax.figure.canvas.draw()
        self.image_ax.figure.canvas.draw()
    
    # Slider change event 
    def onChanged(self):

        if self.waveLengths is None:
            return;        
        
        # event only works when image is loaded
        if 'data' not in dir(self):
            return

            
        # get index of image data  
        if self.waveLengths is not None:
            frame = self.waveLengths.min()
            frame = self.slider.value()
            frame = (np.abs(self.waveLengths - frame)).argmin()
              
        # adjust the image
        display = self.data[frame]
        display = display / display.max()
        self.im.set_data(display)
        self.image_ax.figure.canvas.draw()
      
       # adjust the label showing wavelength
        self.image_ax.set_title("Wavelength (nm): %i" %self.waveLengths[frame])
       
###############################################################################

########################### Utility Functions #################################
   
    # load and display image from file
    def LoadImage(self,filename):

        # read data from file
        infile = h5py.File(filename)
        data = np.array(infile['HERA_HSI'])
        data = data.transpose((0, 2, 1))     
        infile.close()
        
        # read list of wavelengths 
        wavesName = filename[:len(filename)-4] + '_WavelengthAxis' + filename[len(filename)-4:]
        infile = scipy.io.loadmat(wavesName)
        waveLengths = np.array(infile['HERA_WavelengthAxis'])
        waveLengths = np.around(waveLengths.flatten())
 

        # store data in class variables
        self.data = data
        self.waveLengths = waveLengths

        MainView.displayImage(self)
        self.setWindowTitle(filename)
      
    # display image from data array
    def displayImage(self):

         
      # open data file an display image
      if 'data' in dir(self):
          
          # clear all marked pixels
          for p in self.image_ax.patches:
             p.set_visible(False)
             p.remove()

          # clear all points from graph
          for p in self.spectrum_ax.patches:
             p.set_visible(False)
             p.remove()
             
          # reset global variables
          global points
          global rects
          points = []
          rects = []

          # display image in window
          image_data = self.data[0] / self.data[0].max()  # Normalize for display
          self.im = self.image_ax.imshow(image_data, cmap="gray",interpolation='nearest')
 
          # set scale of plots and range of slider
          self.spectrum_ax.set_xlim([int(self.waveLengths.min()), int(self.waveLengths.max())])
          self.slider.setMinimum(int(self.waveLengths.min()))
          self.slider.setMaximum(int(self.waveLengths.max()))
          self.slider.setValue(int(self.waveLengths.min()))
 
          # display image name in main window title
          self.image_ax.figure.canvas.draw()
         # self.spectrum_ax.figure.canvas.draw()
          self.image_canvas.draw()        

# -*- coding: utf-8 -*-

import sys
from PyQt5.QtCore import Qt,  QStandardPaths
from PyQt5.QtWidgets import *
from PyQt5 import QtGui

import MainView

# main mdi window


class MDIWindow(QMainWindow):

    nWindows = 0
    views = {}

    # initialize window and setup
    def __init__(self):
        super().__init__()

        # main application window
        self.mdi = QMdiArea()
        self.mdi.setViewMode(QMdiArea.TabbedView)
        self.mdi.setTabsClosable(True)
        self.mdi.setTabsMovable(True)
        child = self.mdi.findChild(QTabBar)
        child.setExpanding(False)
        self.setCentralWidget(self.mdi)
        
        # application menu 
        self.createMenuBar(self)
        
        # add status bar
        self.statusbar = self.statusBar()

        self.centered = True
        
    # create main menu
    def createMenuBar(self, parent):
      
        menuBar = QMenuBar(self)
        self.setMenuBar(menuBar)
        
        # file menue
        fileMenu = QMenu("&File", self)
        fileMenu.addAction("&Open...")
        fileMenu.addAction("&Save current band")
        fileMenu.addAction("&Save Plots")
        fileMenu.addAction("Save &PCA")
        fileMenu.addAction("Save &MNF")
        fileMenu.addAction("&Export to Video")
        fileMenu.addAction("&Close All")      
        fileMenu.addAction("E&xit")    
        fileMenu.triggered[QAction].connect(self.WindowTrig)
        menuBar.addMenu(fileMenu)
         
        editMenu = menuBar.addMenu("&Edit")
        editMenu.addAction("&Normalize Image")
        editMenu.addAction("&Show Potential Contrast")
        editMenu.triggered[QAction].connect(self.WindowTrig)
          
        windowMenu = menuBar.addMenu("&Windows")
        windowMenu.addAction("&Tile Windows")
        windowMenu.addAction("&Cascade Windows")
        windowMenu.triggered[QAction].connect(self.WindowTrig)
          
        helpMenu = menuBar.addMenu("&Help")
     
 
    # Ensure the application closes all windows and exits
    # This also handles the system menu command
    def closeEvent(self, event):
        app.quit()
       
    # main MDI menu
    def WindowTrig(self, p):

           
        if self.mdi.activeSubWindow() is not None:
            title = self.mdi.activeSubWindow().windowTitle()
        
        # open a file in a new window
        if p.text() == "&Open...":
            MDIWindow.nWindows = MDIWindow.nWindows + 1
            itemView = MainView.MainView(self)
            itemView.openFile()
            subwindow = self.mdi.addSubWindow(itemView)
            subwindow.showMaximized()
            MDIWindow.views[subwindow.windowTitle()] = itemView

        # save current band as image
        elif p.text() == "&Save current band":
            if self.mdi.activeSubWindow() is not None:
                itemView = MDIWindow.views[title]
                itemView.saveSelectedFrame()
        
        # save plots of the active item view
        elif p.text() == "&Save Plots":          
            if self.mdi.activeSubWindow() is not None:
                itemView = MDIWindow.views[title]
                itemView.savePlots()
  
        # save first component of PCA result
        elif p.text() == "Save &PCA":
            if self.mdi.activeSubWindow() is not None:
                itemView = MDIWindow.views[title]
                itemView.savePCA()
                
        # save first component of MNF result
        elif p.text() == "Save &MNF":
            if self.mdi.activeSubWindow() is not None:
                itemView = MDIWindow.views[title]
                itemView.saveMNF()
                
        # export image of the active view to video file 
        elif p.text() == "&Export to Video":
            if self.mdi.activeSubWindow() is not None:
                itemView = MDIWindow.views[title]
                itemView.exportFile(title)
          
        # close all open windoes
        elif p.text() == "&Close All":
            self.mdi.closeAllSubWindows()
            MDIWindow.views = {}

        elif p.text() == "E&xit":
            self.mdi.closeAllSubWindows()
            mdi.close()
            app.exit()

        # normalize the image
        elif p.text() == "&Normalize Image":
            
            if self.mdi.activeSubWindow() is not None:
                itemView = MDIWindow.views[title]
                filename = itemView.normalizeImage(title)
                waveLength = itemView.slider.value()
                MDIWindow.loadNewFile(self, filename, waveLength)
                             
        # Zoom to rectangle on the image
        elif p.text() == "&Show Potential Contrast":
            if self.mdi.activeSubWindow() is not None:
                itemView = MDIWindow.views[title]
                itemView.showPotentialContrast(title)
    
        # Tile windows
        elif p.text() == "&Tile Windows":
            self.mdi.tileSubWindows()                
                
        # cascade windows
        elif p.text() == "&Cascade Windows":
            self.mdi.cascadeSubWindows()                

    # load file in new window
    def loadNewFile(self, filename, waveLength=400):
         
         # open a file view in a new subwindow
         fileView = MainView.MainView(self)
         fileView.LoadImage(filename)
         fileView.slider.setValue(waveLength)
         self.mdi.addSubWindow(fileView)
         fileView.showMaximized()
         MDIWindow.views[filename] = fileView
    
    
################################ Application event loop #######################
app = QApplication(sys.argv)
mdi = MDIWindow()

# center window on screen
x = int(app.desktop().screenGeometry().center().x() - mdi.geometry().width())
y = int(app.desktop().screenGeometry().center().y() - mdi.geometry().height())
mdi.move(x , int(y + mdi.geometry().height()/4))


mdi.show()
app.exec_()


# -*- coding: utf-8 -*-
# includes


import io
from io import BytesIO
import datetime
import numpy as np
import cv2
import os

from PIL import Image
from PIL import ImageEnhance
from PIL import ImageOps 
from PIL import ImageDraw
from PIL import ImageFont
import PIL.Image as PILIM

from pptx import Presentation
from pptx.dml.color import ColorFormat, RGBColor
from pptx.util import Inches, Pt

from matplotlib import cm
from matplotlib import pyplot as plt
from matplotlib import rcParams


from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt

import potentialContrast
import PCA
import MNF

############################## Enumerations #############################

from enum import Enum

class Align(Enum):
    Left = 0
    Center = 1
    Right = 2
    

############################# Image Functions ########################
    
# convert spectral band to graphic image
def rgb2pillow(rgb):
    rgb = (rgb * 255).astype(np.ubyte)
    image = Image.fromarray(rgb)
    return image


# display general information
# Creation date, spectral band number, wave langth
def displayInfo(image,band_number,wavelength, potentialcontrast, best):
  
     
    # font for drawing on image
    drawfont = ImageFont.truetype('C:/Windows/Fonts/ARLRDBD.ttf', 20)

    # color for drawing on image
    color = (255,255,0)
    outImage = ImageDraw.Draw(image)
    
    # Draw current date and time on image
    today = datetime.datetime.now()
    outImage.text((50,50),"date and time:         "         + today.strftime('%d %b %Y at %H:%M'),fill=color,font=drawfont)
    outImage.text((50,70),"band:                          " + str(band_number),fill=color,font=drawfont)
    outImage.text((50,90),"wavelength:             "        + str(int(wavelength)),fill=color, font=drawfont)
    
    if potentialcontrast != -1:
        
        if potentialcontrast >= best:
            color = (0,255,0)
            
        outImage.text((50,110),"potential contrast: "    + str(round(potentialcontrast,3)),fill=color, font=drawfont)

# display grayscale histogram
def displayHistogram(outputImage,image):

    # get the histogram
    histogram = image.histogram()  
    
    # plot the histogram
    figure = plt.figure()
    plt.title("Grayscale Histogram")
    plt.xlabel("grayscale value")
    plt.ylabel("pixel count")
    plt.xlim([0.0, 255.0])
    
    plt.plot(histogram)       
    plt.close(figure) 
  
    # draw the graph at the bottom left corner of the output image
    drawGraph(outputImage, figure, Align.Left)
    
# display vertical and horizontal projection profiles
def displayProjections(outputImage,image):

    
    # collect data for horizaontal and vertical projection profiles
    horizontal = np.mean(image, axis = 1)
    vertical = np.mean(image, axis = 0)
    
    # plot horizontal profile
    figure = plt.figure()
    plt.title("Horizontal Projection Profile")
    plt.xlabel("column")
    plt.ylabel("average color")
    plt.ylim(0,255)
    

    plt.plot(horizontal)       
    plt.close(figure) 

    # draw the graph centered below the main image 
    drawGraph(outputImage, figure, Align.Center)
    
    # plot vertical profile
    figure = plt.figure()
    plt.title("Vertical Projection Profile")
    plt.xlabel("row")
    plt.ylabel("average color")
    plt.ylim(0,255)

    plt.plot(vertical)       
    plt.close(figure) 
    drawGraph(outputImage, figure, Align.Right)

# draw a plot of a graph on the output image
def drawGraph(outputImage, figure, align):
   
    # convert the graph to in-memory image
   figure.canvas.draw()
   buf = io.BytesIO()
   figure.savefig(buf)
   buf.seek(0)
   graph = Image.open(buf)


   
   # resize the graph to fit image area, keep aspect ratio
   width =int(outputImage.size[0]/3) - 2
   newsize = (width, 250)
   graph = graph.resize(newsize)
   
   if align is Align.Left:
       x = 0
   elif align is Align.Center:
       x = width + 2
   elif align is Align.Right:
       x = int(outputImage.size[0] - width - 1)
   
   # draw the graph at the bottom of the output image 
   back_height = outputImage.size[1]
   plot_height = graph.size[1]
   outputImage.paste(graph, (x,back_height - 255))       
      
   
 ######################################################################   
 
 ###################### Presentation Functions ########################
 
def addSlide(presentation):
     
     # create a new blank slide and add it to the presentation
     blank_layout = presentation.slide_layouts[6]
     slide = presentation.slides.add_slide(blank_layout)
   
     # slide background color is black
     fill = slide.background.fill
     fill.solid()
     fill.fore_color.rgb = RGBColor(0, 0, 0)
     
     # return the slide object
     return(slide)

# Add image to presentation
def addImageToSlide(presentation, slide, image):
    
    # save the image into a memory stream
    image_stream = BytesIO()
    image.save(image_stream, format="JPEG")
    
    
    # add image to slide
    slide.shapes.add_picture(image_stream, 0,0)
    
    # close memory stream
    image_stream.close()
    
# Delete a slite from the presentation 
def deleteFirstSlide(presentation):
      
    # Remove slide from presentation
    xml_slides = presentation.slides._sldIdLst
    slides = list(xml_slides)
    xml_slides.remove(slides[0])     
 
 ###################################################################### 
 
##################### main conversion function ########################

def createAVI(parent, 
              img, 
              waveLengths, 
              colorImage, 
              outputFile, 
              fps, 
              equalize, 
              autocontrast, 
              potentialcontrast, 
              forgroundMask,
              backgroundMask,
              createppt):

 
    # number of bands in image
    nbands = img.shape[0]

    # create output video file
    frameSize = (img.shape[2] + 10,img.shape[1] + 440)
    fourcc = cv2.VideoWriter_fourcc(*'DIVX') 
    video = cv2.VideoWriter(outputFile,fourcc,fps,frameSize)


    # create powerpoint presentation
    # Add an empty first slide to the presentation
    # and set the dimensions of all slides to fit the 
    # images.
    if createppt == True:
        
        # new presentation
        presentation = Presentation()
        
        # add empty slide
        slide = addSlide(presentation)
        
        # set dimensions of all slides
        # This is necessary because it is impossible
        # to set slide dimensions in pixels
        outputImage = Image.new(mode="RGB", size=frameSize)
        addImageToSlide(presentation, slide, outputImage)
        presentation.slide_width = slide.shapes[0].width
        presentation.slide_height = slide.shapes[0].height
    
     
    # Color image selected manually
    if colorImage != "":
        color = Image.open(colorImage)
        color_w, color_h = color.size
        frame_w, frame_h = frameSize;
        offset = ((frame_w - color_w)// 2, (frame_h - color_h) // 2)
    
    # image generated from envi file
    else:
        color = (np.dstack((img[29], img[19], img[9])) * 255.999).astype(np.uint8)
        color = color / color.max()
        color = rgb2pillow(color)
        offset = (5, 220)
 
   
     # add color image of object to the start of the video
    outputImage = Image.new(mode="RGB", size=frameSize) 
    outputImage.paste(color, offset)

   
 #   if colorImage == "":
  #      outputImage = ImageOps.autocontrast(outputImage)
   #     outputImage = ImageEnhance.Color(outputImage)
    
    for i in range(fps):
       video.write(cv2.cvtColor(np.array(outputImage), cv2.COLOR_RGB2BGR))
    
    # add color image of object to the start of the presentation
    if createppt == True:
       slide = addSlide(presentation)
       addImageToSlide(presentation,slide,outputImage)
    
    # calculate potential contrast of all bands in file
    best = -1
    if potentialcontrast == True:
         pcs = potentialContrast.PCs(img,0,forgroundMask,forgroundMask)
         best = pcs.max()
    
    progress = QProgressDialog ("Creating video and presentation", "Cancel", 0, 120, parent)
    progress.setWindowTitle("Creating video and presentation")
    progress.setWindowModality(Qt.WindowModal)
    progress.setValue(0)
    progress.setAutoClose(False)
    progress.setMinimumDuration(0)        
    progress.setMaximum(nbands)
    progress.show()

    # video creation loop
    for band in range(nbands) :
   
        # notify user
        progress.setValue(band)
        
        if waveLengths[band] < 550:
           continue
         
        #get band from input image 
        current = img[band]
        current = current / current.max()
               
        # unprocessed grayscale image 
        grayscale = rgb2pillow(current)
      
        
        # create extended image with title above image and 
        # histogram, spectrum and projection profiles under 
        # image 
        outputImage = Image.new(mode="RGB", size=frameSize)   
     
        # calculate potential contrast
        if potentialcontrast == True:
           pc = pcs[band]         
        else:
            pc = -1

        # display band number and wave length
        displayInfo(outputImage,band,waveLengths[band],pc,best)

        # Apply image adjustments to non-spectral images
        if equalize == True:
           grayscale = ImageOps.equalize(grayscale)
                
        if autocontrast == True:
           grayscale = ImageOps.autocontrast(grayscale)
        
             
        # display (adjusted) image in the center of the screen
       
        # crop image to object only
        grayscale = rgb2pillow(current)
        
        
        frame_w, frame_h = frameSize;
        offset = ((frame_w - img.shape[2])// 2, 165)
        outputImage.paste(grayscale, offset)
    
        # display histogram           
        displayHistogram(outputImage,grayscale)    

        # display projection proviles
        displayProjections(outputImage,grayscale)
        
        # add image to video
        video.write(cv2.cvtColor(np.array(outputImage), cv2.COLOR_RGB2BGR))
  
        # add image to presentation
        if createppt == True:
            slide = addSlide(presentation)
            addImageToSlide(presentation,slide,outputImage)
        
        # save image with highest potential contrast
        if potentialcontrast == True:
            if pc == best:
                grayscale.save(outputFile.replace(".avi","_best.png"))          
    

    # close progress dialog
    # progress.close()
  
    
    # Perform PCA analysis, and add the first four images to the video and the presentation
    pca = PCA.computePCA(img, 20)
    nbands = pca.shape[0]
 
 
    drawfont = ImageFont.truetype('C:/Windows/Fonts/ARLRDBD.ttf', 20)
    color = (255,255,0)


    for band in range(nbands) :
 
 
        # get band from input image 
        current = pca[band]
  
        # convert band to RGB image             
        color_image = cv2.cvtColor(np.float32(current),cv2.COLOR_GRAY2RGB)
 
        # write image to temporary file
        filename = outputFile.replace(".avi","_PCA_" + str(band) +".png")
        cv2.imwrite(filename, color_image)
        

        # add image to video and to presentation
         
        color_image = Image.open(filename)
        color_w, color_h = color_image.size
        frame_w, frame_h = frameSize;
        offset = ((frame_w - color_w)// 2, (frame_h - color_h) // 2)       

        outputImage = Image.new(mode="RGB", size=frameSize)   
        outputImage.paste(color_image,offset)


        # color for drawing on image
        outImage = ImageDraw.Draw(outputImage)
   
        # Draw current date and time on image
        outImage.text((50,50),"PCA component: " + str(band + 1), fill=color, font=drawfont)
       
        # add image to video
        video.write(cv2.cvtColor(np.array(outputImage), cv2.COLOR_RGB2BGR))
  
        # add image to presentation
        if createppt == True:
            slide = addSlide(presentation)
            addImageToSlide(presentation,slide,outputImage)
 

    # calculate minimum noise fraction and add the first four images to the video and the presentation
    mnf = MNF.computeMNF(img, 20)          
    nbands = mnf.shape[0]

    for band in range(nbands) :
 
  
        # convert band to RGB image             
        color_image = cv2.cvtColor(np.float32(mnf[band]),cv2.COLOR_GRAY2RGB)
 
        # write image to temporary file
        filename = outputFile.replace(".avi","_MNF_" + str(band) +".png")
        cv2.imwrite(filename, color_image)
        
   
        # add image to video and to presentation
        color_image = Image.open(filename)
        color_w, color_h = color_image.size
        frame_w, frame_h = frameSize;
        offset = ((frame_w - color_w)// 2, (frame_h - color_h) // 2)       

        outputImage = Image.new(mode="RGB", size=frameSize)   
        outputImage.paste(color_image,offset)


        # color for drawing on image
        outImage = ImageDraw.Draw(outputImage)
   
        # Draw current date and time on image
        outImage.text((50,50),"MNF component: " + str(band + 1), fill=color, font=drawfont)
       
        # add image to video
        video.write(cv2.cvtColor(np.array(outputImage), cv2.COLOR_RGB2BGR))
  
        # add image to presentation
        if createppt == True:
            slide = addSlide(presentation)
            addImageToSlide(presentation,slide,outputImage)
  
       
    # Release video stream
    video.release() 
    
    # save presentation
    if createppt == True:
        deleteFirstSlide(presentation)
        presentation.save(outputFile.replace(".avi",".pptx"))
    
    # close progress dialog
    progress.close()
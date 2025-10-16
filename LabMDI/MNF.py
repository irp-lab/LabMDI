# -*- coding: utf-8 -*-

import numpy as np
import cv2
import h5py
import matplotlib.pyplot as plt
import pysptools.noise.dnoise

############################## Minimum Noise Fraction  #########################

def computeMNF(data, n_components):

    data = data.transpose((1, 2, 0))

    # perform mnf
    mnf = pysptools.noise.MNF()
    new_data = mnf.apply(data)
    components = mnf.get_components(20)

    # prepare output images array
    components = components.transpose(2, 0, 1)
    img_shape = components[0].shape
    images = np.zeros((2,img_shape[0],img_shape[1]))
     
    images[0] = components[0]
    images[0] = cv2.normalize(images[0],np.zeros(img_shape),0,255 ,cv2.NORM_MINMAX)
     
    images[1] = components[1]
    images[1] = cv2.normalize(images[1],np.zeros(img_shape),0,255 ,cv2.NORM_MINMAX)

  #  images[2] = components[2]
  #  images[2] = cv2.normalize(images[2],np.zeros(img_shape),0,255 ,cv2.NORM_MINMAX)

   # images[3] = components[3]
   # images[3] = cv2.normalize(images[3],np.zeros(img_shape),0,255 ,cv2.NORM_MINMAX)

   # images[4] = components[4]
   # images[4] = cv2.normalize(images[4],np.zeros(img_shape),0,255 ,cv2.NORM_MINMAX)
     
    return images


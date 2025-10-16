# -*- coding: utf-8 -*-

import numpy as np
# copied as is from Barak's code 4/1/2023

# Apparently this is some form of normalization 
# in order to get values between 0 and 1 in the 
# image array
def ImStretch01(im_arr):
    stretched = im_arr - im_arr.min()
    stretched = stretched/stretched.max()
    return stretched
 
# Divide target image by background 
# to achieve better lighting
def ImDivide(im_bckg, im_target):
     
    # ensure images have the same shape
    if im_target.shape != im_bckg.shape:
        print('Images are of different shapes - taking the minimal overlap')
        print('Target Shape is: ', im_target.shape)
        print('Background Shape is: ', im_bckg.shape)
        curr_shape = min(im_target.shape, im_bckg.shape)
        print('Current Shape is: ', curr_shape)
        im_bckg = im_bckg[:curr_shape[0], :curr_shape[1]]
        im_target = im_target[:curr_shape[0], :curr_shape[1]]
  
    # normalize images
    im_bckg = ImStretch01(im_bckg)
    im_target = ImStretch01(im_target)
     
    # ensure there is no division by 0 be adding 1.e-3
    # to all background pixels
    divided01 = im_target/(im_bckg + 1.e-3) 
     
    # cut off upper percentile pixels
    cutt_off = np.percentile(divided01.flatten(),95)
    divided01[divided01>cutt_off] = cutt_off
     
    # normalize output image
    divided01 = divided01 / divided01.max()
    
     # return value
    return divided01
     
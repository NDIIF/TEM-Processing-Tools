# -*- coding: utf-8 -*-
"""
Created on Tue Apr 21 12:49:21 2026

@author: Alex Sheardy
"""

import numpy as np
import hyperspy.api as hs
import matplotlib.pyplot as plt
from scipy.ndimage import gaussian_filter
import matplotlib.colors as mcolors
from skimage.measure import block_reduce
import tkinter as tk
from tkinter import ttk
from tkinter import filedialog
from matplotlib_scalebar.scalebar import ScaleBar
from mpl_toolkits.axes_grid1.inset_locator import inset_axes

def select_multiple_files(title):
    """Opens a file dialog to select multiple files and returns their paths."""
    root = tk.Tk()
    # root.withdraw()  # Hide the main window
    root.update()

    file_paths = filedialog.askopenfilenames(
        title=title,
        filetypes=(("EMD Files", "*.emd"), ("All files", "*.*"))
    )
    
    root.destroy()
    
    if file_paths:  # Check if files were selected
        return list(file_paths)
    else:
        print("No files selected.")
        return []
    
bg_files = select_multiple_files("Select a Background File, if desired")
sig_files = select_multiple_files("Select Image Files")

def open_background(file):
    bg_signals = hs.load(bg_files[0], lazy=True)
    bg_dict = {s.metadata.General.title: s for s in bg_signals}
    bgs = []
    bgs.append(bg_dict["DFS(0,4)"])
    bgs.append(bg_dict["DFS(1,5)"])
    bgs.append(bg_dict["DFS(2,6)"])
    bgs.append(bg_dict["DFS(3,7)"])
    return bgs

def get_dpc_parameters():
    def submit():
        try:
            params["sigma"] = float(sigma_var.get())
            params["binning"] = int(binning_var.get())
            params["n_arrows"] = int(arrows_var.get())
            params["arrow_scale"] = float(scale_var.get())
            params["scalebar"] = scalebar_var.get()
            root.destroy()
        except ValueError:
            error_label.config(text="Please enter valid numeric values")

    root = tk.Tk()
    root.title("DPC Parameters")

    params = {}

    # Variables with defaults
    sigma_var = tk.StringVar(value="8.0")
    binning_var = tk.StringVar(value="2")
    arrows_var = tk.StringVar(value="20")
    scale_var = tk.StringVar(value="10.0")
    scalebar_var = tk.BooleanVar(value=True)

    # Layout
    ttk.Label(root, text="Gaussian Sigma:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
    ttk.Entry(root, textvariable=sigma_var).grid(row=0, column=1, padx=5)

    ttk.Label(root, text="Binning Factor:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
    ttk.Entry(root, textvariable=binning_var).grid(row=1, column=1, padx=5)

    ttk.Label(root, text="Number of Arrows (grid):").grid(row=2, column=0, sticky="w", padx=5, pady=5)
    ttk.Entry(root, textvariable=arrows_var).grid(row=2, column=1, padx=5)

    ttk.Label(root, text="Arrow Scale (note smaller value gives larger arrows):").grid(row=3, column=0, sticky="w", padx=5, pady=5)
    ttk.Entry(root, textvariable=scale_var).grid(row=3, column=1, padx=5)

    # Checkbox for scalebar
    ttk.Checkbutton(root, text="Include Scalebar", variable=scalebar_var)\
        .grid(row=4, column=0, columnspan=2, pady=5)

    error_label = ttk.Label(root, text="", foreground="red")
    error_label.grid(row=5, column=0, columnspan=2)

    ttk.Button(root, text="OK", command=submit).grid(row=6, column=0, columnspan=2, pady=10)

    root.mainloop()

    return params

def process_data(file, sigma, binning, arrows, scale, scalebar):        
    signals = hs.load(file, lazy=True)
    sig_dict = {s.metadata.General.title: s for s in signals}
    sigs = []
    filtered = []
    sigs.append(sig_dict["DFS(0,4)"])
    sigs.append(sig_dict["DFS(1,5)"])
    sigs.append(sig_dict["DFS(2,6)"])
    sigs.append(sig_dict["DFS(3,7)"])
    h = sigs[0].original_metadata
    theta_DPC = float(h.CustomProperties.DetectorRotation.value)
    for i in range(4):
        segment = np.array(sigs[i])
        if len(bg_files) != 0:
            bg = np.array(bgs[i])
            ratio = np.mean(segment)/np.mean(bg)
            subs = segment-ratio*bg  
        else: subs = segment - np.mean(segment)
        
        filtered_img = gaussian_filter(subs, sigma, mode='reflect')
        filtered.append(filtered_img)
        
    """Calculate the difference between opposing quadrants"""    
    AC = (filtered[0]-filtered[2])
    BD = (filtered[1]-filtered[3])

    """Bin the images to smaller size. Not needed, but can make faster"""
    AC = block_reduce(AC, block_size=(binning, binning), func=np.mean)
    BD = block_reduce(BD, block_size=(binning, binning), func=np.mean)
    
    
    
    X = (AC * np.cos(theta_DPC) - BD * np.sin(theta_DPC))
    Y = (AC * np.sin(theta_DPC) + BD * np.cos(theta_DPC))
    
    """Calculate the magnitude, and angle for the magnetic field"""
    mag = np.sqrt(X**2 + Y**2)
    angle = np.arctan2(Y, X)
    hue = (angle + np.pi) / (2 * np.pi)

    """Normalize"""
    p_low, p_high = np.percentile(mag, (2, 98))
    mag_norm = np.clip((mag - p_low) / (p_high - p_low), 0, 1)

    gamma = 0.7
    mag_norm = mag_norm**gamma

    """Combine hue, satuation and value into single RGB"""
    hsv = np.zeros((AC.shape[0], AC.shape[1], 3))
    hsv[..., 0] = hue          # Hue
    hsv[..., 1] = 1.0          # Saturation
    hsv[..., 2] = mag_norm     # Value (brightness)

    rgb = mcolors.hsv_to_rgb(hsv)
    step = int(X.shape[0]/arrows)
    Y_idx, X_idx = np.mgrid[0:X.shape[0]:step, 0:X.shape[1]:step]
    
    """Calculate vector field"""
    U = X[::step, ::step]
    V = -Y[::step, ::step]
    
    eps = 1e-12
    norm = np.sqrt(U**2 + V**2) + eps

    """Normalize"""
    U_n = U / (np.max(norm))
    V_n = V / (np.max(norm))

    """Setup color wheel"""
    # Wheel size
    size = 200  # pixels
    radius = size // 2

    # Create a grid
    y, x = np.ogrid[-radius:radius, -radius:radius]
    r = np.sqrt(x**2 + y**2)
    theta = np.arctan2(y, x)  # angle in radians

    # Normalize radius for mask
    mask = r <= radius

    # Map angle to hue (0-1)
    hue = (theta + np.pi) / (2 * np.pi)
    hue[~mask] = 0  # outside circle

    # Full saturation, full value
    saturation = np.ones_like(hue)
    value = np.ones_like(hue)

    # Apply mask outside circle
    saturation[~mask] = 0
    value[~mask] = 0

    hsv = np.stack([hue, saturation, value], axis=-1)
    wheel_rgb = mcolors.hsv_to_rgb(hsv)


    """Make figures, first with arrows"""
    fig, ax = plt.subplots(figsize=(6,6))

    # Show DPC image
    ax.imshow(rgb)
    ax.axis('off')

    # Overlay arrows
    ax.quiver(X_idx, Y_idx, U_n, V_n, color='white', scale=scale, width=0.002)
    
    pixel = float(h.BinaryResult.PixelSize.width)
    fontprops = {"family": 'Arial', "size": 16}
    if scalebar:
        scalebar = ScaleBar(pixel*binning, 'm', location='lower left', pad=0.5, border_pad=0.5, font_properties = fontprops)
        ax.add_artist(scalebar)

    # Add inset for color wheel
    axins = inset_axes(ax, width=.5, height=.5, loc='upper right')  # size in inches
    axins.imshow(wheel_rgb)
    axins.axis('off')
    filename = file[:-4] + " with arrows.tif"
    fig.savefig(filename, dpi = 600, bbox_inches='tight', pad_inches=0)


    """Make figure without arrows"""
    fig, ax = plt.subplots(figsize=(6,6))

    # Show DPC image
    ax.imshow(rgb)
    ax.axis('off')

    # Add inset for color wheel
    axins = inset_axes(ax, width=.5, height=.5, loc='upper right')  # size in inches
    axins.imshow(wheel_rgb)
    axins.axis('off')
    
    pixel = float(h.BinaryResult.PixelSize.width)
    fontprops = {"family": 'Arial', "size": 16}
    if scalebar:
        scalebar = ScaleBar(pixel*binning, 'm', location='lower left', pad=0.5, border_pad=0.5, font_properties = fontprops)
        ax.add_artist(scalebar)

    filename = file[:-4] + ".tif"
    fig.savefig(filename, dpi = 600, bbox_inches='tight', pad_inches=0)
 
"""User Variables"""
params = get_dpc_parameters()

sigma = params["sigma"]
binning = params["binning"]
arrows = params["n_arrows"]
scale = params["arrow_scale"]
scalebar = params["scalebar"]

if len(bg_files) != 0:
    bgs = open_background(bg_files[0])
           
for file in sig_files:   
    process_data(file, sigma, binning, arrows, scale, scalebar)

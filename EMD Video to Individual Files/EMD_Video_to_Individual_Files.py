# -*- coding: utf-8 -*-
"""
Created on Wed Feb 25 15:13:38 2026

@author: Alex Sheardy
"""


import numpy as np
import hyperspy.api as hs
import tkinter as tk
from tkinter import filedialog
from tkinter import simpledialog
from tqdm import tqdm
import tifffile
import mrcfile
import os

def select_multiple_files(title):
    """Opens a file dialog to select multiple files and returns their paths."""
    root = tk.Tk()
    # root.withdraw()  # Hide the main window
    root.update()

    file_paths = filedialog.askopenfilenames(
        title=title,
        filetypes=(("EMD Files", "*.emd"), ("All files", "*.*")))
    
    root.destroy()
    
    if file_paths:  # Check if files were selected
        return list(file_paths)
    else:
        print("No files selected.")
        return []

def select_save_folder(title):
    root = tk.Tk()
    root.withdraw()  # Hide main window
    folder_path = filedialog.askdirectory(title=title)
    root.destroy()
    
    if folder_path:
        return folder_path
    else:
        print("No folder selected.")
        return None

class FormatDialog(simpledialog.Dialog):
    def body(self, master):
        self.choice = None

        tk.Label(master, text="Select output format:").pack(pady=10)

        tk.Button(master, text="MRC", width=10,
                  command=lambda: self.set_choice("mrc")).pack(pady=5)

        tk.Button(master, text="TIFF", width=10,
                  command=lambda: self.set_choice("tiff")).pack(pady=5)

        tk.Button(master, text="Both", width=10,
                  command=lambda: self.set_choice("both")).pack(pady=5)

    def set_choice(self, value):
        self.choice = value
        self.destroy()

    def apply(self):
        pass  # Not needed, but required by base class


def ask_file_format():
    root = tk.Tk()
    root.withdraw()  # Hide main window

    dialog = FormatDialog(root)
    result = dialog.choice

    root.destroy()
    return result


def open_and_convert(file, selection):
    signals = hs.load(file, lazy=True)
    signals = signals if isinstance(signals, list) else [signals]
    for detector in signals:
        sp = detector
        h = sp.original_metadata
        pixel = float(h.BinaryResult.PixelSize.width)
        base_name = os.path.splitext(os.path.basename(file))[0] + " " + h.BinaryResult.Detector
        data = np.array(sp)
        f, x, y = np.shape(data)
        if selection in ('tiff','both'):
            for i in tqdm(range(f), desc="Saving TIFFs"):
                frame = data[i,:,:]
                name = os.path.join(tiff_save_folder, f"{base_name}_{i+1:04d}.tif")
                vmin = np.percentile(frame, 1)
                vmax = np.percentile(frame, 99)
                scaled = np.clip((frame - vmin) / (vmax - vmin), 0, 1)
                scaled = (scaled * 255).astype(np.uint8)     
                tifffile.imwrite(name, scaled)
        if selection in ('mrc','both'):          
            for i in tqdm(range(f), desc="Saving mrcs"):
        
                frame = data[i].astype(np.float32)
        
                name = os.path.join(mrc_save_folder, f"{base_name}_{i+1:04d}.mrc")
        
                with mrcfile.new(name, overwrite=True) as mrc:
                    mrc.set_data(frame)
                    mrc.voxel_size = pixel / 10.0  # convert nm → 

if __name__ == "__main__":
    selection = ask_file_format()
    print("User selected:", selection)

files = select_multiple_files("Select EMD Files")
if selection in ('tiff','both'):
    tiff_save_folder = select_save_folder("Select Folder to Save TIFFs")
if selection in ('mrc','both'):  
    mrc_save_folder = select_save_folder("Select Folder to Save mrcs")

for file in files:
    sp = open_and_convert(file, selection)
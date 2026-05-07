# -*- coding: utf-8 -*-
"""
Created on Mon Apr 20 15:01:48 2026

@author: Alex Sheardy
"""

# print("Script started")
# input("Press Enter to continue...")

import numpy as np
import hyperspy.api as hs
import matplotlib.pyplot as plt
import tkinter as tk
from tkinter import filedialog
from tkinter import simpledialog
from matplotlib_scalebar.scalebar import ScaleBar
import matplotlib.animation as animation
from tqdm import tqdm
import matplotlib
import os
matplotlib.rcParams['animation.ffmpeg_path'] = 'ffmpeg'
import rsciio
import rsciio.emd
from matplotlib.animation import FFMpegWriter

import sys
import matplotlib as mpl

if getattr(sys, 'frozen', False):
    base_dir = sys._MEIPASS
    ffmpeg_path = os.path.join(base_dir, "ffmpeg.exe")
else:
    ffmpeg_path = "ffmpeg.exe"

mpl.rcParams['animation.ffmpeg_path'] = ffmpeg_path


import hyperspy.io as io
hs.preferences.General.show_progressbar = False

if getattr(sys, 'frozen', False):
    os.environ["PATH"] = sys._MEIPASS + os.pathsep + os.environ["PATH"]

def select_multiple_files(title):
    """Opens a file dialog to select multiple files and returns their paths."""
    root = tk.Tk()
    root.withdraw()  # Hide the main window
    root.attributes('-topmost', True)
    # root.update()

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
    
def get_playback_speed(default=1.0):
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    # root.update()

    while True:
        value = simpledialog.askfloat(
            "Playback Speed",
            "Enter playback speed (default is 1.0 (realtime), 0.5 would be half-speed, 2.0 would be double, etc.):",
            initialvalue=default,
            minvalue=0.0001
        )
        if value is None:
            root.destroy()
            return default
        if value > 0:
            root.destroy()
            return value

def convert(file, speed = 1):

    print(f"\nProcessing {file} (lazy load)…")

    # --- Load lazily — CRITICAL for large files ---
    # file = os.path.abspath(file)
    # signals = hs.load(file, reader = 'emd', lazy=True)
    signals = hs.load(file, lazy=True)
    signals = signals if isinstance(signals, list) else [signals]
    
    for detector in signals:
    # Confirm it is a 3D stack
        sp = detector
        if len(sp.data.shape) != 3:
            print("Not a 3D image stack. Skipping.")
            return
    
        # Extract metadata
        h = sp.original_metadata
        pixel = float(h.BinaryResult.PixelSize.width)          # meters / pixel
        frametime = float(h.Detectors.Detector1.ExposureTime)
        
        frames, Ny, Nx = sp.data.shape
        print(f"Frames: {frames}, Size: {Ny}×{Nx}, Pixel: {pixel:.3e} m")
    
        # Output video name
        outname = file[:-4] + " " + h.BinaryResult.Detector + ".mp4"
    
        # --- Set up figure ---
        dpi = 100
        fig, ax = plt.subplots()
        fig.set_size_inches(Nx/dpi, Ny/dpi)
    
        # Initialize with first frame (lazy-loaded)
        frame0 = sp.inav[0].data.compute()
        vmin = np.percentile(frame0, 1)
        vmax = np.percentile(frame0, 99)
        im = ax.imshow(frame0, cmap='gray', vmin=vmin, vmax=vmax)
    
        # Scalebar
        fontprops = {"family": 'Arial', "size": 26}
        scalebar = ScaleBar(pixel, 'm', location='lower right', font_properties=fontprops)
        ax.add_artist(scalebar)
    
        ax.axis("off")
        plt.tight_layout(pad=0)
    
        # --- Update function ---
        pbar = tqdm(total=frames, desc=f"Rendering {file}")

        def update(frame):
            frame_data = sp.inav[frame].data.compute()
        
            vmin = np.percentile(frame_data, 1)
            vmax = np.percentile(frame_data, 99)
            im.set_array(frame_data)
            im.set_clim(vmin, vmax)
        
            ax.set_title(f"Time {frame * frametime:.2f} s",
                         fontsize=26, y=1.0, color='yellow',
                         fontname='Arial', pad=-26)
        
            pbar.update(1)
            return [im]
        
        ani = animation.FuncAnimation(
            fig, update, frames=range(frames),
            blit=True, interval=frametime*1000)
        
        # Video speed = realtime by default
        fps = speed / frametime
        writer = FFMpegWriter(
            fps=fps,
            codec="libx264",
            extra_args=[
                "-pix_fmt", "yuv420p",
                "-profile:v", "baseline",
                "-level", "3.0"
            ]
        )
        
        ani.save(outname, writer=writer, dpi=dpi)
        pbar.close()
    
        
    
        print(f"Saving video → {outname}  (fps={fps:.1f})")
    
    
        plt.close(fig)
    print("Done.\n")


# ---------------------- MAIN ---------------------------
files = select_multiple_files("Select Video Files")
speed = get_playback_speed()
for file in files:
    convert(file, speed = speed)
# if __name__ == "__main__":
#     input("Script started... press Enter to continue")

#     try:
#         files = select_multiple_files("Select Video Files")
#         speed = get_playback_speed()
#         for file in files:
#             convert(file, speed = speed)

#         print("Finished successfully.")

#     except Exception as e:
#         import traceback
#         print("ERROR OCCURRED:\n")
#         traceback.print_exc()

#     input("Press Enter to exit...")


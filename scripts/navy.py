"""One set of colours for every map of ice thickness on the site: those of the US Navy's maps of 2018 to 2024, the same as in hycom.js (gofs).
So a colour means the same thickness on every map, whoever measured it. The steps of the scale are not equal: thin ice gets most of the colours."""
import matplotlib.colors as mcolors
import numpy as np

TICKS = [0, .25, .5, .75, 1, 1.25, 1.5, 2, 2.5, 3, 4, 5]
CMAP = mcolors.LinearSegmentedColormap.from_list("navy", ["#ffffff", "#faeefe", "#f3d8fd", "#edc4fc", "#e7b0fa", "#e09cf9", "#da88f8", "#d473f7", "#ce5ff5", "#c74bf4", "#c137f3", "#bb1bf5", "#ae05f9", "#9900fb", "#8700fc", "#7900fc", "#6800fc", "#5400fc", "#4000fc", "#2c00fa", "#0e00f1", "#01069b", "#03223a", "#073a4e", "#0c5069", "#156f89", "#23989b", "#32b4b4", "#46cfcf", "#5ce9e9", "#67f8f2", "#49f0c3", "#30dc93", "#1bad74", "#0c7d47", "#14751e", "#329000", "#6bcc00", "#b4e900", "#e7dc00", "#e58e00", "#e54100", "#cf0000", "#770000", "#190000"], N=512)
NORM = mcolors.FuncNorm((lambda v: np.interp(v, TICKS, np.arange(12) / 11), lambda p: np.interp(p, np.arange(12) / 11, TICKS)), vmin=0, vmax=5)
LAND, SEA = "#363b41", "#10243a"

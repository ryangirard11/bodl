"""3.1.9-3.1.11 put the Frickbear disc (image1543) in the Mets' spot 18; the Yankees row uses spot 19.
Move it to 19 and give the Mets their own disc back from the plain game."""
import sys, shutil, os
P, T = sys.argv[1:3]
d = os.path.join(T, 'tmi-res', 'image1543')
shutil.copy(os.path.join(d, '0018.bmp'), os.path.join(d, '0019.bmp'))
shutil.copy(os.path.join(P, 'tmi-res', 'image1543', '0018.bmp'), os.path.join(d, '0018.bmp'))
print(T, 'Frickbear disc 18 -> 19, Mets 18 restored')

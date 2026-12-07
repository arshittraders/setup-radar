"""Remove a panel number badge (white digit with black outline) from the top-right corner of grid panels.
python3 kb/denum.py p1.png p2.png …  (in place) — run ONLY on grids that actually show number badges (bright halos also trigger it)"""
import sys, cv2, numpy as np
for f in sys.argv[1:]:
    im = cv2.imread(f); h, w = im.shape[:2]; bw, bh = int(w * 0.16), int(h * 0.17)
    roi = im[:bh, w - bw:]; g = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    m = ((g > 225) | (g < 40)).astype(np.uint8) * 255
    m = cv2.dilate(m, np.ones((9, 9), np.uint8))
    full = np.zeros((h, w), np.uint8); full[:bh, w - bw:] = m
    if m.mean() > 25: im = cv2.inpaint(im, full, 9, cv2.INPAINT_TELEA)
    cv2.imwrite(f, im); print(f, round(m.mean(), 1))

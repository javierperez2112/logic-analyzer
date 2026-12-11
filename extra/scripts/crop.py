"""crop.py page x0 y0 x1 y1 [out]  -- crop a rendered page (coords in mm of the sheet) from the 150 dpi render."""
import sys, os
from PIL import Image
O = os.path.join(os.environ.get('TEMP', '.'), 'inst_out')
page = sys.argv[1]
x0, y0, x1, y1 = map(float, sys.argv[2:6])
out = sys.argv[6] if len(sys.argv) > 6 else os.path.join(O, 'crop.png')
im = Image.open(os.path.join(O, 'hi-%s.png' % page))
# page size from paper: A3 420x297, A2 594x420
W = im.size[0]
mm = W / (594.0 if im.size[0] > im.size[1] and abs(im.size[0] / im.size[1] - 594 / 420) < 0.01 and W > 3000 else 420.0)
paper = {'A3': 420.0, 'A2': 594.0}
# decide by pixel width at 150 dpi: A3 -> 2480, A2 -> 3508
pw = 594.0 if W > 3000 else 420.0
s = W / pw
im.crop((int(x0 * s), int(y0 * s), int(x1 * s), int(y1 * s))).save(out)
print(out)

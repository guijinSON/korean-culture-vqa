import cv2, json, sys, os
from pathlib import Path

ff = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
pf = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_profileface.xml')
SCORES = '/tmp/face_scores.json'
out = json.load(open(SCORES)) if os.path.exists(SCORES) else {}
files = [f for f in sorted(Path('data/frames').glob('*.jpg')) if f.name not in out]
limit = int(sys.argv[1]) if len(sys.argv) > 1 else 120
files = files[:limit]
for i, fp in enumerate(files):
    img = cv2.imread(str(fp))
    if img is None:
        out[fp.name] = -1
        continue
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    g = cv2.equalizeHist(g)
    H = g.shape[0]
    ms = (int(H * 0.08), int(H * 0.08))
    faces = list(ff.detectMultiScale(g, 1.08, 6, minSize=ms))
    faces += list(pf.detectMultiScale(g, 1.08, 6, minSize=ms))
    faces += list(pf.detectMultiScale(cv2.flip(g, 1), 1.08, 6, minSize=ms))
    big = max((h for (x, y, w, h) in faces), default=0) / H
    out[fp.name] = round(big, 3)
json.dump(out, open(SCORES, 'w'))
print('total scored:', len(out))

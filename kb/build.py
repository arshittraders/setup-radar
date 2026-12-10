"""Krishna Bhakti Reels: python3 kb/build.py N  → kb/out/kbN.mp4  (voice lines kb/assets/kN_*.mp3, images kb/assets/kN?.png)"""
import sys, os, json, subprocess, numpy as np, wave
N = sys.argv[1]; D = os.path.dirname(os.path.abspath(__file__)); O = D + '/out'; os.makedirs(O, exist_ok=True)
FREE = int(N) >= 8   # reels 08+: free recipe — lines kb/freeN-lines.json, assets kb/aN (grid panels p*.png + vc/tn-l*.mp3)
REQ = {'lines': json.load(open(f'{D}/free{N}-lines.json'))} if FREE else json.load(open(D + ('/req2.json' if int(N) >= 4 else '/req.json')))
ADIR = f'a{N}' if FREE else 'assets3' if N == '7' else 'assets2' if int(N) >= 4 else 'assets'; A = D + '/' + ADIR; TXT = {l['id']: l['text'] for l in REQ['lines']}
SR = 44100
def dec(p, tempo=1.0, cut=None):
    raw = subprocess.run(['ffmpeg', '-v', 'error'] + (['-t', str(cut)] if cut else []) + ['-i', p, '-af', f'atempo={tempo}', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    a = np.frombuffer(raw, '<i2').astype(np.float32) / 32768
    # shorten long internal pauses (> 0.5 s → 0.42 s) so the reel stays short but calm
    blk = int(0.02 * SR); e = np.array([np.abs(a[i:i + blk]).max() for i in range(0, len(a), blk)]) > 0.012
    keep = np.ones(len(e), bool); run = 0
    for i, on in enumerate(e):
        run = 0 if on else run + 1
        if run > (16 if int(N) >= 4 else 21): keep[i] = False
    a = np.concatenate([a[i * blk:(i + 1) * blk] for i in range(len(e)) if keep[i]])
    nz = np.where(np.abs(a) > 0.01)[0]   # trim silence at both ends
    return a[max(0, nz[0] - 800): nz[-1] + 2000] if len(nz) else a
PAN = lambda n: [('p1', f'k{n}_0', f'k{n}_1', (1.0, 1.1, 0, 0.2, 0, -0.2)), ('p2', f'k{n}_2', f'k{n}_2', (1.1, 1.0, -0.3, 0, 0.3, 0)), ('p3', f'k{n}_3', f'k{n}_3', (1.0, 1.1, 0.3, 0, -0.2, 0)), ('p4', f'k{n}_4', f'k{n}_4', (1.1, 1.0, 0, -0.2, 0, 0.2)), ('p5', f'k{n}_5', f'k{n}_5', (1.0, 1.12, 0, 0, 0, -0.3)), ('p6', f'k{n}_6', f'k{n}_7', (1.1, 1.0, 0, 0.2, 0, -0.1))]
CFG = {
 '1': dict(style='gita', seed=11, tempo=1.04, txt={'k1_1': 'कर्मण्येवाधिकारस्ते | मा फलेषु कदाचन।', 'k1_2': 'मा कर्मफलहेतुर्भूर्मा | ते सङ्गोऽस्त्वकर्मणि॥'}, music=(146.8, 'bhupali', 3), chip='श्रीमद्भगवद्गीता · 2.47',
           kinds={'k1_0': 'title', 'k1_1': 'shloka', 'k1_2': 'shloka', 'k1_6': 'cta'},
           title={'k1_0': ('श्रीमद्भगवद्गीता', 'अध्याय 2 · श्लोक 47')},
           gap={'k1_0': 0.8, 'k1_1': 0.4, 'k1_2': 0.9, 'k1_5': 0.8},
           imgs=[('k1a', 'k1_0', 'k1_2', (1.12, 1.0, 0, 0, 0.6, -0.2)), ('k1b', 'k1_3', 'k1_4', (1.0, 1.12, 0, 0, -0.3, 0.3)), ('k1c', 'k1_5', 'k1_6', (1.1, 1.0, -0.4, 0.3, 0.2, 0))]),
 '2': dict(style='sudama', seed=23, tempo=1.1, cut={'k2_1': 3.8}, txt={'k2_1': 'सुदामा, श्रीकृष्ण के बचपन के मित्र थे।'}, music=(130.8, 'yaman', 5), chip='कृष्ण – सुदामा की मित्रता',
           kinds={'k2_7': 'cta'}, title={}, gap={'k2_5': 0.8, 'k2_6': 0.9},
           imgs=[('k2a', 'k2_0', 'k2_2', (1.0, 1.14, 0, 0.3, 0, -0.3)), ('k2b', 'k2_3', 'k2_3', (1.12, 1.0, 0.2, 0, -0.2, 0)), ('k2c', 'k2_4', 'k2_4', (1.0, 1.1, 0, 0, 0, 0.3)), ('k2d', 'k2_5', 'k2_7', (1.15, 1.0, 0, -0.3, 0, 0.2))]),
 '3': dict(style='radhe', seed=37, music=(164.8, 'durga', 9), chip='',
           kinds={'k3_0': 'title', 'k3_6': 'cta'}, title={'k3_0': ('राधे राधे', 'सुप्रभात')}, gap={'k3_0': 0.9, 'k3_5': 0.9},
           imgs=[('k3a', 'k3_0', 'k3_1', (1.0, 1.12, -0.3, 0, 0.3, 0)), ('k3b', 'k3_2', 'k3_4', (1.12, 1.0, 0, 0.2, 0, -0.2)), ('k3c', 'k3_5', 'k3_6', (1.0, 1.1, 0, -0.2, 0, 0.2))]),
 '4': dict(style='shiva', seed=41, tempo=1.19, music=(138.6, 'durga', 14), chip='शिव भक्त कण्णप्पा', cta1='हर हर महादेव 🙏', cta2='आपने ये कथा पहले सुनी थी?<br>कमेंट करें · सब्सक्राइब करें',
           kinds={'k4_0': 'hook', 'k4_8': 'cta'}, title={}, gap={'k4_0': 0.8, 'k4_7': 0.9},
           imgs=[('k4a', 'k4_0', 'k4_2', (1.0, 1.12, 0, 0, 0, -0.3)), ('k4b', 'k4_3', 'k4_3', (1.12, 1.0, 0, 0.2, 0, -0.1)), ('k4c', 'k4_4', 'k4_6', (1.0, 1.12, 0, 0, 0.2, 0.2)), ('k4d', 'k4_7', 'k4_8', (1.12, 1.0, 0, -0.2, 0, 0.1))]),
 '5': dict(style='ganesh', seed=53, tempo=1.08, music=(155.6, 'bhupali', 21), chip='गणेश जी और कुबेर का भोज', cta1='गणपति बप्पा मोरया 🙏', cta2='कमेंट में लिखें · ऐसी ही कथाओं के लिए<br>सब्सक्राइब करें',
           kinds={'k5_0': 'hook', 'k5_7': 'cta'}, title={}, gap={'k5_0': 0.8, 'k5_6': 0.9},
           imgs=[('k5a', 'k5_0', 'k5_2', (1.0, 1.12, 0, 0, 0.2, -0.2)), ('k5b', 'k5_3', 'k5_4', (1.12, 1.0, 0, 0.3, 0, -0.2)), ('k5c', 'k5_5', 'k5_7', (1.0, 1.12, 0, -0.2, 0, 0.2))]),
 '6': dict(style='hanuman', seed=67, tempo=1.05, music=(146.8, 'yaman', 33), chip='हनुमान जी की रामायण', cta1='जय श्री राम 🙏', cta2='कमेंट में लिखें · ऐसी ही कथाओं के लिए<br>सब्सक्राइब करें',
           kinds={'k6_0': 'hook', 'k6_7': 'cta'}, title={}, gap={'k6_0': 0.8, 'k6_6': 0.9},
           imgs=[('k6a', 'k6_0', 'k6_1', (1.0, 1.12, 0, 0.2, 0, -0.2)), ('k6b', 'k6_2', 'k6_3', (1.12, 1.0, 0, 0, 0, 0.2)), ('k6c', 'k6_4', 'k6_4', (1.0, 1.15, 0, 0, 0, -0.3)), ('k6d', 'k6_5', 'k6_7', (1.12, 1.0, 0, 0.2, 0, -0.1))]),
 '7': dict(style='hanuman', seed=67, tempo=1.15, music=(146.8, 'yaman', 33), chip='हनुमान जी की रामायण', cta1='जय श्री राम 🙏', cta2='कमेंट में लिखें · ऐसी ही कथाओं के लिए<br>सब्सक्राइब करें',
           kinds={'k6_0': 'hook', 'k6_7': 'cta'}, title={}, gap={'k6_0': 0.8, 'k6_6': 0.9},
           imgs=[('p1', 'k6_0', 'k6_1', (1.0, 1.1, 0, 0.2, 0, -0.2)), ('p2', 'k6_2', 'k6_2', (1.1, 1.0, -0.9, 0, -0.7, 0)), ('p3', 'k6_3', 'k6_3', (1.0, 1.1, -0.3, 0, 0.3, 0)), ('p5', 'k6_4', 'k6_4', (1.0, 1.12, 0, 0, 0, -0.3)), ('p6', 'k6_5', 'k6_5', (1.1, 1.0, 0, 0.2, 0, -0.1)), ('p4', 'k6_6', 'k6_6', (1.0, 1.1, 0.3, 0, -0.2, 0)), ('p6', 'k6_7', 'k6_7', (1.0, 1.08, 0, 0, 0, 0))]),
 '8': dict(style='sudama', seed=71, tempo=1.26, music=(130.8, 'yaman', 41), chip='करमाबाई की खिचड़ी', cta1='जय जगन्नाथ 🙏', cta2='कमेंट में लिखें · ऐसी ही कथाओं के लिए<br>सब्सक्राइब करें',
           kinds={'k8_0': 'hook', 'k8_7': 'cta'}, title={}, gap={'k8_0': 0.8, 'k8_6': 0.9}, imgs=[('p2', 'k8_0', 'k8_0', (1.0, 1.1, 0, 0.2, 0, -0.2)), ('p3', 'k8_1', 'k8_1', (1.1, 1.0, 0.3, 0, 0, 0)), ('p1', 'k8_2', 'k8_2', (1.0, 1.1, 0, 0, 0, -0.2)), ('p7', 'k8_3', 'k8_3', (1.1, 1.0, -0.3, 0, 0.2, 0)), ('p5', 'k8_4', 'k8_4', (1.0, 1.1, 0.3, 0, -0.2, 0)), ('p4', 'k8_5', 'k8_5', (1.1, 1.0, 0, -0.2, 0, 0.2)), ('p8', 'k8_6', 'k8_6', (1.0, 1.12, 0, 0, 0, -0.2)), ('p7', 'k8_7', 'k8_7', (1.08, 1.0, 0, 0, 0, 0))]),
 '9': dict(style='shiva', seed=83, tempo=1.32, music=(146.8, 'bhupali', 47), chip='नारद जी की परीक्षा', cta1='ॐ नमो नारायणाय 🙏', cta2='कमेंट में लिखें · ऐसी ही कथाओं के लिए<br>सब्सक्राइब करें',
           kinds={'k9_0': 'hook', 'k9_7': 'cta'}, title={}, gap={'k9_0': 0.8, 'k9_6': 0.9}, imgs=[('p1', 'k9_0', 'k9_0', (1.0, 1.1, 0, 0.2, 0, -0.2)), ('p4', 'k9_1', 'k9_1', (1.1, 1.0, -0.3, 0, 0.2, 0)), ('p3', 'k9_2', 'k9_2', (1.0, 1.1, 0, 0, 0, -0.2)), ('p2', 'k9_3', 'k9_3', (1.1, 1.0, 0, 0, 0, 0.2)), ('p6', 'k9_4', 'k9_4', (1.0, 1.1, 0.3, 0, -0.2, 0)), ('p5', 'k9_5', 'k9_5', (1.1, 1.0, 0, -0.2, 0, 0.2)), ('p4', 'k9_6', 'k9_6', (1.0, 1.15, 0.2, 0, 0, -0.2)), ('p2', 'k9_7', 'k9_7', (1.08, 1.0, 0, 0, 0, 0))]),
 '10': dict(style='ganesh', seed=97, tempo=1.26, music=(138.6, 'durga', 53), chip='माँ अन्नपूर्णा की कथा', cta1='जय माँ अन्नपूर्णा 🙏', cta2='कमेंट में लिखें · ऐसी ही कथाओं के लिए<br>सब्सक्राइब करें',
           kinds={'k10_0': 'hook', 'k10_7': 'cta'}, title={}, gap={'k10_0': 0.8, 'k10_6': 0.9}, imgs=[('p1', 'k10_0', 'k10_0', (1.0, 1.1, 0, 0.2, 0, -0.2)), ('p1', 'k10_1', 'k10_1', (1.15, 1.25, 0.3, -0.3, 0.3, -0.2)), ('p2', 'k10_2', 'k10_2', (1.0, 1.1, 0, 0, 0, -0.2)), ('p1', 'k10_3', 'k10_3', (1.35, 1.45, 0.5, -0.6, 0.5, -0.5)), ('p3', 'k10_4', 'k10_4', (1.0, 1.1, 0.2, 0, -0.2, 0)), ('p4', 'k10_5', 'k10_5', (1.1, 1.0, 0, -0.2, 0, 0.2)), ('p5', 'k10_6', 'k10_6', (1.0, 1.12, 0, 0, 0, -0.2)), ('p6', 'k10_7', 'k10_7', (1.08, 1.0, 0, 0, 0, 0))]),
 '11': dict(style='sudama', seed=101, tempo=1.22, music=(155.6, 'yaman', 59), chip='गजेंद्र मोक्ष की कथा', cta1='जय श्री हरि 🙏', cta2='कमेंट में लिखें · ऐसी ही कथाओं के लिए<br>सब्सक्राइब करें',
           kinds={'k11_0': 'hook', 'k11_7': 'cta'}, title={}, gap={'k11_0': 0.8, 'k11_6': 0.9}, imgs=[('p3', 'k11_0', 'k11_0', (1.0, 1.1, 0, 0.2, 0, -0.2)), ('p2', 'k11_1', 'k11_1', (1.25, 1.1, 0.2, -0.3, 0, -0.1)), ('p1', 'k11_2', 'k11_2', (1.1, 1.25, 0, 0, -0.2, 0.4)), ('p2', 'k11_3', 'k11_3', (1.0, 1.1, 0, 0, 0, 0.2)), ('p1', 'k11_4', 'k11_4', (1.35, 1.2, -0.3, -0.7, -0.2, -0.5)), ('p5', 'k11_5', 'k11_5', (1.0, 1.1, 0, -0.2, 0, 0.2)), ('p4', 'k11_6', 'k11_6', (1.1, 1.0, 0, 0.2, 0, -0.1)), ('p6', 'k11_7', 'k11_7', (1.0, 1.08, 0, 0, 0, 0))]),
 '12': dict(style='sudama', seed=113, tempo=1.2, music=(146.8, 'bhupali', 61), chip='कान्हा और फल वाली माई', cta1='जय श्री कृष्ण 🙏', cta2='कमेंट में लिखें · ऐसी ही कथाओं के लिए<br>सब्सक्राइब करें',
           kinds={'k12_0': 'hook', 'k12_7': 'cta'}, title={}, gap={'k12_0': 0.8, 'k12_6': 0.9}, imgs=[('p3', 'k12_0', 'k12_0', (1.0, 1.12, 0, 0.2, 0, -0.2)), ('p2', 'k12_1', 'k12_1', (1.1, 1.0, -0.2, 0, 0.2, 0)), ('p1', 'k12_2', 'k12_2', (1.0, 1.12, 0, -0.2, 0, 0)), ('p1', 'k12_3', 'k12_3', (1.3, 1.45, 0, 0.6, 0, 0.8)), ('p6', 'k12_4', 'k12_4', (1.0, 1.1, 0, -0.2, 0, 0.2)), ('p5', 'k12_5', 'k12_5', (1.1, 1.0, 0, 0.2, 0, -0.1)), ('p4', 'k12_6', 'k12_6', (1.0, 1.15, 0, 0, 0, 0.3)), ('p6', 'k12_7', 'k12_7', (1.08, 1.0, 0, 0, 0, 0))]),
 '13': dict(style='hanuman', seed=127, tempo=1.2, music=(138.6, 'yaman', 67), chip='श्री राम और नन्ही गिलहरी', cta1='जय श्री राम 🙏', cta2='कमेंट में लिखें · ऐसी ही कथाओं के लिए<br>सब्सक्राइब करें',
           kinds={'k13_0': 'hook', 'k13_7': 'cta'}, title={}, gap={'k13_0': 0.8, 'k13_6': 0.9}, imgs=[('p1', 'k13_0', 'k13_0', (1.0, 1.12, 0, 0, 0, -0.2)), ('p2', 'k13_1', 'k13_1', (1.1, 1.0, -0.2, 0, 0.2, 0)), ('p5', 'k13_2', 'k13_2', (1.2, 1.45, 0.6, -0.4, 0.9, -0.9)), ('p6', 'k13_3', 'k13_3', (1.35, 1.2, 0, 0.9, 0, 0.6)), ('p4', 'k13_4', 'k13_4', (1.0, 1.12, 0, 0, 0, -0.2)), ('p5', 'k13_5', 'k13_5', (1.5, 1.7, 0.8, -0.8, 0.95, -0.95)), ('p1', 'k13_6', 'k13_6', (1.15, 1.4, 0.3, 0, 0.7, 0)), ('p3', 'k13_7', 'k13_7', (1.08, 1.0, 0, 0, 0, 0))]),
 '14': dict(style='ganesh', seed=131, tempo=1.2, music=(155.6, 'bhupali', 71), chip='गणेश जी और अंधी माई का वरदान', cta1='गणपति बप्पा मोरया 🙏', cta2='ऐसी ही कथाओं के लिए<br>सब्सक्राइब करें',
           kinds={'k14_0': 'hook', 'k14_7': 'cta'}, title={}, gap={'k14_0': 0.8, 'k14_6': 0.9}, imgs=[('p3', 'k14_0', 'k14_0', (1.0, 1.12, 0, 0, 0, -0.2)), ('p1', 'k14_1', 'k14_1', (1.1, 1.0, -0.2, 0, 0.2, 0)), ('p3', 'k14_2', 'k14_2', (1.2, 1.4, -0.6, 0, -0.8, 0)), ('p2', 'k14_3', 'k14_3', (1.0, 1.1, 0, 0, 0, 0.2)), ('p2', 'k14_4', 'k14_4', (1.25, 1.5, 0, 0.3, 0, 0.5)), ('p6', 'k14_5', 'k14_5', (1.12, 1.0, 0, -0.2, 0, 0.2)), ('p4', 'k14_6', 'k14_6', (1.0, 1.15, 0, 0, 0, 0.2)), ('p5', 'k14_7', 'k14_7', (1.08, 1.0, 0, 0, 0, 0))]),
 '15': dict(style='sudama', seed=139, tempo=1.2, music=(146.8, 'durga', 73), chip='पुंडलिक और विट्ठल', cta1='जय हरि विट्ठल 🙏', cta2='कमेंट में लिखें · ऐसी ही कथाओं के लिए<br>सब्सक्राइब करें',
           kinds={'k15_0': 'hook', 'k15_7': 'cta'}, title={}, gap={'k15_0': 0.8, 'k15_6': 0.9}, imgs=[('p3', 'k15_0', 'k15_0', (1.0, 1.12, 0, 0, 0, -0.2)), ('p2', 'k15_1', 'k15_1', (1.1, 1.0, -0.2, 0, 0.2, 0)), ('p3', 'k15_2', 'k15_2', (1.15, 1.35, 0, 0.8, 0, 0.95)), ('p4', 'k15_3', 'k15_3', (1.15, 1.35, 0, 0.2, 0, 0.4)), ('p5', 'k15_4', 'k15_4', (1.1, 1.22, -0.95, 0.4, -0.8, 0.6)), ('p1', 'k15_5', 'k15_5', (1.0, 1.12, 0, 0, 0, 0.6)), ('p1', 'k15_6', 'k15_6', (1.4, 1.05, 0, 0.9, 0, 0.3)), ('p1', 'k15_7', 'k15_7', (1.08, 1.0, 0, 0, 0, 0))]),
 '16': dict(style='hanuman', seed=149, tempo=1.2, music=(155.6, 'yaman', 79), chip='नरसी मेहता की हुंडी', cta1='जय द्वारकाधीश 🙏', cta2='कमेंट में लिखें · ऐसी ही कथाओं के लिए<br>सब्सक्राइब करें',
           kinds={'k16_0': 'hook', 'k16_7': 'cta'}, title={}, gap={'k16_0': 0.8, 'k16_6': 0.9}, imgs=[('p4', 'k16_0', 'k16_0', (1.0, 1.1, 0, 0, 0, 0.2)), ('p2', 'k16_1', 'k16_1', (1.12, 1.0, 0, 0.3, 0, 0)), ('p3', 'k16_2', 'k16_2', (1.0, 1.1, -0.4, 0, 0.5, 0)), ('p4', 'k16_3', 'k16_3', (1.25, 1.4, -0.5, -0.1, -0.5, 0.1)), ('p5', 'k16_4', 'k16_4', (1.15, 1.0, 0, 0.3, 0, 0)), ('p6', 'k16_5', 'k16_5', (1.12, 1.25, -0.2, -0.9, 0.2, -0.95)), ('p1', 'k16_6', 'k16_6', (1.0, 1.1, 0.7, 0, 0.3, 0.2)), ('p1', 'k16_7', 'k16_7', (1.2, 1.05, 0.8, 0.5, 0.6, 0.2))]),
}[N]
ids = sorted([k for k in TXT if k.startswith(f"k{'6' if N == '7' else N}_")], key=lambda k: int(k.split('_')[1]))
t = 1.2; segs = []; clips = []
for k in ids:
    a = dec(f"{A}/vc/tn-l{int(k.split('_')[1]) + 1}.mp3" if N == '7' or FREE else f'{A}/{k}.mp3', CFG.get('tempo', 1.0), CFG.get('cut', {}).get(k)); d = len(a) / SR; clips.append((t, a))
    kind = CFG['kinds'].get(k, 'line'); s = dict(id=k, t0=round(t, 3), t1=round(t + d, 3), text=CFG.get('txt', {}).get(k, TXT[k]).replace('—', '–'), kind=kind)
    if kind == 'title': s['big'], s['small'] = CFG['title'][k]
    segs.append(s); t += d + CFG['gap'].get(k, 0.4 if int(N) >= 4 else 0.5)
dur = round(segs[-1]['t1'] + (2.2 if int(N) >= 4 else 2.6), 2)
for i, s in enumerate(segs):   # when each text leaves the screen
    nxt = segs[i + 1]['t0'] if i + 1 < len(segs) else dur + 5
    s['hold'] = round(max(s['t1'], nxt - 0.75), 3)
sh = [s for s in segs if s['kind'] == 'shloka']
for j, s in enumerate(sh): s['top'] = 500 + j * 330; s['hold'] = sh[-1]['hold']
for s in segs:
    if s['kind'] == 'line': s['fs'] = 58 if len(s['text']) < 80 else 54; s['top'] = (860 if CFG['style'] == 'radhe' else 1120 if len(s['text']) > 70 else 1180)
im = []
by = {s['id']: s for s in segs}
for src, a, b, kb in CFG['imgs']:
    im.append(dict(src=f"{ADIR}/{src}.png", t0=by[a]['t0'] - (1.2 if a.endswith('_0') else 0.35), t1=by[b]['t1'] + 0.6, kb=dict(zip(['s0', 's1', 'x0', 'y0', 'x1', 'y1'], kb))))
im[0]['t0'] = 0; im[-1]['t1'] = dur
TL = dict(style=CFG['style'], seed=CFG['seed'], chip=CFG['chip'], cta1=CFG.get('cta1'), cta2=CFG.get('cta2'), dur=dur, segs=segs, imgs=im)
json.dump(TL, open(f'{O}/tl{N}.json', 'w'), ensure_ascii=False, indent=1)
# ---- audio: voice + own music, ducked under the voice
n = int((dur + 0.2) * SR); v = np.zeros(n, np.float32); act = np.zeros(n, np.float32)
for t0, a in clips: i = int(t0 * SR); v[i:i + len(a)] += a; act[i:i + len(a)] = 1
f0, sc, sd = CFG['music']; mp = f'{O}/m{N}.wav'
subprocess.run(['python3', D + '/music.py', mp, str(dur + 0.2), str(sd), str(f0), sc], check=True)
w = wave.open(mp); m = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32).reshape(-1, 2) / 32768; m = m[:n]
k = int(0.35 * SR); env = np.convolve(act, np.ones(k) / k, 'same'); env = np.clip(env * 1.5, 0, 1)
gain = 0.30 - 0.20 * env   # music −10 dB-ish while she speaks
vr = v / (np.abs(v).max() + 1e-9) * 0.85
mix = m * gain[:len(m), None] + vr[:len(m), None]
mix = np.tanh(mix * 1.0) * 0.95
pcm = (mix * 32767).astype('<i2'); w = wave.open(f'{O}/a{N}.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes()); w.close()
print('dur', dur, 'segs', [(s['id'], s['t0'], s['t1']) for s in segs])

"""FREE voice for the bulletin (Gemini TTS via Studio w_tts, OIDC) — same layout as el_tts.py + its own fixed lines.
python3 news/gm_tts.py script.json STORY_OUT FIXED_OUT [VOICE]
Story lines → STORY_OUT/i0.mp3..; fixed lines (intro/outro/bathinda/punjab/next/bye/breaking) → FIXED_OUT/*.mp3
Each line gets an emotion style that matches the news (sad / alert / happy / neutral), Devanagari text only."""
import sys, os, json, base64, subprocess, time, re
S = json.load(open(sys.argv[1])); SO, FO = sys.argv[2], sys.argv[3]; VOICE = (sys.argv[4] if len(sys.argv) > 4 else '') or 'Charon'
os.makedirs(SO, exist_ok=True); os.makedirs(FO, exist_ok=True)
CALL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'call.js')
BASE = ('आप एक अनुभवी हिंदी टीवी न्यूज़ एंकर हैं। साफ़, दमदार और भरोसेमंद आवाज़ में, थोड़ी तेज़ रफ़्तार से, '
        'ख़बर के भाव के साथ बोलिए — एकदम असली न्यूज़ चैनल की तरह, रोबोट जैसा नहीं।')
MOODS = [
    (r'मौत|मृत|हादसा|दुर्घटना|हत्या|आग|घायल|शहीद|लाश|डूब|आत्महत्या|निधन', 'यह दुखद ख़बर है — आवाज़ गंभीर, धीमी और संवेदना भरी रखिए।'),
    (r'पुलिस|गिरफ़्तार|गिरफ्तार|चोरी|ठगी|नशा|तस्कर|छापा|लूट|अलर्ट|चेतावनी|कोहरा|ठंड', 'यह ज़रूरी/सावधान करने वाली ख़बर है — आवाज़ सख़्त, सतर्क और ज़ोरदार रखिए।'),
    (r'जीत|सम्मान|उद्घाटन|शुरू|मिलेगा|मिलेगी|ख़ुश|खुश|राहत|सफल|बधाई|मेला|त्योहार|नई', 'यह अच्छी ख़बर है — आवाज़ में ख़ुशी और उत्साह रखिए।'),
]
def style(t):
    for rx, m in MOODS:
        if re.search(rx, t): return BASE + ' ' + m
    return BASE + ' यह सामान्य जानकारी वाली ख़बर है — आवाज़ स्पष्ट और भरोसेमंद रखिए।'
def tts(txt, path, st):
    for k in range(5):
        json.dump({'voice': VOICE, 'text': txt, 'style': st}, open('/tmp/gmreq.json', 'w'), ensure_ascii=False)
        r = subprocess.run(['node', CALL, 'w_tts', '/tmp/gmreq.json'], capture_output=True, text=True)
        if r.returncode == 0:
            open('/tmp/gm.pcm', 'wb').write(base64.b64decode(json.loads(r.stdout)['pcm']))
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', '/tmp/gm.pcm',
                            '-af', 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,atempo=1.06',
                            '-ar', '44100', '-b:a', '160k', path], check=True)
            return
        print('tts retry', k + 1, r.stderr[:150]); time.sleep(6 * (k + 1))
    raise RuntimeError('gemini tts failed: ' + path)
prev = None
for k, it in enumerate(S['items']):
    c = (it.get('city') or '').strip(); t = f"{c}। {it['text']}" if c and c != prev else it['text']; prev = c
    tts(t, f'{SO}/i{k}.mp3', style(it.get('headline', '') + ' ' + it['text']))
FIX = {
    'intro': ('नमस्कार! आप देख रहे हैं अगम न्यूज़। पेश हैं आज की बड़ी ख़बरें।', BASE + ' शुरुआत जोश और ऊर्जा के साथ, जैसे बुलेटिन शुरू होता है।'),
    'bathinda': ('बठिंडा से बड़ी ख़बर।', BASE),
    'punjab': ('अब चलते हैं पंजाब की ख़बरों की तरफ़।', BASE),
    'next': ('अब अगली ख़बर।', BASE),
    'breaking': ('ब्रेकिंग न्यूज़!', BASE + ' बहुत ज़ोरदार और तेज़।'),
    'outro': ('ये थीं आज की बड़ी ख़बरें। ऐसी ही ख़बरों के लिए अगम न्यूज़ को फ़ॉलो कीजिए।', BASE + ' आत्मीय और भरोसे भरे अंदाज़ में।'),
    'bye': ('नमस्कार!', BASE + ' मुस्कुराते हुए।'),
}
for n, (t, st) in FIX.items(): tts(t, f'{FO}/{n}.mp3', st)
print('voice: free gemini', VOICE)

import os, sys, json, base64, urllib.request, time, subprocess
KEY = os.environ.get("GENIE_SERVICE_GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
HERO = "gemini-3-pro-image-preview"
FAST = "gemini-2.5-flash-image"
JOBS = [
  ("hero",       "overhead documentary still life of an unopened paper retail package sitting on a worn linen cloth, soft north-window daylight, warm off-white background, single muted brick-red object peeking from inside the torn paper, no text, no logos, no brand marks, no people, no hands. AVOID: glossy product photography, AVOID: stock-photo styling, AVOID: any readable labels.", HERO),
  ("section-1",  "close-up documentary photograph of a household clothing steamer on a tile floor, steam visible against a dim background, muted earthy palette cream and near-black, natural light, slight grain, no text, no logos, no people. AVOID: commercial product styling.", FAST),
  ("section-2",  "still life of small unmarked glass bottles and folded paper packets arranged on a plain cream surface, soft diffused light, editorial honesty, single brick-red ribbon as accent, no text, no logos, no readable labels, no people. AVOID: wellness-influencer aesthetic, AVOID: pastel gradients.", FAST),
  ("section-3",  "documentary photograph of crumpled plastic bags and bubble wrap pushed to the edge of a wooden table, low contrast, neutral cream background, daylight, slight melancholy, no text, no logos, no people. AVOID: glamorous lighting, AVOID: studio backdrop.", FAST),
]
def attempt(role, prompt, model, tries=3):
    for i in range(tries):
        body = json.dumps({"contents":[{"parts":[{"text":prompt}]}], "generationConfig":{"responseModalities":["IMAGE"]}}).encode()
        req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={KEY}", data=body, headers={"Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.loads(r.read())
            parts = data.get("candidates",[{}])[0].get("content",{}).get("parts",[])
            for p in parts:
                inline = p.get("inlineData") or p.get("inline_data")
                if inline and inline.get("data"):
                    out = f"assets/{role}.jpg"
                    with open(out, "wb") as f:
                        f.write(base64.b64decode(inline["data"]))
                    try:
                        subprocess.run(["magick", out, "-quality","78","-strip","-resize","1600x>", out], check=True, timeout=30)
                    except Exception:
                        pass
                    return role, True, len(open(out,'rb').read())
            print(role, "no_image_part, retry", i, file=sys.stderr)
        except urllib.error.HTTPError as e:
            print(role, "HTTP", e.code, "retry", i, file=sys.stderr)
            if e.code == 429:
                time.sleep(8 + i*4)
                continue
            return role, False, f"http_{e.code}"
        except Exception as e:
            print(role, "ERR", str(e)[:160], file=sys.stderr)
            time.sleep(4)
    return role, False, "exhausted"

for r,p,m in JOBS:
    print(attempt(r,p,m))
    time.sleep(6)

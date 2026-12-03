"""그림 생성: OpenAI gpt-image-2.

요청 형식은 MakingShorts-Engine(rodoku.py)에서 실제로 매일 쓰고 있는 방식과 같다.
    POST https://api.openai.com/v1/images/generations → data[0].b64_json
기준 그림을 함께 넣는 컷 그림은 POST /v1/images/edits (공식 API 레퍼런스 확인, 2026-11-10):
    image 는 파일 1~16장 (png·webp·jpg, 장당 50MB 미만), gpt-image-2 는 input_fidelity 를 넣지 않는다,
    size 는 'WIDTHxHEIGHT'(16의 배수, 비율 1:3~3:1). 여러 장 전송 형식은 공식 openai 패키지에 맡긴다.
"""
from __future__ import annotations

import base64
import io
import re
import time

import requests

MODEL = "gpt-image-2"
SIZES = {"9:16": "864x1536", "16:9": "1536x864", "1:1": "1024x1024", "3:4": "1024x1360"}

# 화면 톤 기준. 확정형 문장만 쓴다.
# 실사 질감 규칙은 Mr. MOON 참고 프롬프트(스트리트 포토, 2026-11-10)에서 가져옴: 피부 결, 필름 색, 자연광, 금지 목록.
# 참고 프롬프트의 워터마크 문구는 다른 사람의 표식이라 넣지 않는다.
SKIN = ("Real skin texture with fine visible pores and a healthy natural glow, natural expression lines, "
        "believable anatomy and natural facial proportions. ")
NEG = (" No beauty filter, no airbrushing, no plastic skin, no waxy skin, no CGI look, no 3D render look, "
       "no HDR, no oversharpening, no exaggerated features. "
       "No text, no letters, no logo, no watermark anywhere in the image.")
TEXT_OK = "The only writing in the image is"       # 이 문구가 지시문에 있으면 '글자 없음' 규칙을 그 글자에 한해 푼다
# 연속성 금지 소품 (2026-11-12 Mr. MOON 결정): 컷마다 나왔다 안 나왔다 하는 작은 소품은 처음부터 뺀다.
# 이야기에 필요한 소품(방문증 등)은 그 컷에서 손에만 들고, 몸에 걸거나 착용하지 않는다.
NO_WEAR = (" Nothing hangs around the neck: no lanyard, no ID badge, no name tag, no access card on the body. "
           "No earrings, no necklace, no rings, no bracelet, no wristwatch, no hair clip, no headband, "
           "no earphones, no headphones. Plain solid-color clothing with no print, no logo, no lettering.")
NO_WEAR_KO = ["사원증·출입증·방문증 목걸이", "명찰", "귀걸이·목걸이·반지·팔찌·시계", "머리핀·헤어밴드",
              "이어폰·헤드폰", "글자·로고·무늬가 있는 옷"]
STYLES = {
    # 02 캐스팅 인물 기준 그림: 스튜디오 프로필 사진. 감정·장면은 넣지 않되, 화보처럼 매끈하지 않게
    # 작품 전체 톤(필름 색, 자연광)에 맞춘 자연스러운 사진으로.
    "ref": ("SUBJECT & IDENTITY: A high-end Korean actor casting portrait, ultra-photorealistic studio photography, "
            "a lead-role actor with an attractive, camera-friendly face. " + SKIN,
            " HAIR & FABRIC: individual hair fibers visible with realistic density, uneven highlights and naturally separated "
            "strands; real knit and fabric texture that follows the body with gentle tension and soft folds. "
            "POSE & COMPOSITION: front-facing, eye-level camera, relaxed shoulders, arms resting naturally at the sides, "
            "direct eye contact with the camera. Vertical 3:4 framing from the top of the head to the upper hips. "
            "Soft warm off-white seamless studio background. "
            "WARMTH: an approachable, trustworthy presence: soft eyes, relaxed brow and facial muscles, a calm friendly face. "
            "LIGHTING & PHOTOGRAPHY: soft warm diffused studio light with gentle directional shadows, natural skin highlights and "
            "real dimensionality without heavy beauty retouching. 85mm portrait lens, realistic depth of field, natural "
            "optical rendering, fine photographic grain, accurate skin and fabric texture, natural color grading." + NO_WEAR + NEG +
            " No artificial hair clumps, no plastic hair shine, no exaggerated anatomy, no distorted facial features, "
            "no artificial facial symmetry, no oversized head, no exaggerated jawline, no unnatural fabric deformation."),
    # 02 캐스팅 장소 마스터: 사람 없는 넓은 공간.
    "location": ("A real wide photograph of an empty location in Seoul, scouted for a Korean drama. ",
                 " Natural daylight with real shadows and uneven exposure, lived-in details, eye-level lens. "
                 "Medium-format film look with Kodak Portra 160 color, fine grain and soft highlight roll-off." + NEG),
    # 04 스틸 컷: 촬영장에서 찍힌 한 순간.
    "cut": ("A real frame captured on the set of a contemporary Korean drama, an unposed split-second moment. " + SKIN,
            " Real daylight mixing soft and hard light, true shadows under the chin and nose, uneven exposure. "
            "Shallow depth of field with a soft out-of-focus foreground object at the frame edge. "
            "Medium-format film look with Kodak Portra 160 color, visible organic film grain, soft highlight roll-off "
            "and a faint vignette. Imperfect natural framing with the subject off center." + NO_WEAR + NEG),
    # 02 소품 기준 그림: 한 화 안에서도, 화가 바뀌어도 같은 물건이 나오게 하는 기준 (노트북 가방, 휴대폰 등)
    "prop": ("A real product reference photograph of one single everyday object, the whole object visible and centered, "
             "nobody in frame, no hands. ",
             " Neutral bright grey seamless studio background, soft diffused studio light, 85mm lens, true material texture, "
             "natural color. Plain design with no brand, no logo, no lettering." + NEG),
    # 02 캐스팅 시트: 확정 정면 그림을 기준 그림으로 넣어 3/4·전신·뒷모습을 만든다 (자세는 VIEWS 문장이 정함).
    "sheet": ("A Korean actor casting reference sheet photo, ultra-photorealistic studio photography. " + SKIN,
              " Real knit and fabric texture with soft folds, individual hair strands visible. "
              "Soft warm off-white seamless studio background, soft warm diffused studio light with gentle shadows, "
              "85mm lens, natural optical rendering, fine photographic grain, natural color grading." + NO_WEAR + NEG),
}
# 작품 화면 톤 (2026-12-03 Mr. MOON 「형님 손에 죽고 눈을 떴더니」 영상 문법 가이드): 화면은 일본·대만 청춘영화처럼 맑게, 이야기는 막장.
# work["tone"] == "youth" 이면 스틸(cut)·장소(location) 그림이 아래 문장으로 바뀐다. main 이 작품을 열 때 TONE 을 정한다.
TONE = "default"
YOUTH_LIGHT = ("Light comes only from sources that exist in this place: by day, soft natural daylight through sheer curtains, "
               "overexposed by half a stop, airy, with backlight catching the edge of the hair; at night, the warm practical lamps "
               "in the frame; an underground garage, its fluorescent tubes; a rainy road, its single street lamp; a fire, its flames. "
               "Threatening moments stay bright. ")
YOUTH_LOOK = ("Pale pastel palette, low saturation, lifted blacks, soft highlight bloom on windows, white walls and hair edges only, "
              "fine film grain like Kodak Portra 400, matte surfaces. ")
YOUTH_NEG = (" No glossy skin, no HDR, no lens flare, no light rays, no bokeh balls, no dark moody grading, no teal-orange grading, "
             "no oversized heads.")
STYLES["cut_youth"] = (
    "A still frame from a Japanese-style youth film, shot on location in Seoul, an unposed moment. " + SKIN,
    " " + YOUTH_LIGHT + YOUTH_LOOK + "Natural skin texture with visible pores and fine peach fuzz. "
    "Realistic adult proportions: head height one-eighth of body height, head width one-third of shoulder width. "
    "Keep the top 15% and the bottom 20% of the frame free of faces and hands for subtitles." + NO_WEAR + NEG + YOUTH_NEG)
STYLES["location_youth"] = (
    "A wide photograph of an empty location in Seoul for a Japanese-style youth film, nobody in frame. ",
    " " + YOUTH_LIGHT + YOUTH_LOOK + "Lived-in details, eye-level camera." + NEG + YOUTH_NEG)
YOUTH_BANNED = ["cinematic", "epic", "dramatic lighting", "moody", "dark", "photorealistic", "hyper-realistic", "ultra-detailed",
                "8k", "hdr", "masterpiece", "glossy", "glistening", "sparkling", "bokeh", "lens flare", "god rays", "volumetric light"]
# 지시문 검사용: dark·glossy 는 물건 묘사(dark walnut, glossy tile)로도 쓰이므로 화면 분위기를 말할 때만 잡는다.
_YOUTH_PAT = [w for w in YOUTH_BANNED if w not in ("dark", "glossy", "glistening", "sparkling")] + [
    "dark lighting", "dark mood", "dark grading", "dark atmosphere", "dark and moody", "low-key lighting", "glossy skin", "sparkling eyes"]


def youth_words(text: str) -> list[str]:
    lo = f" {(text or '').lower()} "
    return [w for w in _YOUTH_PAT if re.search(r"\b" + re.escape(w) + r"\b(?!-)", lo)]


def _style(style: str) -> str:
    if TONE == "youth" and style in ("cut", "location"):
        return style + "_youth"
    return style


# 캐스팅 시트 (「3 Minutes」 4장 세트 방식): 정면 = 확정 그림, 나머지 3장은 정면을 기준 그림으로 생성.
SAME = ("The same person as the reference image: identical face, hairstyle, bangs, hair color and clothing. "
        "Neutral relaxed expression. ")
# 장소 시점: 마스터와 같은 방을 다른 카메라 위치에서 본 기준 그림 (세로 컷이 향하는 방향마다 배경을 고정)
LOC_VIEW = ("The same room as the reference image: identical architecture, materials, furniture, plants, light and time of day. "
            "Nothing is added and nothing is removed. No people. The camera stands inside this room at eye level and frames this part of it: ")
# 분장·의상(룩): 확정 얼굴은 그대로 두고 머리·분장·옷만 바꾼 정면 그림을 만든다.
LOOK_SAME = ("The same person as the reference image: identical face, identical age, identical body. "
             "The hair, make-up and clothing of the reference are replaced by the look described here. "
             "Front view, vertical framing from the top of the head to the upper hips, neutral relaxed expression. Look: ")
# 캐릭터 마스터(기본복) 방식 — 3 DAYS 규칙: 마스터는 몸과 얼굴만 고정, 옷은 룩으로 그때그때 입힌다.
MASTER_WEAR = {"f": "a plain light beige cotton sleeveless tank top and plain light beige cotton shorts, barefoot",
               "m": "a plain light grey cotton sleeveless top and plain light grey cotton shorts, barefoot"}
LOOK_BODY = ("The second reference image shows the same person full body: keep that exact body shape and proportions; "
             "its clothing is not used. ")
MASTER_VIEWS = [  # (슬롯, 이름, 비율, ChatGPT 문장)
    ("front", "상반신 정면", "3:4", "Front view, eye-level camera, vertical framing from the top of the head to the upper hips, arms relaxed at the sides, neutral relaxed expression."),
    ("head", "헤드샷", "3:4", "Close-up headshot from the top of the head to the collarbones, facing the camera directly, neutral relaxed expression."),
    ("full", "전신 정면", "9:16", "Full-body front view from the top of the head to the bare feet, standing straight, arms relaxed at the sides, space above the head and below the feet."),
    ("side", "측면", "9:16", "Full-body side profile facing the left edge of the frame: head, shoulders, chest and hips all turned together 90 degrees, no twist at the neck, standing straight."),
    ("back", "뒷모습", "9:16", "Full-body back view from directly behind, the back of the hair clearly visible, the face not visible."),
    ("emo", "감정 클로즈업", "3:4", "Emotional close-up from the forehead to the chin, facing the camera, {emo}."),
]
EMO_DEFAULT = "eyes glistening with held-back tears, jaw clenched, lips pressed tightly together"   # 인물별 표정이 없을 때
def sex_of(prompt: str) -> str:
    return "m" if re.search(r"\b(man|male|boy|gentleman)\b", prompt, re.I) and not re.search(r"\b(woman|female|girl|lady)\b", prompt, re.I) else "f"


def master_prompt(prompt: str) -> str:
    """캐릭터 마스터(기본복) 지시문: 인물 문장의 옷을 기본복으로 바꾸고 장신구를 뺀다 (몸과 얼굴만 고정)."""
    if "character master" in prompt:
        return prompt
    return (prompt.rstrip(". ") + f". Wardrobe for this character master: {MASTER_WEAR[sex_of(prompt)]}, replacing any clothing, "
            "shoes and accessories described above. No jewelry, no glasses, no hair accessories.")


MASTER_SAME = ("The same person as the reference image: identical face, hairstyle, bangs, hair color, body and the same plain "
               "sleeveless top and shorts, barefoot. Neutral relaxed expression. ")
MASTER_GEN = {   # 엔진이 마스터 시트를 만들 때 (상반신 정면 = 확정 그림을 기준으로)
    "head": ("헤드샷", "3:4", MASTER_SAME + "Close-up headshot from the top of the head to the collarbones, facing the camera directly."),
    "emo": ("감정 클로즈업", "3:4", MASTER_SAME + "Emotional close-up from the forehead to the chin, facing the camera, {emo}."),
    "side": ("측면", "9:16", MASTER_SAME + "Full-body side profile facing the left edge of the frame: head, shoulders, chest and hips all "
             "turned together 90 degrees, no twist at the neck, standing straight, space above the head and below the feet."),
    "full": ("전신", "9:16", MASTER_SAME + "Full-body front view from the top of the head to the bare feet, standing straight, arms relaxed "
             "at the sides, space above the head and below the feet."),
    "back": ("뒷모습", "9:16", MASTER_SAME + "Full-body back view from directly behind, the back of the hairstyle clearly visible, "
             "the face not visible, space above the head and below the feet."),
}
VIEWS = {
    "side": ("3/4", "3:4", SAME + "Three-quarter view: head, shoulders, chest and hips all turned together 45 degrees to the camera's left, "
             "no twist at the neck, eyes looking past the camera. Vertical framing from the top of the head to the upper hips."),
    "full": ("전신", "9:16", SAME + "Full-body front view from the top of the head to the shoes, standing straight, arms relaxed "
             "at the sides, the whole outfit and plain shoes visible, space above the head and below the feet."),
    "back": ("뒷모습", "9:16", SAME + "Back view from directly behind, full body from the head to the shoes, standing straight, "
             "the back of the hairstyle and the back of the outfit clearly visible, the face not visible."),
}
PHOTO_HEAD, PHOTO_TAIL = STYLES["cut"]   # 예전 이름 호환

# 이미지 지시문 금지어 (3 MINUTES 콘솔 BANNED 규칙 계승)
BANNED = [("살짝", "확정 표현으로"), ("약간", "확정 표현으로"), ("정도", "확정 표현으로"), ("또는", "하나만"),
          ("처럼 보", "확정 표현으로"), ("수 있", "확정 표현으로"),
          ("slightly", "definite wording"), (" or ", "one choice only"), ("maybe", "definite wording"),
          ("looks like", "definite wording"), ("might", "definite wording")]


_AUTO_FIX = [(r"\b(slightly|somewhat|a bit|a little|maybe|perhaps|possibly)\s+", ""), (r"\s+(slightly|somewhat)\b", "")]


def clean_banned(text: str) -> str:
    """AI 가 쓴 영어 지시문에서 흐린 수식어(slightly, maybe …)를 지운다. ' or ' 처럼 뜻이 바뀌는 것은 그대로 두고 경고만."""
    for pat, to in _AUTO_FIX:
        text = re.sub(pat, to, text, flags=re.I)
    return text


def chatgpt_prompt(prompt: str, style: str = "ref", aspect: str = "3:4") -> str:
    """ChatGPT(이미지 생성)에 그대로 붙여 넣을 전체 지시문: 엔진이 쓰는 머리·꼬리 문장 + 인물 문장 + 비율."""
    style = _style(style)
    head, tail = STYLES.get(style, STYLES["ref"])
    body = soften(prompt) if style in ("ref", "sheet") else prompt
    lead = "Create one image" if style.endswith("_youth") else "Create one photorealistic image"
    return f"{lead}, vertical {aspect} aspect ratio. " + head + body + tail


def banned_in(text: str) -> list[str]:
    t = f" {text} "
    out = [f"'{w.strip()}' → {why}" for w, why in BANNED if w in t]
    if TONE == "youth":                                # 청춘영화 톤에서 쓰지 않는 말 (영상 문법 가이드 8장)
        out += [f"'{w}' → 청춘영화 톤에서 쓰지 않는 말" for w in youth_words(t)]
    return out


# 인물 기준 그림이 '조폭'처럼 나오는 문제 (2026-11-19 Mr. MOON): 회색 배경 + 어두운 정장 + 무표정 직시 + 날카로운 눈매가 겹치면
# 그림 모델이 범죄물 인상으로 그린다. 악역(antagonist)이 아니면 위압적인 단어를 부드러운 말로 바꾼다.
SOFTEN = [(r"\b(stern|severe|grim|hard|harsh|steely|cold|icy|menacing|intimidating|fierce|tough)\b(?= (?:look|expression|face|gaze|stare|eyes|demeanor|jaw))", "calm"),
          (r"\b(intense|piercing|sharp|penetrating|hawk-like|predatory|narrowed)\s+(gaze|stare|eyes|look)", r"warm steady \2"),
          (r"\bserious (?:expression|look|face)\b", "calm friendly expression with a faint closed-mouth smile"),
          (r"\bneutral (?:expression|look|face)\b", "relaxed friendly expression with a faint closed-mouth smile"),
          (r"\bslicked[- ]back\b", "neatly side-parted"),
          (r"\bstrong,? (?:angular|square|chiseled|defined) jaw(?:line)?\b", "soft natural jawline"),
          (r"\b(?:angular|square|chiseled) jaw(?:line)?\b", "soft natural jawline"),
          (r"\b(?:an? )?open[- ]collar(?:ed)? (?:white )?shirt\b", "a light blue shirt with a plain navy tie"),
          (r"\b(?:an? )?unbuttoned (?:white )?shirt\b", "a light blue shirt with a plain navy tie")]


def soften(prompt: str) -> str:
    """악역이 아닌 인물의 기준 그림 문장에서 위압적인 인상을 만드는 표현을 바꾼다. 'antagonist' 가 적힌 인물은 그대로."""
    if re.search(r"\b(antagonist|villain)\b", prompt, re.I):
        return prompt
    for pat, to in SOFTEN:
        prompt = re.sub(pat, to, prompt, flags=re.I)
    return prompt


def generate(key: str, prompt: str, aspect: str = "9:16", quality: str = "medium", photo: bool = True,
             style: str = "cut") -> bytes:
    """그림 한 장 → JPG 바이트. style: ref(인물 기준) / location(장소 마스터) / cut(스틸 컷)."""
    from PIL import Image
    style = _style(style)
    head, tail = STYLES.get(style, STYLES["cut"])
    if style in ("ref", "sheet"):
        prompt = soften(prompt)
    if TEXT_OK in prompt:                              # 글자가 인쇄된 소품(임시출입증 등)이 있는 컷: 그 글자만 허용
        tail = tail.replace("No text, no letters, no logo, no watermark anywhere in the image.",
                            "No logo, no watermark, and no writing other than the printed text named above.")
    full = (head + prompt + tail) if photo else prompt
    body = {"model": MODEL, "prompt": full[:30000], "size": SIZES.get(aspect, SIZES["9:16"]),
            "quality": quality or "medium", "n": 1}
    r = None
    for attempt in range(3):
        r = requests.post("https://api.openai.com/v1/images/generations", json=body, timeout=300,
                          headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        if r.status_code != 429:
            break
        time.sleep(20 * (attempt + 1))
    if r.status_code != 200:
        try:
            msg = r.json().get("error", {}).get("message", "")
        except Exception:
            msg = r.text[:200]
        raise RuntimeError(f"GPT Image {r.status_code}: {msg}")
    d = (r.json().get("data") or [{}])[0]
    if d.get("b64_json"):
        raw = base64.b64decode(d["b64_json"])
    elif d.get("url"):
        raw = requests.get(d["url"], timeout=120).content
    else:
        raise RuntimeError("GPT Image 응답에 그림이 없습니다")
    out = io.BytesIO()
    Image.open(io.BytesIO(raw)).convert("RGB").save(out, "JPEG", quality=92)
    return out.getvalue()


MAX_REFS = 16


def _to_jpg(raw: bytes) -> bytes:
    from PIL import Image
    out = io.BytesIO()
    Image.open(io.BytesIO(raw)).convert("RGB").save(out, "JPEG", quality=92)
    return out.getvalue()


def edit(key: str, prompt: str, refs: list[tuple[str, bytes]], aspect: str = "9:16", quality: str = "medium",
         style: str = "cut", model: str = "", base_url: str | None = None) -> bytes:
    """기준 그림(인물·장소)을 함께 넣어 컷 그림 한 장 → JPG 바이트.
    refs = [(파일 이름, 바이트)], 앞에서부터 최대 16장. 기준 그림이 없으면 일반 생성으로."""
    if not refs:
        return generate(key, prompt, aspect, quality, style=style)
    from openai import OpenAI
    style = _style(style)
    head, tail = STYLES.get(style, STYLES["cut"])
    if style in ("ref", "sheet"):
        prompt = soften(prompt)
    if TEXT_OK in prompt:                              # 글자가 인쇄된 소품(임시출입증 등)이 있는 컷: 그 글자만 허용
        tail = tail.replace("No text, no letters, no logo, no watermark anywhere in the image.",
                            "No logo, no watermark, and no writing other than the printed text named above.")
    client = OpenAI(api_key=key, base_url=base_url, max_retries=2, timeout=300)
    files = [(name, _to_jpg(data), "image/jpeg") for name, data in refs[:MAX_REFS]]
    r = client.images.edit(model=model or MODEL, image=files, prompt=(head + prompt + tail)[:30000],
                           size=SIZES.get(aspect, SIZES["9:16"]), quality=quality or "medium", n=1)
    d = r.data[0]
    if getattr(d, "b64_json", None):
        return _to_jpg(base64.b64decode(d.b64_json))
    if getattr(d, "url", None):
        return _to_jpg(requests.get(d.url, timeout=120).content)
    raise RuntimeError("GPT Image 편집 응답에 그림이 없습니다")

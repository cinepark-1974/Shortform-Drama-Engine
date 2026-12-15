"""BLUE JEANS · SHORTFORM DRAMA ENGINE  (숏폼드라마 엔진) v0.9

1인 운영 자동화 엔진. Shortform-Engine 대본 → 작품 정리 → 캐스팅 → 회당 컷 분할 → 스틸 → 영상 → 더빙 → 자막 → 편집 → 마스터.
v0.2 범위: 01 대본(작품 정리·정리본 내보내기) · 02 캐스팅 · 03 회당 컷 분할. 04 이후는 자리만.
화면 구성은 「3 MINUTES 제작 콘솔」(단계 띠 · 지금 할 일 · 상태 칸), 색은 블루진 엔진 공통 규칙.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import streamlit as st

from src import videogen, bible as bb
from src import cutter, design, dubbing, editor, imagegen, lipcheck, profiles, qc, script_parser, sound
from src.store import Store, secrets_dict

VERSION = "v1.15.0"
st.set_page_config(page_title="숏폼드라마 엔진", page_icon="🎬", layout="wide")

# ───────── 화면 색: 밝은 푸른 바탕, 포인트 #191970 · #FFCB05, Paperlogy, 그림자·그라데이션 없음 ─────────
st.markdown("""
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/fonts-archive/Paperlogy/subsets/Paperlogy-dynamic-subset.css">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;700&display=swap">
<style>
:root{--navy:#191970;--y:#FFCB05;--bg:#F4F8FD;--card:#FFFFFF;--line:#D6E2EA;--ink:#1A1F3A;--muted:#5F6B85;
--blue:#3B6FD8;--ok-bg:#E8EEFA;--warn-bg:#FFF6CC;--fix:#C62828;--fix-bg:#FDECEC}
html,body,[class*="css"],.stApp,button,input,textarea{font-family:"Paperlogy",-apple-system,"Apple SD Gothic Neo",sans-serif!important}
.stApp{background:var(--bg)!important;color:var(--ink)}
[data-testid="stSidebar"]{background:var(--card)!important;border-right:1px solid var(--line)}
[data-testid="stHeader"]{background:transparent!important}
h1,h2,h3,h4{color:var(--navy)!important}
.stButton>button,.stDownloadButton>button{border:1px solid var(--line)!important;border-radius:8px!important;font-weight:700!important;box-shadow:none!important;background:var(--card)!important;color:var(--navy)!important}
.stButton>button:hover,.stDownloadButton>button:hover{border-color:var(--navy)!important}
.stButton>button[kind="primary"]{background:var(--y)!important;color:var(--navy)!important;border-color:var(--y)!important}
.stButton>button:disabled{opacity:.4!important}
[data-testid="stExpander"]{background:var(--card);border:1px solid var(--line)!important;border-radius:12px!important}
.stTabs [aria-selected="true"]{color:var(--navy)!important}
.stTabs [data-baseweb="tab-highlight"]{background:var(--y)!important}
.brand{background:var(--card);border:1px solid var(--line);border-bottom:4px solid var(--y);padding:16px 22px;border-radius:12px;margin-bottom:10px}
.brand .co{font-size:11px;font-weight:700;letter-spacing:.2em;color:var(--muted)}
.brand .ti{font-size:22px;font-weight:900;margin-top:2px;color:var(--navy)}
.brand .ver{font-family:"JetBrains Mono",monospace;font-size:11px;color:var(--navy);background:var(--y);padding:1px 6px;border-radius:4px;margin-left:8px;font-weight:700}
.brand .m{float:right;text-align:right;font-size:12px;color:var(--muted);line-height:1.6}.brand .m b{color:var(--navy)}
.pipe{display:flex;gap:4px;overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:8px;margin-bottom:10px}
.ps{flex:1 0 92px;padding:6px 8px;border-radius:9px;color:var(--navy)}
.ps .n{font-size:10px;color:var(--muted);letter-spacing:.1em;font-family:"JetBrains Mono",monospace}.ps .t{font-size:13px;font-weight:800;white-space:nowrap}
.ps .c{font-size:11px;color:var(--muted);white-space:nowrap}
.ps .b{height:3px;background:var(--line);border-radius:2px;margin-top:4px;overflow:hidden}.ps .b i{display:block;height:100%;background:var(--blue)}
.ps.on{background:var(--navy);color:#fff}.ps.on .n,.ps.on .c{color:rgba(255,255,255,.85)}.ps.on .b i{background:var(--y)}
.ps.lock{opacity:.4}
.brief{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--navy);border-radius:12px;padding:12px 16px;margin-bottom:12px}
.brief .now{font-size:16px;font-weight:800;color:var(--navy)}.brief .now em{font-style:normal;background:var(--y);color:var(--navy);padding:0 6px;border-radius:4px}
.brief .how{font-size:12.5px;color:var(--muted);margin-top:4px}
.grid{display:grid;grid-template-columns:repeat(20,1fr);gap:4px}
.cell{font-size:11px;font-weight:700;text-align:center;padding:6px 0;border-radius:6px;border:1px solid var(--line);background:var(--card);color:var(--muted);font-family:"JetBrains Mono",monospace}
.cell.done{background:var(--navy);color:#fff;border-color:var(--navy)}.cell.doing{background:var(--ok-bg);color:var(--navy);border-color:var(--blue)}
.cell.fix{background:var(--fix-bg);color:var(--fix);border-color:var(--fix)}
.tag{display:inline-block;font-size:11px;font-weight:800;padding:1px 8px;border-radius:99px;margin-right:4px}
.tag.ok{background:var(--ok-bg);color:var(--navy)}.tag.todo{background:var(--warn-bg);color:var(--navy)}.tag.fix{background:var(--fix-bg);color:var(--fix)}
.tag.mv{background:var(--navy);color:#fff}
.hook{font-weight:800;color:var(--fix)}.dlg b{color:var(--navy)}
.small{font-size:12px;color:var(--muted)}
.issue{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--y);border-radius:8px;padding:8px 12px;margin-bottom:6px;font-size:13px}
.issue b{color:var(--navy)}
.cut{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin-bottom:6px}
.cut .h{font-size:13px;font-weight:800;color:var(--navy)}.cut .h .d{color:var(--blue);font-family:"JetBrains Mono",monospace;margin-left:6px}
.cut .a{font-size:13.5px;margin-top:3px}.cut .s{font-size:12px;color:var(--muted);margin-top:2px}
.rt{height:10px;border-radius:5px;background:var(--bg);border:1px solid var(--line);overflow:hidden;display:flex;margin:4px 0 10px}
.rt i{display:block;height:100%;border-right:1px solid #fff}
.ov{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin-bottom:10px}
.ov .top{display:flex;gap:18px;align-items:flex-end;flex-wrap:wrap;margin-bottom:8px}
.ov .big{font-size:40px;font-weight:900;color:var(--navy);line-height:1;font-family:"JetBrains Mono",monospace}
.ov .big small{font-size:16px}
.ov .bar{flex:1 1 220px;min-width:200px}
.ov .bar .tr{height:12px;border-radius:6px;background:var(--bg);border:1px solid var(--line);overflow:hidden}
.ov .bar .tr i{display:block;height:100%;background:linear-gradient(90deg,var(--navy),#3B4BC8)}
.ov .bar .lb{font-size:11px;color:var(--muted);margin-bottom:3px}
.ov .kpi{min-width:92px}.ov .kpi .v{font-size:20px;font-weight:900;color:var(--navy);font-family:"JetBrains Mono",monospace}
.ov .kpi .k{font-size:11px;color:var(--muted)}
.ov .next{font-size:13px;color:var(--navy);margin:2px 0 8px}.ov .next em{font-style:normal;background:var(--y);padding:0 6px;border-radius:4px;font-weight:800}
.hm{display:grid;grid-template-columns:repeat(20,1fr);gap:3px}
.hm div{font-size:10px;font-weight:700;text-align:center;padding:4px 0;border-radius:4px;border:1px solid var(--line);color:var(--muted);font-family:"JetBrains Mono",monospace}
.hm div.g{border-left:3px solid var(--y)}
.hm div.fx{outline:2px solid var(--fix);outline-offset:-2px}
.lg{display:flex;gap:10px;flex-wrap:wrap;font-size:11px;color:var(--muted);margin-top:6px}
.lg span i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:4px;vertical-align:-1px;border:1px solid var(--line)}
/* 지금 돌아가는 작업(영상 생성 중… 등)은 크게: 노란 바탕 · 굵은 글씨 · 큰 돌림표 */
details:has([data-testid="stExpanderIconSpinner"]){border:3px solid var(--y)!important;background:var(--warn-bg)!important;border-radius:14px!important;
  box-shadow:0 4px 14px rgba(25,25,112,.12)}
details:has([data-testid="stExpanderIconSpinner"]) summary{padding:18px 20px!important;min-height:64px}
details:has([data-testid="stExpanderIconSpinner"]) summary p,
details:has([data-testid="stExpanderIconSpinner"]) summary span{font-size:1.35rem!important;font-weight:800!important;color:var(--navy)!important;line-height:1.4}
[data-testid="stExpanderIconSpinner"]{transform:scale(1.8);margin-right:12px;color:var(--navy)!important;border-color:var(--navy) transparent transparent transparent!important;opacity:1!important}
/* 끝난 작업은 초록 테두리로 한눈에 */
details:has([data-testid="stExpanderIconCheck"]) summary p{font-size:1.1rem!important;font-weight:700!important}
details:has([data-testid="stExpanderIconCheck"]){border:2px solid #34C759!important;border-radius:14px!important}
details:has([data-testid="stExpanderIconError"]){border:3px solid var(--fix)!important;background:var(--fix-bg)!important;border-radius:14px!important}
details:has([data-testid="stExpanderIconError"]) summary p{font-size:1.2rem!important;font-weight:800!important;color:var(--fix)!important}
/* st.spinner (잠깐 걸리는 작업)도 크게 */
[data-testid="stSpinner"]{background:var(--warn-bg);border:3px solid var(--y);border-radius:14px;padding:14px 18px}
[data-testid="stSpinner"] p,[data-testid="stSpinner"] div{font-size:1.25rem!important;font-weight:800!important;color:var(--navy)!important}
</style>""", unsafe_allow_html=True)

KEYS = secrets_dict()
store = Store(KEYS)
SAMPLES = Path(__file__).parent / "samples"

STAGES = [
    ("script", "01", "대본", "원고 읽기 · 작품 정리"),
    ("cast", "02", "캐스팅", "인물 · 장소 · 의상·분장·미술"),
    ("cut", "03", "콘티", "컷 나누기 · 첫 장면 · 움직임"),
    ("still", "04", "콘티 그림", "컷별 첫 장면 스틸 · 자동 검수"),
    ("dub", "05", "더빙", "인물별 고정 목소리"),
    ("clip", "06", "영상", "움직임 · 말하는 컷 입 맞춤"),
    ("sub", "07", "자막·사운드", "한/영 자막 · 효과음"),
    ("edit", "08", "편집", "9:16 렌더링"),
    ("master", "09", "마스터", "확인 · 업로드"),
]
HOW = {
    "sub": "한국어 자막은 콘티의 대사 그대로, 영어 자막은 Claude 가 구어체로 옮깁니다. 자막 시각은 편집에서 더빙에 맞춰 자동으로 잡힙니다.",
    "edit": "컷(영상·스틸)과 더빙, 자막을 세로 9:16 한 화로 이어 붙입니다. 컷 길이는 더빙에 맞춰 늘리고, 정지 컷에는 카메라 움직임을 넣고, 화면 글자는 한글로 얹습니다.",
    "master": "완성본을 처음부터 끝까지 한 번 보고 확정합니다. 사람이 확인하는 두 번째 지점입니다.",
    "dub": "콘티의 대사를 인물별 고정 목소리로 만듭니다 (ElevenLabs). 만든 음성을 다시 글자로 받아 적어 대본과 비교하고, 다르게 읽힌 줄은 2회까지 다시 만듭니다. 음성이 컷보다 길면 편집에서 컷을 늘립니다.",
    "clip": "확정한 스틸을 첫 프레임으로 넣어 영상을 만듭니다. 말 없는 컷은 Kling, 립싱크 컷은 더빙 음성으로 OmniHuman. 만든 직후 엔진이 검사하고, 불합격이면 다시 만듭니다. 립싱크가 두 번 실패하면 뒷모습·속마음으로 바꿉니다.",
    "still": "컷마다 장면 그림을 만듭니다. 인물 확정 그림과 장소 마스터를 기준 그림으로 넣고, 만든 직후 Claude 가 자동 검수합니다(지시문 대상·동작·몸에 거는 소품·같은 얼굴·글자·손). 불합격이면 이유를 지시문에 붙여 2회까지 다시 만들고, 그래도 불합격인 컷만 빨간 표시가 남습니다.",
    "script": "원고를 올리면 장면 머리(S#)와 대사 이름을 그대로 읽어 인물·장소 세트를 바로 정리합니다. Claude 를 쓰지 않습니다. 원고 수정은 감독님이 직접 하고, 고친 원고를 다시 올리면 정리도 다시 됩니다.",
    "cast": "인물마다 프로필을 확정하고 얼굴 후보 중 1장을 고릅니다. 장소는 넓은 마스터 1장을 고릅니다. 직접 만든 이미지는 올리기로 넣습니다.",
    "cut": "대본을 콘티로 바꿉니다. 컷마다 '첫 장면'(스틸로 찍을 사진 한 장, 정지된 한 순간)과 '움직임'(영상에서 일어날 동작 하나)을 따로 쓰고, 감수 AI가 사진 한 장으로 찍히지 않는 컷을 고치거나 나눕니다. 한 화를 14~16컷, 50~70초로 잘게 나눕니다 (보통 컷 1.5~3초, 클라이맥스 한 컷만 4~6초 버티기). 말하는 얼굴은 정지 컷 2.5초 이하, 긴 대사는 듣는 사람 컷으로 이어 갑니다. 컷마다 크기·각도·움직임 종류·대사·화면 글자를 정하고 스틸·영상 지시문을 만듭니다. 빨간 표시는 고쳐야 할 컷입니다.",
}


def slug(name: str) -> str:
    s = re.sub(r"\s+", "_", name.strip())
    return re.sub(r"[^\w가-힣_-]", "", s) or uuid.uuid4().hex[:6]


KST = dt.timezone(dt.timedelta(hours=9))


def now() -> str:
    return dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M")


EMBLEMS = Path(__file__).parent / "assets" / "emblems"


def emblem_list(work: dict) -> dict:
    """벽 엠블럼(회사 CI) 목록 {키: 이름}. 저장소 assets/emblems 의 파일 + 이 작품에 올린 것."""
    out = {}
    try:
        meta = json.loads((EMBLEMS / "emblems.json").read_text("utf-8"))
    except Exception:
        meta = {}
    for f, m in meta.items():
        if (EMBLEMS / f).exists():
            out["repo:" + f] = m.get("label", f)
    for name, k in (work.get("emblems") or {}).items():
        out[k] = name
    return out


def emblem_of(work: dict, loc_id: str, loc_name: str = "") -> str:
    """장소에 걸린 엠블럼 키. 고른 적이 없으면 장소 이름으로 자동 연결(예: '대성' → 대성그룹 CI). 없으면 ''."""
    info = work.get("loc", {}).get(loc_id, {})
    if "emblem" in info:
        return info["emblem"] or ""
    try:
        meta = json.loads((EMBLEMS / "emblems.json").read_text("utf-8"))
    except Exception:
        return ""
    for f, m in meta.items():
        if any(w in loc_name for w in m.get("match", [])) and (EMBLEMS / f).exists():
            return "repo:" + f
    return ""


@st.cache_data(show_spinner=False, ttl=600)
@st.cache_data(max_entries=400, show_spinner=False)
def img_bytes(key: str):
    if key.startswith("asset:"):                     # 저장소에 넣어 둔 그림 (assets/ 아래)
        return (Path(__file__).parent / "assets" / key[6:]).read_bytes()
    if key.startswith("repo:"):
        return (EMBLEMS / key[5:]).read_bytes()
    return store.get_bytes(key)      # 그림 파일 이름은 매번 새로 만들어지므로 저장해 두고 다시 써도 안전


def save(work: dict):
    work["updated"] = now()
    store.save_work(work)


# ───────── 작품 상태 ─────────


def is_extra(c: dict) -> bool:
    """단역 판정: 작품 정리의 role 이 '단역'으로 시작하거나 이름이 경찰·교도관 같은 직함뿐인 인물. '박 형사'·'운전기사로 들어온다'는 단역이 아니다."""
    role, nm = c.get("role", "").strip(), c.get("name", "").strip()
    return bool(re.match(r"단역|행인", role) or re.fullmatch(r"(남자|여자|이웃|행인|경찰|교도관|조사관|직원|의사|간호사)\s*\d*", nm))

def split_uploads(files):
    """한 번에 끌어다 놓은 파일들 → (원고 파일, 작품 정리 dict 또는 None, 오류)."""
    files = files or []
    if not isinstance(files, list):
        files = [files]
    scr = [f for f in files if f.name.lower().endswith((".docx", ".txt"))]
    js = [f for f in files if f.name.lower().endswith(".json")]
    if len(scr) > 1:
        return None, None, "원고는 한 개만 올려 주세요."
    bible_ = None
    if js:
        try:
            bible_ = json.loads(js[0].getvalue().decode("utf-8"))
            if not (isinstance(bible_, dict) and bible_.get("characters") and bible_.get("scene_loc")):
                return None, None, f"{js[0].name} 은 작품 정리 파일이 아닙니다."
        except Exception:
            return None, None, f"{js[0].name} 을 읽지 못했습니다."
    return (scr[0] if scr else None), bible_, ""

def apply_bible(work: dict, newb: dict) -> list[str]:
    """작품 정리를 새로 적용한다. 인물 이름·장소 번호가 바뀌어도 확정한 그림이 따라가도록 옮기고, 이전 정리는 되돌릴 수 있게 보관한다.
    → 옮긴 내용 목록"""
    import copy
    old = work.get("bible") or {}
    notes = []
    if old and old != newb:
        hist = work.setdefault("bible_hist", [])
        hist.append({"at": now(), "bible": old})
        del hist[:-3]
    # 인물: 새 이름의 표기(aliases)에 예전 이름이 있거나, 예전 인물의 표기에 새 이름이 있으면 같은 사람
    cast = work.setdefault("cast", {})
    old_alias = {c["name"]: set(c.get("aliases") or []) for c in old.get("characters", [])}
    for ch in newb.get("characters", []):
        n = ch["name"]
        if cast.get(n, {}).get("pick"):
            continue
        names = {n, *[a for a in (ch.get("aliases") or []) if a]}
        cands = [o for o, v in cast.items() if o != n and v.get("pick") and (o in names or n in old_alias.get(o, set()))]
        if len(cands) == 1:
            cast[n] = copy.deepcopy(cast[cands[0]])
            notes.append(f"인물 {cands[0]} → {n}")
    # 장소: 예전 정리의 번호→이름으로, 같은 이름의 새 번호를 찾아 옮긴다 (번호가 같아도 다른 장소면 옮긴다)
    loc = work.get("loc", {})
    old_name = {l["id"]: l["name"] for l in old.get("locations", [])}
    new_id = {l["name"]: l["id"] for l in newb.get("locations", [])}
    # 확정 그림이 지금 정리가 아니라 새로 넣는 정리의 이름으로 골라져 있으면 (예전 정리 파일로 되돌리는 경우), 장소 번호도 이미 그 정리의 것이다
    picked = {n for n, v in cast.items() if v.get("pick")}
    under_new = len(picked & {c["name"] for c in newb.get("characters", [])})
    under_old = len(picked & {c["name"] for c in old.get("characters", [])})
    if under_new > under_old and not any(v.get("name") for v in loc.values()):
        old_name = {}
        notes.append("확정 그림이 이 작품 정리의 이름으로 골라져 있어 장소 번호는 그대로 둡니다")
    if loc and (old_name or any(v.get("name") for v in loc.values())):
        moved, orphan = {}, work.setdefault("loc_orphan", {})
        for oid, v in loc.items():
            nm = old_name.get(oid) or v.get("name")          # 그림을 확정할 때의 작품 정리가 기준
            nid = new_id.get(nm) if nm else oid
            if nm and not nid:                              # 이름이 조금 다르면 (소회의실 ↔ 대성그룹 소회의실) 한쪽이 다른 쪽을 품는 한 곳만
                near = [i for n_, i in new_id.items() if nm in n_ or n_ in nm]
                nid = near[0] if len(near) == 1 else None
            if nid:
                if nid != oid:
                    notes.append(f"장소 {oid} {nm} → {nid}")
                moved.setdefault(nid, {**v, "name": nm} if nm else v)
            else:
                orphan[f"{oid} {nm}"] = v
                notes.append(f"장소 {oid} {nm}: 새 정리에 없는 장소라 보관함으로")
        work["loc"] = moved
    work["bible"] = newb
    return notes


def chars_ranked(work: dict) -> list[str]:
    b = work.get("bible")
    if not b:
        return []
    n = bb.stats(b, work["parsed"])["lines"]
    chars = b["characters"]
    # 주인공 먼저 (role 에 '주인공'), 그다음 작품 정리의 순서(이야기 비중), 단역은 뒤로. 대사 수는 같은 묶음 안에서만.
    def rank(i_c):
        i, c = i_c
        role = c.get("role", "")
        _lead = work.get("lead") if work.get("lead") in {x["name"] for x in chars} else None   # 원고가 바뀌어 사라진 주인공 지정은 무시
        return (0 if c["name"] == _lead or (not _lead and "주인공" in role) else 2 if is_extra(c) else 1, i, -n.get(c["name"], 0))
    return [c["name"] for _, c in sorted(enumerate(chars), key=rank)]


def locs_ranked(work: dict) -> list[dict]:
    b = work.get("bible")
    if not b:
        return []
    n = bb.stats(b, work["parsed"])["loc"]
    return sorted(b["locations"], key=lambda l: -n.get(l["id"], 0))


def cast_locs(work: dict) -> list[dict]:
    """캐스팅할 장소: 장면 많은 순 상위 loc_n 곳 + 감독님이 따로 추가한 곳(loc_extra)."""
    allr = locs_ranked(work)
    top = allr[: work.get("loc_n", 8)]
    ids = {l["id"] for l in top}
    return top + [l for l in allr if l["id"] in work.get("loc_extra", []) and l["id"] not in ids]


def sheet_of(info: dict) -> dict:
    """캐스팅 시트 {front, side, full, back} → 저장 키. 정면이 바뀌어 예전 정면으로 만든 시트는 쓰지 않는다."""
    if not info.get("pick"):
        return {}
    out = {"front": info["pick"]}
    if info.get("views_of") == info["pick"]:
        out.update({k: v for k, v in (info.get("views") or {}).items() if v})
    return out


def look_info(work: dict, name: str, look: str | None):
    """인물의 분장·의상(룩) 정보. '기본'이거나 등록되지 않은 룩이면 None (확정 캐스팅 그림을 씀).
    캐릭터 마스터(기본복) 방식이면 '기본'도 인물의 기본 룩(default_look)을 입힌다."""
    info = work.get("cast", {}).get(name, {})
    if not look or look == "기본":
        if work.get("master_mode") and info.get("default_look"):
            return (info.get("looks") or {}).get(info["default_look"])
        return None
    return (info.get("looks") or {}).get(look)


def look_text(work: dict, c: dict) -> dict:
    """컷에 배정된 룩 → {인물: (영어 설명, 룩 기준 그림이 있는가)}. 스틸 지시문에 들어간다."""
    out = {}
    names = dict.fromkeys(list((c.get("looks") or {}).keys()) + [ch.split(":")[0] for ch in c.get("chars", [])])
    stt = c.get("state") or {}
    for w in dict.fromkeys(list(names) + list(stt)):
        li = look_info(work, w, (c.get("looks") or {}).get(w))
        if li and li.get("prompt_en"):
            out[w] = (li["prompt_en"], bool(li.get("pick")), stt.get(w, ""))
        elif stt.get(w):                          # 룩 없이 상태만 (울고 난 눈·상처)
            out[w] = ("", True, stt[w])
    return out


def look_notes(work: dict) -> dict:
    """콘티에 넘기는 룩 목록 {인물: {룩 이름: 한 줄 설명}}."""
    return {n: {k: (v.get("note") or v.get("prompt_en", ""))[:120] for k, v in (info.get("looks") or {}).items()}
            for n, info in work.get("cast", {}).items() if info.get("pick")}


def view_notes(work: dict) -> dict:
    """콘티에 넘기는 장소 시점 목록 {장소 id: {시점 이름: 한 줄 설명}}."""
    return {lid: {k: (v.get("note") or v.get("prompt_en", ""))[:100] for k, v in (info.get("views") or {}).items()}
            for lid, info in work.get("loc", {}).items() if info.get("views")}


def prop_texts(work: dict) -> dict:
    """글자가 인쇄된 소품 {소품 이름: 글자}."""
    return {n: v["text"] for n, v in work.get("props", {}).items() if v.get("text")}


def set_loc(work: dict) -> dict:
    """장소에 놓인 소품 {소품 이름: 장소 id}."""
    return {n: v.get("loc", "") for n, v in work.get("props", {}).items() if v.get("kind") == "set" and v.get("loc")}


def register_prep(work: dict, bd: dict) -> int:
    """브레이크다운 결과를 작품에 등록한다 (이미 있는 것은 그대로). 등록한 개수를 돌려준다."""
    n = 0
    for x in bd.get("views", []):
        vs = work.setdefault("loc", {}).setdefault(x["loc"], {}).setdefault("views", {})
        if x["name"] not in vs:
            vs[x["name"]] = {"prompt_en": x["desc_en"], "note": x["note_ko"]}
            n += 1
    for x in bd.get("props", []):
        if x["name"] not in work.setdefault("props", {}):
            work["props"][x["name"]] = {"prompt_en": x["desc_en"], "note": x["note_ko"], "kind": x["kind"], "loc": x["loc"]}
            n += 1
    for x in bd.get("looks", []):
        if x["who"] in work.get("cast", {}):
            lk = work["cast"][x["who"]].setdefault("looks", {})
            if x["name"] not in lk:
                lk[x["name"]] = {"prompt_en": x["desc_en"], "note": x["note_ko"]}
                n += 1
    return n


def prep_items(work: dict, ep_key: str, loc_names: dict) -> list:
    """이 화의 준비물 점검표: 콘티가 쓰는 장소 시점·소품·분장의상 + 브레이크다운이 뽑은 것. 기준 그림이 있는지 표시."""
    cuts = work.get("cuts", {}).get(ep_key, {}).get("cuts", [])
    pre = work.get("prep", {}).get(ep_key, {})
    views = {(c["loc"], c["view"]) for c in cuts if c.get("view")} | {tuple(x) for x in pre.get("views", [])}
    props = {n for c in cuts for n in c.get("props", [])} | set(pre.get("props", []))
    looks = {(w, l) for c in cuts for w, l in (c.get("looks") or {}).items()} | {tuple(x) for x in pre.get("looks", [])}
    used_locs = {c["loc"] for c in cuts} | {v[0] for v in views}
    out = []
    for lid in sorted(used_locs):
        info = work.get("loc", {}).get(lid, {})
        out.append({"kind": "master", "label": f"장소 · {lid} {loc_names.get(lid, '')} (마스터)", "ready": bool(info.get("pick")), "info": info})
    for lid, name in sorted(views):
        info = work.get("loc", {}).get(lid, {}).get("views", {}).get(name)
        if info is not None:
            out.append({"kind": "view", "label": f"장소 시점 · {loc_names.get(lid, lid)} · {name}", "ready": bool(info.get("pick")), "info": info,
                        "ref": work.get("loc", {}).get(lid, {}).get("pick"), "path": f"loc/{slug(lid + '__' + name)}"})
    for n in sorted(props):
        info = work.get("props", {}).get(n)
        if info is not None:
            out.append({"kind": "prop", "label": f"소품 · {n}" + (" (장소에 놓임)" if info.get("kind") == "set" else ""),
                        "ready": bool(info.get("pick")), "info": info, "path": f"prop/{slug(n)}"})
    for w, l in sorted(looks):
        info = look_info(work, w, l)
        if info is not None:
            out.append({"kind": "look", "label": f"분장·의상 · {w} · {l}", "ready": bool(info.get("pick")), "info": info,
                        "ref": work.get("cast", {}).get(w, {}).get("pick"), "path": f"cast/{slug(w + '__' + l)}"})
    return out


def view_for(ch: str, c: dict) -> str:
    """컷의 인물 표기·각도·크기 → 어떤 시트를 기준 그림으로 쓸지."""
    part = ch.partition(":")[2]
    if part == "뒷모습" or c.get("angle") == "뒤에서":
        return "back"
    if part == "손":
        return "front"
    if c.get("angle") in ("3/4 측면", "측면"):
        return "side"
    if c.get("size") in ("WS", "MLS"):
        return "full"
    return "front"


def refresh_cut_status(work: dict | None):
    """콘티 점검 결과(완료/고칠 화)를 지금 규칙으로 다시 계산한다. 규칙이 바뀐 뒤에도 예전 판정이 남지 않게."""
    if not work or not work.get("cuts") or not work.get("bible"):
        return
    b = work["bible"]
    kc, kl = {c["name"] for c in b.get("characters", [])}, {l["id"] for l in b.get("locations", [])}
    eps = work.get("parsed", {}).get("episodes", [])
    for k, rec in work["cuts"].items():
        try:
            scenes = [s_["no"] for s_ in eps[int(k) - 1]["scenes"]]
            iss = cutter.check(cutter.fix_screens(cutter.clean_words(rec["cuts"])), kc, kl, scenes)
        except Exception:
            continue
        # 콘티가 있으면 그 단계는 끝난 것으로 본다. 점검에서 걸린 항목은 빨간 표시로만 남기고 다음 단계를 막지 않는다.
        e_ = work.setdefault("eps", {}).setdefault(k, {})
        e_["cut"], e_["cut_fix"] = "done", sum(1 for i in iss if i["level"] == "fix")


def refresh_clip_status(work: dict | None):
    """영상을 만든 뒤 스틸이 바뀐 컷, 더빙이 생겨서 이제 만들 수 있는 말하는 컷, 립싱크 뒤에 더빙이 바뀐 컷이 있으면
    그 화의 영상 단계를 '진행 중'으로 되돌린다 (사람이 찾아보지 않아도 되게)."""
    if not work:
        return
    lip_on = work.get("talk_model", "omni") != "kling"
    for k, rec in (work.get("clips") or {}).items():
        srec = work.get("stills", {}).get(k, {})
        drec = work.get("dubs", {}).get(k, {})
        back = any(c.get("key") and c.get("still") and c["still"] != srec.get(cid, {}).get("pick") for cid, c in rec.items())
        back = back or any(c.get("key") and c.get("dub_key") and c["dub_key"] != drec.get(cid, {}).get("key") for cid, c in rec.items())
        if not back and lip_on and drec:
            for c in (work.get("cuts", {}).get(k, {}) or {}).get("cuts", []):
                if (c.get("motion") in ("move", "video") and cutter.is_talk(c) and drec.get(c["id"], {}).get("key")
                        and not rec.get(c["id"], {}).get("key")):
                    back = True
                    break
        if back and work.get("eps", {}).get(k, {}).get("clip") == "done":
            work["eps"][k]["clip"] = "doing"


def stage_counts(work: dict | None) -> dict:
    refresh_cut_status(work)
    refresh_clip_status(work)
    out = {k: (0, 0) for k, *_ in STAGES}
    if not work:
        return out
    n_ep = work["summary"]["episodes"]
    out["script"] = (1 if work.get("bible") else 0, 1)
    if work.get("bible"):
        chars = chars_ranked(work)[: work.get("main_n", 6)]
        locs = cast_locs(work)
        done = sum(1 for c in chars if work.get("cast", {}).get(c, {}).get("pick")) + \
            sum(1 for l in locs if work.get("loc", {}).get(l["id"], {}).get("pick"))
        out["cast"] = (done, len(chars) + len(locs))
    eps = work.get("eps", {})
    for k in ("cut", "still", "clip", "dub", "sub", "edit", "master"):
        out[k] = (sum(1 for e in eps.values() if e.get(k) == "done"), n_ep)
    return out


def cast_split(work: dict) -> str:
    """캐스팅 칸 수를 인물·장소로 나눠 보여 준다 (예: 인물 5/13 · 장소 8/8)."""
    chars = chars_ranked(work)[: work.get("main_n", 6)]
    locs = cast_locs(work)
    a = sum(1 for c in chars if work.get("cast", {}).get(c, {}).get("pick"))
    b = sum(1 for l in locs if work.get("loc", {}).get(l["id"], {}).get("pick"))
    return f"인물 {a}/{len(chars)} · 장소 {b}/{len(locs)}"


AUTO_FIX_ROUNDS = 3      # 완성본 검수에서 걸린 컷을 엔진이 스스로 고치는 횟수 (화당). 립싱크는 1번 다시 만들고 그래도 안 되면 처리 방식을 바꾼다


def apply_mode(work: dict, ep_key: str, c: dict, to: str, why: str = "", auto: bool = False, listener: str = "") -> str:
    """컷 하나의 대사 처리 방식을 바꾸고 그 컷의 영상(구도가 바뀌면 스틸도)을 보관함으로 옮긴다.
    → 다음에 거쳐야 할 단계: 'still'(새 스틸 필요) | 'clip'(영상만 다시) | ''(바뀐 것 없음)"""
    frm = cutter.dlg_mode(c)
    redraw = cutter.set_mode(c, to, why, listener)
    if cutter.dlg_mode(c) != to or frm == to:
        return ""
    cid = c["id"]
    boxes = ("clips", "stills") if redraw else ("clips",)
    for box in boxes:
        old = work.get(box, {}).get(ep_key, {}).pop(cid, None)
        if old:
            work.setdefault(box + "_old", {}).setdefault(ep_key, []).append({"at": now(), "data": {cid: old}})
    work.get("mouth", {}).get(ep_key, {}).pop(cid, None)
    e_s = work.setdefault("eps", {}).setdefault(ep_key, {})
    if redraw:
        e_s["still"] = "doing"
    e_s["clip"] = "doing"
    e_s.pop("master", None)
    work.setdefault("mode_log", {}).setdefault(ep_key, []).append(
        {"id": cid, "from": frm, "to": to, "why": why, "auto": auto, "at": now()})
    return "still" if redraw else "clip"
EP_STAGES = ["cut", "still", "dub", "clip", "sub", "edit", "master"]      # 더빙 → 영상 순서 (v1.5)
EP_W = {"cut": 5, "still": 20, "clip": 30, "dub": 10, "sub": 10, "edit": 15, "master": 10}   # 한 화 안에서 작업량 비중(%)
BINGE = 7                                                                                      # 몰아보기 한 편 = 7화


def ep_level(s: dict) -> int:
    """한 화가 앞에서부터 몇 단계까지 끝났는지 (0~7)."""
    n = 0
    for k in EP_STAGES:
        if s.get(k) != "done":
            break
        n += 1
    return n


def shade(level: int) -> tuple[str, str]:
    if level == 0:
        return "#FFFFFF", "var(--muted)"
    if level == 7:
        return "#191970", "#FFCB05"
    a = 0.08 + 0.14 * level
    return f"rgba(25,25,112,{a:.2f})", ("#fff" if level >= 4 else "#191970")


def progress(work: dict) -> dict:
    """작품 전체 진행률. 준비(대본 3 + 캐스팅 7) 10%, 회차 제작 90%."""
    n_ep = work["summary"]["episodes"]
    cnt = stage_counts(work)
    eps = work.get("eps", {})
    a, b = cnt["cast"]
    setup = 3 * cnt["script"][0] + (7 * a / b if b else 0)
    ep_pts = sum(EP_W[k] for s in eps.values() for k in EP_STAGES if s.get(k) == "done")
    pct = setup + 90 * ep_pts / (100 * n_ep) if n_ep else setup
    levels = [ep_level(eps.get(str(i), {})) for i in range(1, n_ep + 1)]
    done = sum(1 for l in levels if l == 7)
    streak = next((i for i, l in enumerate(levels) if l < 7), n_ep)       # EP1부터 끊김 없이 완성된 화 수
    binge_total = -(-n_ep // BINGE)
    binge_ready = sum(1 for g in range(binge_total) if all(l == 7 for l in levels[g * BINGE:(g + 1) * BINGE]))
    left, nk, nep = [], "script", None
    if not work.get("bible"):
        nxt = "01 대본에서 작품 정리"
    elif b and a < b:
        nk = "cast"
        left = [c for c in chars_ranked(work)[: work.get("main_n", 6)] if not work.get("cast", {}).get(c, {}).get("pick")] + \
               [l["name"] for l in cast_locs(work) if not work.get("loc", {}).get(l["id"], {}).get("pick")]
        nxt = f"02 캐스팅 ({cast_split(work)} 확정)"
    elif streak < n_ep:
        nk, nep = EP_STAGES[levels[streak]], streak + 1
        nxt = f"EP {nep} · " + next(f"{n} {t}" for kk, n, t, d in STAGES if kk == nk)
    else:
        nk, nxt = "master", "전 화 완성"
    return {"pct": min(pct, 100), "levels": levels, "done": done, "streak": streak, "n": n_ep,
            "binge": (binge_ready, binge_total), "next": nxt, "next_stage": nk, "next_ep": nep, "left": left}


def heatmap(work: dict, levels: list[int], big: bool = False) -> str:
    eps = work.get("eps", {})
    hooks = {e["ep"]: e["hook"] for e in work["parsed"]["episodes"]}
    names = ["대기"] + [next(t for kk, n, t, d in STAGES if kk == k) + " 완료" for k in EP_STAGES]
    cells = ""
    for i, lv in enumerate(levels, start=1):
        bg, fg = shade(lv)
        e_s = eps.get(str(i), {})
        bad = e_s.get("cut_fix", 0) > 0 or e_s.get("still_qc", 0) > 0 or e_s.get("clip_qc", 0) > 0 or e_s.get("dub_qc", 0) > 0
        cls = ("g " if (i - 1) % BINGE == 0 else "") + ("fx" if bad else "")
        pad = "padding:7px 0;font-size:11px;" if big else ""
        cells += (f'<div class="{cls}" style="{pad}background:{bg};color:{fg}" '
                  f'title="EP {i} · {names[lv]} · {hooks.get(i, "")}">{i}</div>')
    lg = "".join(f'<span><i style="background:{shade(l)[0]}"></i>{names[l]}</span>' for l in range(8))
    return (f'<div class="hm">{cells}</div><div class="lg">{lg}'
            f'<span><i style="border-left:3px solid #FFCB05"></i>몰아보기 7화 묶음 시작</span>'
            f'<span><i style="outline:2px solid #C0392B;outline-offset:-2px"></i>고칠 컷 있음</span></div>')


def overview(work: dict):
    p = progress(work)
    bd, bt = p["binge"]
    kpi = lambda v, k: f'<div class="kpi"><div class="v">{v}</div><div class="k">{k}</div></div>'
    html = (f'<div class="ov"><div class="top">'
            f'<div><div class="big">{p["pct"]:.1f}<small>%</small></div><div class="small">작품 전체 진행률</div></div>'
            f'<div class="bar"><div class="lb">준비(대본·캐스팅) 10% + 회차 제작 90%</div>'
            f'<div class="tr"><i style="width:{p["pct"]:.1f}%"></i></div></div>'
            + kpi(f'{p["done"]}/{p["n"]}', "완성한 화")
            + kpi(f'{p["streak"]}일', f'업로드 비축 (EP1~{p["streak"]})')
            + kpi(f'{bd}/{bt}', "몰아보기 준비")
            + f'</div><div class="next">지금 할 일 <em>{p["next"]}</em></div>'
            + heatmap(work, p["levels"]) + '</div>')
    st.markdown(html, unsafe_allow_html=True)
    go_bar(p)


def stage_label(k: str) -> str:
    return next(f"{n} {t}" for kk, n, t, d in STAGES if kk == k)


def jump(k: str, ep: int | None = None):
    """다음 실행에서 단계(와 화)를 바꿔 띄운다. 위젯이 그려지기 전에 적용된다."""
    st.session_state["stage_jump"] = stage_label(k)
    if ep:
        st.session_state[{"cut": "cut_ep_next", "still": "still_ep_next", "clip": "clip_ep_next"}.get(k, f"{k}_ep_next")] = ep
    st.rerun()


def go_bar(p: dict, key: str = "go_next", primary: bool = True):
    """지금 할 일 안내 + 그 자리로 가는 버튼. 다른 단계에 있으면 노란 버튼으로 데려간다."""
    here = st.session_state.get("stage_pick", stage_label("script"))
    target = stage_label(p["next_stage"])
    c1, c2 = st.columns([3, 1])
    with c1:
        if p["left"]:
            names = ", ".join(p["left"][:8]) + (f" 외 {len(p['left']) - 8}" if len(p["left"]) > 8 else "")
            st.caption(f"확정이 남은 칸: {names} · 인물 수·장소 수 막대를 줄이면 바로 다음 단계가 열립니다.")
    with c2:
        if here != target and st.button(f"지금 할 일로 → {target}", type="primary" if primary else "secondary", key=key, width="stretch"):
            jump(p["next_stage"], p["next_ep"])


def ep_steps(work, ep_no: int, here: str):
    """이 화가 어디까지 왔는지 한 줄로 보여 준다 (끝난 단계 ✓, 지금 할 단계는 노란 칸)."""
    es = work.get("eps", {}).get(str(ep_no), {})
    first = next((k for k in EP_STAGES if es.get(k) != "done"), None)
    chips = []
    for k in EP_STAGES:
        n, t = next((n, t) for kk, n, t, d in STAGES if kk == k)
        done, now_ = es.get(k) == "done", k == first
        bg, fg, bd = ("#191970", "#fff", "#191970") if done else ("#FFCB05", "#191970", "#FFCB05") if now_ else ("#fff", "#8a93a6", "#d5dbe7")
        ring = "box-shadow:0 0 0 3px rgba(25,25,112,.25);" if k == here else ""
        chips.append(f"<span style='display:inline-block;padding:4px 10px;margin:2px 3px 2px 0;border-radius:14px;font-size:13px;font-weight:700;"
                     f"background:{bg};color:{fg};border:1px solid {bd};{ring}'>{n} {t}{' ✓' if done else ' · 지금' if now_ else ''}</span>")
    st.markdown(f"<div style='margin:2px 0 6px'><span class='small'><b>EP {ep_no}</b> 진행 </span>{' → '.join(chips)}</div>", unsafe_allow_html=True)


def guide(text: str, done: bool = False):
    """이 화면에서 지금 누를 버튼을 한 줄로 알려 준다."""
    bg, bd, head = ("#EAF7EE", "#2E9E5B", "이 단계 완료") if done else ("#FFF6CC", "#FFCB05", "지금 누를 버튼")
    st.markdown(f"<div style='background:{bg};border-left:8px solid {bd};padding:10px 14px;border-radius:8px;margin:4px 0 10px;"
                f"font-size:16px;color:#191970'><b>{head}</b> &nbsp;→&nbsp; {text}</div>", unsafe_allow_html=True)


def next_button(work, cur_key: str, ep_no: int, key: str = "go_next_stage"):
    """이 화의 이 단계가 끝났으면 다음 단계로 가는 버튼(노란색) 하나를 보여 준다."""
    if work.get("eps", {}).get(str(ep_no), {}).get(cur_key) != "done":
        return
    i = EP_STAGES.index(cur_key)
    if i + 1 < len(EP_STAGES):
        nk = EP_STAGES[i + 1]
        if st.button(f"다음 단계로 → {stage_label(nk)}", type="primary", key=f"{key}_{cur_key}"):
            jump(nk, ep_no)


def locked(work, k) -> bool:
    if k == "script":
        return False
    if not work or not work.get("bible"):
        return True
    if k in ("cast", "cut"):
        return False
    a, b = stage_counts(work)["cast"]
    return not (b and a >= b)


def header(work):
    title = work["title"] if work else "새 작품"
    meta = f"저장소 <b>{store.kind}</b>"
    if work:
        meta += f"<br>송출 <b>{work.get('channel') or '미정'}</b> · 최종 저장 <b>{work.get('updated','')}</b>"
    st.markdown(f'<div class="brand"><span class="m">{meta}</span><div class="co">BLUE JEANS PICTURES · SHORTFORM DRAMA ENGINE'
                f'<span class="ver">{VERSION}</span></div><div class="ti">{title} 제작 대시보드</div></div>', unsafe_allow_html=True)


def pipe(work, cur):
    cnt = stage_counts(work)
    html = '<div class="pipe">'
    for k, n, t, d in STAGES:
        a, b = cnt[k]
        pct = int(100 * a / b) if b else 0
        cls = "ps" + (" on" if k == cur else "") + (" lock" if locked(work, k) and k != cur else "")
        html += f'<div class="{cls}"><div class="n">{n}</div><div class="t">{t}</div><div class="c">{a} / {b}</div><div class="b"><i style="width:{pct}%"></i></div></div>'
    st.markdown(html + "</div>", unsafe_allow_html=True)


def brief(stage, todo):
    k, n, t, d = next(s for s in STAGES if s[0] == stage)
    st.markdown(f'<div class="brief"><div class="now">{n} {t} <span class="small">{d}</span> · <em>{todo}</em></div>'
                f'<div class="how">{HOW.get(stage, "다음 버전에서 열립니다. 앞 단계가 끝나면 자동으로 이어집니다.")}</div></div>',
                unsafe_allow_html=True)


# ───────── 사이드바 ─────────
with st.sidebar:
    st.markdown("### 작품")
    works = store.works()
    if any("eps" not in w for w in works) and not st.session_state.get("idx_fixed"):   # 예전 목록: 화 수·배우 수 채우기 (한 번)
        for w in works:
            _x = store.load_work(w["id"]) or {}
            w["eps"] = len((_x.get("parsed") or {}).get("episodes") or [])
            w["cast"] = sum(1 for v in (_x.get("cast") or {}).values() if isinstance(v, dict) and v.get("pick"))
        store.save_index(works)
        st.session_state["idx_fixed"] = True
    _wmap = {w["id"]: w for w in works}

    def _wlabel(i):                                  # 제목이 길어 잘려도 구별되게: 만든 날·번호·화 수·배우 수를 앞에
        if i is None:
            return "＋ 새 작품"
        w = _wmap[i]
        bits = [i]
        if w.get("eps"):
            bits.append(f"{w['eps']}화")
        if w.get("cast"):
            bits.append(f"배우 {w['cast']}명")
        return " · ".join(bits) + f" · {w['title']}"
    if "wid" not in st.session_state and works:      # 앱을 새로 열면 마지막으로 저장한 작품을 바로 연다
        st.session_state["wid"] = works[0]["id"]
    _opts = [None] + [w["id"] for w in works]
    idx = _opts.index(st.session_state.get("wid")) if st.session_state.get("wid") in _opts else 0
    sel = st.selectbox("작품 선택", _opts, index=idx, format_func=_wlabel, label_visibility="collapsed")
    st.session_state["wid"] = sel
    st.caption("저장은 자동입니다. 대본·작품 정리·캐스팅·컷은 만들거나 고르는 즉시 저장소에 저장되고, 앱을 다시 열면 마지막 작품이 열립니다.")
    if st.session_state.get("wid"):
        with st.expander("작품 전체 저장 · 불러오기 (json)"):
            st.caption("캐스팅·콘티·스틸·더빙·영상·완성본 기록이 모두 들어 있습니다. 그림·영상 파일은 저장소에 그대로 있고, 파일 위치만 담깁니다.")
            try:
                _w = store.load_work(st.session_state["wid"])
                st.download_button("작품 전체 내려받기 (json)", json.dumps(_w, ensure_ascii=False, indent=1).encode("utf-8"),
                                   file_name=f"{_w.get('title', 'work')}_{_w['id']}_{dt.datetime.now().strftime('%m%d_%H%M')}.json",
                                   mime="application/json", width="stretch")
            except Exception as ex:
                st.caption(f"내려받기 준비 실패: {ex}")
            up_ = st.file_uploader("작품 전체 불러오기 (json)", type=["json"], key="work_up")
            if up_:
                try:
                    _n = json.loads(up_.getvalue().decode("utf-8"))
                    ok_ = isinstance(_n, dict) and _n.get("id") and _n.get("parsed")
                except Exception:
                    ok_ = False
                if not ok_:
                    st.error("작품 전체 json 이 아닙니다. 01 대본의 '정리 결과 불러오기'는 작품 정리(json)용입니다.")
                else:
                    st.warning(f"「{_n.get('title')}」({_n['id']}) 을 이 파일 내용으로 되돌립니다. 지금 상태는 덮어쓰기 전에 기록으로 남깁니다.")
                    if st.button("이 파일로 되돌리기", type="primary", key="work_restore"):
                        try:
                            cur_ = store.load_work(_n["id"])
                            store.put_bytes(f"works/{_n['id']}/backup/before_restore_{uuid.uuid4().hex[:6]}.json",
                                            json.dumps(cur_, ensure_ascii=False).encode("utf-8"), "application/json")
                        except Exception:
                            pass
                        store.save_work(_n)
                        st.session_state["wid"] = _n["id"]
                        st.rerun()
    if st.session_state.get("wid"):
        _tw = store.load_work(st.session_state["wid"]) or {}
        _tones = {"default": "기본 (드라마 실사)", "youth": "청춘영화 톤 (맑고 밝게 · 막장은 이야기로)"}
        _t = st.selectbox("작품 화면 톤", list(_tones), index=list(_tones).index(_tw.get("tone", "default")),
                          format_func=_tones.get, key=f"tone_{st.session_state['wid']}",
                          help="04 콘티 그림·장소 그림·06 영상 지시문의 빛과 색을 정합니다. 청춘영화 톤은 '영상 문법 가이드'(창가 자연광, 맑은 파스텔, 필름 그레인, 자막 여백, 슬로모션 금지)를 따릅니다. 이미 만든 그림은 바뀌지 않습니다.")
        if _t != _tw.get("tone", "default") and _tw:
            _tw["tone"] = _t
            store.save_work(_tw)
            st.rerun()
    if st.session_state.get("wid"):
        with st.expander("이 작품 지우기"):
            _dw = _wmap.get(st.session_state["wid"], {})
            st.caption("작품 기록과 그 작품의 그림·영상·음성 파일을 저장소에서 모두 지웁니다. 되돌릴 수 없습니다. "
                       "배우를 다른 작품으로 가져갔다면 그 작품에는 복사본이 있어 그대로 남습니다.")
            st.markdown(f"<div class='small'><b>{_wlabel(st.session_state['wid'])}</b></div>", unsafe_allow_html=True)
            _ok = st.checkbox("이 작품을 지웁니다", key=f"del_ok_{st.session_state['wid']}")
            if st.button("지우기", disabled=not _ok, key="del_go"):
                with st.spinner("저장소에서 지우는 중…"):
                    _n = store.delete_work(st.session_state["wid"])
                st.session_state["wid"] = None
                st.session_state["del_msg"] = f"작품을 지웠습니다 (파일 {_n}개)."
                st.rerun()
    if st.session_state.get("del_msg"):
        st.success(st.session_state.pop("del_msg"))
    st.markdown("### 연결 상태")
    for k, label in [("OPENAI_API_KEY", "그림 · gpt-image-2"), ("ANTHROPIC_API_KEY", "정리·컷 · Claude"),
                     ("ELEVENLABS_API_KEY", "더빙 · ElevenLabs"), ("REPLICATE_API_TOKEN", "영상 · Replicate"), ("MORPHIC_API_KEY", "영상 · Morphic (시험)")]:
        st.markdown(f'<span class="tag {"ok" if KEYS.get(k) else "todo"}">{"연결" if KEYS.get(k) else "없음"}</span>{label}',
                    unsafe_allow_html=True)
    st.markdown(f'<span class="tag {"ok" if store.r2 else "todo"}">{"연결" if store.r2 else "임시"}</span>저장 · {store.kind}',
                unsafe_allow_html=True)
    quality = st.selectbox("그림 품질", ["high", "medium", "low"],
                           index=0 if (KEYS.get("OPENAI_IMAGE_QUALITY") or "high") == "high" else 1,
                           help="캐스팅 후보는 얼굴이 기준이 되므로 high 권장 (세로 1장 약 $0.165, medium 약 $0.041).")
    AUTO_QC = st.toggle("자동 검수 (Claude)", value=bool(KEYS.get("ANTHROPIC_API_KEY")), disabled=not KEYS.get("ANTHROPIC_API_KEY"),
                        help="스틸·영상을 만든 직후 Claude 가 보고 판정합니다. 불합격이면 이유를 지시문에 붙여 2회까지 다시 만듭니다.")
    QC_RETRY = 2
    MODEL = KEYS.get("CLAUDE_MODEL", "")

work = store.load_work(st.session_state["wid"]) if st.session_state.get("wid") else None
imagegen.TONE = cutter.TONE = (work or {}).get("tone", "default")   # 작품 화면 톤: 스틸·장소·영상 지시문에 적용

# ───────── 청춘영화 톤 점검 (영상 문법 가이드) ─────────
# 톤을 바꾼 뒤 새로 만든 장소·스틸 그림의 저장 위치를 work["tone_keys"] 에 남긴다. 여기 없는 확정 그림 = 예전 톤 그림.
_put_plain = store.put_bytes


def _put_tone(key, data, content_type="application/octet-stream"):
    r = _put_plain(key, data, content_type)
    if work and work.get("tone") == "youth" and key.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) and ("/loc/" in key or "/still/" in key):
        tk = work.setdefault("tone_keys", [])
        if key not in tk:
            tk.append(key)
    return r


store.put_bytes = _put_tone
TONE_PRICE = {"high": 0.165, "medium": 0.041}          # 그림 1장 (세로 기준, 사이드바 안내와 같은 값)
_CURTAIN = re.compile(r"\b(?:thick|heavy|blackout|dark|velvet)(?:[ ,]+\w+){0,2}? (?:drapes? curtains?|curtains?|drapes?)\b(?: (?:on|over|across) the windows?)?(?: (?:drawn |pulled )?(?:closed|shut))?", re.I)
CURTAIN_OPEN = "thick curtains drawn fully open to the sides, with sheer white curtains over the glass"


def tone_prompt_issues(p: str) -> list[str]:
    """장소 지시문에서 청춘영화 톤과 어긋나는 말: 창빛을 막는 커튼, 가이드 8장의 금지어."""
    out = []
    if _CURTAIN.search(p or "") and "drawn fully open" not in (p or ""):
        out.append("창빛을 막는 커튼")
    out += imagegen.youth_words(p or "")
    return out


# 비용 없이 지워도 뜻이 안 바뀌는 말만 자동으로 지운다. dark·glossy 같은 말은 물건 묘사(dark walnut)일 수 있어 사람이 고친다.
TONE_AUTO_DROP = ["cinematic", "epic", "dramatic lighting", "moody", "photorealistic", "hyper-realistic", "ultra-detailed", "8k", "hdr",
                  "masterpiece", "bokeh", "lens flare", "god rays", "volumetric light", "dark lighting", "dark mood", "dark grading",
                  "dark atmosphere", "dark and moody", "low-key lighting"]


def tone_fix_prompt(p: str) -> str:
    """비용 없이 고칠 수 있는 것만 고친다: 두꺼운 커튼 → 걷힌 두꺼운 커튼 + 얇은 흰 커튼, 금지어 삭제."""
    if "drawn fully open" not in p:
        p = _CURTAIN.sub(lambda mt: CURTAIN_OPEN[0].upper() + CURTAIN_OPEN[1:]
                         if mt.group(0)[0].isupper() and (mt.start() == 0 or p[:mt.start()].rstrip().endswith(".")) else CURTAIN_OPEN, p)
    for w in TONE_AUTO_DROP:
        p = re.sub(r"\s*\b" + re.escape(w) + r"\b(?!-),?", "", p, flags=re.I)
    return re.sub(r"\s{2,}", " ", p).strip()


def tone_items(work: dict, ep_no: int) -> list[dict]:
    """이 화 영상 전에 청춘영화 톤으로 다시 만들 것. 장소 마스터 → 장소 시점 → 이 화 스틸 순서.
    pending = 확정 그림이 톤을 바꾸기 전 그림이고, 사람이 '그대로 통과'로 표시하지 않은 것."""
    if work.get("tone") != "youth":
        return []
    new = set(work.get("tone_keys", []))
    cuts = (work.get("cuts", {}).get(str(ep_no)) or {}).get("cuts", [])
    locs = work.get("loc", {})
    out, seen = [], set()

    def old(info):
        pk = info.get("pick")
        return bool(pk) and pk not in new and info.get("tone_pass") != pk

    for c in cuts:
        lid = c.get("loc") or ""
        if lid and lid not in seen and lid in locs:
            seen.add(lid)
            info = locs[lid]
            out.append({"kind": "master", "id": f"M:{lid}", "label": f"{lid} 장소 마스터", "info": info, "lid": lid,
                        "pending": old(info), "issues": tone_prompt_issues(info.get("prompt_en", "")), "path": f"loc/{slug(lid)}"})
        vn = c.get("view") or ""
        if lid in locs and vn and f"{lid}/{vn}" not in seen and vn in locs[lid].get("views", {}):
            seen.add(f"{lid}/{vn}")
            vi = locs[lid]["views"][vn]
            m_ok = not old(locs[lid])
            out.append({"kind": "view", "id": f"V:{lid}/{vn}", "label": f"{lid} 시점 · {vn}", "info": vi, "lid": lid,
                        "pending": old(vi), "issues": tone_prompt_issues(vi.get("prompt_en", "")),
                        "blocked": "" if m_ok else "마스터를 먼저 새로 확정", "path": f"loc/{slug(lid + '__' + vn)}"})
    rec = work.get("stills", {}).get(str(ep_no), {})
    for c in cuts:
        cell = rec.get(c["id"], {})
        if cell.get("pick"):
            out.append({"kind": "still", "id": f"S:{c['id']}", "label": f"컷 {c['id']}", "info": cell, "cut": c,
                        "pending": old(cell), "issues": []})
    return out




def apply_setup(work: dict) -> list[str]:
    """저장소 assets/locations/<작품>/setup.json 을 한 번만 적용한다 (Claude 가 저장소로 넣어 준 확정 장소 그림·의상).
    지금 확정 그림은 후보 칸에 남겨 되돌릴 수 있게 한다. → 바꾼 내용"""
    notes = []
    for f in sorted((Path(__file__).parent / "assets" / "locations").glob("*/setup.json")):
        try:
            cfg = json.loads(f.read_text("utf-8"))
        except Exception:
            continue
        tag = f"{f.parent.name}:{cfg.get('version')}"
        if cfg.get("work_title") != work.get("title") or tag in work.get("setups_done", []):
            continue
        names = {l["id"]: l["name"] for l in (work.get("bible") or {}).get("locations", [])}
        cast_ = work.setdefault("cast", {})
        for ch in (work.get("bible") or {}).get("characters", []):     # 예전 이름으로 확정된 얼굴을 새 이름에 이어 붙임 (한세영 → 세영)
            if cast_.get(ch["name"], {}).get("pick"):
                continue
            src_ = [o for o in (ch.get("aliases") or []) if cast_.get(o, {}).get("pick")]
            if len(src_) == 1:
                import copy as _cp
                keep_ = cast_.get(ch["name"], {}).get("looks")
                cast_[ch["name"]] = _cp.deepcopy(cast_[src_[0]])
                if keep_:
                    cast_[ch["name"]].setdefault("looks", {}).update(keep_)
                notes.append(f"인물 {src_[0]} → {ch['name']}")
        for lid, v in cfg.get("locations", {}).items():
            if names.get(lid) != v["name"]:              # 번호가 가리키는 장소가 다르면 건너뜀
                notes.append(f"{lid}: 이름이 '{names.get(lid)}' 라서 건너뜀")
                continue
            info = work.setdefault("loc", {}).setdefault(lid, {})
            k = f"asset:locations/{f.parent.name}/{v['file']}"
            if info.get("pick") and info["pick"] != k:
                info.setdefault("cands", []).append(info["pick"])
            info.setdefault("cands", [])
            if k not in info["cands"]:
                info["cands"].append(k)
            info["pick"] = k
            info["emblem"] = v.get("emblem", "")
            notes.append(f"{lid} {v['name']}")
        for who, looks in cfg.get("looks", {}).items():
            if who in work.get("cast", {}):
                for ln, lv in looks.items():
                    work["cast"][who].setdefault("looks", {}).setdefault(ln, dict(lv))
                    notes.append(f"{who} · {ln} 의상")
        sl = cfg.get("scene_looks", {})
        for ek, rec in (work.get("cuts") or {}).items():
            if ek == "1":                                 # 1화는 동결
                continue
            for c in rec.get("cuts", []):
                for who, ln in (sl.get(c.get("loc")) or {}).items():
                    if any(ch.split(":")[0] == who for ch in c.get("chars", [])) and (c.get("looks") or {}).get(who) != ln:
                        c.setdefault("looks", {})[who] = ln
                        work.get("stills", {}).get(ek, {}).pop(c["id"], None)
                        notes.append(f"EP{ek} {c['id']} {who}·{ln}")
        work.setdefault("setups_done", []).append(tag)
    return notes


if work:
    _sn = apply_setup(work)
    if _sn:
        store.save_work(work)
        st.session_state["setup_notes"] = _sn
if st.session_state.get("setup_notes"):
    st.success("저장소에서 받은 설정을 적용했습니다: " + " · ".join(st.session_state.pop("setup_notes")))
cutter.ALL_MOVE = bool(work.get("all_move", True)) if work else True   # 모든 컷 영상(기본) / 절약

# ───────── 새 작품 ─────────
if not work:
    header(None)
    pipe(None, "script")
    brief("script", "대본을 올려 주세요")
    c1, c2 = st.columns([2, 1])
    with c1:
        _ups = st.file_uploader("원고(docx · txt)와 작품 정리(json)를 한꺼번에 끌어다 놓으세요. 정리 파일이 있으면 Claude 를 쓰지 않습니다.",
                                type=["docx", "txt", "json"], accept_multiple_files=True)
        up, _nb, _uerr = split_uploads(_ups)
        if _uerr:
            st.error(_uerr)
    with c2:
        channel = st.text_input("송출 채널", "", placeholder="채널 이름 (나중에 01 대본에서 바꿀 수 있음)")
        subs = st.multiselect("자막 언어", ["한국어", "영어", "일본어"], default=["한국어", "영어"])
    if up:
        raw = up.getvalue()
        parsed = script_parser.parse(script_parser.read_text(raw, up.name))
        summ = script_parser.summarize(parsed)
        st.success(f"「{parsed['title']}」 {summ['episodes']}화 · 장면 {summ['scenes']}개 · 대사 인물 {len(summ['dialogue_lines'])}명 · 장면 머리 장소 {len(summ['places'])}가지")
        if summ["missing_hook"]:
            st.warning(f"훅 자막이 없는 화: {summ['missing_hook']}")
        if _nb:
            _v = bb.validate(json.loads(json.dumps(_nb)), parsed)
            if _v["_missing_scenes"] or _v["_bad_loc"]:
                st.warning(f"작품 정리 파일이 이 원고와 맞지 않습니다 (빠진 장면 {len(_v['_missing_scenes'])}개). 정리 없이 만들고 01 대본에서 다시 정리하세요.")
                _nb = None
            else:
                st.success(f"작품 정리 함께 적용: 인물 {len(_nb['characters'])}명 · 장소 세트 {len(_nb.get('locations', []))}곳 (Claude 호출 없음)")
        else:
            _fb = bb.from_script(parsed)
            st.success(f"작품 정리는 원고에서 바로 만듭니다 (Claude 호출 없음): 주인공 {_fb['characters'][0]['name'] if _fb['characters'] else '-'} · "
                       f"인물 {len(_fb['characters'])}명 · 장소 세트 {len(_fb['locations'])}곳")
        if st.button("이 대본으로 작품 만들기", type="primary"):
            wid = dt.datetime.now(KST).strftime("%y%m%d") + "-" + uuid.uuid4().hex[:4]
            store.put_bytes(f"works/{wid}/script.{up.name.rsplit('.', 1)[-1].lower()}", raw)
            save({"id": wid, "title": parsed["title"] or up.name, "created": now(), "channel": channel, "subs": subs,
                  "parsed": parsed, "summary": summ, "bible": None, "main_n": 6, "loc_n": 8,
                  "cast": {}, "loc": {}, "eps": {}, "cuts": {}, "master_mode": True})
            _w = store.load_work(wid)                  # 작품 정리: 함께 올린 파일, 없으면 원고에서 바로 (어느 쪽도 Claude 호출 없음)
            st.session_state["bible_notes"] = apply_bible(_w, bb.validate(_nb, parsed) if _nb else bb.from_script(parsed))
            save(_w)
            st.session_state["wid"] = wid
            st.rerun()
    st.stop()

# ───────── 작품 화면 ─────────
header(work)
if "stage_jump" in st.session_state:          # '지금 할 일로' 버튼: 단계 선택을 위젯이 그려지기 전에 바꿈
    st.session_state["stage_pick"] = st.session_state.pop("stage_jump")
overview(work)
stage = st.radio("단계", [f"{n} {t}" for k, n, t, d in STAGES], horizontal=True, label_visibility="collapsed", key="stage_pick")
cur = next(k for k, n, t, d in STAGES if stage.startswith(n))
pipe(work, cur)
_af = st.session_state.get("auto_fix")
if _af:                                       # 자동 고치기 중: 사람이 누를 것이 없다는 것을 화면 맨 위에 크게
    _step = {"still": "새 스틸 그리기", "clip": "영상 다시 만들기", "edit": "편집·렌더링"}.get(_af.get("stage"), "")
    st.markdown(f"<div style='background:#191970;color:#fff;border-radius:12px;padding:14px 18px;margin:6px 0 10px;font-size:1.05rem'>"
                f"<b>엔진이 자동으로 고치는 중입니다 · 아무것도 누르지 마세요</b><br>"
                f"EP {_af.get('ep')} · {', '.join(_af.get('cuts') or []) or '표시된 컷'} · 지금 단계: {_step} · "
                f"끝나면 09 마스터로 돌아옵니다. 화면이 단계를 옮겨 다니고 아래에 흐린 버튼이 잠깐 보이는 것은 정상입니다.</div>",
                unsafe_allow_html=True)
    if st.button("자동 고치기 멈추기", key="af_stop"):
        st.session_state.pop("auto_fix", None)
        st.rerun()
parsed, summ = work["parsed"], work["summary"]
B = work.get("bible")

if locked(work, cur):
    brief(cur, "01 대본에서 작품 정리를 먼저 해 주세요" if not B else "캐스팅 완료 후 열립니다")
    st.stop()

# ===== 01 대본 =====
if cur == "script":
    brief("script", "작품 정리 완료" if B else f"{summ['episodes']}화 읽기 완료 · 작품 정리 필요")
    with st.expander(f"송출 채널 · {work.get('channel') or '미정'}"):
        ch_new = st.text_input("송출 채널 이름", work.get("channel", ""), key="ch_edit")
        if st.button("채널 이름 저장", disabled=ch_new.strip() == work.get("channel", "")):
            work["channel"] = ch_new.strip()
            save(work)
            st.rerun()
    with st.expander("고친 원고 올리기 (같은 작품에서 원고만 바꾸기)"):
        st.markdown("<div class='small'>캐스팅·의상 설계·컷은 그대로 두고 원고만 바꿉니다. 바뀐 화를 찾아 알려 드립니다. "
                    "바뀐 화의 콘티는 03 이후에서 다시 만들면 됩니다. 인물이나 장소가 늘었으면 작품 정리를 다시 돌립니다.</div>", unsafe_allow_html=True)
        _ups2 = st.file_uploader("고친 원고(docx · txt) — 작품 정리(json)가 있으면 함께 끌어다 놓으세요", type=["docx", "txt", "json"],
                                 accept_multiple_files=True, key="script_replace")
        up2, _nb2, _uerr2 = split_uploads(_ups2)
        if _uerr2:
            st.error(_uerr2)
        if up2:
            raw2 = up2.getvalue()
            p2 = script_parser.parse(script_parser.read_text(raw2, up2.name))
            s2 = script_parser.summarize(p2)

            def _ep_sig(e):
                return json.dumps(e.get("scenes", []), ensure_ascii=False, sort_keys=True) + e.get("hook", "")
            old = {e["ep"]: _ep_sig(e) for e in parsed["episodes"]}
            changed = [e["ep"] for e in p2["episodes"] if old.get(e["ep"]) != _ep_sig(e)]
            new_sp = sorted(set(s2["dialogue_lines"]) - set(summ["dialogue_lines"]))
            gone_sp = sorted(set(summ["dialogue_lines"]) - set(s2["dialogue_lines"]))
            new_pl = sorted(set(s2["places"]) - set(summ["places"]))
            st.info(f"「{p2['title']}」 {s2['episodes']}화 · 장면 {s2['scenes']}개 · 바뀐 화 {len(changed)}개"
                    + (f" ({', '.join(map(str, changed[:40]))}{' …' if len(changed) > 40 else ''})" if changed else ""))
            if new_sp:
                st.warning(f"새 대사 인물: {', '.join(new_sp)}")
            if gone_sp:
                st.warning(f"사라진 대사 인물: {', '.join(gone_sp)}")
            if new_pl:
                st.warning(f"새 장소: {', '.join(new_pl)}")
            if st.button("이 원고로 바꾸기", type="primary", key="script_replace_go"):
                ext2 = up2.name.rsplit(".", 1)[-1].lower()
                for _ext in ("docx", "txt"):            # 예전 원고는 backup 으로
                    _old = store.get_bytes(f"works/{work['id']}/script.{_ext}")
                    if _old:
                        store.put_bytes(f"works/{work['id']}/backup/script_{dt.datetime.now(KST).strftime('%y%m%d%H%M')}.{_ext}", _old)
                store.put_bytes(f"works/{work['id']}/script.{ext2}", raw2)
                work["parsed"], work["summary"] = p2, s2
                if p2.get("title"):
                    work["title"] = p2["title"]
                work["script_changed_eps"] = sorted(set(work.get("script_changed_eps", [])) | set(changed))
                _v2 = bb.validate(_nb2, p2) if _nb2 else None
                if not _v2 or _v2["_missing_scenes"] or _v2["_bad_loc"]:
                    _v2 = bb.from_script(p2)            # 정리 파일이 없거나 원고와 안 맞으면 원고에서 바로 (Claude 호출 없음)
                st.session_state["bible_notes"] = apply_bible(work, _v2)
                work.pop("bible_stale", None)
                save(work)
                st.rerun()
    if work.get("bible_stale"):
        st.warning("원고가 바뀌어 인물·장소가 달라졌습니다. 아래 '원고에서 다시 정리 (무료)'를 눌러 주세요.")
    if work.get("script_changed_eps"):
        _ce = work["script_changed_eps"]
        st.warning(f"원고가 바뀐 화: {', '.join(map(str, _ce[:40]))}{' …' if len(_ce) > 40 else ''} · 이 화들의 콘티는 다시 만들어야 합니다.")
        if st.button("확인함 (표시 지우기)", key="ce_clear"):
            work.pop("script_changed_eps", None)
            save(work)
            st.rerun()
    t_bible, t_board, t_read, t_out = st.tabs(["작품 정리", "화별 진행판", "대본 보기", "정리본 내보내기"])

    with t_bible:
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("원고에서 다시 정리 (무료)", type="primary", key="bible_free",
                         help="원고의 장면 머리와 대사 이름을 그대로 읽어 인물·장소를 정리합니다. Claude 를 쓰지 않습니다."):
                st.session_state["bible_notes"] = apply_bible(work, bb.from_script(parsed))
                work.pop("bible_stale", None)
                save(work)
                st.rerun()
            if st.button("AI로 다듬기 (Claude · 유료)", disabled=not KEYS.get("ANTHROPIC_API_KEY"),
                         help="원고 형식이 흐트러져 이름·장소 표기가 화마다 다를 때만 씁니다. 형식대로 쓴 원고는 필요 없습니다."):
                with st.status("장면 전체를 읽고 인물·장소를 통일하는 중… (3~5분, 창을 닫지 마세요)") as s:
                    if "intro" not in parsed:      # 예전에 올린 작품: 저장된 대본에서 표지 소개 글만 다시 읽음
                        for _ext in ("docx", "txt"):
                            _raw = store.get_bytes(f"works/{work['id']}/script.{_ext}")
                            if _raw:
                                parsed["intro"] = script_parser.parse(script_parser.read_text(_raw, f"s.{_ext}")).get("intro", [])
                                break
                    st.session_state["bible_notes"] = apply_bible(work, bb.build(KEYS["ANTHROPIC_API_KEY"], parsed, MODEL))
                    work.pop("bible_stale", None)
                    save(work)
                    s.update(label="작품 정리 완료", state="complete")
                st.rerun()
        with c2:
            jf = st.file_uploader("정리 결과 불러오기 (JSON)", type=["json"], key="bible_up")
            if jf and st.button("불러온 정리 결과 적용"):
                st.session_state["bible_notes"] = apply_bible(work, bb.validate(json.loads(jf.getvalue().decode("utf-8")), parsed))
                work.pop("bible_stale", None)
                save(work)
                st.rerun()
        with c3:
            smp = SAMPLES / "danjjan_bible.json"
            if parsed.get("title") == "단짠단짠" and smp.exists():
                if st.button("「단짠단짠」 정리본 적용 (Claude 분석본)"):
                    st.session_state["bible_notes"] = apply_bible(work, bb.validate(json.loads(smp.read_text("utf-8")), parsed))
                    save(work)
                    st.rerun()
        if st.session_state.get("bible_notes"):
            st.success("작품 정리를 적용했습니다. 확정한 그림을 새 이름·번호로 옮겼습니다: " + " · ".join(st.session_state.pop("bible_notes")))
        if work.get("bible_hist"):
            h_ = work["bible_hist"][-1]
            if st.button(f"이전 작품 정리로 되돌리기 ({h_['at'][:16]} 이전 판)", key="bible_undo"):
                work["bible_hist"].pop()
                st.session_state["bible_notes"] = apply_bible(work, h_["bible"])
                work["bible_hist"].pop()            # 되돌리기는 되돌린 판을 기록에 다시 쌓지 않는다
                save(work)
                st.rerun()
        if B:
            if B.get("_missing_scenes") or B.get("_bad_loc"):
                st.markdown(f'<span class="tag fix">점검</span> 장소가 비어 있는 장면 {B.get("_missing_scenes")} · 없는 장소 id {B.get("_bad_loc")}',
                            unsafe_allow_html=True)
            stt = bb.stats(B, parsed)
            st.markdown(f"#### 수정 제안 {len(B['issues'])}건 <span class='small'>엔진은 대본 문장을 고치지 않습니다. 감독님이 원고를 고친 뒤 다시 올리면 됩니다.</span>", unsafe_allow_html=True)
            for w in B.get("_issue_warn") or bb.issue_warnings(B, parsed):
                st.markdown(f'<span class="tag todo">확인</span> <span class="small">{w}</span>', unsafe_allow_html=True)
            for i in B["issues"]:
                st.markdown(f"<div class='issue'><b>EP {i.get('eps','')} · {i.get('type','')}</b><br>{i.get('what','')}"
                            f"<br><span class='small'>제안: {i.get('suggest','')} · 엔진 처리: {i.get('applied','')}</span></div>", unsafe_allow_html=True)
            a, b2 = st.columns(2)
            with a:
                st.markdown(f"#### 인물 {len(B['characters'])}명")
                st.dataframe([{"이름": c["name"], "표기": ", ".join(c.get("aliases", [])), "대사": stt["lines"].get(c["name"], 0),
                               "역할": c.get("role", ""), "나이": c.get("age", "")} for c in sorted(B["characters"], key=lambda c: -stt["lines"].get(c["name"], 0))],
                             hide_index=True, width="stretch")
            with b2:
                st.markdown(f"#### 장소 세트 {len(B['locations'])}곳 <span class='small'>장면 머리 {len(summ['places'])}가지 → 세트 {len(B['locations'])}곳</span>", unsafe_allow_html=True)
                st.dataframe([{"id": l["id"], "세트": l["name"], "장면": stt["loc"].get(l["id"], 0), "공간": l.get("desc", "")}
                              for l in sorted(B["locations"], key=lambda l: -stt["loc"].get(l["id"], 0))], hide_index=True, width="stretch")
                with st.expander("세트 합치기 (같은 공간으로 쓰기)"):
                    st.caption("예: 세영의 아파트 거실을 세영의 원룸으로 합치면, 아파트로 적힌 장면도 모두 원룸 세트로 만듭니다. 대본 문장은 바뀌지 않습니다.")
                    lab = {l["id"]: f'{l["id"]} {l["name"]} · 장면 {stt["loc"].get(l["id"], 0)}' for l in B["locations"]}
                    ids = sorted(lab, key=lambda i: -stt["loc"].get(i, 0))
                    m1, m2 = st.columns(2)
                    src = m1.selectbox("없앨 세트", ids, index=None, placeholder="고르세요", format_func=lab.get, key="mg_src")
                    dst = m2.selectbox("합칠 곳", ids, index=None, placeholder="고르세요", format_func=lab.get, key="mg_dst")
                    if st.button(f"{src or '?'} → {dst or '?'} 합치기", disabled=not (src and dst) or src == dst):
                        for k, v in list(B["scene_loc"].items()):
                            if v == src:
                                B["scene_loc"][k] = dst
                        B["locations"] = [l for l in B["locations"] if l["id"] != src]
                        B.setdefault("merged", []).append({"from": src, "to": dst, "at": now()})
                        if src in work.get("loc", {}):
                            work["loc"].pop(src)
                        work["bible"] = B
                        save(work)
                        st.success(f"{src} 장면을 모두 {dst} 로 옮겼습니다.")
                        st.rerun()

    with t_board:
        p = progress(work)
        st.markdown(heatmap(work, p["levels"], big=True), unsafe_allow_html=True)
        st.caption("칸 색이 진할수록 많이 진행된 화입니다. 남색에 노란 숫자는 완성(마스터)된 화. 칸에 마우스를 올리면 단계와 훅 자막이 보입니다.")
        rows = []
        for k in EP_STAGES:
            a, b = stage_counts(work)[k]
            rows.append({"단계": next(f"{n} {t}" for kk, n, t, d in STAGES if kk == k), "끝난 화": a, "전체": b,
                         "진행률": f"{100 * a / b:.0f}%" if b else "0%", "한 화 안 비중": f"{EP_W[k]}%"})
        st.dataframe(rows, hide_index=True, width="stretch")

    with t_read:
        n = st.number_input("화", 1, len(parsed["episodes"]), 1, key="read_ep")
        e = parsed["episodes"][n - 1]
        st.markdown(f"**EP {e['ep']}** · {e['emotion']}  \n<span class='hook'>{e['hook']}</span>", unsafe_allow_html=True)
        for s in e["scenes"]:
            loc = bb.loc_of(B, e["ep"], s["no"])
            st.markdown(f"**S#{s['no']}. {s['slug']}**" + (f"  <span class='tag ok'>{loc['id']} {loc['name']}</span>" if loc else ""), unsafe_allow_html=True)
            for l in s["lines"]:
                if l["type"] == "dialogue":
                    note = f" ({l['note']})" if l["note"] else ""
                    st.markdown(f"<div class='dlg'><b>{bb.who(B, e['ep'], l['who'])}</b>{note} {l['text']}</div>", unsafe_allow_html=True)
                else:
                    st.markdown(f"<div class='small'>{l['text']}</div>", unsafe_allow_html=True)

    with t_out:
        if not B:
            st.info("작품 정리 후 내보낼 수 있습니다.")
        else:
            st.markdown("통일된 인물 표기·장소 세트·수정 제안이 들어간 **AI 숏폼 제작용 정리본**입니다. Shortform-Engine 의 '기존 글 → 숏폼 변환'에 넣어 다시 다듬을 수 있습니다.")
            txt = bb.export_text(B, parsed)
            c1, c2 = st.columns(2)
            with c1:
                st.download_button("정리본 (txt)", txt.encode("utf-8"), f"{work['title']}_AI숏폼정리본.txt", "text/plain")
            with c2:
                st.download_button("작품 정리 데이터 (json)", json.dumps({k: v for k, v in B.items() if not k.startswith("_")}, ensure_ascii=False, indent=1).encode("utf-8"),
                                   f"{work['title']}_bible.json", "application/json")
            st.text_area("미리보기", txt[:4000], height=300)

# ===== 02 캐스팅 =====
elif cur == "cast":
    chars_all, locs_all = chars_ranked(work), locs_ranked(work)
    a, b = stage_counts(work)["cast"]
    brief("cast", f"확정 {cast_split(work)}" + (" · 캐스팅 완료" if b and a >= b else ""))
    # 작품 정리가 바뀌어 이름이 달라진 확정 그림 (한세영 → 세영): 버튼 한 번으로 새 이름에 이어 붙인다
    _cast = work.get("cast", {})
    _ren = []
    for ch in (work.get("bible") or {}).get("characters", []):
        if _cast.get(ch["name"], {}).get("pick"):
            continue
        cand_ = [o for o in (ch.get("aliases") or []) if _cast.get(o, {}).get("pick")]
        if len(cand_) == 1:
            _ren.append((cand_[0], ch["name"]))
    if _ren:
        st.markdown(f"<div class='cut'><div class='h'>예전 이름으로 확정된 그림 {len(_ren)}명</div><div class='s'>작품 정리가 바뀌면서 이름이 달라졌습니다: "
                    + " · ".join(f"{o} → {n}" for o, n in _ren) + ". 새로 뽑지 않고 확정 그림을 그대로 이어 붙입니다.</div></div>", unsafe_allow_html=True)
        if st.button(f"① 확정 그림 이어 받기 ({len(_ren)}명)", type="primary", key="cast_carry"):
            import copy as _copy
            for o, n in _ren:
                _cast[n] = _copy.deepcopy(_cast[o])
            save(work)
            st.rerun()
    picks = [(f"01_CAST_FINAL/{c}_ref_{vw}.jpg", k) for c, v in work.get("cast", {}).items() for vw, k in sheet_of(v).items()] + \
            [(f"02_MAKEUP_COSTUME/{c}_{ln}_{vw}.jpg", k) for c, v in work.get("cast", {}).items()
             for ln, li in (v.get("looks") or {}).items() for vw, k in sheet_of(li).items()] + \
            [(f"04_PROP/{n}.jpg", v["pick"]) for n, v in work.get("props", {}).items() if v.get("pick")] + \
            [(f"03_LOCATION_MASTER/{lid}_{next((l['name'] for l in B['locations'] if l['id'] == lid), '')}_view_{vn}.jpg", vi["pick"])
             for lid, v in work.get("loc", {}).items() for vn, vi in (v.get("views") or {}).items() if vi.get("pick")] + \
            [(f"05_EMBLEM/{n}.jpg", k) for n, k in (work.get("emblems") or {}).items()] + \
            [(f"03_LOCATION_MASTER/{lid}_{next((l['name'] for l in B['locations'] if l['id'] == lid), '')}_master.jpg", v["pick"])
             for lid, v in work.get("loc", {}).items() if v.get("pick")]
    if picks:
        def _zip():
            import io, re, zipfile
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                for name, k in picks:
                    d = img_bytes(k)
                    if d:
                        z.writestr(re.sub(r'[\\:*?"<>|·]', "_", name).replace(" ", "_"), d)
            return buf.getvalue()
        st.download_button(f"확정 그림 {len(picks)}장 내려받기 (드라이브용 이름 정리, zip)", _zip, file_name=f"casting_{work['id']}.zip",
                           mime="application/zip", help="01_CAST_FINAL · 02_MAKEUP_COSTUME · 03_LOCATION_MASTER · 04_PROP · 05_EMBLEM 폴더로 나뉘고, 이름이 '인물_ref_front', '장소번호_장소_master' 로 정리됩니다. 압축을 풀어 드라이브 작업 폴더에 그대로 올리면 됩니다.")
    if work.get("design") and work["design"].get("states_v") != 1:   # 예전 설계: 메이크업만 다른 룩을 상태로 옮기고 그 룩·그림 삭제
        _fn = design.fold_existing(work, delete=store.delete)
        save(work)
        if _fn:
            st.success("룩 정리: " + " · ".join(n for n in _fn if "→" in n) + " (그림 삭제, 장면에는 상태로 들어갑니다)")
    if work.get("design"):                    # 캐스팅이 확정된 인물의 룩·소품·세트 드레싱을 조용히 등록 (컷은 건드리지 않음)
        if design.register(work, work["design"], cuts=False):
            save(work)
    def B_cast():
        """캐스팅 초안용 바이블: 의상 설계가 있으면 인물별 기본 룩을 함께 넘긴다."""
        bl = {c["who"]: design.look_note(c) for c in (work.get("design") or {}).get("costume", []) if c["look"] == "기본" and design.look_note(c)}
        return dict(B, _base_looks=bl) if bl else B
    t_design, t_char, t_loc, t_prop = st.tabs(["의상·분장·미술 설계", "인물", "장소 (마스터)", "소품"])
    stt = bb.stats(B, parsed)

    def gen_many(prompts, aspect, style="ref", refs=None):
        def one(p):
            try:
                if refs:
                    return imagegen.edit(KEYS["OPENAI_API_KEY"], p, refs, aspect, quality, style=style, model=KEYS.get("IMAGE_MODEL", ""))
                return imagegen.generate(KEYS["OPENAI_API_KEY"], p, aspect, quality, style=style)
            except Exception as ex:
                return ex
        with ThreadPoolExecutor(4) as ex:
            return list(ex.map(one, prompts))

    def asset_board(kind, key, label, info, aspect, n_cand):
        base = f"works/{work['id']}/{kind}/{slug(key)}"
        stored = info.get("prompt_en") or info.get("prompt") or info.get("image_prompt") or ""
        if not stored.strip() and (info.get("look_ko") or info.get("desc_ko")):
            st.markdown('<span class="tag todo">영어 지시문 없음</span> <span class="small">아래 버튼으로 이 칸만 다시 씁니다.</span>', unsafe_allow_html=True)
            if st.button("영어 지시문 쓰기 (Claude)", key=f"re_{kind}_{key}", disabled=not KEYS.get("ANTHROPIC_API_KEY")):
                with st.spinner("한국어 설명을 영어 지시문으로 옮기는 중…"):
                    stored = profiles.to_prompt(KEYS["ANTHROPIC_API_KEY"], kind, label, info, MODEL)
                if stored:
                    info["prompt_en"] = stored
                    save(work)
                    st.rerun()
        # 입력칸 이름에 저장된 지시문의 지문을 붙여, 저장값이 바뀌면 칸이 새로 그려지게 함 (빈 칸이 남는 문제 방지)
        import hashlib
        fp = hashlib.md5(stored.encode()).hexdigest()[:8]
        prompt = st.text_area("이미지 지시문 (영어, 확정형)", stored, key=f"p_{kind}_{key}_{fp}", height=110)
        bad = imagegen.banned_in(prompt)
        if bad:
            st.markdown(f'<span class="tag fix">금지어</span> {" · ".join(bad)}', unsafe_allow_html=True)
        if prompt != stored and prompt.strip():
            info["prompt_en"] = prompt
            save(work)
        c1, c2 = st.columns([1, 2])
        with c1:
            go = st.button(f"후보 {n_cand}장 만들기", key=f"g_{kind}_{key}", disabled=not (KEYS.get("OPENAI_API_KEY") and prompt and not bad))
        with c2:
            upf = st.file_uploader("직접 올리기", type=["png", "jpg", "jpeg", "webp"], key=f"u_{kind}_{key}", label_visibility="collapsed")
        if go:
            with st.status(f"{label} 후보 {n_cand}장 생성 중… (장당 30초~1분)") as s:
                g_prompt, g_refs, g_style = prompt, None, {"cast": "ref", "prop": "prop"}.get(kind, "location")
                if kind == "cast" and work.get("master_mode") and not info.get("_face") and "__" not in key and not info.get("extra"):
                    g_prompt = imagegen.master_prompt(prompt)          # 캐릭터 마스터: 기본복으로 몸과 얼굴만
                if kind == "cast" and info.get("_face"):            # 분장·의상(룩): 확정 얼굴을 기준 그림으로 넣고 머리·분장·옷만 바꾼다
                    g_prompt, g_refs, g_style = imagegen.LOOK_SAME + prompt, [("face.jpg", img_bytes(info["_face"]))], "sheet"
                    if info.get("_body"):                           # 마스터 전신도 함께: 옷을 바꿔도 체형은 그대로
                        g_prompt = imagegen.LOOK_BODY + g_prompt
                        g_refs.append(("body.jpg", img_bytes(info["_body"])))
                if kind == "loc" and info.get("dressing_en") and not info.get("_master") and info["dressing_en"] not in g_prompt:
                    g_prompt = g_prompt + " Set dressing: " + info["dressing_en"]   # 미술 설계의 세트 드레싱
                if kind == "loc" and info.get("_master"):           # 장소 시점: 마스터를 기준 그림으로 넣어 같은 방을 다른 쪽에서
                    g_prompt, g_refs = imagegen.LOC_VIEW + prompt, [("master.jpg", img_bytes(info["_master"]))]
                if kind == "loc" and info.get("_emblem"):          # 벽 엠블럼(회사 CI)을 기준 그림으로 넣어 마스터를 만든다
                    g_prompt = cutter.no_logo_words(prompt) + " " + cutter.EMBLEM_MASTER
                    g_refs = [("emblem.jpg", img_bytes(info["_emblem"]))]
                for r in gen_many([g_prompt] * n_cand, aspect, g_style, g_refs):
                    if isinstance(r, Exception):
                        st.error(str(r))
                        continue
                    k = f"{base}/cand_{uuid.uuid4().hex[:6]}.jpg"
                    store.put_bytes(k, r, "image/jpeg")
                    info.setdefault("cands", []).append(k)
                save(work)
                s.update(label=f"{label} 후보 생성 완료", state="complete")
        if upf is not None and not st.session_state.get(f"done_{upf.file_id}"):
            from io import BytesIO
            from PIL import Image
            im = Image.open(BytesIO(upf.getvalue())).convert("RGB")
            im.thumbnail((2048, 2048))
            buf = BytesIO()
            im.save(buf, "JPEG", quality=92)
            k = f"{base}/up_{uuid.uuid4().hex[:6]}.jpg"
            store.put_bytes(k, buf.getvalue(), "image/jpeg")
            info.setdefault("cands", []).append(k)
            if not info.get("pick"):                 # 직접 올린 그림은 확정이 없을 때 바로 확정 (ChatGPT에서 만든 주인공 등)
                info["pick"] = k
            st.session_state[f"done_{upf.file_id}"] = True
            save(work)
            st.rerun()
        cands = info.get("cands", [])
        if cands:
            cols = st.columns(4)
            for i, k in enumerate(reversed(cands[-8:])):
                with cols[i % 4]:
                    data = img_bytes(k)
                    if data:
                        st.image(data, width="stretch")
                    picked = info.get("pick") == k
                    if st.button("✓ 확정됨" if picked else "이걸로 확정", key=f"pk_{k}", type="primary" if picked else "secondary"):
                        info["pick"] = None if picked else k
                        save(work)
                        st.rerun()

    def sheet_board(c, info):
        """캐스팅 시트: 정면(확정) + 3/4 · 전신 · 뒷모습. 컷의 각도에 맞는 시트가 스틸의 기준 그림이 된다."""
        sh = sheet_of(info)
        stale = bool(info.get("views")) and info.get("views_of") != info["pick"]
        st.markdown(f"**캐스팅 시트** <span class='small'>정면을 바꾸면 시트를 다시 만들어야 합니다. 뒷모습 컷·측면 컷·전신 컷의 기준 그림으로 씁니다.</span>"
                    + (" <span class='tag fix'>정면이 바뀜 · 다시 만들기 필요</span>" if stale else ""), unsafe_allow_html=True)
        _master = work.get("master_mode") and "__" not in c and not info.get("extra")   # 캐릭터 마스터 시트 (룩·단역은 예전 방식)
        _gen = imagegen.MASTER_GEN if _master else imagegen.VIEWS
        need = [v for v in _gen if v not in sh]
        base = f"works/{work['id']}/cast/{slug(c)}"

        def make_views(views):
            front = img_bytes(info["pick"])
            desc = info.get("prompt_en", "")

            def one(v):
                try:
                    if _master:
                        return imagegen.edit(KEYS["OPENAI_API_KEY"], _gen[v][2].replace("{emo}", info.get("emo_en") or imagegen.EMO_DEFAULT)
                                             + " " + imagegen.master_prompt(desc), [("front.jpg", front)],
                                             _gen[v][1], quality, style="sheet", model=KEYS.get("IMAGE_MODEL", ""))
                    return imagegen.edit(KEYS["OPENAI_API_KEY"], imagegen.VIEWS[v][2] + " " + desc, [("front.jpg", front)],
                                         imagegen.VIEWS[v][1], quality, style="sheet", model=KEYS.get("IMAGE_MODEL", ""))
                except Exception as ex:
                    return ex
            with ThreadPoolExecutor(3) as ex:
                res = list(ex.map(one, views))
            if info.get("views_of") != info["pick"]:
                info["views"], info["views_of"] = {}, info["pick"]
            for v, r in zip(views, res):
                if isinstance(r, Exception):
                    st.error(f"{c} {_gen[v][0]}: {r}")
                    continue
                k = f"{base}/sheet_{v}_{uuid.uuid4().hex[:6]}.jpg"
                store.put_bytes(k, r, "image/jpeg")
                info["views"][v] = k
            save(work)

        if need and st.button(f"시트 {len(need)}장 만들기 ({', '.join(_gen[v][0] for v in need)})", key=f"sh_{c}",
                              type="primary", disabled=not KEYS.get("OPENAI_API_KEY")):
            with st.status(f"{c} 캐스팅 시트 {len(need)}장 생성 중… (1~2분)") as s:
                make_views(need)
                s.update(label="시트 생성 완료", state="complete")
            st.rerun()
        _slots = [("front", "정면 (확정)")] + [(k, imagegen.VIEWS[k][0]) for k in imagegen.VIEWS]
        if work.get("master_mode") and "__" not in c:     # 캐릭터 마스터: 헤드샷 칸 추가, 3/4 칸은 측면도 받음
            _slots = [("front", "상반신 정면 (확정)"), ("head", "헤드샷")] + [(k, "측면·3/4" if k == "side" else imagegen.VIEWS[k][0]) for k in imagegen.VIEWS] \
                + [("emo", "감정 클로즈업")]
        if _master:                                    # 감정 클로즈업: 표정을 지어도 얼굴이 무너지지 않는지 보는 칸 (스틸 기준 그림으로는 쓰지 않음)
            _emo = st.text_input("감정 클로즈업 표정 (영어, 확정형 한 줄)", value=info.get("emo_en") or imagegen.EMO_DEFAULT, key=f"emo_{c}",
                                 help="예: a cold sneer with one corner of the mouth raised, eyes narrowed. 이 표정에서도 정면과 같은 사람이어야 합격입니다.")
            if _emo.strip() and _emo.strip() != (info.get("emo_en") or imagegen.EMO_DEFAULT):
                info["emo_en"] = _emo.strip()
                save(work)
        cols = st.columns(len(_slots))
        for i, (v, lab) in enumerate(_slots):
            with cols[i]:
                st.caption(lab)
                if sh.get(v):
                    d = img_bytes(sh[v])
                    if d:
                        st.image(d, width="stretch")
                if v == "front":
                    continue
                if v in _gen and sh.get(v) and st.button("다시", key=f"shr_{c}_{v}", disabled=not KEYS.get("OPENAI_API_KEY")):
                    with st.spinner(f"{c} {lab} 다시 만드는 중…"):
                        make_views([v])
                    st.rerun()
                up = st.file_uploader("올리기", type=["png", "jpg", "jpeg", "webp"], key=f"shu_{c}_{v}", label_visibility="collapsed")
                if up is not None and not st.session_state.get(f"done_{up.file_id}"):
                    from io import BytesIO
                    from PIL import Image
                    im = Image.open(BytesIO(up.getvalue())).convert("RGB")
                    im.thumbnail((2048, 2048))
                    buf = BytesIO()
                    im.save(buf, "JPEG", quality=92)
                    k = f"{base}/sheet_{v}_up_{uuid.uuid4().hex[:6]}.jpg"
                    store.put_bytes(k, buf.getvalue(), "image/jpeg")
                    if info.get("views_of") != info["pick"]:
                        info["views"], info["views_of"] = {}, info["pick"]
                    info["views"][v] = k
                    st.session_state[f"done_{up.file_id}"] = True
                    save(work)
                    st.rerun()

    def master_upload(c, info):
        """캐릭터 마스터 세트(상반신·헤드샷·전신·측면·뒷모습)를 한 번에 올린다. 파일 이름으로 칸을 짐작하고, 칸은 바꿀 수 있다."""
        slots = [("front", "상반신 정면 (확정)"), ("head", "헤드샷"), ("full", "전신"), ("side", "측면·3/4"), ("back", "뒷모습"),
                 ("emo", "감정 클로즈업"), ("skip", "올리지 않음")]
        guess_rules = [("emo", r"감정|표정|emo"), ("head", r"헤드|head|얼굴|face|클로즈"), ("side", r"측면|옆|side|profile|3_?4"), ("back", r"뒷|back|rear"),
                       ("full", r"전신|full|body|몸"), ("front", r"상반신|정면|front|upper|bust")]
        with st.expander("마스터 세트 한 번에 올리기 (여러 장)", expanded=not info.get("pick")):
            ups = st.file_uploader("그림 여러 장을 한꺼번에 끌어다 놓으세요", type=["png", "jpg", "jpeg", "webp"],
                                   accept_multiple_files=True, key=f"mu_{c}_{info.get('mu_n', 0)}")
            if not ups:
                st.caption("파일 이름에 ‘상반신·헤드샷·전신·측면·뒷모습·감정’이 들어 있으면 칸을 자동으로 맞춥니다.")
                return
            from io import BytesIO
            from PIL import Image
            used, plan = set(), []
            for i, f in enumerate(ups):
                hit = [k for k, pat in guess_rules if re.search(pat, f.name, re.I)]
                g = next((k for k in hit if k not in used), "skip" if hit else None)   # 이름이 겹치면(헤드샷2) 올리지 않음
                if g is None:                          # 이름으로 모르면 비율로: 세로가 길면 전신, 아니면 상반신
                    im0 = Image.open(BytesIO(f.getvalue()))
                    g = next((k for k in (["full", "side", "back"] if im0.height > im0.width * 1.4 else ["front", "head"]) if k not in used), "skip")
                used.add(g)
                c1, c2 = st.columns([1, 3])
                with c1:
                    st.image(f.getvalue(), width="stretch")
                with c2:
                    sel = st.selectbox(f.name, [k for k, _ in slots], index=[k for k, _ in slots].index(g),
                                       format_func=dict(slots).get, key=f"mus_{c}_{i}_{f.file_id}")
                plan.append((f, sel))
            fronts = [f for f, k in plan if k == "front"]
            if len(fronts) > 1:
                st.warning("상반신 정면은 한 장만 고르세요.")
            elif not fronts and not info.get("pick"):
                st.warning("상반신 정면을 한 장 골라야 나머지 칸이 그 사람의 시트로 묶입니다.")
            elif st.button("이 칸들로 등록", type="primary", key=f"mug_{c}"):
                base = f"works/{work['id']}/cast/{slug(c)}"

                def jpg(f):
                    im = Image.open(BytesIO(f.getvalue())).convert("RGB")
                    im.thumbnail((2048, 2048))
                    buf = BytesIO()
                    im.save(buf, "JPEG", quality=92)
                    return buf.getvalue()
                for f in fronts:
                    k = f"{base}/up_{uuid.uuid4().hex[:6]}.jpg"
                    store.put_bytes(k, jpg(f), "image/jpeg")
                    info.setdefault("cands", []).append(k)
                    info["pick"] = k
                if info.get("views_of") != info["pick"]:
                    info["views"], info["views_of"] = {}, info["pick"]
                for f, v in plan:
                    if v in ("front", "skip"):
                        continue
                    k = f"{base}/sheet_{v}_up_{uuid.uuid4().hex[:6]}.jpg"
                    store.put_bytes(k, jpg(f), "image/jpeg")
                    info["views"][v] = k
                info["mu_n"] = info.get("mu_n", 0) + 1        # 올리기 칸 비우기
                save(work)
                st.rerun()

    def looks_board(c, info):
        """분장·의상 (Make-up & Costume): 인물마다 머리·분장·옷 묶음(룩)을 여러 개 고정해 둔다.
        '기본'은 위에서 확정한 캐스팅 그림의 차림. 콘티가 장면마다 룩 하나를 고르고, 그 룩의 그림이 컷의 기준 그림이 된다."""
        looks = info.setdefault("looks", {})
        st.markdown(f"**분장·의상 (Make-up & Costume)** <span class='small'>기본 = 위 확정 그림의 차림 · 추가 룩 {len(looks)}개. "
                    "집·출근·환자복처럼 장면에 따라 바뀌는 차림을 등록합니다. 주연 3~4개, 조연 1~2개가 적당합니다.</span>", unsafe_allow_html=True)
        l1, l2, l3 = st.columns([1, 3, 1])
        with l1:
            ln = st.text_input("룩 이름", placeholder="집", key=f"lk_name_{c}")
        with l2:
            lm = st.text_input("머리·분장·의상 메모 (한국어)", placeholder="머리를 풀고 화장기 없는 얼굴, 아이보리 맨투맨, 회색 트레이닝 바지, 맨발", key=f"lk_note_{c}")
        with l3:
            st.write("")
            if st.button("룩 추가", key=f"lk_add_{c}", disabled=not (ln.strip() and ln.strip() != "기본" and KEYS.get("ANTHROPIC_API_KEY"))) \
                    and ln.strip() not in looks:
                with st.spinner("분장·의상 설명을 쓰는 중…"):
                    d = cutter.look_desc(KEYS["ANTHROPIC_API_KEY"], c, ln.strip(), lm.strip(), info.get("prompt_en", ""), MODEL)
                looks[ln.strip()] = {"prompt_en": d, "note": lm.strip()}
                save(work)
                st.rerun()
        def _seg(t, k):
            m = re.search(rf"{k}:(.*?)(?:Make-up:|Clothing:|Hair:|$)", t or "", re.S)
            return re.sub(r"\s+", " ", m.group(1)).strip().lower() if m else ""
        _base = looks.get(info.get("default_look") or "", {}).get("prompt_en", "")
        for name in list(looks):
            li = looks[name]
            state = "그림 확정" if li.get("pick") else "그림 없음 · 글 설명으로만 들어감"
            if _base and name != info.get("default_look") and _seg(li.get("prompt_en"), "Hair") == _seg(_base, "Hair") \
                    and _seg(li.get("prompt_en"), "Clothing") == _seg(_base, "Clothing"):
                st.caption(f"‘{name}’은 기본 룩과 옷·머리가 같고 메이크업만 다릅니다. 설계를 다시 하면 ‘상태’로 옮겨집니다. 그림이 필요 없으면 이 룩을 삭제하세요.")
            st.markdown(f"<div class='cut'><div class='h'>{c} · {name} <span class='tag {'ok' if li.get('pick') else 'todo'}'>{state}</span></div>"
                        f"<div class='s'>{li.get('note', '')}</div></div>", unsafe_allow_html=True)
            if st.toggle("이 룩 열기", key=f"lk_open_{c}_{name}", value=not li.get("pick")):
                li["_face"] = info["pick"]
                _full = sheet_of(info).get("full")
                if _full:
                    li["_body"] = _full
                asset_board("cast", f"{c}__{name}", f"{c} · {name}", li, "3:4", 2)
                li.pop("_face", None)
                li.pop("_body", None)
                if li.get("pick"):
                    sheet_board(f"{c}__{name}", li)
                if st.button("이 룩 삭제", key=f"lk_del_{c}_{name}"):
                    looks.pop(name)
                    save(work)
                    st.rerun()

    with t_design:
        st.markdown("<div class='small'>프리프로덕션: 대본 전체를 한 번 읽고 <b>의상</b>(인물마다 룩과 입는 장면), <b>헤어메이크업</b>(머리·분장, 화가 흐르며 바뀌는 얼굴), "
                    "<b>미술</b>(장소마다 놓인 물건, 이야기 소품과 그 변화)을 정합니다. 결과는 아래 인물·장소·소품 탭과 03 콘티에 그대로 들어갑니다. "
                    "같은 이야기 날(D-숫자)은 같은 옷입니다. 대본 문장은 고치지 않습니다.</div>", unsafe_allow_html=True)
        DZ = work.get("design")
        if st.button("AI로 의상·분장·미술 설계 (Claude)" if not DZ else "설계 다시 하기 (Claude)", type="primary" if not DZ else "secondary",
                     disabled=not KEYS.get("ANTHROPIC_API_KEY"), key="design_go"):
            with st.status("의상 팀장이 대본 전체를 분석하고, 미술 감독이 세트·소품을 정하는 중… (5~8분, 창을 닫지 마세요)"):
                _old_conf = (work.get("design") or {}).get("confirmed") or []
                DZ = design.build(KEYS["ANTHROPIC_API_KEY"], parsed, B, work.get("cast"), MODEL)
                DZ["confirmed"] = _old_conf            # 다시 설계해도 감독님이 확인한 추론 룩은 유지
            work["design"] = DZ
            _dn = design.register(work, DZ)
            save(work)
            st.session_state["design_notes"] = _dn
            st.rerun()
        if st.session_state.get("design_notes"):
            _dn = st.session_state.pop("design_notes")
            st.success(f"설계를 등록했습니다 · {len(_dn)}건: " + " · ".join(_dn[:12]) + (" …" if len(_dn) > 12 else ""))
        if DZ:
            _ln = {l["id"]: l["name"] for l in B["locations"]}
            st.markdown("#### 의상 팀장 · 대본 분석")
            if DZ.get("season_ko"):
                st.markdown(f"**계절** · {DZ['season_ko']}")
            for an in DZ.get("analysis", []):
                with st.expander(f"{an['who']} · {an['concept_ko'][:60]}", expanded=False):
                    st.markdown(f"- **처지·위계**: {an['status_ko']}\n- **변화(아크)**: {an['arc_ko']}\n"
                                f"- **색**: {' · '.join(an['palette'])}　**실루엣·소재**: {an['silhouette_ko']}\n- **다른 인물과 구별**: {an['contrast_ko']}")
                    stg = [x for x in DZ.get("stages", []) if x["who"] == an["who"]]
                    if stg:
                        st.markdown("**단계**  " + "  →  ".join(f"EP{x['eps']} {x['concept_ko']}" for x in stg))
                    if an["clues"]:
                        st.markdown("**대본 속 단서**")
                        st.dataframe([{"화": c["ep"], "대본": c["text"]} for c in an["clues"]], hide_index=True, width="stretch")
            if DZ.get("change_signals"):
                with st.expander(f"룩이 바뀌는 신호 · {len(DZ['change_signals'])}건 (확정 / 추론 / 유지)"):
                    st.dataframe([{"장면": x["scene"], "인물": x["who"], "신호": x["signal"], "판정": x["verdict"], "대본": x["evidence"], "메모": x["note_ko"]}
                                  for x in DZ["change_signals"]], hide_index=True, width="stretch")
            st.markdown("#### 룩북 · 의상 플롯")
            st.markdown("<div class='small'>룩 = 인물 + 의상(W) + 헤어(H) + 메이크업(M) + 몸 소품(P). <b>확정</b> 룩은 바로 등록되고, "
                        "<b>추론</b> 룩(장소·행동으로 짐작한 변화)은 아래에서 확인해야 등록됩니다. ● = 반전 화 첫 3초에 보여야 하는 훅 룩.</div>",
                        unsafe_allow_html=True)
            _conf = set(DZ.get("confirmed") or [])
            for who in [c["name"] for c in B["characters"]]:
                rows = [c for c in DZ["costume"] if c["who"] == who]
                if not rows:
                    continue
                st.markdown(f"**{who}** <span class='small'>룩 {len(rows)}개" + ("" if who in work.get("cast", {}) else " · 캐스팅 후 인물 탭에 등록됩니다") + "</span>",
                            unsafe_allow_html=True)
                st.dataframe([{"룩": f"{c.get('id', '')} {c['look']}".strip() + (" ●" if c.get("hook") else ""),
                               "판정": c.get("verdict", "확정") + (" · 확인함" if c.get("verdict") == "추론" and design.look_usable(c, DZ) else ""),
                               "D-날": c.get("days", ""), "근거": c.get("reason_ko", ""), "의상": c["costume_ko"], "헤어": c["hair_ko"],
                               "메이크업": c["makeup_ko"], "몸 소품": c.get("worn_ko", ""),
                               "필터": c.get("filter", "보통") + (f" → {c.get('filter_alt_ko', '')}" if c.get("filter") == "높음" else ""),
                               "장면": "나머지 전부" if c["look"] == "기본" else f"{len(c['scenes'])}개 · " + ", ".join(c["scenes"][:8]) + (" …" if len(c["scenes"]) > 8 else "")}
                              for c in rows], hide_index=True, width="stretch")
                for c in [c for c in rows if c.get("verdict") == "추론"]:
                    key_ = c.get("id") or c["look"]
                    ok_ = st.checkbox(f"{who} · {c['look']} 적용 (추론: {c.get('reason_ko', '')[:50]})", value=key_ in _conf, key=f"dz_cf_{who}_{key_}")
                    if ok_ != (key_ in _conf):
                        (_conf.add if ok_ else _conf.discard)(key_)
                        DZ["confirmed"] = sorted(_conf)
                        if ok_:
                            _dn = design.register(work, DZ)
                        else:                          # 확인을 풀면 그 룩이 들어간 컷을 기본으로 되돌림
                            work.get("cast", {}).get(who, {}).get("looks", {}).pop(c["look"], None)
                            _dn = design.apply_scene_looks(work, DZ)
                        save(work)
                        st.session_state["design_notes"] = _dn
                        st.rerun()
            for wmsg in design.look_count_warnings(DZ, parsed):
                st.warning(wmsg)
            if DZ.get("hmu_progress"):
                st.markdown("**헤어메이크업 진행표** <span class='small'>화가 흐르며 바뀌는 얼굴·머리</span>", unsafe_allow_html=True)
                st.dataframe([{"인물": h["who"], "화": h["eps"], "얼굴·머리": h["note_ko"]} for h in DZ["hmu_progress"]], hide_index=True, width="stretch")
            if DZ.get("states"):
                st.markdown("**상태 (룩 위에 얹는 흔적)** <span class='small'>옷·머리는 그 장면의 룩 그대로, 얼굴·몸 흔적만 더합니다. 룩 그림을 따로 만들지 않습니다.</span>",
                            unsafe_allow_html=True)
                st.dataframe([{"인물": x["who"], "상태": x["name"], "흔적": x["makeup_ko"], "장면": ", ".join(x["scenes"][:10]) + (" …" if len(x["scenes"]) > 10 else "")}
                              for x in DZ["states"]], hide_index=True, width="stretch")
            if DZ.get("continuity"):
                st.markdown("**의상 연속성 메모**", unsafe_allow_html=True)
                st.dataframe([{"인물": x["who"], "물건": x["item"], "화": x["eps"], "메모": x["note_ko"]} for x in DZ["continuity"]], hide_index=True, width="stretch")
            if DZ.get("extras"):
                st.markdown("**단역 의상**", unsafe_allow_html=True)
                st.dataframe([{"인물": x["who"], "화": x["eps"], "의상": x["costume_ko"]} for x in DZ["extras"]], hide_index=True, width="stretch")
            st.markdown("#### 미술")
            if DZ.get("sets"):
                st.markdown("**세트 드레싱** <span class='small'>장소 마스터 그림에 들어갑니다</span>", unsafe_allow_html=True)
                st.dataframe([{"장소": f"{s['loc']} {_ln.get(s['loc'], '')}", "놓여 있는 것": s["dressing_ko"], "화마다 바뀌는 것": s["continuity_ko"]}
                              for s in DZ["sets"]], hide_index=True, width="stretch")
            if DZ.get("props"):
                st.markdown("**이야기 소품** <span class='small'>소품 탭에 등록되어 콘티·스틸에 같은 설명으로 들어갑니다</span>", unsafe_allow_html=True)
                st.dataframe([{"소품": p["name"], "종류": "장소" if p["kind"] == "set" else "손", "장소": _ln.get(p["loc"], ""), "나오는 화": p["eps"],
                               "설명": p["note_ko"], "흐름": p["continuity_ko"]} for p in DZ["props"]], hide_index=True, width="stretch")
            _sh = design.sheets(DZ, parsed, B)
            st.markdown("#### 프리프로덕션 출력물")
            with st.expander(f"생성 블록 · 룩 {len(_sh['blocks'])}개 (같은 룩끼리 묶어 기준 그림·스틸을 만듭니다)"):
                st.dataframe(_sh["blocks"], hide_index=True, width="stretch")
            _q = lambda x: '"' + str(x).replace('"', "'") + '"'
            _bd = [",".join(_q(k) for k in _sh["breakdown"][0])] + [",".join(_q(v) for v in r.values()) for r in _sh["breakdown"]] if _sh["breakdown"] else []
            _ct = [",".join(map(_q, ["인물", "항목"] + _sh["cont_cols"]))] + \
                  [",".join(map(_q, [w, it] + [cells.get(k, "") for k in _sh["cont_cols"]])) for (w, it), cells in sorted(_sh["continuity"].items())]
            d1, d2 = st.columns(2)
            with d1:
                st.download_button("브레이크다운 시트 (장면별, CSV)", "\n".join(_bd).encode("utf-8-sig"),
                                   file_name=f"{work.get('title', 'work')[:20]}_브레이크다운.csv", mime="text/csv", key="dz_bd", width="stretch")
            with d2:
                st.download_button("연속성 표 (항목 × 장면, CSV)", "\n".join(_ct).encode("utf-8-sig"),
                                   file_name=f"{work.get('title', 'work')[:20]}_연속성표.csv", mime="text/csv", key="dz_ct", width="stretch")
            _csv = ["구분,인물/장소,이름,언제/화,의상/설명,헤어,메이크업,장면/흐름"]
            q = lambda x: '"' + str(x).replace('"', "'") + '"'
            _csv += [",".join(map(q, ["의상", c["who"], c["look"], c["when_ko"], c["costume_ko"], c["hair_ko"], c["makeup_ko"],
                                      "나머지 전부" if c["look"] == "기본" else " ".join(c["scenes"])])) for c in DZ["costume"]]
            _csv += [",".join(map(q, ["헤어메이크업", h["who"], "", h["eps"], h["note_ko"], "", "", ""])) for h in DZ.get("hmu_progress", [])]
            _csv += [",".join(map(q, ["세트", _ln.get(s["loc"], s["loc"]), "", "", s["dressing_ko"], "", "", s["continuity_ko"]])) for s in DZ.get("sets", [])]
            _csv += [",".join(map(q, ["소품", _ln.get(p["loc"], ""), p["name"], p["eps"], p["note_ko"], "", "", p["continuity_ko"]])) for p in DZ.get("props", [])]
            st.download_button("룩북·소품표 (CSV, 엑셀에서 열림)", "\n".join(_csv).encode("utf-8-sig"),
                               file_name=f"{work.get('title', 'work')[:20]}_의상분장미술.csv", mime="text/csv", key="design_csv")

    with t_char:
        if not work.get("design"):
            st.info("순서: 먼저 ‘의상·분장·미술 설계’ 탭에서 설계를 하면, 아래 인물 지시문이 그 설계의 기본 룩 차림으로 써집니다. "
                    "주인공은 ChatGPT에서 직접 만들어 올려도 됩니다(각 인물 칸의 ‘ChatGPT에서 직접 만들기’).")
        _lead_opts = [c["name"] for c in B["characters"]]
        _lead_now = chars_all[0] if chars_all else ""
        _lead = st.selectbox("주인공", _lead_opts, index=_lead_opts.index(_lead_now) if _lead_now in _lead_opts else 0, key="lead_pick",
                             help="주인공이 맨 위에 옵니다. 작품 정리가 주인공을 잘못 잡았을 때만 바꾸면 됩니다.")
        if work.get("lead") and work["lead"] not in _lead_opts:   # 원고가 바뀌어 사라진 인물이 주인공으로 남아 있으면 지움
            work.pop("lead")
            save(work)
            st.rerun()
        if _lead != work.get("lead") and _lead != _lead_now:
            work["lead"] = _lead
            save(work)
            st.rerun()
        if "master_mode" not in work:                # 새 작품은 캐릭터 마스터(기본복) 방식, 이미 확정한 작품은 예전 방식
            work["master_mode"] = not any(v.get("pick") for v in work.get("cast", {}).values())
            save(work)
        _mm = st.toggle("캐릭터 마스터 방식 (기본복 마스터 + 화마다 룩)", value=work["master_mode"], key="master_mode_t",
                        help="인물 기준 그림은 몸과 얼굴만 고정(기본복: 민소매·반바지)하고, 평소 차림을 포함한 모든 옷은 의상 설계의 룩으로 입힙니다.")
        if _mm != work["master_mode"]:
            work["master_mode"] = _mm
            if work.get("design"):
                design.register(work, work["design"], cuts=False)
            save(work)
            st.rerun()
        _others = [w for w in store.works() if w.get("id") != work["id"]]
        if _others:
            with st.expander("다른 작품에서 배우 가져오기", expanded=not any(v.get("pick") for v in work.get("cast", {}).values())):
                st.markdown("<div class='small'>예전 작품에서 확정한 얼굴(정면)과 캐스팅 시트(헤드샷·전신·측면·뒷모습), 영어 지시문을 그대로 가져옵니다. "
                            "그림은 이 작품 폴더로 복사하므로 예전 작품을 지워도 남습니다. 룩(의상)은 가져오지 않습니다. 의상은 이 작품의 의상 설계로 새로 입힙니다.</div>",
                            unsafe_allow_html=True)
                _src_id = st.selectbox("가져올 작품", [w["id"] for w in _others],
                                       format_func=lambda i: next(f"{w.get('title', '')}  ·  {i}" for w in _others if w["id"] == i), key="imp_src")
                _src = store.load_work(_src_id) or {}
                _picked = {n: v for n, v in (_src.get("cast") or {}).items() if v.get("pick") and "__" not in n}
                if not _picked:
                    st.caption("이 작품에는 확정한 배우가 없습니다.")
                else:
                    _alias = {a.replace(" ", ""): r["name"] for r in B["characters"] for a in [r["name"]] + r.get("aliases", [])}
                    _targets = ["가져오지 않음"] + [r["name"] for r in B["characters"]]
                    _plan = []
                    for _n, _v in _picked.items():
                        _g = _alias.get(_n.replace(" ", ""))
                        if not _g:
                            _g = next((r["name"] for r in B["characters"] if _n in r["name"] or r["name"] in _n), "가져오지 않음")
                        _c1, _c2 = st.columns([1, 3])
                        with _c1:
                            _d = img_bytes(_v["pick"])
                            if _d:
                                st.image(_d, width="stretch")
                        with _c2:
                            _t = st.selectbox(f"{_n} → 이 작품의", _targets, index=_targets.index(_g) if _g in _targets else 0,
                                              key=f"imp_{_src_id}_{_n}")
                            if _t != "가져오지 않음" and work.get("cast", {}).get(_t, {}).get("pick"):
                                st.caption(f"{_t}은(는) 이미 확정된 얼굴이 있습니다. 가져오면 바뀝니다.")
                        _plan.append((_n, _v, _t))
                    _go = [(n, v, t) for n, v, t in _plan if t != "가져오지 않음"]
                    _dup = {t for _, _, t in _go if [x[2] for x in _go].count(t) > 1}
                    if _dup:
                        st.warning(f"한 인물에 배우가 두 명 연결되어 있습니다: {', '.join(_dup)}")
                    elif _go and st.button(f"배우 {len(_go)}명 가져오기", type="primary", key="imp_go"):
                        with st.spinner("그림을 이 작품 폴더로 복사하는 중…"):
                            for _n, _v, _t in _go:
                                _base = f"works/{work['id']}/cast/{slug(_t)}"

                                def _cp(k, tag):
                                    _b = store.get_bytes(k) if k else None
                                    if not _b:
                                        return None
                                    _nk = f"{_base}/{tag}_imp_{uuid.uuid4().hex[:6]}.jpg"
                                    store.put_bytes(_nk, _b, "image/jpeg")
                                    return _nk
                                _ci = work.setdefault("cast", {}).setdefault(_t, {})
                                _pk = _cp(_v["pick"], "up")
                                if not _pk:
                                    st.error(f"{_n}: 정면 그림을 찾지 못했습니다.")
                                    continue
                                _ci["pick"] = _pk
                                _ci.setdefault("cands", []).append(_pk)
                                _vw = {}
                                if _v.get("views_of") == _v["pick"]:
                                    for _sv, _sk in (_v.get("views") or {}).items():
                                        _nk = _cp(_sk, f"sheet_{_sv}")
                                        if _nk:
                                            _vw[_sv] = _nk
                                _ci["views"], _ci["views_of"] = _vw, _pk
                                for _f in ("prompt_en", "age", "look_ko", "outfit_ko", "sex"):
                                    if _v.get(_f):
                                        _ci[_f] = _v[_f]
                                _ci["imported_from"] = f"{_src_id}:{_n}"
                                st.session_state.pop(f"p_cast_{_t}", None)
                            save(work)
                        st.rerun()
        main_n = st.slider("기준 이미지를 만들 인물 수 (주인공부터)", 1, max(1, len(chars_all)), min(work.get("main_n", 6), max(1, len(chars_all))))
        if main_n != work.get("main_n"):
            work["main_n"] = main_n
            save(work)
        chars = chars_all[:main_n]
        _roles = {r["name"]: r for r in B["characters"]}
        for _nm, _r in _roles.items():                 # 단역(경찰·교도관 등)은 마스터 기본복이 아니라 제 옷 그대로 캐스팅
            _ci = work.setdefault("cast", {}).setdefault(_nm, {})
            if is_extra(_r) and not _ci.get("extra"):
                _ci["extra"] = True
                save(work)
            elif not is_extra(_r) and _ci.get("extra") and not _ci.get("pick"):   # 예전 규칙이 주연(박 형사·강도윤)을 단역으로 잘못 찍은 것 되돌림
                _ci.pop("extra", None)
                if _ci.get("prompt_en", "").startswith("A Korean adult man in his thirties with an ordinary natural face, a supporting extra."):
                    _ci.pop("prompt_en", None)
                    st.session_state.pop(f"p_cast_{_nm}", None)
                save(work)
        for _x in (work.get("design") or {}).get("extras", []):      # 단역: 의상 설계의 단역 의상으로 지시문을 바로 채움
            _nm = _x.get("who")
            if _nm in _roles and is_extra(_roles[_nm]) and _x.get("desc_en") and not work.get("cast", {}).get(_nm, {}).get("prompt_en"):
                _ci = work.setdefault("cast", {}).setdefault(_nm, {})
                _ci["prompt_en"] = imagegen.clean_banned("A Korean adult man in his thirties with an ordinary natural face, a supporting extra. "
                                                         + _x["desc_en"])
                _ci["extra"] = True
                st.session_state.pop(f"p_cast_{_nm}", None)
                save(work)
        need = [c for c in chars if not work.get("cast", {}).get(c, {}).get("prompt_en")]
        if need and st.button(f"프로필 초안 만들기 ({len(need)}명, Claude)", disabled=not KEYS.get("ANTHROPIC_API_KEY")):
            with st.spinner("대본에서 나이·직업·처지를 읽는 중…"):
                d = profiles.draft(KEYS["ANTHROPIC_API_KEY"], parsed, need, {}, MODEL, B_cast())
            alias = {a.replace(" ", ""): r["name"] for r in B["characters"] for a in [r["name"]] + r.get("aliases", [])}
            for c in d.get("characters", []):
                nm = alias.get(str(c.get("name", "")).replace(" ", ""), c.get("name"))   # '세영' → '한세영'
                if nm in chars:
                    c["name"] = nm
                    if c.get("prompt_en"):
                        c["prompt_en"] = imagegen.clean_banned(c["prompt_en"])
                    work.setdefault("cast", {}).setdefault(nm, {}).update(c)
                    st.session_state.pop(f"p_cast_{nm}", None)   # 비어 있던 입력칸 기억을 지워야 새 지시문이 보임
            save(work)
            _miss = [c for c in need if not work.get("cast", {}).get(c, {}).get("prompt_en")]
            if _miss:                                  # 초안이 빠뜨린 인물(단역 등)은 한 명씩 다시 요청
                for _c in _miss:
                    _d1 = profiles.draft(KEYS["ANTHROPIC_API_KEY"], parsed, [_c], {}, MODEL, B_cast())
                    _got = next((x for x in _d1.get("characters", []) if x.get("prompt_en")), None)
                    if _got:
                        _got["name"] = _c
                        _got["prompt_en"] = imagegen.clean_banned(_got["prompt_en"])
                        work.setdefault("cast", {}).setdefault(_c, {}).update(_got)
                        st.session_state.pop(f"p_cast_{_c}", None)
                save(work)
            st.rerun()
        roles = {c["name"]: c for c in B["characters"]}
        for c in chars:
            info = work.setdefault("cast", {}).setdefault(c, {})
            with st.expander(f"{'✓ ' if info.get('pick') else ''}{c} · 대사 {stt['lines'].get(c, 0)}줄 · {roles.get(c, {}).get('role', '')[:40]}", expanded=not info.get("pick")):
                if info.get("design_base"):
                    st.markdown(f"<div class='small'>설계의 기본 룩: {info['design_base']}</div>", unsafe_allow_html=True)
                if info.get("look_ko") or info.get("outfit_ko"):
                    st.markdown(f"<div class='small'>{info.get('age','')} · 외모: {info.get('look_ko','')}<br>의상: {info.get('outfit_ko','')}</div>", unsafe_allow_html=True)
                if info.get("look_ko") and st.button("외모 다시 잡기 (Claude)", key=f"rd_{c}", disabled=not KEYS.get("ANTHROPIC_API_KEY"),
                                                    help="주연급 외모 기준으로 이 인물의 외모·의상·영어 지시문을 새로 씁니다."):
                    with st.spinner(f"{c} 외모를 다시 잡는 중…"):
                        d = profiles.draft(KEYS["ANTHROPIC_API_KEY"], parsed, [c], {}, MODEL, B_cast())
                    got = next((x for x in d.get("characters", []) if x.get("prompt_en")), None)
                    if got:
                        got["name"] = c
                        got["prompt_en"] = imagegen.clean_banned(got["prompt_en"])
                        info.update(got)
                        save(work)
                        st.rerun()
                    st.error("다시 잡기에 실패했습니다. 한 번 더 눌러 주세요.")
                if not info.get("pick"):
                    if not info.get("prompt_en"):
                        st.warning("이미지 지시문이 비어 있어 ‘후보 만들기’가 꺼져 있습니다. 위의 ‘프로필 초안 만들기’를 누르거나, ChatGPT에서 만든 그림을 바로 올리세요.")
                    elif imagegen.banned_in(info["prompt_en"]):
                        st.warning("지시문에 금지어가 있어 ‘후보 만들기’가 꺼져 있습니다. 아래 지시문에서 그 낱말을 지우면 켜집니다.")
                with st.expander("ChatGPT에서 직접 만들기 (토큰 절약) · 붙여 넣을 지시문", expanded=False):
                    st.markdown("<div class='small'>① 정면 지시문을 ChatGPT에 붙여 넣어 만들고, 마음에 드는 1장을 아래 ‘직접 올리기’에 올리면 바로 확정됩니다. "
                                "② 시트(3/4·전신·뒷모습)도 ChatGPT에서 만들려면, 정면 그림을 첨부하고 각 지시문을 붙여 넣은 뒤 캐스팅 시트 칸에 올리세요."
                                + ("" if info.get("design_base") else " 의상 설계를 먼저 하면 옷이 설계의 기본 룩으로 들어갑니다.") + "</div>", unsafe_allow_html=True)
                    _pe = info.get("prompt_en") or ""
                    if work.get("master_mode") and _pe and not info.get("extra"):
                        _sex = "m" if re.search(r"\b(man|male|boy|gentleman)\b", _pe, re.I) and not re.search(r"\b(woman|female|girl)\b", _pe, re.I) else "f"
                        _mp = _pe + f" Wardrobe for this character master: {imagegen.MASTER_WEAR[_sex]}, replacing any clothing described above. No accessories."
                        st.markdown("<div class='small'>캐릭터 마스터: 몸과 얼굴만 고정하는 기본복 그림입니다. 아래 6장을 만들어 ‘마스터 세트 한 번에 올리기’에 함께 올리세요. "
                                    "감정 클로즈업은 표정을 지어도 같은 얼굴인지 보는 검수용입니다. 옷은 의상 설계의 룩으로 화마다 입힙니다.</div>", unsafe_allow_html=True)
                        for slot, lab, asp, txt in imagegen.MASTER_VIEWS:
                            txt = txt.replace("{emo}", info.get("emo_en") or imagegen.EMO_DEFAULT)
                            st.markdown(f"**{lab} ({asp})**" + ("" if slot == "front" else " · 상반신 정면 그림을 첨부하고"))
                            if slot == "front":
                                st.code(imagegen.clean_banned(imagegen.chatgpt_prompt(_mp + " " + txt, "ref", asp)), language=None, wrap_lines=True)
                            else:
                                st.code(f"Using the attached image as the same person (identical face, hair, body and clothing), create one photorealistic image, "
                                        f"vertical {asp} aspect ratio, plain warm beige seamless studio background. " + txt, language=None, wrap_lines=True)
                        _pe = ""
                    if info.get("design_base") and info.get("design_base") not in _pe:
                        _base_en = next((x.get("desc_en", "") for x in (work.get("design") or {}).get("costume", [])
                                         if x["who"] == c and x["look"] == "기본" and x.get("desc_en")), "")
                        if _base_en:
                            _pe = (_pe + " Wardrobe for this portrait — " + _base_en).strip()
                    if _pe and not work.get("master_mode"):
                        st.markdown("**정면 (3:4)**")
                        st.code(imagegen.clean_banned(imagegen.chatgpt_prompt(_pe, "ref", "3:4")), language=None, wrap_lines=True)
                        for v, (lab, asp, txt) in imagegen.VIEWS.items():
                            st.markdown(f"**{lab} ({asp})** · 정면 그림을 첨부하고")
                            st.code(f"Using the attached image, create one photorealistic image, vertical {asp} aspect ratio. " + txt,
                                    language=None, wrap_lines=True)
                    elif not info.get("prompt_en"):
                        st.caption("지시문이 아직 없습니다. ‘프로필 초안 만들기’를 먼저 누르세요.")
                master_upload(c, info)
                asset_board("cast", c, c, info, "3:4", 4)
                if info.get("pick"):
                    sheet_board(c, info)
                    looks_board(c, info)

    with t_loc:
        loc_n = st.slider("마스터를 만들 장소 수 (장면 많은 순)", 1, max(1, len(locs_all)), min(work.get("loc_n", 8), max(1, len(locs_all))))
        if loc_n != work.get("loc_n"):
            work["loc_n"] = loc_n
            save(work)
        rest = [l for l in locs_all[loc_n:]]
        if "loc_extra_ms" not in st.session_state:
            st.session_state["loc_extra_ms"] = [i for i in work.get("loc_extra", []) if i in {l["id"] for l in rest}]
        extra = st.multiselect("장소 따로 추가 (장면이 적어도 마스터가 필요한 곳)", [l["id"] for l in rest], key="loc_extra_ms",
                               format_func=lambda i: f'{i} {next(l["name"] for l in locs_all if l["id"] == i)} · 장면 {stt["loc"].get(i, 0)}개',
                               placeholder="예: 1화의 회사 소회의실")
        if extra != work.get("loc_extra", []):
            work["loc_extra"] = extra
            save(work)
        locs = cast_locs(work)
        need = [l for l in locs if not work.get("loc", {}).get(l["id"], {}).get("prompt_en")]
        if need and st.button(f"장소 지시문 초안 ({len(need)}곳, Claude)", disabled=not KEYS.get("ANTHROPIC_API_KEY")):
            with st.spinner("장면 머리에서 공간을 읽는 중…"):
                slugs = {f'{l["id"]} {l["name"]}': [f"EP{e['ep']} {s['slug']}" for e in parsed["episodes"] for s in e["scenes"]
                                     if B["scene_loc"].get(f"{e['ep']}-{s['no']}") == l["id"]][:5] for l in need}
                d = profiles.draft(KEYS["ANTHROPIC_API_KEY"], parsed, [], slugs, MODEL, B)
            got = [x for x in d.get("locations", []) if isinstance(x, dict) and x.get("prompt_en")]

            def match(x, i):
                """돌아온 이름 → 장소 id: id 가 들어 있으면 id, 이름이 겹치면 이름, 아니면 순서대로."""
                nm = str(x.get("name", "")) + " " + str(x.get("id", ""))
                for l in need:
                    if l["id"] in nm:
                        return l["id"]
                for l in need:
                    a, b = l["name"].replace(" ", ""), nm.replace(" ", "")
                    if a in b or (b.strip() and b.strip() in a):
                        return l["id"]
                return need[i]["id"] if i < len(need) and len(got) == len(need) else None
            for i, x in enumerate(got):
                lid = match(x, i)
                if lid:
                    work.setdefault("loc", {}).setdefault(lid, {}).update({k: v for k, v in x.items() if k != "name"})
            if not got:
                st.error("지시문을 받지 못했습니다. 한 번 더 누르거나 장소마다 '영어 지시문 쓰기'를 쓰세요.")
            save(work)
            st.rerun()
        with st.expander(f"벽 엠블럼 (회사 CI) 보관함 · {len(emblem_list(work))}개"):
            st.markdown("<div class='small'>글자 없는 도형 엠블럼 그림을 올려 두면 장소마다 골라 쓸 수 있습니다. 회사 이름 글자는 그림에 넣지 않고 편집 자막으로 넣습니다.</div>", unsafe_allow_html=True)
            ecols = st.columns(6)
            for i, (k, nm_) in enumerate(emblem_list(work).items()):
                with ecols[i % 6]:
                    st.image(img_bytes(k), caption=nm_, width="stretch")
            en = st.text_input("엠블럼 이름", placeholder="서경F&B CI", key="em_new_name")
            eu = st.file_uploader("엠블럼 그림 올리기", type=["png", "jpg", "jpeg", "webp"], key="em_new_file")
            if eu is not None and en.strip() and not st.session_state.get(f"done_{eu.file_id}"):
                from io import BytesIO
                from PIL import Image
                im = Image.open(BytesIO(eu.getvalue())).convert("RGBA")
                bg = Image.new("RGB", im.size, "white")
                bg.paste(im, mask=im.split()[3])
                bg.thumbnail((1024, 1024))
                buf = BytesIO()
                bg.save(buf, "JPEG", quality=92)
                k = f"works/{work['id']}/emblem/{slug(en.strip())}_{uuid.uuid4().hex[:6]}.jpg"
                store.put_bytes(k, buf.getvalue(), "image/jpeg")
                work.setdefault("emblems", {})[en.strip()] = k
                st.session_state[f"done_{eu.file_id}"] = True
                save(work)
                st.rerun()
        st.caption("장소마다 넓은 마스터 1장을 확정합니다. 같은 장소의 모든 컷은 이 마스터에서 만듭니다.")
        for l in locs:
            info = work.setdefault("loc", {}).setdefault(l["id"], {})
            info.setdefault("desc_ko", l.get("desc", ""))     # 영어 지시문이 비었을 때 이 설명으로 바로 쓸 수 있게
            with st.expander(f"{'✓ ' if info.get('pick') else ''}{l['id']} {l['name']} · 장면 {stt['loc'].get(l['id'], 0)}개", expanded=not info.get("pick")):
                st.markdown(f"<div class='small'>{l.get('desc','')}</div>", unsafe_allow_html=True)
                ems = emblem_list(work)
                cur = emblem_of(work, l["id"], l["name"])
                opts = [""] + list(ems)
                e1, e2 = st.columns([3, 1])
                with e1:
                    sel = st.selectbox("벽 엠블럼 (회사 CI)", opts, index=opts.index(cur) if cur in opts else 0, key=f"em_{l['id']}",
                                       format_func=lambda k: ems.get(k, "없음"),
                                       help="고르면 이 장소의 마스터를 만들 때와, 엠블럼이 보이는 컷을 만들 때 이 그림이 기준 그림으로 들어갑니다. 글자 없는 도형만 씁니다.")
                with e2:
                    if cur:
                        st.image(img_bytes(cur), width=90)
                if sel != cur:
                    info["emblem"] = sel
                    save(work)
                    st.rerun()
                info["_emblem"] = cur
                asset_board("loc", l["id"], l["name"], info, "16:9", 2)
                info.pop("_emblem", None)
                views = info.setdefault("views", {})
                st.markdown(f"**장소 시점** <span class='small'>카메라가 향하는 쪽마다 기준 그림 한 장 · {len(views)}개. 마스터를 기준으로 같은 방을 세로로 다시 그립니다. "
                            "컷은 이 그림을 배경으로 써서 컷마다 벽·로고·가구가 바뀌지 않습니다. 03 콘티의 '준비물 뽑기'가 자동으로 등록합니다.</span>", unsafe_allow_html=True)
                v1, v2, v3 = st.columns([1, 3, 1])
                with v1:
                    vn = st.text_input("시점 이름", placeholder="게이트 쪽", key=f"vw_name_{l['id']}")
                with v2:
                    vm = st.text_input("메모 (한국어)", placeholder="게이트가 줄지어 있고 뒤로 유리 출입문이 보인다", key=f"vw_note_{l['id']}")
                with v3:
                    st.write("")
                    if st.button("시점 추가", key=f"vw_add_{l['id']}", disabled=not (vn.strip() and KEYS.get("ANTHROPIC_API_KEY"))) and vn.strip() not in views:
                        with st.spinner("시점 설명을 쓰는 중…"):
                            d = cutter.view_desc(KEYS["ANTHROPIC_API_KEY"], l["name"], vn.strip(), vm.strip(), MODEL)
                        views[vn.strip()] = {"prompt_en": d, "note": vm.strip()}
                        save(work)
                        st.rerun()
                for vname in list(views):
                    vi = views[vname]
                    st.markdown(f"<div class='cut'><div class='h'>{l['name']} · {vname} <span class='tag {'ok' if vi.get('pick') else 'todo'}'>"
                                f"{'그림 확정' if vi.get('pick') else '그림 없음'}</span></div><div class='s'>{vi.get('note', '')}</div></div>", unsafe_allow_html=True)
                    if st.toggle("이 시점 열기", key=f"vw_open_{l['id']}_{vname}", value=False):
                        if not info.get("pick"):
                            st.info("마스터를 먼저 확정해야 시점 그림을 만들 수 있습니다. 직접 올리기는 가능합니다.")
                        vi["_master"] = info.get("pick")
                        asset_board("loc", f"{l['id']}__{vname}", f"{l['name']} · {vname}", vi, "9:16", 2)
                        vi.pop("_master", None)
                        if st.button("이 시점 삭제", key=f"vw_del_{l['id']}_{vname}"):
                            views.pop(vname)
                            save(work)
                            st.rerun()

    with t_prop:
        props = work.setdefault("props", {})
        st.markdown("<div class='small'>손에 드는 소품(가방, 휴대폰)과 장소에 놓인 소품(회의실 전화기, 책상 노트북)을 한 번 정해 두면 모든 컷에 같은 설명과 같은 기준 그림이 들어갑니다. "
                    "콘티를 만들 때 새 소품은 자동으로 등록됩니다. 이미 만든 콘티에는 첫 장면 문장에 소품 이름(예: 노트북 가방)이 나오는 컷에 자동으로 붙습니다.</div>",
                    unsafe_allow_html=True)
        a1, a2, a3 = st.columns([2, 3, 1])
        with a1:
            pn = st.text_input("소품 이름", placeholder="세영의 노트북 가방", key="prop_new_name")
        with a2:
            pm = st.text_input("메모 (한국어, 비워도 됨)", placeholder="검은 나일론, 손잡이 두 개, 한 손에 든다", key="prop_new_note")
        with a3:
            st.write("")
            if st.button("소품 추가", disabled=not (pn.strip() and KEYS.get("ANTHROPIC_API_KEY"))) and pn.strip() not in props:
                with st.spinner("소품 설명을 쓰는 중…"):
                    d = cutter.prop_desc(KEYS["ANTHROPIC_API_KEY"], pn.strip(), pm.strip(), MODEL)
                props[pn.strip()] = {"prompt_en": d, "note": pm.strip()}
                save(work)
                st.rerun()
        if not props:
            st.info("등록된 소품이 없습니다. 위에서 추가하거나 03 콘티를 만들면 자동으로 등록됩니다.")
        for name in list(props):
            info = props[name]
            with st.expander(f"{name} · {'기준 그림 확정' if info.get('pick') else '기준 그림 없음 (설명만 들어감)'}", expanded=not info.get("pick")):
                kinds = ["hand", "set"]
                k1, k2 = st.columns(2)
                with k1:
                    kd = st.selectbox("종류", kinds, index=kinds.index(info.get("kind", "hand")), key=f"pk_kind_{name}",
                                      format_func=lambda k: {"hand": "손에 드는 소품", "set": "장소에 놓인 소품"}[k])
                lid = info.get("loc", "")
                if kd == "set":
                    with k2:
                        lopts = [x["id"] for x in B["locations"]]
                        lid = st.selectbox("놓인 장소", lopts, index=lopts.index(lid) if lid in lopts else 0, key=f"pk_loc_{name}",
                                           format_func=lambda i: f"{i} {next((x['name'] for x in B['locations'] if x['id'] == i), '')}",
                                           help="이 장소의 컷(얼굴 클로즈업 제외)에 이 소품의 설명과 기준 그림이 자동으로 들어갑니다.")
                if kd != info.get("kind", "hand") or (kd == "set" and lid != info.get("loc", "")):
                    info["kind"], info["loc"] = kd, (lid if kd == "set" else "")
                    save(work)
                    st.rerun()
                ptxt = st.text_input("소품에 인쇄된 글자 (없으면 비워 둠)", info.get("text", ""), key=f"pk_text_{name}", placeholder="임시출입증",
                                     help="이 글자만 그림에 허용합니다. 글자가 있는 소품은 기준 그림을 직접 올리는 것이 정확합니다 (엔진이 만드는 소품 그림에는 글자를 넣지 않습니다).")
                if ptxt.strip() != info.get("text", ""):
                    info["text"] = ptxt.strip()
                    save(work)
                    st.rerun()
                asset_board("prop", name, name, info, "3:4", 2)
                if st.button("이 소품 삭제", key=f"pdel_{name}"):
                    props.pop(name)
                    save(work)
                    st.rerun()

# ===== 03 컷 =====
elif cur == "cut":
    allcuts = work.setdefault("cuts", {})
    n_ep = len(parsed["episodes"])
    done_n = sum(1 for k, v in work.get("eps", {}).items() if v.get("cut") == "done")
    fix_n = sum(1 for k, v in work.get("eps", {}).items() if v.get("cut_fix", 0) > 0)
    brief("cut", f"콘티 {done_n} / {n_ep}화" + (f" · 점검 표시 {fix_n}화" if fix_n else ""))
    known_c = {c["name"] for c in B["characters"]}
    known_l = {l["id"] for l in B["locations"]}
    castdesc = {c: (work.get("cast", {}).get(c, {}).get("prompt_en", "") or c).split(".")[0] for c in known_c}
    locdesc = {l["id"]: (l["name"], work.get("loc", {}).get(l["id"], {}).get("prompt_en", "") or l.get("desc", "")) for l in B["locations"]}
    propdesc = {n: v.get("prompt_en", "") for n, v in work.get("props", {}).items()}

    def run_breakdown(n: int, ep_: dict, raw: dict | None = None):
        """이 화 대본에서 준비물(장소 시점·소품·분장의상)을 뽑아 등록한다. 실패해도 콘티는 계속 만든다.
        raw 가 있으면 API 를 부르지 않고 파일로 받은 준비물을 같은 규칙으로 거른다."""
        try:
            bd = (cutter.breakdown_from(raw, B, propdesc, look_notes(work), view_notes(work)) if raw is not None else
                  cutter.breakdown(KEYS["ANTHROPIC_API_KEY"], ep_, B, propdesc, look_notes(work), view_notes(work), MODEL))
        except Exception as ex:
            st.warning(f"준비물 뽑기 실패 ({str(ex)[:100]}). 콘티는 그대로 만듭니다.")
            return
        register_prep(work, bd)
        pre = work.setdefault("prep", {}).setdefault(str(n), {"views": [], "props": [], "looks": []})
        pre["views"] += [[x["loc"], x["name"]] for x in bd["views"] if [x["loc"], x["name"]] not in pre["views"]]
        pre["props"] += [x["name"] for x in bd["props"] if x["name"] not in pre["props"]]
        pre["looks"] += [[x["who"], x["name"]] for x in bd["looks"] if [x["who"], x["name"]] not in pre["looks"]]
        for x in bd["props"]:
            propdesc.setdefault(x["name"], x["desc_en"])

    def make_prep(items: list):
        """기준 그림이 없는 준비물을 한 장씩 만들어 바로 확정한다 (마음에 안 들면 02 캐스팅에서 바꿈)."""
        def one(it):
            d = it["info"].get("prompt_en", "")
            try:
                if it["kind"] == "view":
                    return imagegen.edit(KEYS["OPENAI_API_KEY"], imagegen.LOC_VIEW + d, [("master.jpg", img_bytes(it["ref"]))],
                                         "9:16", quality, style="location", model=KEYS.get("IMAGE_MODEL", ""))
                if it["kind"] == "look":
                    return imagegen.edit(KEYS["OPENAI_API_KEY"], imagegen.LOOK_SAME + d, [("face.jpg", img_bytes(it["ref"]))],
                                         "3:4", quality, style="sheet", model=KEYS.get("IMAGE_MODEL", ""))
                return imagegen.generate(KEYS["OPENAI_API_KEY"], d, "3:4", quality, style="prop")
            except Exception as ex:
                return ex
        with ThreadPoolExecutor(4) as ex:
            res = list(ex.map(one, items))
        for it, r in zip(items, res):
            if isinstance(r, Exception):
                st.error(f"{it['label']}: {r}")
                continue
            k = f"works/{work['id']}/{it['path']}/cand_{uuid.uuid4().hex[:6]}.jpg"
            store.put_bytes(k, r, "image/jpeg")
            it["info"].setdefault("cands", []).append(k)
            it["info"]["pick"] = k
        save(work)

    def add_props(r: dict):
        """콘티가 새로 등록한 소품을 작품 소품 목록에 넣는다 (이미 있는 소품의 설명은 그대로)."""
        for n, d in (r.get("props") or {}).items():
            work.setdefault("props", {}).setdefault(n, {"prompt_en": d})
            propdesc.setdefault(n, d)
        for x in r.get("new_looks") or []:            # 콘티가 새로 등록한 분장·의상 (그림은 02 캐스팅에서 만든다)
            if x["who"] in work.get("cast", {}):
                work["cast"][x["who"]].setdefault("looks", {}).setdefault(x["name"], {"prompt_en": x["desc_en"], "note": x["note_ko"]})

    def store_cuts(ep_no: int, cuts: list, src: str, changes: list | None = None):
        """콘티 저장. 콘티가 바뀌면 컷 번호의 내용이 달라지므로 그 화의 스틸·영상은 보관함(stills_old·clips_old)으로 옮기고 처음부터."""
        k = str(ep_no)
        old = allcuts.get(k)
        if old and old.get("cuts") != cuts:
            for box in ("stills", "clips"):
                if work.get(box, {}).get(k):
                    work.setdefault(box + "_old", {}).setdefault(k, []).append({"at": now(), "data": work[box].pop(k)})
            e_s = work.setdefault("eps", {}).setdefault(k, {})
            for st_k in ("still", "clip", "still_qc", "clip_qc"):
                e_s.pop(st_k, None)
        allcuts[k] = {"cuts": cuts, "src": src, "at": now(), "changes": changes or []}
        if work.get("design"):                 # 의상 설계의 장면별 룩을 새 콘티에 넣음
            design.apply_scene_looks(work, work["design"], eps=[k])
        iss = cutter.check(cuts, known_c, known_l, [s["no"] for s in parsed["episodes"][ep_no - 1]["scenes"]])
        e_ = work.setdefault("eps", {}).setdefault(str(ep_no), {})
        e_["cut"], e_["cut_fix"] = "done", sum(1 for i in iss if i["level"] == "fix")

    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        if "cut_ep_next" in st.session_state:
            st.session_state["cut_ep"] = st.session_state.pop("cut_ep_next")
        ep_no = st.number_input("화", 1, n_ep, 1, key="cut_ep")
    ep = parsed["episodes"][ep_no - 1]
    with c2:
        st.write("")
        if st.button("① 이 화 콘티 만들기" if str(ep_no) not in allcuts else "이 화 콘티 다시 만들기",
                     type="primary" if str(ep_no) not in allcuts else "secondary", disabled=not KEYS.get("ANTHROPIC_API_KEY"),
                     help="다시 만들면 이 화의 기존 스틸·영상은 보관함으로 옮기고 새 콘티로 처음부터 만듭니다."):
            with st.spinner(f"EP {ep_no} 콘티 만드는 중… 준비물 뽑기 → 컷 나누기 → 감수 (2~3분)"):
                run_breakdown(ep_no, ep)
                r = cutter.split(KEYS["ANTHROPIC_API_KEY"], ep, B, MODEL, props=propdesc, looks=look_notes(work), views=view_notes(work))
            add_props(r)
            store_cuts(ep_no, r["cuts"], r["model"], r.get("changes"))
            save(work)
            st.rerun()
    with c3:
        st.write("")
        todo = [e["ep"] for e in parsed["episodes"] if str(e["ep"]) not in allcuts]
        # 한꺼번에 돌리지 않는다: 버튼 한 번 = 한 화. 감독님이 결과를 보고 다음 화로 넘어간다.
        if todo and st.button(f"다음 화 콘티 (EP {todo[0]})", disabled=not KEYS.get("ANTHROPIC_API_KEY")):
            n = todo[0]
            with st.spinner(f"EP {n} 콘티 만드는 중… 준비물 뽑기 → 컷 나누기 → 감수 (2~3분)"):
                run_breakdown(n, parsed["episodes"][n - 1])
                r = cutter.split(KEYS["ANTHROPIC_API_KEY"], parsed["episodes"][n - 1], B, MODEL, props=propdesc, looks=look_notes(work), views=view_notes(work))
            add_props(r)
            store_cuts(n, r["cuts"], r["model"], r.get("changes"))
            save(work)
            st.session_state["cut_ep_next"] = n      # 다음 실행에서 이 화를 화면에 띄움
            st.rerun()
    smp = SAMPLES / f"danjjan_ep{ep_no}_cuts.json"
    if parsed.get("title") == "단짠단짠" and smp.exists() and st.button(f"EP {ep_no} 샘플 분할 적용 (Claude 작성본)"):
        store_cuts(ep_no, cutter.normalize(json.loads(smp.read_text("utf-8"))["cuts"], ep, B), "sample")
        save(work)
        st.rerun()

    with st.expander("콘티 파일로 만들기 (API 비용 없음 · Claude 프로젝트에서 작성)", expanded=not KEYS.get("ANTHROPIC_API_KEY")):
        st.caption("① 의뢰서를 내려받아 Claude 프로젝트 대화에 올리면, Claude가 엔진과 같은 규칙(감독·감수·조감독)으로 콘티 파일을 만들어 줍니다. "
                   "② 그 파일을 아래에 올리면 화마다 준비물 등록 → 컷 정리 → 저장까지 버튼과 똑같이 처리됩니다. Anthropic API 는 부르지 않습니다.")
        q1, q2 = st.columns(2)
        with q1:
            rq_from = st.number_input("의뢰서 시작 화", 1, n_ep, min(todo) if todo else ep_no, key="rq_from")
        with q2:
            rq_to = st.number_input("끝 화", 1, n_ep, min(n_ep, int(rq_from) + 9), key="rq_to")
        rq_eps = list(range(int(rq_from), int(max(rq_from, rq_to)) + 1))
        req = {"kind": "cut_request", "version": 1, "work_title": work.get("title") or parsed.get("title", ""),
               "rules": {"director": cutter.SYSTEM, "review": cutter.REVIEW, "breakdown": cutter.BREAKDOWN},
               "answer_format": {"kind": "cut_answer", "work_title": "(같은 제목)",
                                 "episodes": {"<화 번호>": {"breakdown": "조감독 규칙의 JSON (views·props·looks)",
                                                         "props": "감독 규칙의 props", "new_looks": "감독 규칙의 new_looks",
                                                         "cuts": "감수까지 끝난 cuts", "changes": "감수에서 고친 점"}}},
               "registered": {"props": propdesc, "looks": look_notes(work), "views": view_notes(work),
                              "characters": [c["name"] for c in B["characters"]], "locations": {l["id"]: l["name"] for l in B["locations"]}},
               "episodes": {str(n): {"text": cutter.episode_text(parsed["episodes"][n - 1], B, propdesc, look_notes(work), view_notes(work)),
                                     "has_cuts": str(n) in allcuts} for n in rq_eps}}
        st.download_button(f"① 콘티 의뢰서 내려받기 (EP {rq_eps[0]}~{rq_eps[-1]})", json.dumps(req, ensure_ascii=False, indent=1).encode("utf-8"),
                           file_name=f"콘티의뢰서_EP{rq_eps[0]:03d}-{rq_eps[-1]:03d}.json", mime="application/json", key="rq_dl")
        ans_f = st.file_uploader("② 콘티 파일 올리기 (Claude 가 만든 cut_answer JSON)", type=["json"], key="ans_up")
        over = st.checkbox("콘티가 이미 있는 화도 바꾸기 (그 화의 스틸·영상은 보관함으로 옮겨짐)", key="ans_over")
        if ans_f is not None:
            try:
                ans = json.loads(ans_f.getvalue().decode("utf-8"))
            except Exception as ex:
                ans = {}
                st.error(f"JSON 을 읽지 못했습니다: {ex}")
            eps_in = {int(k): v for k, v in (ans.get("episodes") or {}).items() if str(k).isdigit() and 1 <= int(k) <= n_ep and isinstance(v, dict)}
            if ans and ans.get("kind") != "cut_answer":
                st.error("콘티 파일(cut_answer)이 아닙니다.")
            elif ans and ans.get("work_title") and ans["work_title"] != (work.get("title") or parsed.get("title", "")):
                st.error(f"다른 작품의 콘티 파일입니다: {ans['work_title']}")
            elif eps_in:
                skip = [n for n in eps_in if str(n) in allcuts and not over]
                go = sorted(n for n in eps_in if n not in skip)
                st.markdown(f"<span class='small'>파일 안 화: {', '.join(map(str, sorted(eps_in)))}"
                            + (f" · 콘티가 이미 있어 건너뜀: {', '.join(map(str, skip))}" if skip else "") + "</span>", unsafe_allow_html=True)
                if go and st.button(f"② 콘티 {len(go)}화 넣기 (EP {go[0]}~{go[-1]}, 비용 없음)", type="primary", key="ans_go"):
                    done_, bad_ = [], []
                    for n in go:
                        raw = eps_in[n]
                        try:
                            if raw.get("breakdown") is not None:
                                run_breakdown(n, parsed["episodes"][n - 1], raw["breakdown"])
                            r = cutter.split_from(raw, parsed["episodes"][n - 1], B, "claude-project",
                                                  props=propdesc, looks=look_notes(work), views=view_notes(work))
                            if not r["cuts"]:
                                raise ValueError("cuts 가 비어 있음")
                            add_props(r)
                            store_cuts(n, r["cuts"], "claude-project", r.get("changes"))
                            done_.append(n)
                        except Exception as ex:
                            bad_.append(f"EP {n}: {str(ex)[:80]}")
                    save(work)
                    st.session_state["ans_msg"] = (done_, bad_)
                    st.rerun()
        if st.session_state.get("ans_msg"):
            d_, b_ = st.session_state.pop("ans_msg")
            if d_:
                st.success(f"콘티를 넣었습니다: EP {', '.join(map(str, d_))}")
            for x in b_:
                st.error(x)

    st.markdown(f"**EP {ep['ep']}** · {ep['emotion']} · <span class='hook'>{ep['hook']}</span>", unsafe_allow_html=True)
    items = prep_items(work, str(ep_no), {l["id"]: l["name"] for l in B["locations"]})
    lack = [it for it in items if not it["ready"]]
    can = [it for it in lack if it["kind"] == "prop" or (it["kind"] in ("view", "look") and it.get("ref"))]
    ep_steps(work, ep_no, "cut")
    if str(ep_no) not in allcuts:
        guide("<b>① 이 화 콘티 만들기</b> — 대본을 컷으로 나누고 이 화에 필요한 준비물을 뽑습니다 (2~3분).")
    elif can:
        guide(f"<b>② 없는 기준 그림 한 번에 만들기 ({len(can)}장)</b> — 아래 '이 화 준비물' 칸 안에 있습니다.")
    else:
        guide("콘티와 준비물이 준비됐습니다. 아래 노란 버튼으로 다음 단계로 갑니다.", done=True)
        next_button(work, "cut", ep_no)
    with st.expander(f"이 화 준비물 · {len(items)}개 · 기준 그림 없음 {len(lack)}개", expanded=bool(lack)):
        st.markdown("<div class='small'>이 화 대본에서 뽑은 장소 시점 · 소품 · 분장의상입니다. 콘티를 만들 때 자동으로 뽑아 등록합니다. "
                    "기준 그림이 있어야 컷마다 배경·소품·옷이 같게 나옵니다. 그림을 바꾸거나 직접 올리려면 02 캐스팅에서 합니다.</div>", unsafe_allow_html=True)
        for it in items:
            st.markdown(f"<span class='tag {'ok' if it['ready'] else 'fix'}'>{'그림 있음' if it['ready'] else '그림 없음'}</span> {it['label']} "
                        f"<span class='small'>{(it['info'].get('note') or '')[:80]}</span>", unsafe_allow_html=True)
        p1, p2 = st.columns(2)
        with p1:
            if st.button("준비물만 다시 뽑기 (콘티는 그대로)", disabled=not KEYS.get("ANTHROPIC_API_KEY"), key="prep_only"):
                with st.spinner("대본에서 준비물을 뽑는 중…"):
                    run_breakdown(ep_no, ep)
                save(work)
                st.rerun()
        with p2:
            if st.button(f"② 없는 기준 그림 한 번에 만들기 ({len(can)}장)", type="primary" if can else "secondary", disabled=not (KEYS.get("OPENAI_API_KEY") and can), key="prep_make",
                         help="장소 시점은 마스터를, 분장·의상은 확정 얼굴을 기준 그림으로 넣어 한 장씩 만들고 바로 확정합니다. 마스터가 없는 장소는 02 캐스팅에서 먼저 만듭니다."):
                with st.status(f"기준 그림 {len(can)}장 생성 중… (4장씩 동시)") as stt_:
                    make_prep(can)
                    stt_.update(label="기준 그림 생성 완료", state="complete")
                st.rerun()
        if any(it["kind"] == "master" and not it["ready"] for it in items):
            st.markdown("<span class='tag fix'>마스터 없음</span> <span class='small'>마스터가 없는 장소는 02 캐스팅 · 장소 탭에서 먼저 확정해야 시점 그림을 만들 수 있습니다.</span>", unsafe_allow_html=True)
    rec = allcuts.get(str(ep_no))
    if not rec:
        st.info("아직 나누지 않은 화입니다.")
    else:
        cuts = rec["cuts"]
        total = sum(c["dur"] for c in cuts)
        color = {"still": "#D6E2EA", "move": "#7FA2E6", "video": "#191970"}
        bar = "".join(f'<i title="{c["id"]} {c["dur"]}초" style="width:{100 * c["dur"] / max(total, 1):.1f}%;background:{color[c["motion"]]}"></i>' for c in cuts)
        st.markdown(f"<span class='small'>러닝타임</span> <b style='color:var(--navy)'>{total:.1f}초</b> · 컷 {len(cuts)}개 · "
                    f"<span class='small'>연회색 정지 · 파랑 짧은 움직임 · 남색 완전 영상</span><div class='rt'>{bar}</div>", unsafe_allow_html=True)
        iss = cutter.check(cuts, known_c, known_l, [s["no"] for s in ep["scenes"]])
        main_iss = [i for i in iss if i["level"] != "info"]
        extras = sorted({i["msg"].split("'")[1] for i in iss if i["level"] == "info"})
        for i in main_iss:
            st.markdown(f"<span class='tag {i['level']}'>{'고침' if i['level'] == 'fix' else '확인'}</span> {i['id']} · {i['msg']}", unsafe_allow_html=True)
        if extras:
            st.markdown(f"<span class='tag ok'>단역</span> {', '.join(extras)} <span class='small'>(바이블 밖 인물, 기준 이미지 없이 생성)</span>", unsafe_allow_html=True)
        if not main_iss:
            st.markdown("<span class='tag ok'>점검 통과</span> 컷 수 · 길이 · 움직임 규칙 · 대사 길이 · 첫 장면 · 금지어 모두 통과", unsafe_allow_html=True)
        # 장면별 분장·의상: 한 장면 안에서는 같은 옷. 02 캐스팅에서 등록한 룩 중에서 고른다 (예: 세영 · 집)
        scn = {}
        for c in cuts:
            for ch in c.get("chars", []):
                w = ch.split(":")[0]
                if w in work.get("cast", {}):
                    scn.setdefault(c.get("scene"), {}).setdefault(w, []).append(c)
        n_look = sum(1 for c in cuts for l in (c.get("looks") or {}).values() if l and l != "기본")
        with st.expander(f"장면별 의상 · 기본이 아닌 의상 {n_look}컷 (엔진이 정함 · 바꿀 때만 엽니다)"):
            st.markdown("<div class='small'>고를 수 있는 의상은 02 캐스팅 → 인물 → '분장·의상'에 등록한 룩입니다. 없으면 거기서 먼저 룩을 추가합니다 "
                        "(예: 세영 · 집 · '머리를 풀고 화장기 없는 얼굴, 아이보리 맨투맨, 회색 트레이닝 바지'). 바꾼 장면의 스틸은 새로 그립니다.</div>",
                        unsafe_allow_html=True)
            for sc, who in sorted(scn.items(), key=lambda kv: (kv[0] is None, kv[0])):
                lid_ = next((c.get("loc") or "" for c in cuts if c.get("scene") == sc), "")
                place = {l["id"]: l["name"] for l in (work.get("bible") or {}).get("locations", [])}.get(lid_, lid_)
                st.markdown(f"**장면 {sc}** <span class='small'>{place}</span>", unsafe_allow_html=True)
                for w, wc in who.items():
                    opts = ["기본"] + list((work["cast"][w].get("looks") or {}).keys())
                    cur_ = (wc[0].get("looks") or {}).get(w) or "기본"
                    if cur_ not in opts:
                        opts.append(cur_)
                    l1, l2 = st.columns([1, 2])
                    with l1:
                        st.markdown(f"<div class='small' style='padding-top:8px'>{w} · {len(wc)}컷</div>", unsafe_allow_html=True)
                    with l2:
                        nl = st.selectbox("의상", opts, index=opts.index(cur_), key=f"look_{ep_no}_{sc}_{w}", label_visibility="collapsed")
                    if nl != cur_:
                        ek = str(ep_no)
                        for c in wc:
                            c.setdefault("looks", {})[w] = nl
                            for box in ("stills", "clips"):
                                old = work.get(box, {}).get(ek, {}).pop(c["id"], None)
                                if old:
                                    work.setdefault(box + "_old", {}).setdefault(ek, []).append({"at": now(), "data": {c["id"]: old}})
                        e_ = work.setdefault("eps", {}).setdefault(ek, {})
                        if e_.get("still"):
                            e_["still"] = "doing"
                        if e_.get("clip"):
                            e_["clip"] = "doing"
                        e_.pop("master", None)
                        save(work)
                        st.rerun()
        dcuts = [c for c in cuts if c.get("dialogue")]
        n_lip = sum(1 for c in dcuts if cutter.dlg_mode(c) == "lip")
        with st.expander(f"대사 처리 방식 · 립싱크 {n_lip}컷 / 대사 {len(dcuts)}컷 (엔진이 정함 · 고칠 때만 엽니다)"):
            st.markdown("<div class='small'>립싱크는 그 화의 결정적인 대사 1~3줄에만 씁니다. 나머지는 속마음 · 리액션 · 뒷모습 · 화면 밖으로 처리해 입을 맞출 일이 없게 합니다. "
                        "립싱크가 두 번 실패하면 엔진이 아래 '실패하면' 방식으로 스스로 바꿉니다. 소리 내어 한 대사를 속마음으로 바꾸면 상대가 못 들은 말이 됩니다.</div>",
                        unsafe_allow_html=True)
            mlist = list(cutter.MODES)
            for c in dcuts:
                m1, m2, m3 = st.columns([3, 1.3, 1.1])
                with m1:
                    st.markdown(f"<div class='small'><b>{c['id']}</b> {c['dialogue']['who']}: {c['dialogue']['text']}</div>", unsafe_allow_html=True)
                with m2:
                    nm_ = st.selectbox("방식", mlist, index=mlist.index(cutter.dlg_mode(c)), key=f"mode_{c['id']}", label_visibility="collapsed",
                                       format_func=lambda x: cutter.MODES[x])
                with m3:
                    fb_ = st.selectbox("실패하면", ["back", "inner"], index=1 if cutter.lip_fallback(c) == "inner" else 0, key=f"fb_{c['id']}",
                                       label_visibility="collapsed", format_func=lambda x: "실패하면 " + cutter.MODES[x],
                                       disabled=nm_ != "lip")
                if nm_ != cutter.dlg_mode(c):
                    apply_mode(work, str(ep_no), c, nm_, "사람이 고름", listener=cutter.pick_listener(cuts, c))
                    save(work)
                    st.rerun()
                if nm_ == "lip" and fb_ != (c["dialogue"].get("fallback") or "back"):
                    c["dialogue"]["fallback"] = fb_
                    save(work)
            # 처리 방식을 바꾼 컷: 버튼 한 번으로 새 스틸 → 영상 → 편집 → 09 마스터까지 자동
            changed = [c["id"] for c in dcuts if any(x.get("id") == c["id"] and not x.get("auto")
                                                     for x in work.get("mode_log", {}).get(str(ep_no), []))
                       and (not work.get("stills", {}).get(str(ep_no), {}).get(c["id"], {}).get("pick")
                            or not work.get("clips", {}).get(str(ep_no), {}).get(c["id"], {}).get("key"))]
            if changed:
                if st.button(f"② 바꾼 {len(changed)}컷 새로 만들기 (그림 → 영상 → 편집 자동)", type="primary", key=f"mode_go_{ep_no}"):
                    need_still = any(not work.get("stills", {}).get(str(ep_no), {}).get(x, {}).get("pick") for x in changed)
                    st.session_state["auto_fix"] = {"ep": ep_no, "stage": "still" if need_still else "clip",
                                                    "round": AUTO_FIX_ROUNDS - 1, "cuts": changed}
                    jump("still" if need_still else "clip", ep_no)
        if rec.get("changes"):
            with st.expander(f"감수가 고친 곳 {len(rec['changes'])}건"):
                for x in rec["changes"]:
                    st.markdown(f"<div class='small'>· {x}</div>", unsafe_allow_html=True)
        for c in cuts:
            loc = locdesc.get(c["loc"], ("?", ""))[0]
            d = c["dialogue"]
            dl = (f"<div class='s dlg'><span class='tag {'mv' if cutter.dlg_mode(c) == 'lip' else 'ok'}'>{cutter.MODES[cutter.dlg_mode(c)]}</span> "
                  f"<b>{d['who']}</b> {d['text']}</div>") if d else ""
            stx = f"<div class='s'>화면 글자: {c['screen_text']}</div>" if c["screen_text"] else ""
            clx = "<span class='tag fix'>클라이맥스</span>" if c["climax"] else ""
            st.markdown(f"<div class='cut'><div class='h'>{c['id']} · {c['size']} · {c['angle']} · {c['camera']}<span class='d'>{c['dur']}s</span> "
                        f"<span class='tag {'mv' if c['motion'] == 'video' else 'ok'}'>{cutter.MOTIONS[c['motion']]}</span>"
                        f"{clx}</div>"
                        f"<div class='a'>{c['action']}</div>"
                        f"<div class='s'><b>첫 장면</b> {c.get('frame_ko') or c['action']}</div>"
                        + (f"<div class='s'><b>분장·의상</b> {', '.join(f'{w} · {l}' for w, l in c['looks'].items())}</div>" if c.get("looks") else "") +
                        f"<div class='s'><b>움직임</b> {c.get('motion_ko') or ('카메라만 움직인다' if c['motion'] == 'still' else c.get('motion_en', ''))}</div>{dl}{stx}<div class='s'>{c['loc']} {loc}{' · 시점 ' + c['view'] if c.get('view') else ''} · 인물 {', '.join(c['chars']) or '없음'}"
                        f"{' · 효과음 ' + c['sfx'] if c['sfx'] else ''}</div></div>", unsafe_allow_html=True)
            with st.expander(f"{c['id']} 지시문 보기"):
                st.markdown("**스틸 지시문** (gpt-image-2, 기준 그림 함께)")
                st.code(cutter.still_prompt(c, castdesc, locdesc, None, propdesc, look_text(work, c), set(set_loc(work)), prop_texts(work)), language=None)
                st.markdown("**영상 지시문**")
                st.code(cutter.video_prompt(c, castdesc), language=None)
        with st.expander("컷 데이터 직접 고치기 (JSON)"):
            raw = st.text_area("cuts", json.dumps(cuts, ensure_ascii=False, indent=1), height=300, label_visibility="collapsed")
            if st.button("고친 내용 저장"):
                try:
                    store_cuts(ep_no, cutter.normalize(json.loads(raw), ep, B), "edited")
                    save(work)
                    st.rerun()
                except Exception as ex:
                    st.error(f"JSON 형식 오류: {ex}")

# ===== 04 스틸 =====
elif cur == "still":
    allcuts = work.get("cuts", {})
    stills = work.setdefault("stills", {})
    eps_state = work.setdefault("eps", {})
    ready = [e["ep"] for e in parsed["episodes"] if str(e["ep"]) in allcuts]
    done_n = sum(1 for v in eps_state.values() if v.get("still") == "done")
    brief("still", f"스틸 완료 {done_n} / {len(parsed['episodes'])}화")
    if not ready:
        st.info("03 콘티에서 먼저 콘티를 만든 화가 있어야 합니다.")
        st.stop()
    known_c = {c["name"] for c in B["characters"]}
    castdesc = {c: (work.get("cast", {}).get(c, {}).get("prompt_en", "") or c).split(".")[0] for c in known_c}
    locdesc = {l["id"]: (l["name"], work.get("loc", {}).get(l["id"], {}).get("prompt_en", "") or l.get("desc", "")) for l in B["locations"]}
    propdesc = {n: v.get("prompt_en", "") for n, v in work.get("props", {}).items()}

    def refs_for(c):
        """컷에 넣을 기준 그림: 화면에 나오는 인물(확정 그림) → 장소 마스터. 이름 순서가 지시문의 '기준 그림 n번'."""
        out = []
        for ch in c["chars"]:
            base = ch.split(":")[0]
            li = look_info(work, base, (c.get("looks") or {}).get(base))
            sh = sheet_of(li if li and li.get("pick") else work.get("cast", {}).get(base, {}))   # 룩 그림이 있으면 그 룩의 시트
            if not sh or base in [n for n, _ in out]:
                continue
            v = view_for(ch, c)
            out.append((base, sh.get(v) or sh["front"]))
            if sh.get(v) and v != "front":            # 측면·뒷모습·전신 시트를 쓸 때는 얼굴 기준으로 정면도 함께
                out.append((f"{base}@정면", sh["front"]))
            elif v == "front" and sh.get("full"):     # 얼굴(정면)만 붙이면 체형이 컷마다 달라짐 → 전신도 함께 (3 DAYS 규칙)
                out.append((f"{base}@전신", sh["full"]))
            _m = work.get("cast", {}).get(base, {})
            _head = sheet_of(_m).get("head")
            if _head and c.get("size") in ("ECU", "CU", "MCU"):   # 클로즈업: 마스터 헤드샷으로 얼굴 고정
                out.append((f"{base}@얼굴", _head))
        k = work.get("loc", {}).get(c["loc"], {}).get("pick")
        vk = work.get("loc", {}).get(c["loc"], {}).get("views", {}).get(c.get("view") or "", {}).get("pick")
        if vk:                                        # 시점 그림이 이 컷의 배경, 마스터는 전경 참고
            out.append((c["loc"], vk))
            if k:
                out.append((c["loc"] + "@전경", k))
        elif k:
            out.append((c["loc"], k))
        em = emblem_of(work, c["loc"], locdesc.get(c["loc"], ("", ""))[0])
        if em and cutter.shows_emblem(c):             # 벽 엠블럼이 보이는 컷
            out.append(("엠블럼", em))
        for n in c.get("props", []):                  # 소품 기준 그림
            pk = work.get("props", {}).get(n, {}).get("pick")
            if pk:
                out.append(("소품:" + n, pk))
        return out

    def still_state(n):
        cuts = cutter.fix_screens(cutter.fill_props(allcuts[str(n)]["cuts"], propdesc, set_loc(work)))
        rec = stills.setdefault(str(n), {})
        picked = sum(1 for c in cuts if rec.get(c["id"], {}).get("pick"))
        return cuts, rec, picked

    todo = [n for n in ready if eps_state.get(str(n), {}).get("still") != "done"]
    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        if "still_ep_next" in st.session_state:
            st.session_state["still_ep"] = st.session_state.pop("still_ep_next")
        default = todo[0] if todo else ready[0]
        ep_no = st.selectbox("화", ready, index=ready.index(st.session_state.get("still_ep", default)) if st.session_state.get("still_ep", default) in ready else 0,
                             format_func=lambda n: f"EP {n}" + (" ✓" if eps_state.get(str(n), {}).get("still") == "done" else ""), key="still_ep")
    with c2:
        n_c = st.selectbox("컷당 후보", [1, 2], index=0, help="2장이면 고르는 재미는 있지만 비용이 두 배입니다.")
    cuts, rec, picked = still_state(ep_no)
    missing = [c for c in cuts if not rec.get(c["id"], {}).get("cands")]

    def gen_chain(c, prompt, refs):
        """컷 하나: 만들기 → 자동 검수 → 불합격이면 이유를 지시문에 붙여 다시 (최대 QC_RETRY 회).
        스레드 안에서 돌고, 저장은 하지 않는다. → [{'img','prompt','qc'} …] 시도 기록."""
        ref_data = [(n, img_bytes(k)) for n, k in refs]
        tries, p = [], prompt
        for attempt in range(1 + (QC_RETRY if AUTO_QC else 0)):
            try:
                img = imagegen.edit(KEYS["OPENAI_API_KEY"], p, [(f"{n}.jpg", d) for n, d in ref_data],
                                    "9:16", quality, style="cut", model=KEYS.get("IMAGE_MODEL", ""))
            except Exception as ex:
                tries.append({"err": str(ex), "prompt": p})
                if attempt == 0 and any(x in str(ex) for x in ("429", "500", "502", "503", "imeout")):
                    continue                          # 일시적인 오류는 한 번 더
                break
            res = None
            if AUTO_QC:
                try:
                    res = qc.judge_still(KEYS["ANTHROPIC_API_KEY"], img, ref_data, c, p, MODEL)
                except Exception as ex:              # 검수 자체가 실패하면 그림은 살리고 표시만 남김
                    res = {"pass": True, "items": {}, "fails": [], "note": f"검수 오류: {str(ex)[:120]}"}
            tries.append({"img": img, "prompt": p, "qc": res})
            if res is None or res["pass"]:
                break
            p = qc.fix_prompt(p, res)
        return tries

    def make(targets):
        """targets = [(컷, 지시문, 기준그림)] → 동시에 4개씩 생성·검수.
        컷 하나가 끝날 때마다 바로 저장한다 (창이 닫혀도 이미 만든 그림은 남음).
        컷마다 이번에 만든 그림 중 합격한 첫 그림(없으면 불합격 항목이 가장 적은 그림)을 확정한다."""
        from concurrent.futures import as_completed
        jobs = [t for t in targets for _ in range(n_c)]
        best = {}
        with ThreadPoolExecutor(4) as ex:
            futs = {ex.submit(gen_chain, *t): t for t in jobs}
            for f in as_completed(futs):
                c, prompt, refs = futs[f]
                try:
                    tries = f.result()
                except Exception as e:
                    st.error(f"{c['id']}: {e}")
                    continue
                cell = rec.setdefault(c["id"], {})
                for t in tries:
                    if "err" in t:
                        st.error(f"{c['id']}: {t['err']}")
                        continue
                    k = f"works/{work['id']}/still/ep{ep_no:03d}/{c['id']}_{uuid.uuid4().hex[:6]}.jpg"
                    store.put_bytes(k, t["img"], "image/jpeg")
                    cell.setdefault("cands", []).append(k)
                    cell.setdefault("qc_by", {})[k] = t["qc"]
                    cell.setdefault("prompt_by", {})[k] = t["prompt"]
                    sc = qc.score(t["qc"]) if t["qc"] else 0
                    if c["id"] not in best or sc < best[c["id"]][0]:
                        best[c["id"]] = (sc, k)
                if c["id"] in best:
                    set_pick(cell, best[c["id"]][1])
                finish()                             # 컷마다 저장

    def set_pick(cell, k):
        cell["pick"] = k
        cell["qc"] = cell.get("qc_by", {}).get(k)
        cell["prompt"] = cell.get("prompt_by", {}).get(k) or cell.get("prompt")
        cell.pop("qc_ok", None)

    def qc_bad(cell) -> bool:
        q = cell.get("qc")
        return bool(q) and not q.get("pass") and not cell.get("qc_ok")

    def finish():
        cs, rc, pk = still_state(ep_no)
        e_s = eps_state.setdefault(str(ep_no), {})
        e_s["still"] = "done" if pk == len(cs) else "doing"
        e_s["still_qc"] = sum(1 for c in cs if qc_bad(rc.get(c["id"], {})))
        save(work)

    # ── 청춘영화 톤 점검: 예전 톤으로 만든 장소·스틸을 체크해서 다시 만든다. 끝나야 06 영상이 열린다. ──
    t_items = tone_items(work, ep_no)
    t_pend = [it for it in t_items if it["pending"]]
    t_loc_pend = [it for it in t_pend if it["kind"] != "still"]
    t_fixable = [it for it in t_items if it["kind"] != "still" and it["issues"]]
    if t_items:
        with st.expander(f"청춘영화 톤 점검 · EP {ep_no} · 다시 만들 것 {len(t_pend)}개" + (" (끝나야 06 영상이 열립니다)" if t_pend else " · 완료"),
                         expanded=bool(t_pend or t_fixable)):
            st.caption("영상 문법 가이드 기준입니다. 톤을 바꾸기 전에 확정한 그림은 '다시 만들 것'으로 표시됩니다. "
                       "순서: ① 장소 지시문 고치기(비용 없음) → ② 장소 마스터 → ③ 장소 시점 → ④ 이 화 스틸. "
                       "다시 만들 필요가 없는 그림은 체크를 풀고 '그대로 통과'를 누릅니다.")
            if t_fixable:
                st.markdown(f"<span class='tag fix'>장소 지시문 {len(t_fixable)}개</span> <span class='small'>"
                            + " · ".join(f"{it['label']}: {', '.join(it['issues'])}" for it in t_fixable) + "</span>", unsafe_allow_html=True)
                if st.button(f"① 장소 지시문 고치기 ({len(t_fixable)}개 · 비용 없음)", key=f"tone_fixp_{ep_no}",
                             help="두꺼운 커튼은 '양옆으로 걷힌 두꺼운 커튼 + 창의 얇은 흰 커튼'으로 바꾸고, cinematic·moody 같은 화면 꾸밈말은 지웁니다. dark·glossy 처럼 물건 묘사일 수 있는 말은 그대로 두니 02 캐스팅의 장소 칸에서 직접 고칩니다. 그림은 그대로입니다."):
                    for it in t_fixable:
                        it["info"]["prompt_en"] = tone_fix_prompt(it["info"].get("prompt_en", ""))
                    save(work)
                    st.rerun()
            groups = [("master", "② 장소 마스터"), ("view", "③ 장소 시점"), ("still", f"④ EP {ep_no} 스틸")]
            chosen = []
            for kind, title in groups:
                rows = [it for it in t_items if it["kind"] == kind]
                if not rows:
                    continue
                n_p = sum(1 for it in rows if it["pending"])
                st.markdown(f"**{title}** · 다시 만들 것 {n_p} / {len(rows)}")
                cols = st.columns(4)
                for i, it in enumerate(rows):
                    with cols[i % 4]:
                        data = img_bytes(it["info"]["pick"]) if it["info"].get("pick") else None
                        if data:
                            st.image(data, width="stretch")
                        if not it["pending"]:
                            st.markdown(f"<span class='tag ok'>톤 맞음</span> <span class='small'>{it['label']}</span>", unsafe_allow_html=True)
                            continue
                        if it.get("blocked"):
                            st.markdown(f"<span class='tag todo'>{it['blocked']}</span> <span class='small'>{it['label']}</span>", unsafe_allow_html=True)
                            continue
                        if st.checkbox(f"{it['label']} 다시 만들기", value=True, key=f"tone_ck_{ep_no}_{it['id']}"):
                            chosen.append(it)
                        new_c = [k for k in it["info"].get("cands", []) if k in set(work.get("tone_keys", [])) and k != it["info"].get("pick")]
                        if new_c and it["kind"] != "still":       # 새로 만든 장소 후보: 여기서 바로 확정
                            st.caption("새 후보 — 마음에 드는 것을 확정합니다")
                            for k in new_c[-2:]:
                                d_ = img_bytes(k)
                                if d_:
                                    st.image(d_, width="stretch")
                                if st.button("이걸로 확정", key=f"tone_pk_{k}"):
                                    it["info"]["pick"] = k
                                    save(work)
                                    st.rerun()
            _ch_ids = {it["id"] for it in chosen}
            unchecked_ = [it for it in t_pend if not it.get("blocked") and it["id"] not in _ch_ids]
            n_loc = sum(1 for it in chosen if it["kind"] != "still")
            n_st = sum(1 for it in chosen if it["kind"] == "still")
            n_img = n_loc * 2 + n_st * n_c
            price = TONE_PRICE.get(quality)
            cost_txt = f"약 ${n_img * price:.2f} ({quality} 기준)" if price else f"{quality} 품질 금액은 확인 안 됨"
            if n_st and t_loc_pend:
                st.markdown("<span class='tag todo'>순서</span> <span class='small'>장소가 아직 예전 톤입니다. 스틸은 장소를 새로 확정한 뒤에 만들어야 새 빛이 들어갑니다. "
                            "지금은 장소만 다시 만들고, 스틸 체크는 장소 확정 뒤에 반영됩니다.</span>", unsafe_allow_html=True)
                n_st, n_img = 0, n_loc * 2
                cost_txt = f"약 ${n_img * price:.2f} ({quality} 기준)" if price else cost_txt
            b1, b2 = st.columns(2)
            with b1:
                if st.button(f"체크한 것 다시 만들기 (장소 {n_loc}곳 × 후보 2장 · 스틸 {n_st}컷 · {n_img}장 · {cost_txt})",
                             key=f"tone_go_{ep_no}", type="primary" if n_img else "secondary",
                             disabled=not (KEYS.get("OPENAI_API_KEY") and n_img)):
                    st.session_state["tone_ask"] = ep_no
            with b2:
                if st.button(f"체크 안 한 것 그대로 통과 ({len(unchecked_)}개)", key=f"tone_pass_{ep_no}", disabled=not unchecked_,
                             help="예전 톤 그림이지만 이 그림으로 가겠다는 표시입니다. 그 그림을 바꾸면 다시 점검 대상이 됩니다."):
                    for it in unchecked_:
                        it["info"]["tone_pass"] = it["info"]["pick"]
                    save(work)
                    st.rerun()
            if st.session_state.get("tone_ask") == ep_no:
                st.markdown(f"<span class='tag fix'>확인</span> <span class='small'>{n_img}장을 만듭니다 ({cost_txt}). "
                            "장소는 후보 2장씩 만들고, 위에서 마음에 드는 후보를 직접 확정합니다. 스틸은 자동 검수 뒤 바로 확정됩니다. "
                            "생성 요청은 실패해도 다시 보내지 않습니다.</span>", unsafe_allow_html=True)
                y_, n__ = st.columns(2)
                with y_:
                    tone_go = st.button("네, 만듭니다", type="primary", key=f"tone_yes_{ep_no}")
                with n__:
                    if st.button("취소", key=f"tone_no_{ep_no}"):
                        st.session_state.pop("tone_ask", None)
                        st.rerun()
                if tone_go:
                    st.session_state.pop("tone_ask", None)
                    loc_jobs = [it for it in chosen if it["kind"] != "still"]
                    st_jobs = [it for it in chosen if it["kind"] == "still"] if not t_loc_pend else []
                    with st.status(f"청춘영화 톤으로 {n_img}장 만드는 중…") as s_:
                        def one_loc(it):
                            info = it["info"]
                            p = info.get("prompt_en", "")
                            try:
                                if it["kind"] == "view":
                                    return imagegen.edit(KEYS["OPENAI_API_KEY"], imagegen.LOC_VIEW + p,
                                                         [("master.jpg", img_bytes(locs_[it["lid"]]["pick"]))], "9:16", quality,
                                                         style="location", model=KEYS.get("IMAGE_MODEL", ""))
                                if info.get("dressing_en") and info["dressing_en"] not in p:
                                    p += " Set dressing: " + info["dressing_en"]
                                if info.get("_emblem"):
                                    return imagegen.edit(KEYS["OPENAI_API_KEY"], cutter.no_logo_words(p) + " " + cutter.EMBLEM_MASTER,
                                                         [("emblem.jpg", img_bytes(info["_emblem"]))], "16:9", quality,
                                                         style="location", model=KEYS.get("IMAGE_MODEL", ""))
                                return imagegen.generate(KEYS["OPENAI_API_KEY"], p, "16:9", quality, style="location")
                            except Exception as ex:
                                return ex
                        locs_ = work.get("loc", {})
                        if loc_jobs:
                            with ThreadPoolExecutor(4) as ex:
                                res_ = list(ex.map(one_loc, [it for it in loc_jobs for _ in range(2)]))
                            for it, r in zip([it for it in loc_jobs for _ in range(2)], res_):
                                if isinstance(r, Exception):
                                    st.error(f"{it['label']}: {r}")
                                    continue
                                k = f"works/{work['id']}/{it['path']}/cand_{uuid.uuid4().hex[:6]}.jpg"
                                store.put_bytes(k, r, "image/jpeg")
                                it["info"].setdefault("cands", []).append(k)
                            save(work)
                        if st_jobs:
                            make([(it["cut"], cutter.still_prompt(it["cut"], castdesc, locdesc, [n for n, _ in refs_for(it["cut"])], propdesc,
                                                                  look_text(work, it["cut"]), set(set_loc(work)), prop_texts(work)),
                                   refs_for(it["cut"])) for it in st_jobs])
                            finish()
                        s_.update(label="다시 만들기 완료 · 장소는 위에서 새 후보를 확정합니다", state="complete")
                    st.rerun()

    with c3:
        st.write("")
        label = f"① EP {ep_no} 그림 만들기 ({len(missing)}컷)" if missing else f"EP {ep_no} 그림 완료 · {picked}/{len(cuts)}컷 확정"
        if t_loc_pend and missing:
            st.caption("장소를 청춘영화 톤으로 새로 확정한 뒤에 열립니다 (위 톤 점검).")
        if st.button(label, type="primary" if missing else "secondary", disabled=not (KEYS.get("OPENAI_API_KEY") and missing) or bool(t_loc_pend)):
            with st.status(f"EP {ep_no} 스틸 {len(missing) * n_c}장 생성{' · 자동 검수' if AUTO_QC else ''} 중… (4컷씩 동시, 2~6분)") as s:
                make([(c, cutter.still_prompt(c, castdesc, locdesc, [n for n, _ in refs_for(c)], propdesc, look_text(work, c), set(set_loc(work)), prop_texts(work)), refs_for(c)) for c in missing])
                finish()
                s.update(label="생성 완료", state="complete")
            st.rerun()
    lack_ = [it["label"] for it in prep_items(work, str(ep_no), {l["id"]: l["name"] for l in B["locations"]}) if not it["ready"]]
    if lack_:
        st.markdown(f"<span class='tag fix'>준비물 그림 없음 {len(lack_)}개</span> <span class='small'>{' · '.join(lack_[:6])}"
                    " — 이대로 만들면 글 설명으로만 들어가 컷마다 달라질 수 있습니다. 03 콘티의 '이 화 준비물'에서 한 번에 만들 수 있습니다.</span>", unsafe_allow_html=True)
    st.caption("버튼 한 번에 한 화만 만듭니다. 만든 직후 자동 검수를 거쳐 합격한 그림이 확정됩니다. 빨간 표시가 남은 컷만 보면 됩니다.")

    chain = st.session_state.get("auto_fix") or {}
    if chain.get("ep") == ep_no and chain.get("stage") == "still":     # 자동 고치기: 처리 방식이 바뀐 컷의 새 스틸 → 영상으로
        if missing and KEYS.get("OPENAI_API_KEY"):
            with st.status(f"처리 방식이 바뀐 컷 {len(missing)}개의 새 스틸을 만드는 중… (자동)") as s:
                make([(c, cutter.still_prompt(c, castdesc, locdesc, [n for n, _ in refs_for(c)], propdesc, look_text(work, c), set(set_loc(work)), prop_texts(work)), refs_for(c)) for c in missing])
                finish()
                s.update(label="새 스틸 완료", state="complete")
        cs_, rc_, pk_ = still_state(ep_no)
        if pk_ == len(cs_):
            st.session_state["auto_fix"] = {**chain, "stage": "clip"}
            jump("clip", ep_no)
        st.session_state.pop("auto_fix", None)              # 스틸을 만들지 못했으면 멈추고 화면에 남긴다
        st.error("새 스틸을 만들지 못해 자동 고치기를 멈췄습니다. 위 '① 그림 만들기'를 누르면 이어서 진행됩니다.")
    have = [c for c in cuts if rec.get(c["id"], {}).get("pick")]
    bad_cuts = [c for c in cuts if qc_bad(rec.get(c["id"], {}))]
    unchecked = [c for c in have if not rec[c["id"]].get("qc")]
    ep_steps(work, ep_no, "still")
    # 화면 컷(휴대폰·노트북)인데 예전 규칙으로 그려 화면이 비스듬한 그림: 정면 한가운데 구도로 다시 그릴 대상
    screen_old = [c for c in cuts if c.get("screen_text") and rec.get(c["id"], {}).get("pick")
                  and "exact center of the frame" not in (rec[c["id"]].get("prompt") or "")]
    if missing:
        guide(f"<b>① EP {ep_no} 그림 만들기 ({len(missing)}컷)</b> — 컷마다 첫 장면을 그리고 자동으로 검수합니다 (2~6분).")
    elif bad_cuts:
        guide(f"<b>② 불합격 컷 고치기 ({len(bad_cuts)}컷)</b> — 검수에서 떨어진 컷만 고쳐서 다시 그립니다.")
    elif screen_old:
        guide(f"<b>③ 화면 컷 {len(screen_old)}개 정면으로 다시 그리기</b> — 휴대폰·노트북 화면이 비스듬한 그림({', '.join(c['id'] for c in screen_old)})을 "
              "화면이 정면 한가운데에 오는 구도로 다시 그립니다. 다른 컷은 건드리지 않습니다.")
    else:
        guide("그림이 모두 확정됐습니다. 아래 노란 버튼으로 다음 단계로 갑니다.", done=True)
        next_button(work, "still", ep_no)
    if screen_old and not missing:
        if st.button(f"③ 화면 컷 {len(screen_old)}개 정면으로 다시 그리기", type="primary" if not bad_cuts else "secondary",
                     disabled=not KEYS.get("OPENAI_API_KEY"), key="screen_front"):
            with st.status(f"화면 컷 {len(screen_old)}개를 정면 구도로 다시 그리는 중…") as s:
                for c in screen_old:
                    rec[c["id"]].pop("prompt", None)
                    st.session_state.pop(f"sp_{c['id']}", None)
                make([(c, cutter.still_prompt(c, castdesc, locdesc, [n for n, _ in refs_for(c)], propdesc, look_text(work, c), set(set_loc(work)), prop_texts(work)),
                       refs_for(c)) for c in screen_old])
                finish()
                s.update(label="다시 그리기 완료", state="complete")
            st.rerun()
    q1, q2, q3 = st.columns([1, 1, 2])
    with q1:
        if st.button(f"검수만 하기 ({len(have)}컷 · 그림 비용 없음)", disabled=not (KEYS.get("ANTHROPIC_API_KEY") and have),
                     help="이미 확정된 그림을 다시 만들지 않고 검수만 합니다. 예전에 만든 화를 점검할 때 씁니다."):
            with st.status(f"EP {ep_no} {len(have)}컷 검수 중… (4컷씩 동시)") as s:
                def judge(c):
                    cell = rec[c["id"]]
                    try:
                        return qc.judge_still(KEYS["ANTHROPIC_API_KEY"], img_bytes(cell["pick"]),
                                              [(n, img_bytes(k)) for n, k in refs_for(c)], c,
                                              cell.get("prompt") or cutter.still_prompt(c, castdesc, locdesc, [n for n, _ in refs_for(c)], propdesc, look_text(work, c), set(set_loc(work)), prop_texts(work)), MODEL)
                    except Exception as ex:
                        return {"pass": True, "items": {}, "fails": [], "note": f"검수 오류: {str(ex)[:120]}"}
                with ThreadPoolExecutor(4) as ex:
                    res = list(ex.map(judge, have))
                for c, r in zip(have, res):
                    cell = rec[c["id"]]
                    cell["qc"] = r
                    cell.setdefault("qc_by", {})[cell["pick"]] = r
                    cell.pop("qc_ok", None)
                finish()
                s.update(label=f"검수 완료 · 불합격 {sum(1 for r in res if not r['pass'])}컷", state="complete")
            st.rerun()
    with q2:
        if st.button(f"② 불합격 컷 고치기 ({len(bad_cuts)}컷)", disabled=not (KEYS.get("OPENAI_API_KEY") and bad_cuts),
                     type="primary" if bad_cuts else "secondary"):
            with st.status(f"불합격 {len(bad_cuts)}컷을 고쳐 다시 만드는 중… (컷당 최대 {1 + QC_RETRY}회)") as s:
                make([(c, qc.fix_prompt(rec[c["id"]].get("prompt") or cutter.still_prompt(c, castdesc, locdesc, [n for n, _ in refs_for(c)], propdesc, look_text(work, c), set(set_loc(work)), prop_texts(work)),
                                        rec[c["id"]]["qc"]), refs_for(c)) for c in bad_cuts])
                finish()
                s.update(label="다시 만들기 완료", state="complete")
            st.rerun()
    with q3:
        if have:
            ok_n = sum(1 for c in have if (rec[c["id"]].get("qc") or {}).get("pass") or rec[c["id"]].get("qc_ok"))
            st.markdown(f"<div class='small' style='margin-top:8px'>검수 합격 <b>{ok_n}</b> · 불합격 <b style='color:var(--fix)'>{len(bad_cuts)}</b>"
                        f" · 검수 전 <b>{len(unchecked)}</b></div>", unsafe_allow_html=True)

    made = [c for c in cuts if rec.get(c["id"], {}).get("cands")]
    if made:
        r1, r2 = st.columns([1, 3])
        with r1:
            if st.button(f"이 화 스틸 전체 다시 만들기 ({len(cuts)}컷)", key="still_redo",
                         help="콘티는 그대로 두고 이 화의 스틸을 모두 새로 만듭니다. 지금 스틸과 영상은 보관함으로 옮깁니다."):
                st.session_state["still_redo_ask"] = ep_no
        if st.session_state.get("still_redo_ask") == ep_no:
            with r2:
                st.markdown(f"<span class='tag fix'>확인</span> <span class='small'>EP {ep_no} 스틸 {len(made)}컷과 이 화의 영상을 보관함으로 옮기고 "
                            f"{len(cuts)}컷을 새로 만듭니다 (high 기준 약 ${len(cuts) * 0.165:.1f}, 다시 만들기 제외). "
                            "배경·소품이 흔들려서 다시 하는 경우에는 03 콘티에서 '콘티 다시 만들기'를 먼저 하는 것이 맞습니다 (장소 시점이 콘티에서 정해짐).</span>",
                            unsafe_allow_html=True)
                y, n_ = st.columns(2)
                with y:
                    go_redo = st.button("네, 전체 다시 만들기", type="primary", key="still_redo_yes", disabled=not KEYS.get("OPENAI_API_KEY"))
                with n_:
                    if st.button("취소", key="still_redo_no"):
                        st.session_state.pop("still_redo_ask", None)
                        st.rerun()
            if go_redo:
                st.session_state.pop("still_redo_ask", None)
                k = str(ep_no)
                for box in ("stills", "clips"):
                    if work.get(box, {}).get(k):
                        work.setdefault(box + "_old", {}).setdefault(k, []).append({"at": now(), "data": work[box].pop(k)})
                for st_k in ("still", "clip", "still_qc", "clip_qc"):
                    eps_state.setdefault(k, {}).pop(st_k, None)
                for c in cuts:
                    st.session_state.pop(f"sp_{c['id']}", None)
                save(work)
                cuts, rec, picked = still_state(ep_no)
                with st.status(f"EP {ep_no} 스틸 {len(cuts) * n_c}장 새로 생성{' · 자동 검수' if AUTO_QC else ''} 중… (4컷씩 동시)") as s_:
                    make([(c, cutter.still_prompt(c, castdesc, locdesc, [n for n, _ in refs_for(c)], propdesc, look_text(work, c), set(set_loc(work)), prop_texts(work)), refs_for(c)) for c in cuts])
                    finish()
                    s_.update(label="생성 완료", state="complete")
                st.rerun()
    old_p = [c for c in cuts if rec.get(c["id"], {}).get("prompt")]
    if old_p and st.button(f"이 화 지시문 전체 새로 쓰기 ({len(old_p)}컷 · 비용 없음)",
                           help="엔진 규칙·소품·기준 그림이 바뀐 뒤에 누릅니다. 그림은 그대로 두고 지시문만 지금 규칙으로 다시 조립합니다. 그다음 다시 만들 컷만 '이 컷 다시'를 누르세요."):
        for c in old_p:
            rec[c["id"]].pop("prompt", None)
            st.session_state.pop(f"sp_{c['id']}", None)
        save(work)
        st.rerun()
    st.markdown(f"**EP {ep_no}** · {parsed['episodes'][ep_no - 1]['emotion']} · <span class='hook'>{parsed['episodes'][ep_no - 1]['hook']}</span>", unsafe_allow_html=True)
    cols = st.columns(4)
    for i, c in enumerate(cuts):
        cell = rec.get(c["id"], {})
        refs = refs_for(c)
        with cols[i % 4]:
            q = cell.get("qc")
            if not q:
                qtag = ""
            elif cell.get("qc_ok"):
                qtag = "<span class='tag ok'>통과 처리</span>"
            elif q.get("pass"):
                qtag = "<span class='tag ok'>검수 합격</span>" + (f"<div class='s'>{q['note']}</div>" if q.get("note") else "")
            else:
                qtag = f"<span class='tag fix'>불합격</span><div class='s' style='color:var(--fix)'>{qc.label(q)}</div>"
            st.markdown(f"<div class='cut'><div class='h'>{c['id']} · {c['size']}<span class='d'>{c['dur']}s</span> "
                        f"<span class='tag {'mv' if c['motion'] == 'video' else 'ok'}'>{cutter.MOTIONS[c['motion']]}</span></div>"
                        f"<div class='s'><b>첫 장면</b> {c.get('frame_ko') or c['action']}</div>"
                        + (f"<div class='s'><b>분장·의상</b> {', '.join(f'{w} · {l}' for w, l in c['looks'].items())}</div>" if c.get("looks") else "") +
                        f"<div class='s'>기준 그림: {', '.join(n for n, _ in refs) or '없음 (지시문만)'}</div>{qtag}</div>", unsafe_allow_html=True)
            if cell.get("pick"):
                data = img_bytes(cell["pick"])
                if data:
                    st.image(data, width="stretch")
            if qc_bad(cell) and st.button("이대로 통과", key=f"sok_{c['id']}", help="검수 판정이 틀렸을 때 사람이 통과시킵니다."):
                cell["qc_ok"] = True
                finish()
                st.rerun()
            others = [k for k in cell.get("cands", []) if k != cell.get("pick")]
            if others:
                oc = st.columns(min(3, len(others)))
                for j, k in enumerate(others[-3:]):
                    with oc[j]:
                        d = img_bytes(k)
                        if d:
                            st.image(d, width="stretch")
                        qk = cell.get("qc_by", {}).get(k)
                        if qk:
                            st.caption("합격" if qk.get("pass") else "불합격")
                        if st.button("이걸로", key=f"spk_{k}"):
                            set_pick(cell, k)
                            finish()
                            st.rerun()
            upc = st.file_uploader(f"{c['id']} 그림 직접 올리기", type=["png", "jpg", "jpeg", "webp"], key=f"sup_{c['id']}",
                                   help="에이전트·ChatGPT에서 만든 이 컷 그림을 올리면 바로 이 컷의 확정 그림이 됩니다 (청춘영화 톤 점검에서도 새 그림으로 셉니다).")
            if upc is not None and not st.session_state.get(f"done_{upc.file_id}"):
                from io import BytesIO
                from PIL import Image
                im = Image.open(BytesIO(upc.getvalue())).convert("RGB")
                im.thumbnail((2048, 2048))
                buf = BytesIO()
                im.save(buf, "JPEG", quality=92)
                k = f"works/{work['id']}/still/ep{ep_no:03d}/{c['id']}_up{uuid.uuid4().hex[:6]}.jpg"
                store.put_bytes(k, buf.getvalue(), "image/jpeg")
                cell = rec.setdefault(c["id"], {})
                cell.setdefault("cands", []).append(k)
                set_pick(cell, k)
                st.session_state[f"done_{upc.file_id}"] = True
                finish()
                st.rerun()
            with st.expander("지시문 · 다시 만들기"):
                base_p = cell.get("prompt") or cutter.still_prompt(c, castdesc, locdesc, [n for n, _ in refs], propdesc, look_text(work, c), set(set_loc(work)), prop_texts(work))
                if cell.get("prompt") and st.button("지시문 새로 쓰기 (지금 규칙·소품·기준 그림으로)", key=f"snew_{c['id']}",
                                                    help="예전 규칙으로 만든 지시문을 버리고 새로 조립합니다. 그다음 '이 컷 다시'를 누르세요."):
                    cell.pop("prompt", None)
                    st.session_state.pop(f"sp_{c['id']}", None)
                    save(work)
                    st.rerun()
                p2 = st.text_area("지시문", base_p, key=f"sp_{c['id']}", height=160, label_visibility="collapsed")
                st.caption(f"에이전트·ChatGPT용 전체 지시문 — 기준 그림을 이 순서로 함께 넣습니다: {', '.join(n for n, _ in refs) or '없음'}")
                st.code(imagegen.chatgpt_prompt(p2, "cut", "9:16"), language=None, wrap_lines=True)
                bad = imagegen.banned_in(p2)
                if bad:
                    st.markdown(f'<span class="tag fix">금지어</span> {" · ".join(bad)}', unsafe_allow_html=True)
                if st.button("이 컷 다시", key=f"sre_{c['id']}", disabled=not (KEYS.get("OPENAI_API_KEY") and not bad)):
                    with st.spinner(f"{c['id']} 다시 만드는 중…"):
                        make([(c, p2, refs)])
                        finish()
                    st.rerun()
    if picked == len(cuts) and todo and ep_no in todo:
        finish()
    nxt = [n for n in todo if n != ep_no]
    if eps_state.get(str(ep_no), {}).get("still") == "done" and nxt and st.button(f"다음 화로 (EP {nxt[0]})"):
        st.session_state["still_ep_next"] = nxt[0]
        st.rerun()

# ===== 06 영상 =====
elif cur == "clip":
    allcuts = work.get("cuts", {})
    stills = work.get("stills", {})
    clips = work.setdefault("clips", {})
    eps_state = work.setdefault("eps", {})
    ready = [e["ep"] for e in parsed["episodes"] if eps_state.get(str(e["ep"]), {}).get("still") == "done"]
    done_n = sum(1 for v in eps_state.values() if v.get("clip") == "done")
    brief("clip", f"영상 완료 {done_n} / {len(parsed['episodes'])}화")
    if not ready:
        st.info("04 콘티 그림에서 모든 컷 그림이 확정된 화가 있어야 합니다.")
        st.stop()
    TOKEN = KEYS.get("REPLICATE_API_TOKEN", "")
    VMODEL = KEYS.get("REPLICATE_VIDEO_MODEL", "") or videogen.DEFAULT_MODEL
    if not TOKEN:
        st.warning("Streamlit 시크릿에 REPLICATE_API_TOKEN 을 넣으면 영상 생성 버튼이 열립니다.")
    known_c = {c["name"] for c in B["characters"]}
    castdesc = {c: (work.get("cast", {}).get(c, {}).get("prompt_en", "") or c).split(".")[0] for c in known_c}

    todo = [n for n in ready if eps_state.get(str(n), {}).get("clip") != "done"]
    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        if "clip_ep_next" in st.session_state:
            st.session_state["clip_ep"] = st.session_state.pop("clip_ep_next")
        dflt = st.session_state.get("clip_ep", todo[0] if todo else ready[0])
        ep_no = st.selectbox("화", ready, index=ready.index(dflt) if dflt in ready else 0, key="clip_ep",
                             format_func=lambda n: f"EP {n}" + (" ✓" if eps_state.get(str(n), {}).get("clip") == "done" else ""))
    _tp = [it for it in tone_items(work, ep_no) if it["pending"]]
    if _tp:
        st.error(f"EP {ep_no} 청춘영화 톤 점검이 끝나지 않았습니다 · 다시 만들 것 {len(_tp)}개 "
                 f"({', '.join(it['label'] for it in _tp[:8])}{' …' if len(_tp) > 8 else ''}). 점검이 끝나야 이 화 영상을 만듭니다.")
        if st.button("04 콘티 그림의 톤 점검으로 가기", type="primary", key="tone_jump"):
            jump("still", ep_no)
        st.stop()
    cuts = cutter.fix_screens(allcuts[str(ep_no)]["cuts"])   # 화면 글자 컷은 정지 컷 (영상을 만들지 않음)
    with st.expander("Morphic 연결 시험 (Replicate 교체 준비 · 비용 없음)"):
        st.markdown("<div class='small'>Streamlit 시크릿에 MORPHIC_API_KEY 를 넣고 누릅니다. 도구 목록과 프로젝트 목록만 읽어 오므로 크레딧이 들지 않습니다. "
                    "나온 결과를 그대로 복사해 Claude 에게 보내 주시면, 그 응답 모양에 맞춰 영상 연결을 만듭니다.</div>", unsafe_allow_html=True)
        if st.button("연결 시험", disabled=not KEYS.get("MORPHIC_API_KEY"), key="morphic_test"):
            from src import morphic
            with st.spinner("Morphic 에 묻는 중…"):
                try:
                    c1_, r1_ = morphic.catalog(KEYS["MORPHIC_API_KEY"])
                    c2_, r2_ = morphic.call(KEYS["MORPHIC_API_KEY"], "list_projects")
                    names = [t.get("name") for t in (r1_.get("tools") if isinstance(r1_, dict) else []) or [] if isinstance(t, dict)]
                    st.session_state["morphic_res"] = {"catalog_status": c1_, "tool_names": names or str(r1_)[:1500],
                                                       "list_projects_status": c2_, "list_projects": r2_ if isinstance(r2_, dict) else str(r2_)[:1500]}
                except Exception as ex:
                    st.session_state["morphic_res"] = {"error": str(ex)[:500]}
        if st.session_state.get("morphic_res"):
            _mr = st.session_state["morphic_res"]
            if _mr.get("catalog_status") == 403 or "direct_api_disabled" in json.dumps(_mr, ensure_ascii=False):
                st.warning("아직 Direct API 가 이 조직에 켜지지 않았습니다 (403). Morphic 쪽 활성화 회신을 기다리면 됩니다.")
            st.code(json.dumps(_mr, ensure_ascii=False, indent=1)[:6000], language="json")
    with st.expander("설정 (기본값 그대로 두면 됩니다)"):
        mode = st.selectbox("화질", ["pro", "standard"], format_func=lambda m: {"standard": "720p (시험용)", "pro": "1080p (기본 · 4K 업스케일 대비)"}[m],
                            help="720p로 시험한 테이크를 1080p로 다시 만들면 다른 움직임이 나옵니다. 본편은 처음부터 1080p로 만듭니다.")
        all_on = st.checkbox("모든 컷을 영상으로 만들기 (끄면 일부 컷만 영상 · 나머지는 정지 그림에 카메라 움직임)", value=cutter.ALL_MOVE, key="all_move_box")
        tk_new = st.radio("말하는 컷", ["omni", "kling"], index=0 if work.get("talk_model", "omni") != "kling" else 1, horizontal=True, key="talk_kind_box",
                          format_func=lambda k: {"omni": "더빙 음성에 입 맞추기 (OmniHuman 1.5)", "kling": "입만 움직임 (Kling, 음성과 맞지 않음)"}[k])
    if tk_new != work.get("talk_model", "omni"):
        work["talk_model"] = tk_new
        save(work)
        st.rerun()
    if all_on != cutter.ALL_MOVE:
        work["all_move"] = cutter.ALL_MOVE = all_on
        save(work)
    if cutter.apply_move(cuts, cutter.ALL_MOVE):       # 이미 만든 콘티에도 적용 (원래 배정은 motion0 에 보관)
        if work["eps"].get(str(ep_no), {}).get("clip") == "done":
            work["eps"][str(ep_no)]["clip"] = "doing"
        save(work)
    drec0 = work.get("dubs", {}).get(str(ep_no), {})
    for c in cuts:
        c["talk"] = cutter.is_talk(c)
        c["clip_sec"] = cutter.talk_seconds(c, drec0.get(c["id"], {}).get("sec"))
    rec = clips.setdefault(str(ep_no), {})
    srec = stills.get(str(ep_no), {})
    moving = [c for c in cuts if c["motion"] in ("move", "video")]
    TALK_KIND = work.get("talk_model", "omni")          # 말하는 컷 방식: omni = 더빙 음성에 입 맞추기, kling = 입만 움직임
    def lip(c) -> bool:
        """더빙 음성에 입을 맞춰 만드는 컷."""
        return TALK_KIND != "kling" and bool(c.get("talk"))
    def stale(c) -> bool:
        """영상을 만든 뒤에 스틸이 바뀐 컷(영상이 예전 스틸에서 시작) 또는 립싱크 뒤에 더빙이 바뀐 컷: 다시 만들어야 한다."""
        cell = rec.get(c["id"], {})
        if cell.get("key") and cell.get("still") and cell["still"] != srec.get(c["id"], {}).get("pick"):
            return True
        return bool(cell.get("key") and cell.get("dub_key") and cell["dub_key"] != drec0.get(c["id"], {}).get("key"))

    def relip(c) -> bool:
        """입만 움직이게 만든 예전 영상이 있는 말하는 컷: 더빙이 있으면 음성에 맞춰 다시 만든다 (직접 올린 영상은 그대로)."""
        cell = rec.get(c["id"], {})
        return bool(lip(c) and cell.get("key") and not cell.get("lipsync") and not cell.get("manual") and drec0.get(c["id"], {}).get("key"))

    for _cid, _cell in rec.items():                     # v1.4 데이터: 립싱크 요청이 실패했는데 표시만 남은 컷을 바로잡는다
        if _cell.get("lipsync") and "lip_takes" not in _cell:
            good = _cell.get("status") == "succeeded" and _cell.get("takes") and _cell.get("key") == _cell["takes"][-1]
            _cell["lip_takes"] = [_cell["key"]] if good else []
            _cell["lipsync"] = bool(good)
            _cell["lip_job"] = True

    waiting = [c for c in moving if lip(c) and not drec0.get(c["id"], {}).get("key") and not rec.get(c["id"], {}).get("key")]   # 더빙이 아직 없는 말하는 컷
    wait_ids = {c["id"] for c in waiting}
    missing = [c for c in moving if c["id"] not in wait_ids
               and (not rec.get(c["id"], {}).get("key") or stale(c) or relip(c) or rec.get(c["id"], {}).get("rescan_bad")
                    or rec.get(c["id"], {}).get("redo"))]          # redo = 사람이나 완성본 검수가 '다시 만들기'로 표시한 컷
    chain = st.session_state.get("auto_fix") or {}
    chain_here = chain.get("ep") == ep_no and chain.get("stage") == "clip"      # 09·08 에서 넘어온 자동 고치기: 영상 → 편집 → 확인
    running = {cid: r["get"] for cid, r in rec.items() if r.get("get") and r.get("status") not in videogen.DONE}

    cutmap = {c["id"]: c for c in cuts}
    conv = {"still": [], "clip": []}                  # 이번 실행에서 처리 방식이 바뀐 컷 → 거쳐야 할 단계

    def convert(cid, why):
        """립싱크가 1번 다시 만들어도 실패한 컷: 같은 방식으로 다시 뽑지 않고 처리 방식을 바꾼다 (뒷모습 → 새 스틸, 속마음 → 영상만)."""
        c = cutmap[cid]
        lis = cutter.pick_listener(cuts, c)
        nxt = apply_mode(work, str(ep_no), c, cutter.lip_fallback(c, lis), why, auto=True, listener=lis)
        c["talk"] = cutter.is_talk(c)
        if nxt:
            conv[nxt].append(cid)

    def after_conv() -> bool:
        """처리 방식이 바뀐 컷이 있으면 자동으로 다음 단계로 (새 스틸 → 영상 → 편집). 옮겨 갔으면 True."""
        if not (conv["still"] or conv["clip"]):
            return False
        nxt = "still" if conv["still"] else "clip"
        st.session_state["auto_fix"] = {"ep": ep_no, "stage": nxt, "round": int(chain.get("round", 0)),
                                        "cuts": sorted(set(chain.get("cuts", [])) | set(conv["still"]) | set(conv["clip"]))}
        if nxt == "still":
            jump("still", ep_no)
        st.rerun()
        return True

    def clip_bad(cell) -> bool:
        return bool(cell.get("fallback")) and not cell.get("qc_ok")

    def finish():
        ok = all(rec.get(c["id"], {}).get("key") and not stale(c) and not relip(c) and not rec[c["id"]].get("rescan_bad")
                 and not rec[c["id"]].get("redo") for c in moving if c["id"] not in wait_ids)
        e_s = eps_state.setdefault(str(ep_no), {})
        e_s["clip"] = "done" if ok else "doing"
        e_s["clip_qc"] = sum(1 for c in moving if clip_bad(rec.get(c["id"], {})))
        save(work)

    def motion_only(c, data):
        """Claude 검수를 끈 상태에서도 움직임(정지화면 여부)만은 엔진이 직접 잰다."""
        m = qc.motion(data, qc.use_seconds(c))
        if not qc.hard_fail(m, c):
            return {"pass": True, "items": {}, "fails": [], "note": "움직임만 확인 (Claude 검수 꺼짐)", "motion": m}
        return {"pass": False, "items": {"motion": False}, "motion": m,
                "fails": [{"item": "motion", "reason": qc.MOTION_KO[m["verdict"]], "fix_en": qc.GENERIC_FIX["motion"]}]}

    mouths = work.setdefault("mouth", {}).setdefault(str(ep_no), {})

    def mouth_box(c, still_b):
        """말하는 사람의 입 위치 (스틸이 바뀌면 다시 찾음). 못 찾으면 None."""
        pick = srec.get(c["id"], {}).get("pick")
        m = mouths.get(c["id"])
        if not m or m.get("pick") != pick:
            who = (c.get("dialogue") or {}).get("who", "")
            b = (lipcheck.find_mouth(KEYS["ANTHROPIC_API_KEY"], still_b, f"{who} — {castdesc.get(who, '')}"[:300], MODEL)
                 if KEYS.get("ANTHROPIC_API_KEY") and still_b else None)
            m = mouths[c["id"]] = {"pick": pick, "box": list(b) if b else None}
        return tuple(m["box"]) if m.get("box") else None

    def lip_audio(c):
        """말하는 컷에 넣는 음성: 앞에 0.1초 무음(편집에서 더빙이 0.1초 뒤에 나옴) + 컷 길이까지 뒷무음. → (음성, 초) 또는 (None, 0)."""
        dcell = drec0.get(c["id"], {})
        raw = store.get_bytes(dcell["key"]) if dcell.get("key") else None
        if not raw:
            return None, 0
        want = max(float(c.get("clip_sec") or c["dur"]), float(dcell.get("sec") or 0) + 0.4)
        return videogen.fit_audio(raw, min_sec=round(want, 2), max_sec=33.0, lead_ms=100), want

    def lip_check(cid, data, still_b):
        """립싱크 영상의 입이 대사에 맞춰 움직이는지 숫자로 잰다. 크게 어긋났으면 편집에서 음성을 옮길 값(sync_ms)을 남긴다."""
        c = cutmap[cid]
        aud, _ = lip_audio(c)
        if not aud:
            return None
        box = mouth_box(c, still_b)
        r = lipcheck.check_clip(data, aud, box)
        r["tiny"] = bool(box and (box[2] - box[0]) < 0.11)          # 전신 구도처럼 입이 작게 찍힌 컷: 재기 어려워 불합격으로 치지 않음
        rec[cid].pop("sync_ms", None)
        if r.get("verdict") == "ok" and (r.get("corr") or 0) >= 0.6 and abs(r.get("lag_ms") or 0) >= lipcheck.SHIFT_MIN and not r["tiny"]:
            rec[cid]["sync_ms"] = int(r["lag_ms"])
        return r

    def judge_take(cid, data):
        c = cutmap[cid]
        still = img_bytes(srec.get(cid, {}).get("pick", "")) if srec.get(cid, {}).get("pick") else None
        try:
            if not (AUTO_QC and still):
                q = motion_only(c, data)
            else:
                q = qc.judge_clip(KEYS["ANTHROPIC_API_KEY"], data, still, c, rec[cid].get("prompt", ""), MODEL, use_sec=qc.use_seconds(c))
        except Exception as ex:
            q = {"pass": True, "items": {}, "fails": [], "note": f"검수 오류: {str(ex)[:120]}"}
        if lip(c) and (rec[cid].get("lip_job") or rec[cid].get("manual")):      # 말하는 컷: 입이 대사에 맞춰 움직이는지
            try:
                lp = lip_check(cid, data, still)
            except Exception as ex:
                lp = {"verdict": "skip", "why": str(ex)[:100]}
            if lp:
                q["lip"] = lp
                if lp.get("verdict") == "none" and lp.get("found_box") and not lp.get("tiny"):
                    q["pass"] = False
                    q.setdefault("items", {})["lip"] = False
                    q.setdefault("fails", []).append({"item": "lip", "reason": f"입이 대사에 맞춰 움직이지 않음 (일치 {lp.get('corr')})", "fix_en": ""})
        return q

    def motion_of(cell) -> dict | None:
        return ((cell.get("qc_by") or {}).get(cell.get("key")) or cell.get("qc") or {}).get("motion")

    def rescan():
        """이미 만든 영상(움직임 검사 전 테이크)을 다시 재서, 정지화면·카메라만 움직인 컷을 찾아 표시한다."""
        found = []
        for c in moving:
            cell = rec.get(c["id"], {})
            if not cell.get("key") or stale(c):
                continue
            data = img_bytes(cell["key"])
            if not data:
                continue
            m = qc.motion(data, qc.use_seconds(c))
            q = dict((cell.get("qc_by") or {}).get(cell["key"]) or cell.get("qc") or {"pass": True, "items": {}, "fails": []})
            q["motion"] = m
            if qc.hard_fail(m, c):
                q["pass"] = False
                q["items"] = {**(q.get("items") or {}), "motion": False}
                q["fails"] = [f for f in (q.get("fails") or []) if f.get("item") != "motion"] + [
                    {"item": "motion", "reason": qc.MOTION_KO[m["verdict"]], "fix_en": qc.GENERIC_FIX["motion"]}]
                if not cell.get("qc_ok"):
                    cell["fallback"] = True
                    cell["rescan_bad"] = True
                    cell["prompt"] = qc.fix_prompt(cell.get("prompt") or cutter.video_prompt(c, castdesc), q)
                    found.append(c["id"])
            cell.setdefault("qc_by", {})[cell["key"]] = q
            cell["qc"] = q
        finish()
        return found

    def collect(jobs, box):
        """진행 중인 예측을 끝까지 기다렸다가 영상을 저장소에 넣고 자동 검수한다.
        불합격이면 이유를 지시문에 붙여 다시 만들고(컷당 QC_RETRY 회), 그래도 불합격이면 불합격 항목이 가장 적은 테이크를 남기고
        그 컷을 '정지+카메라로 전환' 표시한다 (편집에서 스틸을 씀). 창을 닫아도 '결과 불러오기'로 이어 받을 수 있다."""
        while jobs:
            def tick(res):
                n = sum(1 for r in res.values() if r.get("status") in videogen.DONE)
                box.update(label=f"영상 {n}/{len(jobs)}개 완료 (컷마다 1~5분)")
            res = videogen.wait_all(TOKEN, jobs, on_tick=tick)
            retry = []
            for cid, r in res.items():
                cell = rec.setdefault(cid, {})
                cell["status"] = r.get("status")
                if r.get("status") == "succeeded" and r.get("output"):
                    try:
                        data = videogen.download(r["output"])
                    except Exception as ex:          # 받기 실패: 예측 번호는 남아 있으니 '결과 불러오기'로 다시
                        cell["status"] = "processing"
                        st.error(f"{cid}: 영상 받기 실패 ({ex}). 잠시 뒤 '결과 불러오기'를 누르세요.")
                        continue
                    k = f"works/{work['id']}/clip/ep{ep_no:03d}/{cid}_{uuid.uuid4().hex[:6]}.mp4"
                    store.put_bytes(k, data, "video/mp4")
                    cell.setdefault("takes", []).append(k)
                    cell["key"] = k
                    cell.pop("manual", None)
                    if cell.get("lip_job"):
                        cell.setdefault("lip_takes", []).append(k)
                    cell["lipsync"] = k in cell.get("lip_takes", [])
                    box.update(label=f"{cid} 영상 검수 중…")
                    q = judge_take(cid, data)
                    cell["qc"] = q
                    cell.setdefault("qc_by", {})[k] = q
                    cell.pop("qc_ok", None)
                    lipfail = bool(cell.get("lip_job")) and (q or {}).get("items", {}).get("lip") is False
                    if not q or q["pass"]:
                        cell.pop("fallback", None)
                    elif lipfail and cell.get("tries", 0) >= 1:        # 립싱크 1번 다시 만들어도 실패 → 처리 방식 전환
                        convert(cid, f"립싱크 2번 실패 (일치 {(q.get('lip') or {}).get('corr')})")
                    elif cell.get("tries", 0) < QC_RETRY:
                        retry.append((cutmap[cid], qc.fix_prompt(cell.get("prompt", ""), q)))
                    else:                            # 다시 만들어도 불합격: 가장 나은 테이크 + 정지 컷 전환 표시
                        new = cell["takes"][int(cell.get("from_take", 0)):] or cell["takes"][-1:]   # 이번에 만든 테이크 안에서만 고른다 (예전 영상이 다시 나오지 않게)
                        lipnew = [t for t in new if t in cell.get("lip_takes", [])]
                        pool = lipnew if cell.get("lip_job") and lipnew else new        # 말하는 컷은 립싱크 테이크 안에서만
                        bk = min(pool, key=lambda t: qc.score(cell.get("qc_by", {}).get(t)))
                        cell["key"], cell["qc"] = bk, cell["qc_by"].get(bk)
                        cell["lipsync"] = bk in cell.get("lip_takes", [])
                        cell["fallback"] = not (cell["qc"] or {}).get("pass", True)
                elif r.get("status") in ("failed", "canceled"):
                    cell["error"] = str(r.get("error"))[:300]
                    if r.get("status") == "failed" and cell.get("tries", 0) < 1:   # 서버 쪽 실패는 같은 지시문으로 한 번 더
                        retry.append((cutmap[cid], cell.get("prompt", "")))
                    elif cell.get("lip_job") and not cell.get("key"):            # 립싱크 영상이 두 번 다 만들어지지 않음 → 전환
                        convert(cid, "립싱크 영상 생성 2번 실패")
            finish()
            if not retry:
                break
            box.update(label=f"불합격 {len(retry)}컷 고쳐서 다시 만드는 중…")
            jobs = launch(retry, again=True)

    def launch(targets, again: bool = False):
        """again=True 는 자동 검수 불합격으로 다시 만드는 경우 (시도 횟수를 이어서 셈)."""
        jobs = {}
        for c, prompt in targets:
            still = srec.get(c["id"], {}).get("pick")
            data = img_bytes(still) if still else None
            if not data:
                st.error(f"{c['id']}: 확정 스틸이 없습니다")
                continue
            dcell = drec0.get(c["id"], {})
            use_lip = lip(c) and bool(dcell.get("key"))
            try:
                if use_lip:          # 말하는 컷: 스틸 + 더빙 음성 → 음성에 입이 맞는 영상 (길이 = 컷 길이만큼 무음을 붙인 음성)
                    aud, want = lip_audio(c)
                    if not aud:
                        st.error(f"{c['id']}: 더빙 파일을 읽지 못했습니다")
                        continue
                    prompt = cutter.talk_prompt(c, castdesc)
                    p = videogen.start_talk(TOKEN, TALK_KIND, prompt, data, aud, int(want + 0.99))
                else:
                    p = videogen.start(TOKEN, prompt, data, videogen.clip_seconds(c.get("clip_sec") or c["dur"]), VMODEL, mode)
            except Exception as ex:
                st.error(f"{c['id']}: {ex}")
                continue
            old = rec.get(c["id"], {})
            keep = ("takes", "qc_by", "key") if old.get("still") in (None, still) else ("takes", "qc_by")   # 스틸이 바뀌었으면 예전 영상은 확정에서 뺌
            rec[c["id"]] = {**{k: v for k, v in old.items() if k in keep}, "still": still,
                            "tries": old.get("tries", 0) + 1 if again else 0,
                            "from_take": old.get("from_take", 0) if again else len(old.get("takes") or []),     # 이번 만들기의 첫 테이크 위치
                            "pred": p["id"], "get": p["get"], "status": p["status"], "prompt": prompt, "mode": mode,
                            "model": videogen.TALK_MODELS[TALK_KIND]["model"] if use_lip else VMODEL,
                            **({k: old[k] for k in ("lip_takes", "lipsync", "manual") if k in old and "key" in keep}),
                            **({"lip_fails": old["lip_fails"]} if old.get("lip_fails") else {}),
                            **({"dub_key": dcell["key"], "lip_job": True} if use_lip else {})}
            jobs[c["id"]] = p["get"]
        save(work)                      # 예측 번호를 먼저 저장 (창을 닫아도 이어 받기)
        return jobs

    with c3:
        st.write("")
        auto_make = bool(st.session_state.pop("run_make", False))
        if running:
            if st.button(f"① 진행 중인 영상 결과 불러오기 ({len(running)}컷)", type="primary", disabled=not TOKEN) or (chain_here and TOKEN):
                with st.status("Replicate 결과 확인 중…") as box:
                    collect(running, box)
                    box.update(label="확인 완료", state="complete")
                after_conv()
                st.rerun()
        else:
            # 비용 승인: 이 화에서 처음 만드는 영상이면 첫 컷 하나만 먼저 만들고, 감독님이 보고 승인해야 나머지를 만든다
            _es = eps_state.setdefault(str(ep_no), {})
            _fresh = not any(rec.get(c["id"], {}).get("key") for c in moving)
            _gate = bool(missing) and not _es.get("first_ok")
            targets = missing[:1] if (_gate and _fresh) else missing
            if not missing:
                label = f"EP {ep_no} 영상 완료 · {len(moving)}컷"
            elif _gate and _fresh:
                label = f"① 첫 컷 하나만 먼저 만들기 ({missing[0]['id']} · {videogen.clip_seconds(missing[0].get('clip_sec') or missing[0]['dur'])}초)"
            elif _gate:
                label = f"② 첫 컷 확인함 · 나머지 {len(missing)}컷 만들기"
            else:
                label = f"① EP {ep_no} 영상 만들기 ({len(missing)}컷)"
            pressed = st.button(label, type="primary" if missing else "secondary", disabled=not (TOKEN and missing))
            if _gate and not _fresh:
                st.caption("아래 첫 컷 영상을 보고 얼굴·옷·움직임이 맞으면 누릅니다. 틀렸으면 그 컷의 '다시 만들기'나 04 콘티 그림에서 고칩니다.")
            if (pressed or ((auto_make or chain_here) and not (_gate and _fresh))) and TOKEN and missing:
                if _gate and not _fresh:
                    _es["first_ok"] = True
                with st.status(f"EP {ep_no} 영상 {len(targets)}개 생성 시작…") as box:
                    jobs = launch([(c, rec[c["id"]].get("prompt") if rec.get(c["id"], {}).get("rescan_bad") and rec[c["id"]].get("prompt")
                                    else cutter.video_prompt(c, castdesc)) for c in targets])
                    if jobs:
                        collect(jobs, box)
                    for c in targets:                        # 만들지 못한 컷에 표시가 남아 자동 고치기가 끝없이 돌지 않게
                        rec.get(c["id"], {}).pop("redo", None)
                    finish()
                    save(work)
                    box.update(label="생성 끝", state="complete")
                after_conv()                                 # 처리 방식이 바뀐 컷이 있으면 새 스틸·영상부터
                if chain_here:                               # 자동 고치기: 이어서 편집으로
                    st.session_state["auto_fix"] = {**chain, "stage": "edit"}
                    jump("edit", ep_no)
                st.rerun()
            elif chain_here:                                 # 다시 만들 컷이 없으면 바로 편집으로
                st.session_state["auto_fix"] = {**chain, "stage": "edit"}
                jump("edit", ep_no)
    sec_all = sum(videogen.clip_seconds(c.get("clip_sec") or c["dur"]) for c in moving)
    sec_todo = sum(videogen.clip_seconds(c.get("clip_sec") or c["dur"]) for c in missing)
    with st.expander(f"예상 비용 · 이번에 만들 분량 {len(missing)}컷 · {sec_todo}초", expanded=bool(missing)):
        _p_new = st.number_input("영상 1초 단가 (USD · Replicate 요금표의 값을 넣으세요)", min_value=0.0, value=float(work.get("price_per_sec") or 0.0),
                                 step=0.01, format="%.3f", key="price_box",
                                 help="말 없는 컷과 말하는 컷의 모델 요금이 다르면 더 비싼 쪽을 넣으면 넉넉하게 잡힙니다.")
        if _p_new != float(work.get("price_per_sec") or 0.0):
            work["price_per_sec"] = _p_new
            save(work)
        if _p_new:
            st.markdown(f"이번 분량 **약 ${sec_todo * _p_new:,.2f}** · 이 화 전체 약 ${sec_all * _p_new:,.2f} · "
                        f"100화 기준 약 ${sec_all * _p_new * 100:,.0f} (이 화와 같은 분량이라고 칠 때)")
        else:
            st.caption("단가를 넣으면 이번 분량·이 화·100화 기준 예상 비용을 계산합니다. 엔진은 요금표를 알지 못해 값을 넣지 않았습니다.")
    n_lip = sum(1 for c in moving if lip(c))
    st.caption(f"확정 스틸을 첫 장면으로 씁니다. 영상 {len(moving)}컷 · 합계 {sec_all}초 (이번에 만들 분량 {len(missing)}컷 · {sec_todo}초), 초 단위로 과금됩니다. "
               f"말이 없는 컷은 {VMODEL}, 말하는 컷 {n_lip}개는 스틸과 더빙 음성으로 입이 맞는 영상을 만듭니다. "
               "화면 글자 컷만 정지 그림으로 둡니다. 버튼 한 번에 한 화만 진행합니다.")
    unscanned = [c for c in moving if rec.get(c["id"], {}).get("key") and not motion_of(rec[c["id"]])]
    fb = [c["id"] for c in moving if clip_bad(rec.get(c["id"], {}))]
    ep_steps(work, ep_no, "clip")
    if running:
        guide(f"<b>① 진행 중인 영상 결과 불러오기 ({len(running)}컷)</b> — 만들던 영상을 받아 와서 검수합니다.")
    elif missing and not eps_state.get(str(ep_no), {}).get("first_ok") and not any(rec.get(c["id"], {}).get("key") for c in moving):
        guide(f"<b>① 첫 컷 하나만 먼저 만들기</b> — 이 화에서 처음 만드는 영상입니다. 한 컷으로 얼굴·옷·움직임을 확인한 뒤 나머지 {len(missing) - 1}컷을 만듭니다.")
    elif missing and not eps_state.get(str(ep_no), {}).get("first_ok"):
        guide(f"<b>② 첫 컷 확인함 · 나머지 {len(missing)}컷 만들기</b> — 첫 컷이 맞으면 누릅니다. 예상 비용은 위 '예상 비용'에 있습니다.")
    elif missing:
        guide(f"<b>① EP {ep_no} 영상 만들기 ({len(missing)}컷 · {sec_todo}초 분량)</b> — 말 없는 컷과 말하는 컷을 알아서 나눠 만들고 자동으로 검수합니다 (10~20분).")
    elif waiting:
        guide(f"말하는 컷 {len(waiting)}개는 더빙 음성이 있어야 만들 수 있습니다. <b>{stage_label('dub')}</b> 를 먼저 만듭니다.")
        if st.button(f"더빙 만들러 가기 → {stage_label('dub')}", type="primary", key="go_dub_first"):
            jump("dub", ep_no)
    elif fb:
        guide(f"빨간 표시가 뜬 컷 {len(fb)}개({', '.join(fb)})만 아래에서 확인합니다. 컷 아래 <b>이 컷 다시</b> 또는 <b>영상 그대로 쓰기</b>.")
    else:
        guide("영상이 모두 준비됐습니다. 아래 노란 버튼으로 다음 단계로 갑니다.", done=True)
        next_button(work, "clip", ep_no)
    made_ids = [c["id"] for c in moving if rec.get(c["id"], {}).get("key")]
    if made_ids and not running:
        r1, r2 = st.columns([3, 1])
        with r1:
            pick_redo = st.multiselect("다시 만들 컷 고르기 (마음에 안 드는 컷 번호를 고릅니다)", made_ids, key=f"redo_pick_{ep_no}",
                                       placeholder="예: 1-7, 1-11")
        with r2:
            st.write("")
            if st.button(f"② 고른 컷 다시 만들기 ({len(pick_redo)}컷)", disabled=not (TOKEN and pick_redo), key="redo_go",
                         type="primary" if pick_redo and not missing else "secondary"):
                for cid in pick_redo:
                    rec[cid]["redo"] = True
                eps_state.setdefault(str(ep_no), {})["clip"] = "doing"
                save(work)
                st.session_state.pop(f"redo_pick_{ep_no}", None)
                st.session_state["run_make"] = True
                st.rerun()
    if waiting and missing:
        st.info(f"말하는 컷 {len(waiting)}개({', '.join(c['id'] for c in waiting)})는 더빙 음성이 있어야 만들 수 있습니다. "
                f"{stage_label('dub')} 를 만든 뒤 여기로 돌아와 ① 버튼을 한 번 더 누르면 그 컷들이 만들어집니다.")
    if fb:
        st.warning(f"정지+카메라로 바뀐 컷 {len(fb)}개: {', '.join(fb)} — 이 컷은 완성본에서 영상이 아니라 스틸에 카메라 움직임만 들어갑니다. "
                   "'영상 만들기'로 다시 만들거나, 판정이 틀렸으면 컷 아래 '영상 그대로 쓰기'를 누르세요.")
    with st.expander("고급 · 이미 만든 영상의 움직임 다시 재기" + (f" (미측정 {len(unscanned)}컷)" if unscanned else "")):
        if st.button("이 화 영상 움직임 검사", disabled=not any(rec.get(c['id'], {}).get('key') for c in moving),
                     help="이미 만든 영상에서 인물이 실제로 움직이는지 엔진이 직접 잽니다. 정지화면이거나 카메라만 움직인 컷은 다시 만들 컷으로 표시합니다."):
            with st.spinner("움직임 재는 중… (컷당 2~5초)"):
                bad = rescan()
            st.toast(f"정지화면·카메라만 움직인 컷 {len(bad)}개" + (f": {', '.join(bad)}" if bad else ""))
            st.rerun()

    # ── 콘솔 차선: 다른 곳(Morphic·Higgsfield·AICRON 등)에서 만든 영상을 받아 같은 자리에 넣는다 ──
    # ── 말하는 컷 모델 시험: 같은 스틸·같은 더빙으로 음성에 입을 맞추는 모델을 나란히 본다 ──
    with st.expander("고급 · 말하는 컷 모델 시험 (OmniHuman 1.5 / Wan 2.7)"):
        tests = work.setdefault("talk_tests", {}).setdefault(str(ep_no), {})
        cand = [c for c in cuts if cutter.is_talk(c) and srec.get(c["id"], {}).get("pick") and drec0.get(c["id"], {}).get("key")]
        if not cand:
            st.info("말하는 얼굴 컷 가운데 스틸과 더빙이 모두 있는 컷이 없습니다. 04 콘티 그림과 05 더빙을 먼저 만드세요.")
        else:
            st.caption("한 컷을 골라 같은 스틸과 같은 더빙 음성을 두 모델에 보냅니다. 결과는 소리와 함께 재생되니 입 모양이 대사와 맞는지 바로 볼 수 있습니다. "
                       "한 번에 두 영상(각 3~6초) 값이 Replicate에서 나갑니다.")
            tc = st.selectbox("시험할 컷", cand, key=f"talk_pick_{ep_no}",
                              format_func=lambda c: f"{c['id']} · {c['dialogue'].get('who', '')}: {c['dialogue'].get('text', '')[:28]}")
            kinds = st.multiselect("모델", list(videogen.TALK_MODELS), default=list(videogen.TALK_MODELS), key=f"talk_kinds_{ep_no}",
                                   format_func=lambda k: videogen.TALK_MODELS[k]["label"])
            if st.button(f"{tc['id']} 컷으로 시험하기", disabled=not (TOKEN and kinds)):
                with st.status("말하는 컷 시험 영상 만드는 중… (모델마다 1~5분)") as box:
                    still_b = img_bytes(srec[tc["id"]]["pick"])
                    dsec = float(drec0[tc["id"]].get("sec") or 3)
                    raw = store.get_bytes(drec0[tc["id"]]["key"])
                    if not (still_b and raw):
                        st.error("이 컷의 스틸이나 더빙 파일을 읽지 못했습니다. 05 더빙에서 이 줄을 다시 만든 뒤 시험하세요.")
                        st.stop()
                    aud = videogen.fit_audio(raw)
                    pr = cutter.video_prompt(tc, castdesc)
                    cellt = tests.setdefault(tc["id"], {})
                    jobs = {}
                    for kd in kinds:
                        try:
                            jobs[kd] = videogen.start_talk(TOKEN, kd, pr, still_b, aud, int(dsec + 0.99) if dsec > 3 else 3)["get"]
                            cellt[kd] = {"status": "processing"}
                        except Exception as ex:
                            cellt[kd] = {"status": "failed", "error": str(ex)[:400]}
                    save(work)
                    res = videogen.wait_all(TOKEN, jobs) if jobs else {}
                    for kd, r in res.items():
                        if r.get("status") == "succeeded" and r.get("output"):
                            try:
                                k = f"works/{work['id']}/test/ep{ep_no:03d}/{tc['id']}_{kd}_{uuid.uuid4().hex[:6]}.mp4"
                                store.put_bytes(k, videogen.download(r["output"]), "video/mp4")
                                cellt[kd] = {"status": "succeeded", "key": k}
                            except Exception as ex:
                                cellt[kd] = {"status": "failed", "error": f"받기 실패: {str(ex)[:300]}"}
                        else:
                            cellt[kd] = {"status": r.get("status") or "failed", "error": str(r.get("error"))[:400]}
                    save(work)
                    box.update(label="시험 완료", state="complete")
                st.rerun()
            got = {kd: tr for kd, tr in tests.get(tc["id"], {}).items() if kd in videogen.TALK_MODELS or tr.get("key")}
            if got:
                tcols = st.columns(1 + len(got))
                with tcols[0]:
                    st.markdown("**지금 영상 (Kling)**")
                    kk = rec.get(tc["id"], {}).get("key")
                    if kk:
                        st.video(store.get_bytes(kk))
                    else:
                        st.image(img_bytes(srec[tc["id"]]["pick"]), caption="아직 영상 없음 (스틸)")
                for j, (kd, tr) in enumerate(got.items(), start=1):
                    with tcols[j]:
                        st.markdown(f"**{videogen.TALK_MODELS.get(kd, {}).get('label', kd)}**")
                        if tr.get("key"):
                            st.video(store.get_bytes(tr["key"]))
                            if st.button("이 영상을 이 컷에 쓰기", key=f"talk_use_{ep_no}_{tc['id']}_{kd}"):
                                oc = rec.get(tc["id"], {})
                                rec[tc["id"]] = {"takes": oc.get("takes", []) + [tr["key"]], "qc_by": oc.get("qc_by", {}), "key": tr["key"],
                                                 "still": srec[tc["id"]]["pick"], "status": "succeeded", "tries": 0, "manual": True,
                                                 "prompt": cutter.video_prompt(tc, castdesc), "model": videogen.TALK_MODELS[kd]["model"],
                                                 "lipsync": True, "lip_takes": [tr["key"]], "dub_key": drec0.get(tc["id"], {}).get("key")}
                                finish()
                                save(work)
                                st.rerun()
                        else:
                            st.error(f"{tr.get('status')}: {tr.get('error', '')}")

    with st.expander("고급 · 다른 곳에서 만든 영상 넣기 (Morphic · Higgsfield · AICRON 등)"):
        st.caption("① 꾸러미를 내려받습니다: 컷마다 스틸(첫 장면)·더빙 음성·지시문이 들어 있습니다. ② 바깥 도구에서 스틸로 영상을 만들고, 말하는 컷은 더빙 음성으로 립싱크를 합니다. "
                   "③ 파일 이름을 컷 번호로 시작하게 저장해(예: 1-5.mp4) 한꺼번에 올립니다. 올린 영상은 엔진이 검수하고 편집에 씁니다.")
        import io as _io, re as _re, zipfile as _zip
        k1, k2 = st.columns(2)
        with k1:
            if st.button(f"EP {ep_no} 꾸러미 만들기 ({len(moving)}컷)"):
                buf, lines = _io.BytesIO(), [f"{work['title']} EP{ep_no} — 영상 꾸러미", "파일 이름: 컷번호.jpg = 첫 장면, 컷번호.mp3 = 더빙 음성. 만든 영상은 컷번호.mp4 로 저장해 올립니다.", ""]
                with _zip.ZipFile(buf, "w", _zip.ZIP_DEFLATED) as z:
                    for c in moving:
                        pick = srec.get(c["id"], {}).get("pick")
                        d = img_bytes(pick) if pick else None
                        if d:
                            z.writestr(f"{c['id']}.jpg", d)
                        dk = drec0.get(c["id"], {}).get("key")
                        if dk:
                            try:
                                z.writestr(f"{c['id']}.mp3", store.get_bytes(dk))
                            except Exception:
                                pass
                        dl = c.get("dialogue") or {}
                        lines += [f"=== {c['id']} · {c['size']} · {videogen.clip_seconds(c.get('clip_sec') or c['dur'])}초"
                                  + (" · 말하는 컷(립싱크)" if c.get("talk") else ""),
                                  f"움직임: {c.get('motion_ko') or c.get('action', '')}",
                                  (f"대사({dl.get('who', '')}): {dl.get('text', '')}" if dl else "대사 없음"),
                                  "지시문:", cutter.video_prompt(c, castdesc), ""]
                    z.writestr("지시문.txt", "\n".join(lines))
                st.session_state["console_pack"] = (ep_no, buf.getvalue())
            pack = st.session_state.get("console_pack")
            if pack and pack[0] == ep_no:
                st.download_button(f"꾸러미 내려받기 (EP{ep_no}.zip)", pack[1], file_name=f"EP{ep_no:03d}_console.zip", mime="application/zip")
        with k2:
            ups = st.file_uploader("만든 영상 올리기 (여러 개 한꺼번에, 파일 이름이 컷 번호로 시작)", type=["mp4", "mov", "webm"],
                                   accept_multiple_files=True, key=f"console_up_{ep_no}")
            found = []
            for f in ups or []:
                m = _re.match(r"\s*(\d+-\d+)", f.name)
                cid = m.group(1) if m else None
                found.append((f, cid if cid in cutmap else None))
            miss_names = [f.name for f, cid in found if not cid]
            if miss_names:
                st.warning("컷 번호를 못 찾은 파일: " + ", ".join(miss_names) + " — 이름을 '1-5.mp4'처럼 바꿔 다시 올려 주세요.")
            okf = [(f, cid) for f, cid in found if cid]
            if st.button(f"올린 영상 {len(okf)}개 넣기", type="primary" if okf else "secondary", disabled=not okf):
                with st.status("올린 영상 저장·검수 중…") as box:
                    for f, cid in okf:
                        data = f.getvalue()
                        c = cutmap[cid]
                        if c["motion"] == "still":          # 화면 글자 컷 등 정지로 잡힌 컷에 영상을 올린 경우: 영상 컷으로
                            c["motion0"], c["motion"] = c.get("motion0") or "still", "move"
                        k = f"works/{work['id']}/clip/ep{ep_no:03d}/{cid}_up{uuid.uuid4().hex[:6]}.mp4"
                        store.put_bytes(k, data, "video/mp4")
                        old_cell = rec.get(cid, {})
                        rec[cid] = {"takes": old_cell.get("takes", []) + [k], "qc_by": old_cell.get("qc_by", {}), "key": k,
                                    "still": srec.get(cid, {}).get("pick"), "status": "succeeded", "tries": 0, "manual": True,
                                    "prompt": cutter.video_prompt(c, castdesc), "model": "직접 올림",
                                    "lipsync": bool(c.get("talk")), "lip_takes": [k] if c.get("talk") else []}
                        box.update(label=f"{cid} 검수 중…")
                        q = judge_take(cid, data)
                        rec[cid]["qc"] = q
                        rec[cid]["qc_by"][k] = q
                    finish()
                    save(work)
                    box.update(label="넣기 완료", state="complete")
                st.rerun()

    cols = st.columns(4)
    for i, c in enumerate(cuts):
        cell = rec.get(c["id"], {})
        with cols[i % 4]:
            st.markdown(f"<div class='cut'><div class='h'>{c['id']} · {c['size']}<span class='d'>{c['dur']}s</span> "
                        f"<span class='tag {'mv' if c['motion'] == 'video' else 'ok'}'>{cutter.MOTIONS[c['motion']]}</span></div>"
                        f"<div class='s'><b>움직임</b> {c.get('motion_ko') or c.get('motion_en') or c['action']}</div></div>", unsafe_allow_html=True)
            if c["motion"] == "still":
                d = img_bytes(srec.get(c["id"], {}).get("pick", "")) if srec.get(c["id"], {}).get("pick") else None
                if d:
                    st.image(d, width="stretch")
                st.caption("편집에서 카메라 움직임만 넣습니다")
                continue
            if stale(c):
                st.markdown("<span class='tag fix'>스틸이 바뀜</span> <span class='small'>이 영상은 예전 스틸에서 시작합니다. 위의 '영상 만들기'를 누르면 이 컷만 다시 만듭니다.</span>",
                            unsafe_allow_html=True)
            q = cell.get("qc")
            if cell.get("fallback") and not cell.get("qc_ok"):
                st.markdown(f"<span class='tag fix'>정지+카메라로 전환</span><div class='small' style='color:var(--fix)'>{qc.label(q)}</div>",
                            unsafe_allow_html=True)
            elif cell.get("qc_ok"):
                st.markdown("<span class='tag ok'>통과 처리</span>", unsafe_allow_html=True)
            elif q:
                st.markdown(f"<span class='tag {'ok' if q.get('pass') else 'fix'}'>{'검수 합격' if q.get('pass') else '불합격'}</span>"
                            f"<span class='small'>{q.get('note', '') if q.get('pass') else qc.label(q)}</span>", unsafe_allow_html=True)
            if cell.get("key"):
                v = img_bytes(cell["key"])
                if v:
                    st.video(v)
                mo = motion_of(cell)
                st.markdown(f"<div class='small'>{qc.motion_label(mo) if mo else '움직임 미측정 (위의 움직임 검사)'}</div>", unsafe_allow_html=True)
                if clip_bad(cell) and st.button("영상 그대로 쓰기", key=f"vok_{c['id']}", help="검수 판정이 틀렸을 때 사람이 통과시킵니다."):
                    cell["qc_ok"] = True
                    finish()
                    st.rerun()
            elif cell.get("status") and cell["status"] not in videogen.DONE:
                st.markdown('<span class="tag todo">생성 중</span>', unsafe_allow_html=True)
            elif cell.get("error"):
                st.markdown(f'<span class="tag fix">실패</span> <span class="small">{cell["error"]}</span>', unsafe_allow_html=True)
            takes = [k for k in cell.get("takes", []) if k != cell.get("key")]
            for k in takes[-2:]:
                if st.button("이전 테이크로", key=f"vtk_{k}"):
                    cell["key"] = k
                    cell["qc"] = cell.get("qc_by", {}).get(k)
                    cell["fallback"] = bool(cell["qc"]) and not cell["qc"].get("pass")
                    finish()
                    st.rerun()
            with st.expander("지시문 · 다시 만들기"):
                p2 = st.text_area("지시문", cell.get("prompt") or cutter.video_prompt(c, castdesc), key=f"vp_{c['id']}",
                                  height=150, label_visibility="collapsed")
                if st.button("이 컷 다시", key=f"vre_{c['id']}", disabled=not TOKEN or bool(running)):
                    with st.status(f"{c['id']} 다시 만드는 중… (1~5분)") as box:
                        jobs = launch([(c, p2)])
                        if jobs:
                            collect(jobs, box)
                    st.rerun()
    nxt = [n for n in todo if n != ep_no]
    if eps_state.get(str(ep_no), {}).get("clip") == "done" and nxt and st.button(f"다음 화로 (EP {nxt[0]})"):
        st.session_state["clip_ep_next"] = nxt[0]
        st.rerun()

# ===== 05 더빙 =====
elif cur == "dub":
    allcuts = work.get("cuts", {})
    dubs = work.setdefault("dubs", {})
    vmap = work.setdefault("voices", {})
    eps_state = work.setdefault("eps", {})
    EKEY = KEYS.get("ELEVENLABS_API_KEY", "")
    n_ep = len(parsed["episodes"])
    brief("dub", f"더빙 완료 {sum(1 for v in eps_state.values() if v.get('dub') == 'done')} / {n_ep}화")
    ready = [e["ep"] for e in parsed["episodes"] if str(e["ep"]) in allcuts]
    if not EKEY:
        st.info("Streamlit Secrets 에 ELEVENLABS_API_KEY 를 넣으면 더빙을 만들 수 있습니다.")
    if not ready:
        st.info("03 콘티를 만든 화가 있어야 합니다.")
        st.stop()

    @st.cache_data(show_spinner=False, ttl=900)
    def voice_list(_key: str, tag: str):
        return dubbing.voices(_key)

    d1, d2, d3 = st.columns([1, 1, 2])
    with d1:
        todo_d = [n for n in ready if eps_state.get(str(n), {}).get("dub") != "done"]
        if "dub_ep_next" in st.session_state:
            st.session_state["dub_ep"] = st.session_state.pop("dub_ep_next")
        ep_no = st.selectbox("화", ready, index=ready.index(todo_d[0]) if todo_d else 0, key="dub_ep",
                             format_func=lambda n: f"EP {n}" + (" ✓" if eps_state.get(str(n), {}).get("dub") == "done" else ""))
    with d2:
        speed = st.slider("말 빠르기", 0.8, 1.2, float(work.get("dub_speed", 1.0)), 0.05,
                          help="1.0 이 기본입니다. 숏폼은 1.0~1.1 이 자연스럽습니다. 바꾸면 그다음에 만드는 대사부터 적용됩니다.")
        if speed != work.get("dub_speed", 1.0):
            work["dub_speed"] = speed
            save(work)
    cuts = allcuts[str(ep_no)]["cuts"]
    rec = dubs.setdefault(str(ep_no), {})
    lines = [(i, c) for i, c in enumerate(cuts) if c.get("dialogue") and c["dialogue"].get("text", "").strip()]
    whos = []
    for _, c in lines:
        if c["dialogue"]["who"] not in whos:
            whos.append(c["dialogue"]["who"])
    speakers = whos + [n for n in chars_ranked(work)[: work.get("main_n", 6)] if n not in whos]

    def stale_d(c) -> bool:
        """대사나 배정한 목소리가 바뀐 줄: 다시 만들어야 한다."""
        cell = rec.get(c["id"], {})
        v = vmap.get(c["dialogue"]["who"], {}).get("id")
        return bool(cell.get("key")) and (cell.get("text") != c["dialogue"]["text"] or cell.get("voice") != v)

    def dub_bad(cell) -> bool:
        return bool(cell.get("key")) and not cell.get("pass", True) and not cell.get("ok")

    def finish_d():
        ok = all(rec.get(c["id"], {}).get("key") and not stale_d(c) for _, c in lines)
        e_s = eps_state.setdefault(str(ep_no), {})
        e_s["dub"] = "done" if ok else "doing"
        e_s["dub_qc"] = sum(1 for _, c in lines if dub_bad(rec.get(c["id"], {})))
        save(work)

    # ── 목소리 배정 (작품당 한 번) ──
    no_voice = [w for w in whos if not vmap.get(w, {}).get("id")]
    with st.expander(f"① 목소리 배정 · {sum(1 for w in speakers if vmap.get(w, {}).get('id'))} / {len(speakers)}명"
                     + (f" · 이 화에 필요한 {len(no_voice)}명 미배정" if no_voice else ""), expanded=bool(no_voice)):
        st.markdown("<div class='small'>인물마다 목소리 하나를 고르면 100화 내내 그 목소리로 만듭니다. 목록은 ElevenLabs 계정에서 쓸 수 있는 목소리입니다. "
                    "한국어 목소리가 적으면 ElevenLabs 의 Voice Library 에서 한국어 목소리를 'Add' 한 뒤 '목록 새로 받기'를 누르세요.</div>", unsafe_allow_html=True)
        vs = []
        if EKEY:
            try:
                vs = voice_list(EKEY, st.session_state.get("voice_tag", "0"))
            except Exception as ex:
                st.error(f"목소리 목록을 받지 못했습니다: {ex}")
        f1, f2, f3, f4 = st.columns([1, 1, 2, 1])
        with f1:
            fg = st.selectbox("성별", ["전체", "여", "남"], key="vf_gender")
        with f2:
            fk = st.checkbox("한국어 목소리만", value=False, key="vf_ko")
        with f3:
            fq = st.text_input("이름·설명으로 찾기", key="vf_q")
        with f4:
            st.write("")
            if st.button("목록 새로 받기", key="vf_reload"):
                st.session_state["voice_tag"] = uuid.uuid4().hex[:6]
                st.rerun()
        gmap = {"여": "female", "남": "male"}
        shown = [v for v in vs if (fg == "전체" or v["gender"] == gmap[fg]) and (not fk or v["ko"])
                 and (not fq.strip() or fq.strip().lower() in (v["name"] + " " + v["desc"]).lower())]
        st.caption(f"목소리 {len(shown)}개 (전체 {len(vs)}개)")
        byid = {v["id"]: v for v in vs}
        for w in speakers:
            cur_id = vmap.get(w, {}).get("id", "")
            opts = [""] + [v["id"] for v in shown] + ([cur_id] if cur_id and cur_id not in [v["id"] for v in shown] else [])
            a1, a2, a3 = st.columns([2, 2, 1])
            with a1:
                sel = st.selectbox(w + (" · 이 화에 나옴" if w in whos else ""), opts, index=opts.index(cur_id) if cur_id in opts else 0, key=f"vsel_{w}",
                                   format_func=lambda i: dubbing.voice_label(byid[i]) if i in byid else (vmap.get(w, {}).get("name", "") if i else "고르지 않음"))
            with a2:
                pv = byid.get(sel, {}).get("preview")
                if pv:
                    st.audio(pv)
                samp = st.session_state.get(f"vsamp_{w}_{sel}")
                if samp:
                    st.audio(samp, format="audio/mpeg")
            with a3:
                st.write("")
                first = next((c["dialogue"]["text"] for _, c in lines if c["dialogue"]["who"] == w), "")
                if sel and first and st.button("대사로 들어 보기", key=f"vtry_{w}", disabled=not EKEY, help=f"이 화의 첫 대사를 이 목소리로 만들어 들려줍니다: {first[:30]}"):
                    try:
                        st.session_state[f"vsamp_{w}_{sel}"] = dubbing.speak(EKEY, sel, first, model=KEYS.get("ELEVEN_MODEL", ""), speed=speed)
                    except Exception as ex:
                        st.error(str(ex))
                    st.rerun()
            if sel != cur_id:
                if sel:
                    vmap[w] = {"id": sel, "name": byid.get(sel, {}).get("name", "")}
                else:
                    vmap.pop(w, None)
                finish_d()
                st.rerun()

    missing_d = [(i, c) for i, c in lines if (not rec.get(c["id"], {}).get("key") or stale_d(c)) and vmap.get(c["dialogue"]["who"], {}).get("id")]

    def make_dub(targets):
        """targets = [(i, 컷)] → 3줄씩 동시에 만들고 받아 적기로 검수. 한 줄이 끝날 때마다 저장."""
        from concurrent.futures import as_completed

        def one(i, c):
            prev, nxt = dubbing.context(cuts, i)
            return dubbing.make_line(EKEY, vmap[c["dialogue"]["who"]]["id"], c["dialogue"]["text"], prev, nxt,
                                     KEYS.get("ELEVEN_MODEL", ""), speed, check=True)
        with ThreadPoolExecutor(3) as ex:
            futs = {ex.submit(one, i, c): c for i, c in targets}
            for f in as_completed(futs):
                c = futs[f]
                try:
                    r = f.result()
                except Exception as e:
                    st.error(f"{c['id']}: {e}")
                    continue
                k = f"works/{work['id']}/dub/ep{ep_no:03d}/{c['id']}_{uuid.uuid4().hex[:6]}.mp3"
                store.put_bytes(k, r["mp3"], "audio/mpeg")
                old = rec.get(c["id"], {})
                rec[c["id"]] = {"key": k, "takes": (old.get("takes") or []) + [k], "sec": r["sec"], "heard": r["heard"], "score": r["score"],
                                "pass": r["pass"], "note": r["note"], "tries": r["tries"], "text": c["dialogue"]["text"],
                                "voice": vmap[c["dialogue"]["who"]]["id"], "who": c["dialogue"]["who"]}
                finish_d()

    with d3:
        st.write("")
        lab = f"② EP {ep_no} 더빙 만들기 ({len(missing_d)}줄)" if missing_d else (f"EP {ep_no} 더빙 완료 · {len(lines)}줄" if lines else f"EP {ep_no} 대사 없음")
        if st.button(lab, type="primary" if missing_d else "secondary", disabled=not (EKEY and missing_d)):
            with st.status(f"EP {ep_no} 대사 {len(missing_d)}줄 생성 · 받아 적기 검수 중… (3줄씩 동시)") as s_:
                make_dub(missing_d)
                finish_d()
                s_.update(label="더빙 완료", state="complete")
            st.rerun()
    if not lines and eps_state.get(str(ep_no), {}).get("dub") != "done":
        finish_d()
    ep_steps(work, ep_no, "dub")
    if no_voice:
        guide(f"<b>① 목소리 배정</b> — 이 화에 나오는 {len(no_voice)}명({', '.join(no_voice[:4])})의 목소리를 위 '목소리 배정' 칸에서 고릅니다. 작품당 한 번만 합니다.")
    elif missing_d:
        guide(f"<b>② EP {ep_no} 더빙 만들기 ({len(missing_d)}줄)</b> — 대사를 목소리로 만들고 받아 적어 검수합니다.")
    else:
        guide("더빙이 끝났습니다. 아래 노란 버튼으로 다음 단계로 갑니다.", done=True)
        next_button(work, "dub", ep_no)
    if no_voice:
        st.markdown(f"<span class='tag fix'>목소리 미배정</span> <span class='small'>{' · '.join(no_voice)} — 위 '목소리 배정'에서 고르면 그 인물의 대사를 만듭니다.</span>", unsafe_allow_html=True)
    total = sum(max(c["dur"], rec.get(c["id"], {}).get("sec", 0) + 0.2 if c.get("dialogue") else 0) for c in cuts)
    st.caption(f"버튼 한 번에 한 화만 만듭니다. 만든 음성을 다시 글자로 받아 적어 대본과 비교하고, 다르게 읽힌 줄은 2회까지 다시 만듭니다. "
               f"빨간 표시가 남은 줄만 들어 보면 됩니다. · 더빙을 반영한 이 화 길이 약 {total:.0f}초")

    for i, c in lines:
        cell = rec.get(c["id"], {})
        d = c["dialogue"]
        vname = vmap.get(d["who"], {}).get("name", "미배정")
        if not cell.get("key"):
            tag = "<span class='tag todo'>대기</span>"
        elif stale_d(c):
            tag = "<span class='tag fix'>대사·목소리가 바뀜</span>"
        elif cell.get("ok"):
            tag = "<span class='tag ok'>통과 처리</span>"
        elif cell.get("pass", True):
            tag = "<span class='tag ok'>검수 합격</span>" + (f" <span class='small'>{cell['note']}</span>" if cell.get("note") else "")
        else:
            tag = f"<span class='tag fix'>다르게 읽힘</span> <span class='small' style='color:var(--fix)'>들린 말: {cell.get('heard', '')}</span>"
        over = cell.get("sec", 0) + 0.2 - c["dur"]
        longer = f" <span class='tag todo'>컷보다 {over:.1f}초 김 · 편집에서 컷을 늘림</span>" if cell.get("key") and over > 0.05 else ""
        l1, l2, l3 = st.columns([3, 2, 1])
        with l1:
            st.markdown(f"<div class='cut'><div class='h'>{c['id']} · {d['who']} <span class='d'>{vname}</span>"
                        f"<span class='d'>{cell.get('sec', 0):.1f}s / 컷 {c['dur']}s</span></div>"
                        f"<div class='a'>{d['text']}</div>{tag}{longer}</div>", unsafe_allow_html=True)
        with l2:
            if cell.get("key"):
                a = img_bytes(cell["key"])
                if a:
                    st.audio(a, format="audio/mpeg")
        with l3:
            if vmap.get(d["who"], {}).get("id") and st.button("이 줄 다시", key=f"dre_{c['id']}", disabled=not EKEY):
                with st.spinner(f"{c['id']} 다시 만드는 중…"):
                    make_dub([(i, c)])
                    finish_d()
                st.rerun()
            if dub_bad(cell) and st.button("이대로 통과", key=f"dok_{c['id']}", help="받아 적기가 틀렸을 때 사람이 통과시킵니다."):
                cell["ok"] = True
                finish_d()
                st.rerun()
    nxt_d = [n for n in ready if n != ep_no and eps_state.get(str(n), {}).get("dub") != "done"]
    if eps_state.get(str(ep_no), {}).get("dub") == "done" and nxt_d and st.button(f"다음 화로 (EP {nxt_d[0]})"):
        st.session_state["dub_ep_next"] = nxt_d[0]
        st.rerun()

# ===== 07 자막 · 08 편집 · 09 마스터 =====
else:
    allcuts = work.get("cuts", {})
    eps_state = work.setdefault("eps", {})
    subs_all = work.setdefault("captions", {})      # (work["subs"] 는 채널 자막 언어 목록이라 다른 이름을 씀)
    finals = work.setdefault("finals", {})
    n_ep = len(parsed["episodes"])
    brief(cur, f"{dict((k, t) for k, _, t, _ in STAGES)[cur]} 완료 {sum(1 for v in eps_state.values() if v.get(cur) == 'done')} / {n_ep}화")
    ready = [e["ep"] for e in parsed["episodes"] if str(e["ep"]) in allcuts]
    if not ready:
        st.info("03 콘티를 만든 화가 있어야 합니다.")
        st.stop()
    todo_x = [n for n in ready if eps_state.get(str(n), {}).get(cur) != "done"]
    x1, x2 = st.columns([1, 3])
    with x1:
        if f"{cur}_ep_next" in st.session_state:
            st.session_state[f"{cur}_ep"] = st.session_state.pop(f"{cur}_ep_next")
        dflt_x = st.session_state.get(f"{cur}_ep", todo_x[0] if todo_x else ready[0])
        ep_no = st.selectbox("화", ready, index=ready.index(dflt_x) if dflt_x in ready else 0, key=f"{cur}_ep",
                             format_func=lambda n: f"EP {n}" + (" ✓" if eps_state.get(str(n), {}).get(cur) == "done" else ""))
    k = str(ep_no)
    ep = parsed["episodes"][ep_no - 1]
    cuts = cutter.fix_screens(allcuts[k]["cuts"])
    srec, crec, drec = work.get("stills", {}).get(k, {}), work.get("clips", {}).get(k, {}), work.get("dubs", {}).get(k, {})
    sub = subs_all.setdefault(k, {})
    lines = [c for c in cuts if c.get("dialogue") and c["dialogue"].get("text", "").strip()]
    hook = (ep.get("hook") or "").strip()

    def subs_stale() -> bool:
        return any(sub.get("ko", {}).get(c["id"]) != c["dialogue"]["text"] for c in lines) or sub.get("hook_ko") != hook

    def make_subs():
        r = editor.translate(KEYS["ANTHROPIC_API_KEY"], hook, [{"id": c["id"], "who": c["dialogue"]["who"], "ko": c["dialogue"]["text"]} for c in lines], MODEL)
        sub.update({"hook_ko": hook, "hook_en": r["hook"], "ko": {c["id"]: c["dialogue"]["text"] for c in lines}, "lines": r["lines"]})
        eps_state.setdefault(k, {})["sub"] = "done"
        save(work)

    snd = work.setdefault("sounds", {}).setdefault(k, {})

    def sound_sig() -> str:
        """음악·효과음을 정한 근거(컷 구성)의 지문. 콘티가 바뀌면 다시 만든다."""
        import hashlib
        return hashlib.md5(json.dumps([[c["id"], c.get("dur"), c.get("sfx"), c.get("screen_text"), c.get("climax")] for c in cuts],
                                      ensure_ascii=False).encode()).hexdigest()[:10]

    def sound_ready() -> bool:
        return bool(snd.get("bgm", {}).get("key")) and snd.get("sig") == sound_sig()

    def make_sound(say=None):
        """배경 음악 한 곡 + 효과음(최대 5개). Claude 가 콘티를 읽고 정하고, ElevenLabs 가 만든다."""
        ek = KEYS["ELEVENLABS_API_KEY"]
        say = say or (lambda t: None)
        say("어떤 음악·효과음을 넣을지 정하는 중…")
        pl = sound.plan(KEYS["ANTHROPIC_API_KEY"], hook, cuts, MODEL)
        total = sum(float(c.get("dur") or 2.5) for c in cuts) + 8          # 더빙으로 컷이 늘어나는 몫까지 넉넉히 (남으면 편집에서 자름)
        base = f"works/{work['id']}/sound/ep{int(k):03d}"
        say("배경 음악을 만드는 중… (1~3분)")
        mk = f"{base}/bgm_{uuid.uuid4().hex[:6]}.mp3"
        store.put_bytes(mk, sound.music(ek, pl["bgm"], total), "audio/mpeg")
        out = {"bgm": {"key": mk, "prompt": pl["bgm"], "sec": round(total, 1)}, "sfx": {}, "sig": sound_sig(), "at": now(), "on": snd.get("on", True)}
        for i, x in enumerate(pl["sfx"]):
            say(f"효과음 {i + 1}/{len(pl['sfx'])} ({x['id']}) 만드는 중…")
            try:
                fk = f"{base}/sfx_{x['id']}_{uuid.uuid4().hex[:6]}.mp3"
                store.put_bytes(fk, sound.sfx(ek, x["en"], x["sec"]), "audio/mpeg")
                out["sfx"][x["id"]] = {"key": fk, "prompt": x["en"], "sec": x["sec"]}
            except Exception as ex:                       # 효과음 하나가 실패해도 나머지는 넣는다
                out.setdefault("errors", []).append(f"{x['id']}: {str(ex)[:120]}")
        snd.clear()
        snd.update(out)
        save(work)

    def sound_pack():
        """렌더링에 넘길 소리: 음악을 끈 화는 None."""
        if not snd.get("on", True) or not snd.get("bgm", {}).get("key"):
            return None
        return {"bgm": img_bytes(snd["bgm"]["key"]),
                "sfx": [(cid, img_bytes(v["key"])) for cid, v in (snd.get("sfx") or {}).items() if v.get("key")]}

    def edit_sig() -> str:
        """편집에 들어간 재료의 지문. 재료(스틸·영상·더빙·자막·컷 길이)가 바뀌면 달라진다 → 다시 렌더링할 화로 표시."""
        import hashlib
        parts = [json.dumps([[c["id"], c["dur"], c["motion"], c.get("camera"), c.get("screen_text"), (c.get("dialogue") or {}).get("text")] for c in cuts], ensure_ascii=False),
                 json.dumps({c["id"]: [srec.get(c["id"], {}).get("pick"), crec.get(c["id"], {}).get("key"), drec.get(c["id"], {}).get("key"),
                                       bool(crec.get(c["id"], {}).get("fallback")) and not crec.get(c["id"], {}).get("qc_ok"),
                                       (((crec.get(c["id"], {}).get("qc_by") or {}).get(crec.get(c["id"], {}).get("key")) or {}).get("motion") or {}).get("start")] for c in cuts}),
                 json.dumps(sub.get("lines", {}), ensure_ascii=False, sort_keys=True), hook, str(work.get("edit_en", True)),
                 json.dumps({c["id"]: crec.get(c["id"], {}).get("sync_ms") for c in cuts if crec.get(c["id"], {}).get("sync_ms")}),
                 json.dumps([snd.get("on", True), snd.get("bgm", {}).get("key"), sorted((snd.get("sfx") or {}).items(), key=lambda kv: kv[0])],
                            ensure_ascii=False, default=str),
                 "edit-v4"]          # 편집 방식이 바뀌면 올린다 (v1.8: 화면 합성 손가락 처리 · 음악·효과음) (v1.5: 화면 합성 · 립싱크 처리 · 완성본 검수) → 다시 렌더링할 화로 표시
        return hashlib.md5("|".join(parts).encode()).hexdigest()[:12]

    fin = finals.get(k, {})
    stale_f = bool(fin.get("key")) and fin.get("sig") != edit_sig()
    if stale_f and eps_state.get(k, {}).get("edit") == "done":
        eps_state[k]["edit"] = "doing"
        eps_state[k].pop("master", None)
        save(work)

    # ── 07 자막 ──
    if cur == "sub":
        with x2:
            st.write("")
            need = not sub.get("lines") or subs_stale()
            if st.button(f"① EP {ep_no} 영어 자막 만들기" if need else f"EP {ep_no} 자막 완료 · {len(lines)}줄", type="primary" if need else "secondary",
                         disabled=not (KEYS.get("ANTHROPIC_API_KEY") and need)):
                with st.spinner("영어 자막을 쓰는 중… (10~20초)"):
                    make_subs()
                st.rerun()
        ep_steps(work, ep_no, "sub")
        can_snd = bool(KEYS.get("ELEVENLABS_API_KEY") and KEYS.get("ANTHROPIC_API_KEY"))
        need_snd = can_snd and snd.get("on", True) and not sound_ready()
        if need:
            guide(f"<b>① EP {ep_no} 영어 자막 만들기</b> — 10~20초 걸립니다. 건너뛰어도 08 편집에서 자동으로 만들어집니다.")
        elif need_snd:
            guide(f"<b>② EP {ep_no} 배경 음악·효과음 만들기</b> — 2~4분 걸립니다. 건너뛰어도 08 편집에서 자동으로 만들어집니다.")
        else:
            guide("자막이 준비됐습니다. 아래 노란 버튼으로 다음 단계로 갑니다.", done=True)
            if eps_state.get(k, {}).get("sub") != "done":
                eps_state.setdefault(k, {})["sub"] = "done"
                save(work)
            next_button(work, "sub", ep_no)
        st.caption("한국어 자막은 콘티의 대사 그대로입니다. 영어 자막은 Claude 가 구어체로 옮깁니다. 자막 시각은 08 편집에서 더빙 길이에 맞춰 자동으로 잡힙니다.")
        st.markdown("#### 배경 음악 · 효과음")
        s_a, s_b = st.columns([1, 2])
        with s_a:
            on_ = st.checkbox("이 화에 음악·효과음 넣기", value=bool(snd.get("on", True)), key=f"snd_on_{k}")
            if on_ != snd.get("on", True):
                snd["on"] = on_
                save(work)
                st.rerun()
        with s_b:
            lab_ = (f"② EP {ep_no} 배경 음악·효과음 만들기" if need_snd else f"EP {ep_no} 음악·효과음 다시 만들기")
            if st.button(lab_, type="primary" if (need_snd and not need) else "secondary", disabled=not (can_snd and on_), key=f"snd_go_{k}"):
                with st.status("음악·효과음을 만드는 중…") as ss_:
                    try:
                        make_sound(lambda t: ss_.update(label=t))
                        ss_.update(label="음악·효과음 완료", state="complete")
                    except Exception as ex:
                        ss_.update(label="음악·효과음 실패", state="error")
                        st.error(f"음악·효과음을 만들지 못했습니다: {ex}")
                st.rerun()
        if not can_snd:
            st.info("Streamlit Secrets 에 ELEVENLABS_API_KEY 가 있어야 음악·효과음을 만들 수 있습니다.")
        if snd.get("bgm", {}).get("key"):
            if snd.get("sig") != sound_sig():
                st.markdown("<span class='tag fix'>콘티가 바뀜</span> <span class='small'>음악·효과음을 만든 뒤 콘티가 바뀌었습니다. 08 편집에서 자동으로 다시 만듭니다.</span>", unsafe_allow_html=True)
            st.markdown(f"<div class='cut'><div class='h'>배경 음악 · {snd['bgm'].get('sec')}초</div><div class='s'>{snd['bgm'].get('prompt', '')}</div></div>", unsafe_allow_html=True)
            try:
                st.audio(img_bytes(snd["bgm"]["key"]), format="audio/mpeg")
            except Exception:
                pass
            for cid, v in (snd.get("sfx") or {}).items():
                f1, f2 = st.columns([2, 1])
                with f1:
                    st.markdown(f"<div class='cut'><div class='h'>효과음 · {cid} · {v.get('sec')}초</div><div class='s'>{v.get('prompt', '')}</div></div>", unsafe_allow_html=True)
                with f2:
                    try:
                        st.audio(img_bytes(v["key"]), format="audio/mpeg")
                    except Exception:
                        pass
            for e_ in snd.get("errors") or []:
                st.caption(f"효과음 실패: {e_}")
        if subs_stale() and sub.get("lines"):
            st.markdown("<span class='tag fix'>대사가 바뀜</span> <span class='small'>콘티의 대사가 자막을 만든 뒤에 바뀌었습니다. 다시 만들면 됩니다.</span>", unsafe_allow_html=True)
        st.markdown(f"<div class='cut'><div class='h'>첫머리 훅 자막</div><div class='a'>{hook}</div><div class='s'>{sub.get('hook_en', '')}</div></div>", unsafe_allow_html=True)
        for c in lines:
            en0 = sub.get("lines", {}).get(c["id"], "")
            s1, s2 = st.columns(2)
            with s1:
                st.markdown(f"<div class='cut'><div class='h'>{c['id']} · {c['dialogue']['who']}</div><div class='a'>{c['dialogue']['text']}</div></div>", unsafe_allow_html=True)
            with s2:
                # 키에 현재 글을 넣는다: 자막을 새로 만들면 입력칸이 예전 값(빈칸)으로 덮어쓰지 않게
                en1 = st.text_input("영어", en0, key=f"en_{k}_{c['id']}_{abs(hash(en0)) % 100000}", label_visibility="collapsed")
                if en1 != en0 and sub.get("lines") is not None:
                    sub.setdefault("lines", {})[c["id"]] = en1
                    save(work)

    # ── 08 편집 ──
    elif cur == "edit":
        def final_report(mp4: bytes, tl_: list) -> list:
            """완성본을 엔진이 직접 본다: 사람이 봐야 할 컷만 골라 낸다. → [{'id','level'(fix|todo),'text','start','dur','go'}]"""
            import os as _os, tempfile as _tf
            out = []
            lipt.clear()
            mouths = work.setdefault("mouth", {}).setdefault(k, {})
            castd = {n_: (v_.get("prompt_en", "") or n_).split(".")[0] for n_, v_ in (work.get("cast") or {}).items()}
            with _tf.TemporaryDirectory() as td_:
                fp = _os.path.join(td_, "final.mp4")
                open(fp, "wb").write(mp4)
                for c, seg in zip(cuts, tl_):
                    cell = crec.get(c["id"]) or {}
                    base = {"id": c["id"], "start": round(seg["start"], 2), "dur": round(seg["dur"], 2)}
                    dlg = c.get("dialogue") or {}
                    has_dub = bool(drec.get(c["id"], {}).get("key"))
                    talk = cutter.is_talk(c)
                    if c["motion"] != "still" and seg.get("kind") != "clip":
                        out.append({**base, "level": "fix", "go": "clip",
                                    "text": "영상이 없거나 검수 불합격이라 정지 그림으로 들어감"})
                    elif talk and has_dub and not seg.get("lipsync"):
                        out.append({**base, "level": "fix", "go": "clip", "lipfail": True, "text": "말하는 컷인데 립싱크 영상이 아님 (입이 대사와 맞지 않음)"})
                    elif talk and has_dub:
                        m = mouths.get(c["id"]) or {}
                        pick = srec.get(c["id"], {}).get("pick")
                        if m.get("pick") != pick:
                            sb_ = img_bytes(pick) if pick else None
                            b_ = (lipcheck.find_mouth(KEYS["ANTHROPIC_API_KEY"], sb_, f"{dlg.get('who', '')} — {castd.get(dlg.get('who', ''), '')}"[:300], MODEL)
                                  if KEYS.get("ANTHROPIC_API_KEY") and sb_ else None)
                            m = mouths[c["id"]] = {"pick": pick, "box": list(b_) if b_ else None}
                        box = tuple(m["box"]) if m.get("box") else None
                        r = lipcheck.check_segment(fp, seg["start"], seg["dur"], box)
                        tiny = bool(box and (box[2] - box[0]) < 0.11)
                        lipt.append({"id": c["id"], "mode": "lip", "corr": r.get("corr"), "lag": r.get("lag_ms"), "verdict": r.get("verdict")})
                        if (r.get("corr") or 0) >= 0.6 and abs(r.get("lag_ms") or 0) >= lipcheck.SHIFT_MIN and seg.get("lipsync"):
                            # 입은 맞는데 소리와 시각이 어긋남: 다시 만들지 않고 음성 위치만 옮겨 다시 렌더링 (빠른 쪽·늦은 쪽 모두)
                            cell["sync_ms"] = int(cell.get("sync_ms") or 0) + int(r["lag_ms"])
                            resync.append(c["id"])
                        if r.get("verdict") == "none" and box and not tiny:
                            out.append({**base, "level": "fix", "go": "clip", "lip": r, "lipfail": True,
                                        "text": f"입이 대사에 맞춰 움직이지 않음 (일치 {r.get('corr')})"})
                        elif r.get("verdict") in ("weak", "none") and box:
                            out.append({**base, "level": "todo", "go": "clip", "lip": r,
                                        "text": f"입과 소리가 약하게 맞음 (일치 {r.get('corr')}) — 이 컷만 들어 보세요"})
                    if dlg.get("text") and not talk:
                        lipt.append({"id": c["id"], "mode": cutter.dlg_mode(c), "corr": None, "lag": None, "verdict": "normal"})
                    if dlg.get("text") and not has_dub:
                        out.append({**base, "level": "todo", "go": "dub", "text": "더빙이 없어 자막만 나옴"})
                    if seg.get("kind") == "clip" and (seg.get("frozen") or 0) >= 0.8:
                        out.append({**base, "level": "todo", "go": "clip", "text": f"마지막 장면이 {seg['frozen']}초 멈춰 있음"})
                    if c.get("screen_text") and seg.get("kind") != "clip" and seg.get("screen") != "quad":
                        out.append({**base, "level": "todo", "go": "still",
                                    "text": "화면의 네 모서리를 찾지 못해 글자만 얹음 — 화면이 정면으로 크게 보이는 스틸로 다시 만들면 해결"})
            return out

        lipt, resync = [], []          # 완성본 입 검사 표 · 음성 위치를 옮긴 컷 (final_report 가 채움)
        miss_s = [c["id"] for c in cuts if not srec.get(c["id"], {}).get("pick")]
        miss_d = [c["id"] for c in lines if not drec.get(c["id"], {}).get("key")]
        with x2:
            o1, o2 = st.columns([1, 2])
            with o1:
                en_on = st.checkbox("영어 자막 넣기", value=bool(work.get("edit_en", True)))
                if en_on != work.get("edit_en", True):
                    work["edit_en"] = en_on
                    save(work)
                    st.rerun()
            with o2:
                st.write("")
                has = bool(fin.get("key")) and not stale_f
                chain = st.session_state.get("auto_fix") or {}
                chain_e = chain.get("ep") == ep_no and chain.get("stage") == "edit"      # 자동 고치기에서 넘어옴: 바로 렌더링
                if chain_e and miss_s:
                    st.session_state.pop("auto_fix", None)
                    chain_e = False
                if st.button(f"EP {ep_no} 편집 완료 · 다시 렌더링" if has else f"① EP {ep_no} 편집 · 렌더링 ({len(cuts)}컷)", type="secondary" if has else "primary",
                             disabled=bool(miss_s)) or chain_e:
                    with st.status(f"EP {ep_no} 렌더링 중… ({len(cuts)}컷, 2~5분)") as s_:
                        if en_on and (not sub.get("lines") or subs_stale()) and KEYS.get("ANTHROPIC_API_KEY") and lines:
                            s_.update(label="영어 자막을 쓰는 중…")
                            make_subs()
                        if snd.get("on", True) and not sound_ready() and KEYS.get("ELEVENLABS_API_KEY") and KEYS.get("ANTHROPIC_API_KEY"):
                            try:
                                make_sound(lambda t: s_.update(label=t))
                            except Exception as ex:          # 음악이 실패해도 완성본은 만든다 (소리 없이)
                                st.warning(f"음악·효과음을 만들지 못해 빼고 렌더링합니다: {ex}")
                        boxes = work.setdefault("screen_box", {}).setdefault(k, {})

                        def screen_box(c, still):
                            """화면의 네 모서리(찾으면 화면 전체를 그려 붙임). 못 찾으면 사각형, 그것도 없으면 None."""
                            pick = srec[c["id"]]["pick"]
                            e = boxes.get(c["id"], {})
                            if e.get("pick") != pick or "quad" not in e:        # 스틸이 바뀌면 화면 위치를 다시 찾는다
                                has = bool(KEYS.get("ANTHROPIC_API_KEY"))
                                q = editor.find_screen_quad(KEYS["ANTHROPIC_API_KEY"], still, MODEL) if has else None
                                b = None if q else (editor.find_screen(KEYS["ANTHROPIC_API_KEY"], still, MODEL) if has else None)
                                e = boxes[c["id"]] = {"pick": pick, "quad": q["quad"] if q else None, "kind": q["kind"] if q else None,
                                                      "box": list(b) if b else None}
                            if e.get("quad"):
                                return {"quad": e["quad"], "kind": e.get("kind") or "phone"}
                            return tuple(e["box"]) if e.get("box") else None
                        pack = sound_pack()
                        for attempt in range(2):            # 음성 위치만 어긋난 컷이 있으면 옮겨서 한 번 더 렌더링 (영상은 다시 만들지 않음)
                            resync.clear()
                            try:
                                mp4, tl = editor.render_episode(cuts, img_bytes, srec, crec, drec, sub, hook=hook, english=en_on, screen_box=screen_box,
                                                                on_step=lambda i, n, cid: s_.update(label=f"컷 {i + 1}/{n} ({cid}) 렌더링 중…" if i < n else "음악·효과음 섞는 중…"),
                                                                sound=pack)
                            except Exception as ex:
                                st.session_state.pop("auto_fix", None)
                                st.error(f"렌더링 실패: {ex}")
                                st.stop()
                            s_.update(label="완성본 자동 검수 중…")
                            report = final_report(mp4, tl)
                            if not resync or attempt == 1:
                                break
                            s_.update(label=f"입과 소리 시각을 맞추는 중 ({', '.join(resync)}) · 다시 렌더링…")
                        fk = f"works/{work['id']}/final/ep{ep_no:03d}_{uuid.uuid4().hex[:6]}.mp4"
                        store.put_bytes(fk, mp4, "video/mp4")
                        finals[k] = {"key": fk, "sig": edit_sig(), "sec": round(tl[-1]["start"] + tl[-1]["dur"], 1), "mb": round(len(mp4) / 1e6, 1),
                                     "at": now(), "takes": (fin.get("takes") or []) + [fk], "report": report, "lipt": list(lipt),
                                     "tl": [[c["id"], round(seg["start"], 2), round(seg["dur"], 2)] for c, seg in zip(cuts, tl)],
                                     "plan": {c["id"]: {x: seg.get(x) for x in ("kind", "clip_start", "slow", "frozen")} for c, seg in zip(cuts, tl)}}
                        eps_state.setdefault(k, {})["edit"] = "done"
                        eps_state[k]["sub"] = "done"            # 영어 자막 없이 렌더링해도 자막 단계는 끝난 것으로 본다
                        eps_state[k].pop("master", None)
                        # 완성본 검수에서 '고쳐야 함'으로 나온 영상 컷은 엔진이 스스로 다시 만들고 다시 편집한다 (화당 최대 2번)
                        rnd = int(chain.get("round", 0)) if chain_e else 0
                        fix_ids = sorted({r_["id"] for r_ in report if r_["level"] == "fix" and r_.get("go") == "clip"})
                        auto_next = bool(fix_ids) and rnd < AUTO_FIX_ROUNDS and bool(KEYS.get("REPLICATE_API_TOKEN"))
                        next_stage = "clip"
                        if auto_next:
                            cmap_ = {c["id"]: c for c in cuts}
                            lipbad = {r_["id"] for r_ in report if r_.get("lipfail")}
                            for cid in fix_ids:
                                cell_ = crec.setdefault(cid, {})
                                if cid in lipbad:
                                    cell_["lip_fails"] = int(cell_.get("lip_fails", 0)) + 1
                                if cid in lipbad and cell_["lip_fails"] >= 2:     # 립싱크가 두 번 걸림: 다시 뽑지 않고 처리 방식을 바꾼다
                                    c_ = cmap_[cid]
                                    lis_ = cutter.pick_listener(cuts, c_)
                                    if apply_mode(work, k, c_, cutter.lip_fallback(c_, lis_), "완성본 검수에서 립싱크 2번 불합격", auto=True,
                                                  listener=lis_) == "still":
                                        next_stage = "still"
                                else:
                                    cell_["redo"] = True
                            eps_state[k]["clip"] = "doing"
                        elif chain_e and chain.get("cuts"):          # 엔진이 스스로 고친 뒤의 완성본이라는 기록
                            finals[k]["auto"] = {"round": rnd, "cuts": chain["cuts"]}
                        save(work)
                        s_.update(label="렌더링 완료" + (f" · 표시된 {len(fix_ids)}컷을 자동으로 다시 만듭니다" if auto_next else ""), state="complete")
                    if auto_next:
                        st.session_state["auto_fix"] = {"ep": ep_no, "stage": next_stage, "round": rnd + 1,
                                                        "cuts": sorted(set(chain.get("cuts", []) if chain_e else []) | set(fix_ids))}
                        jump(next_stage, ep_no)
                    st.session_state.pop("auto_fix", None)
                    if chain_e:
                        jump("master", ep_no)
                    st.rerun()
        ep_steps(work, ep_no, "edit")
        if miss_s:
            guide(f"그림이 없는 컷이 있어 편집할 수 없습니다. <b>{stage_label('still')}</b> 에서 먼저 만듭니다.")
        elif not has:
            guide(f"<b>① EP {ep_no} 편집 · 렌더링</b> — 컷을 이어 붙이고 자막·더빙을 얹은 뒤 엔진이 완성본을 직접 검사합니다 (2~5분).")
        else:
            guide("완성본이 나왔습니다. 아래 노란 버튼으로 마지막 확인 단계로 갑니다.", done=True)
            next_button(work, "edit", ep_no)
        if miss_s:
            st.markdown(f"<span class='tag fix'>스틸 없음</span> <span class='small'>{' · '.join(miss_s)} — 04 콘티 그림에서 먼저 만듭니다.</span>", unsafe_allow_html=True)
        if miss_d:
            st.markdown(f"<span class='tag todo'>더빙 없는 대사 {len(miss_d)}줄</span> <span class='small'>{' · '.join(miss_d)} — 이대로 렌더링하면 그 줄은 자막만 나옵니다.</span>", unsafe_allow_html=True)
        if stale_f:
            st.markdown("<span class='tag fix'>재료가 바뀜</span> <span class='small'>편집한 뒤에 스틸·영상·더빙·자막이 바뀌었습니다. 다시 렌더링하면 반영됩니다.</span>", unsafe_allow_html=True)
        st.caption("컷 길이는 더빙 길이에 맞춰 자동으로 늘립니다. 영상 컷은 잘라 쓰고, 정지 컷은 스틸에 카메라 움직임을 넣습니다. "
                   "화면 글자(휴대폰·모니터)는 화면 위치를 찾아 한글로 얹습니다. 세로 1080×1920, 30fps.")
        tl = editor.timeline(cuts, drec)
        if fin.get("key"):
            v1, v2 = st.columns([1, 2])
            with v1:
                v = img_bytes(fin["key"])
                if v:
                    st.video(v)
            with v2:
                st.markdown(f"**EP {ep_no} 완성본** · {fin.get('sec')}초 · {fin.get('mb')}MB · {fin.get('at', '')}", unsafe_allow_html=True)
                for c, seg in zip(cuts, tl):
                    cell = crec.get(c["id"]) or {}
                    kind = "영상" if c["motion"] != "still" and cell.get("key") and not (cell.get("fallback") and not cell.get("qc_ok")) else "정지+카메라"
                    if c["motion"] != "still" and kind == "정지+카메라":
                        kind = "<span style='color:var(--fix)'>정지+카메라 (영상 불합격)</span>"
                    pl = (fin.get("plan") or {}).get(c["id"]) or {}
                    if pl.get("kind") == "clip":
                        kind += (f" · {pl['clip_start']}초부터" if pl.get("clip_start") else "") + (f" · {pl['slow']}배 느리게" if (pl.get("slow") or 1) > 1 else "")
                        if (pl.get("frozen") or 0) > 0.1:
                            kind += f" · <span style='color:var(--fix)'>마지막 장면 {pl['frozen']}초 멈춤</span>"
                    st.markdown(f"<div class='small'>{seg['start']:>5.1f}s · {c['id']} · {seg['dur']}s · {kind}"
                                + (f" · {c['dialogue']['who']}: {c['dialogue']['text'][:24]}" if c.get("dialogue") else "")
                                + (f" · 화면 글자: {c['screen_text'][:16]}" if c.get("screen_text") else "") + "</div>", unsafe_allow_html=True)
        else:
            st.markdown(f"<div class='small'>예상 길이 {tl[-1]['start'] + tl[-1]['dur']:.0f}초 · {len(cuts)}컷 "
                        f"(영상 {sum(1 for c in cuts if c['motion'] != 'still')} · 정지 {sum(1 for c in cuts if c['motion'] == 'still')})</div>", unsafe_allow_html=True)

    # ── 09 마스터 ──
    else:
        ep_steps(work, ep_no, "master")
        if not fin.get("key") or stale_f:
            guide(f"아직 완성본이 없습니다. <b>{stage_label('edit')}</b> 에서 렌더링하면 여기에서 확인합니다.")
            if st.button(f"편집하러 가기 → {stage_label('edit')}", type="primary", key="go_edit_first"):
                jump("edit", ep_no)
        else:
            _rep = fin.get("report")
            if eps_state.get(k, {}).get("master") == "done":
                guide("이 화는 마스터로 확정됐습니다. 완성본을 내려받아 올리면 됩니다.", done=True)
            elif _rep:
                guide(f"표시된 컷 {len({r_['id'] for r_ in _rep})}개만 <b>이 컷만 보기</b>로 확인합니다. 괜찮으면 <b>① 확인 완료</b>, "
                      "다시 만들 컷이 있으면 <b>② 고른 컷 다시 만들고 다시 편집</b> (영상·편집·검수가 자동으로 이어집니다).")
            else:
                guide("<b>① 확인 완료 · 이 화 마스터 확정</b> — 엔진 검수에서 표시된 컷이 없습니다. "
                      "마음에 안 드는 컷이 있으면 번호를 골라 <b>② 고른 컷 다시 만들고 다시 편집</b>.")
            m1, m2 = st.columns([1, 2])
            with m1:
                v = img_bytes(fin["key"])
                if v:
                    st.video(v)
            with m2:
                done = eps_state.get(k, {}).get("master") == "done"
                st.markdown(f"**EP {ep_no} 완성본** · {fin.get('sec')}초 · {fin.get('mb')}MB", unsafe_allow_html=True)
                mlog = [x for x in work.get("mode_log", {}).get(k, []) if x.get("auto")]
                if mlog:                                   # 엔진이 스스로 처리 방식을 바꾼 컷: 보고만 남긴다 (손댈 필요 없음)
                    seen_ = {}
                    for x in mlog:
                        seen_[x["id"]] = x
                    st.markdown("<span class='tag ok'>엔진이 바꾼 컷</span> <span class='small'>"
                                + " · ".join(f"{x['id']} {cutter.MODES.get(x['from'], x['from'])} → {cutter.MODES.get(x['to'], x['to'])} ({x['why']})"
                                             for x in seen_.values()) + "</span>", unsafe_allow_html=True)
                if fin.get("lipt"):                        # 대사 컷마다 입 검사 결과: 립싱크 컷만 기준 적용, 나머지는 정상
                    with st.expander("대사 컷 입 검사 표"):
                        vk = {"ok": "합격", "weak": "약함", "none": "불합격", "normal": "정상"}
                        st.table([{"컷": r_["id"], "처리 방식": cutter.MODES.get(r_["mode"], r_["mode"]),
                                   "일치": "" if r_["corr"] is None else r_["corr"],
                                   "어긋남(ms)": "" if r_["lag"] is None else f"{r_['lag']:+d}", "판정": vk.get(r_["verdict"], r_["verdict"])}
                                  for r_ in fin["lipt"]])
                rep = fin.get("report")
                if rep is None:
                    st.markdown("<span class='tag todo'>자동 검수 전</span> <span class='small'>08 편집에서 한 번 더 렌더링하면 엔진이 완성본을 직접 검사합니다.</span>",
                                unsafe_allow_html=True)
                elif not rep:
                    st.markdown("<span class='tag ok'>자동 검수 통과</span> <span class='small'>엔진이 완성본을 검사했고 표시된 컷이 없습니다. "
                                "입 모양·멈춘 장면·화면 글자를 확인했습니다.</span>", unsafe_allow_html=True)
                else:
                    n_fix = sum(1 for r_ in rep if r_["level"] == "fix")
                    st.markdown(f"<span class='tag fix'>표시된 컷 {len({r_['id'] for r_ in rep})}개</span> "
                                f"<span class='small'>고쳐야 함 {n_fix} · 확인 권장 {len(rep) - n_fix}. 전체를 다 보지 않고 아래 컷만 보면 됩니다.</span>",
                                unsafe_allow_html=True)
                    for i_, r_ in enumerate(rep):
                        q1, q2 = st.columns([3, 1])
                        with q1:
                            st.markdown(f"<span class='tag {'fix' if r_['level'] == 'fix' else 'todo'}'>{r_['id']}</span> "
                                        f"<span class='small'>{r_['start']:.1f}초 · {r_['text']}</span>", unsafe_allow_html=True)
                        with q2:
                            if st.button("이 컷만 보기", key=f"rep_play_{k}_{i_}"):
                                st.session_state["rep_play"] = (k, r_["start"], r_["start"] + r_["dur"])
                                st.rerun()
                    pl_ = st.session_state.get("rep_play")
                    if pl_ and pl_[0] == k and v:
                        try:
                            st.video(v, start_time=float(pl_[1]), end_time=float(pl_[2]), loop=True, autoplay=True)
                        except Exception:
                            st.video(v, start_time=int(pl_[1]))
                    go_ = next((r_["go"] for r_ in rep if r_["level"] == "fix" and r_.get("go") != "clip"), None)
                    if go_ and st.button(f"고치러 가기 → {stage_label(go_)}", key=f"rep_go_{k}"):
                        jump(go_, ep_no)
                # 다시 만들 컷: 표시된 컷이 미리 골라져 있고, 표시되지 않은 컷도 고를 수 있다. 버튼 하나로 영상 다시 → 편집 다시 → 여기로 돌아옴
                vid_ids = [c["id"] for c in cuts if c["motion"] != "still"]
                flagged = [i for i in dict.fromkeys(r_["id"] for r_ in (rep or []) if r_.get("go") == "clip") if i in vid_ids]
                m1, m2 = st.columns([3, 1])
                with m1:
                    redo_ids = st.multiselect("다시 만들 컷 (표시된 컷이 골라져 있습니다. 다른 컷 번호를 더 고를 수 있습니다)", vid_ids, default=flagged,
                                              key=f"m_redo_{k}_{fin.get('key', '')[-10:]}", placeholder="예: 1-7, 1-11")
                with m2:
                    st.write("")
                    if st.button(f"② 고른 {len(redo_ids)}컷 다시 만들고 다시 편집", disabled=not (redo_ids and KEYS.get("REPLICATE_API_TOKEN")),
                                 type="primary" if redo_ids else "secondary", key=f"m_redo_go_{k}",
                                 help="고른 컷의 영상을 다시 만들고, 이어서 편집·검수까지 자동으로 한 뒤 이 화면으로 돌아옵니다."):
                        for cid in redo_ids:
                            crec.setdefault(cid, {})["redo"] = True
                        eps_state.setdefault(k, {})["clip"] = "doing"
                        save(work)
                        st.session_state["auto_fix"] = {"ep": ep_no, "stage": "clip", "round": AUTO_FIX_ROUNDS}   # 사람이 고른 것은 한 번만 돌고 돌아온다
                        jump("clip", ep_no)
                au_ = fin.get("auto")
                if au_:
                    st.caption(f"이 완성본은 엔진이 검수에서 걸린 컷({', '.join(au_.get('cuts', []))})을 스스로 다시 만든 뒤 편집한 {au_.get('round')}번째 결과입니다.")
                if v:
                    st.download_button("완성본 내려받기 (mp4)", v, file_name=f"{work['title']}_EP{ep_no:03d}.mp4", mime="video/mp4")
                if not done and st.button("① 확인 완료 · 이 화 마스터 확정", type="primary"):
                    eps_state.setdefault(k, {})["master"] = "done"
                    save(work)
                    st.rerun()
                if done:
                    st.markdown("<span class='tag ok'>마스터 확정</span> <span class='small'>업로드할 때 '변경되거나 합성된 콘텐츠' 표시를 '예'로 체크합니다.</span>", unsafe_allow_html=True)
                    st.markdown(f"<div class='cut'><div class='h'>업로드 제목 초안</div><div class='a'>{hook} | {work['title']} EP{ep_no}</div></div>", unsafe_allow_html=True)

# ───────── 화면 맨 아래: 다음 할 일 안내 ─────────
st.divider()
_p = progress(work)
st.markdown(f"<div class='small'>다음 할 일 · <b>{_p['next']}</b></div>", unsafe_allow_html=True)
go_bar(_p, key="go_next_bottom", primary=False)

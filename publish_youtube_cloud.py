#!/usr/bin/env python3
"""
Codigo Zero — YouTube Cloud Autopilot (6 videos/dia por 90 dias no GitHub Actions — PC desligado)
- Roda 24/7 na nuvem via GitHub Actions usando YouTube Data API v3 oficial (OAuth2 refresh_token permanente)
- TRAVA OBRIGATORIA DE CANAL: so publica em @codigozero14dias (UCVn_J2TevBNU2BjcFp07-zw)
- Puxa automaticamente a release publica mais recente (cz-reel-*) ainda nao publicada no YouTube
- Mantem historico persistente em youtube_cloud_history.json (zero repeticao + impede pausa de 60 dias do GitHub)
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).parent
HISTORY_FILE = ROOT / "youtube_cloud_history.json"
WORK_DIR = ROOT / "build" / "yt_cloud_tmp"
EXPECTED_CHANNEL_ID = "UCVn_J2TevBNU2BjcFp07-zw"
MAX_CLOUD_DAYS = int(os.environ.get("YOUTUBE_CLOUD_DAYS", "90"))
MAX_CLOUD_VIDEOS = MAX_CLOUD_DAYS * 6  # 90 dias x 6 videos/dia = 540 videos
SOURCE_REPO = os.environ.get("SOURCE_RELEASES_REPO", "wallbigg/ideepregai-auto")
QUIZ_BASE_URL = "https://codigo-zero-quiz.pages.dev/"
DRY_RUN = os.environ.get("DRY_RUN", "false").strip().lower() in ("1", "true", "yes")


def load_history() -> dict:
    if HISTORY_FILE.exists():
        try:
            data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("posted_tags", [])
                data.setdefault("history", [])
                return data
        except Exception:
            pass
    return {"posted_tags": [], "history": []}


def save_history(data: dict) -> None:
    HISTORY_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def get_youtube_client():
    client_id = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
    client_secret = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
    refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()

    if not (client_id and client_secret and refresh_token):
        print(
            "::error::YOUTUBE_SECRETS_PENDENTES: cadastre YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET e YOUTUBE_REFRESH_TOKEN "
            "em Settings -> Secrets -> Actions deste repositório para ativar o envio automático para @codigozero14dias."
        )
        sys.exit(1)

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=[
            "https://www.googleapis.com/auth/youtube.upload",
            "https://www.googleapis.com/auth/youtube.readonly",
        ],
    )
    creds.refresh(Request())
    return build("youtube", "v3", credentials=creds)


def verify_target_channel(youtube) -> str:
    resp = youtube.channels().list(part="snippet", mine=True).execute()
    items = resp.get("items") or []
    if not items:
        raise RuntimeError("Nenhum canal YouTube encontrado para este token.")
    ch_id = items[0]["id"]
    ch_title = items[0]["snippet"].get("title", "")
    if ch_id != EXPECTED_CHANNEL_ID:
        raise RuntimeError(
            f"TRAVA DE ISOLAMENTO ACIONADA! Canal '{ch_title}' ({ch_id}) != {EXPECTED_CHANNEL_ID} (@codigozero14dias)."
        )
    print(f"Canal verificado na nuvem: {ch_title} ({ch_id})")
    return ch_title


def _api_get_json(url: str):
    tok = os.environ.get("GITHUB_TOKEN", "").strip()
    header_variants = []
    if tok:
        header_variants.append({
            "User-Agent": "codigo-zero-youtube-cloud-90d",
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {tok}",
        })
    header_variants.append({
        "User-Agent": "codigo-zero-youtube-cloud-90d",
        "Accept": "application/vnd.github+json",
    })
    last_err = None
    for headers in header_variants:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code in (401, 403):
                continue
            raise
    if last_err:
        raise last_err
    return []


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "codigo-zero-youtube-cloud-90d"})
    with urllib.request.urlopen(req, timeout=180) as resp, dest.open("wb") as f:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            f.write(chunk)


def _norm_title_key(text: str) -> str:
    s = re.sub(r"\s*#shorts\b", "", text or "", flags=re.IGNORECASE)
    s = re.sub(r"\s*[\|—\(].*$", "", s)
    s = re.sub(r"[^a-zA-Z0-9áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ]+", " ", s).strip().lower()
    return s[:42]


def collect_live_posted_state(youtube) -> tuple[set[str], set[str]]:
    """Le os ultimos 25 uploads reais de @codigozero14dias para impedir duplicatas de tag ou tema."""
    found_tags: set[str] = set()
    found_titles: set[str] = set()
    try:
        ch = youtube.channels().list(part="contentDetails", id=EXPECTED_CHANNEL_ID).execute()
        items = ch.get("items") or []
        if not items:
            return found_tags, found_titles
        upl = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        resp = youtube.playlistItems().list(part="snippet", playlistId=upl, maxResults=25).execute()
        for it in (resp.get("items") or []):
            sn = it.get("snippet") or {}
            desc = sn.get("description") or ""
            for m in re.findall(r"utm_campaign=(cz-reel-[A-Za-z0-9._-]+)", desc):
                found_tags.add(m)
            tkey = _norm_title_key(sn.get("title") or "")
            if tkey:
                found_titles.add(tkey)
    except Exception as exc:
        print(f"Aviso ao verificar duplicatas ao vivo no canal: {exc}")
    return found_tags, found_titles


def pick_next_release(posted_tags: set[str], live_titles: set[str] | None = None) -> dict | None:
    # Varre ate 3 paginas (300 releases publicas) buscando a mais recente nao postada e sem titulo repetido
    live_titles = live_titles or set()
    fallback_rel = None
    checked_meta = 0
    for page in range(1, 4):
        url = f"https://api.github.com/repos/{SOURCE_REPO}/releases?per_page=100&page={page}"
        releases = _api_get_json(url)
        if not releases:
            break
        for rel in releases:
            tag = (rel.get("tag_name") or "").strip()
            if not tag.startswith("cz-reel-") or tag in posted_tags:
                continue
            assets = {a["name"]: a["browser_download_url"] for a in (rel.get("assets") or [])}
            if "reel_final.mp4" not in assets:
                continue
            cand = {"tag": tag, "assets": assets}
            if fallback_rel is None:
                fallback_rel = cand
            if live_titles and "meta.json" in assets and checked_meta < 20:
                checked_meta += 1
                try:
                    mreq = urllib.request.Request(assets["meta.json"], headers={"User-Agent": "codigo-zero-youtube-cloud-90d"})
                    with urllib.request.urlopen(mreq, timeout=15) as mresp:
                        mdata = json.loads(mresp.read().decode("utf-8"))
                    tkey = _norm_title_key(re.sub(r"\s*\(História.*?\)", "", (mdata.get("topic") or "").strip()))
                    if tkey and tkey in live_titles:
                        continue
                except Exception:
                    pass
            return cand
    return fallback_rel


def build_metadata(tag: str, meta: dict, raw_caption: str) -> tuple[str, str, list[str]]:
    """Aplica yt-viral (formulas outliers 401k-2.4M views do nicho BR) + yt-package (<=60 chars) + yt-funnel (CTA bio + Quiz)."""
    raw_topic = (meta.get("topic") or "").strip()
    clean_topic = re.sub(r"\s*\(História.*?\)", "", raw_topic).strip()
    clean_topic = re.sub(r"\s+", " ", clean_topic).strip(" .:-")
    if not clean_topic:
        clean_topic = "ISSO acontece na mente do ex no Contato Zero"

    # Angulos outliers reais minerados no nicho (yt-viral: 401k a 2.4M views)
    outlier_suffixes = [
        "| Mente do Ex",
        "(NÃO faça isso)",
        "| Contato Zero",
        "— O que muda",
        "| Regra 72h",
    ]
    # Deterministico por tag para variar o angulo de CTR sem repetir o mesmo molde
    idx = sum(ord(c) for c in tag) % len(outlier_suffixes)
    suffix = outlier_suffixes[idx]

    # yt-package lint: <= 51 chars + " #shorts" (<= 59 chars total, zero truncamento no feed!)
    if len(clean_topic) + 1 + len(suffix) <= 51:
        short_hook = f"{clean_topic} {suffix}"
    else:
        short_hook = clean_topic[:51].rstrip(" ,;:-")
    title = f"{short_hook} #shorts"

    first_lines = "\n".join(
        ln.strip() for ln in raw_caption.splitlines()[:3] if ln.strip() and not ln.strip().startswith("#")
    )
    quiz_url = f"{QUIZ_BASE_URL}?utm_source=youtube&utm_medium=shorts&utm_campaign={tag}"

    description = (
        "👉 DIAGNÓSTICO GRATUITO (2 MIN) — DESCUBRA EM QUAL FASE DO CONTATO ZERO VOCÊ ESTÁ:\n"
        f"{quiz_url}\n"
        "⬆️ Nos Shorts, clique no link azul no topo do canal @codigozero14dias (Quiz Gratuito — Código Zero)\n\n"
        f"{clean_topic}\n"
        f"{first_lines}\n\n"
        "O que você destrava no Protocolo Código Zero (R$ 47 · acesso imediato · pagamento único · garantia 7 dias):\n"
        "• Protocolo Completo de 14 Dias (Fases Z, E, R, O — neurociência aplicada ao término)\n"
        "• 16 Scripts prontos de WhatsApp para responder sem perder o respeito\n"
        "• 6 Cartões SOS de emergência para bloquear recaídas da madrugada em 90s\n\n"
        f"Faça o Quiz gratuito agora: {quiz_url}\n\n"
        "Você manteria o silêncio ou responderia? Comente ZERO aqui embaixo 👇\n\n"
        "#contatozero #termino #comosuperartermino #mentedoex #psicologia #codigozero #shorts"
    )[:4900]

    tags = [
        "contato zero",
        "como superar termino",
        "como curar coracao partido",
        "fases do contato zero",
        "psicologia do termino",
        "mente do ex",
        "silencio do ex",
        "codigo zero",
        "scripts whatsapp ex",
        "superar ex em 14 dias",
        "shorts",
    ]
    return title, description, tags


def main() -> None:
    history = load_history()
    now_utc = datetime.now(timezone.utc)

    # Controle exato de 90 dias (540 videos = 6/dia) na nuvem
    started_str = history.get("started_at_utc")
    if started_str:
        try:
            started_dt = datetime.strptime(started_str, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            elapsed_days = (now_utc - started_dt).total_seconds() / 86400.0
            if elapsed_days >= MAX_CLOUD_DAYS or len(history.get("posted_tags", [])) >= MAX_CLOUD_VIDEOS:
                print(
                    f"Ciclo de {MAX_CLOUD_DAYS} dias concluido "
                    f"({len(history.get('posted_tags', []))}/{MAX_CLOUD_VIDEOS} videos, {elapsed_days:.1f} dias)."
                )
                sys.exit(0)
        except Exception:
            pass
    elif not DRY_RUN:
        history["started_at_utc"] = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
        history["target_days"] = MAX_CLOUD_DAYS

    posted_tags = set(history.get("posted_tags", []))

    youtube = get_youtube_client()
    verify_target_channel(youtube)

    live_tags, live_titles = collect_live_posted_state(youtube)
    if live_tags or live_titles:
        posted_tags |= live_tags
        print(f"Dedup ao vivo: {len(live_tags)} tag(s) e {len(live_titles)} titulo(s) ja publicados no canal.")

    rel = pick_next_release(posted_tags, live_titles)
    if not rel:
        print("Nenhuma release cz-reel-* nova pendente para publicar no YouTube.")
        sys.exit(0)

    tag = rel["tag"]
    assets = rel["assets"]
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    mp4_path = WORK_DIR / f"{tag}.mp4"
    _download(assets["reel_final.mp4"], mp4_path)

    meta = {}
    if "meta.json" in assets:
        mp = WORK_DIR / f"{tag}_meta.json"
        _download(assets["meta.json"], mp)
        try:
            meta = json.loads(mp.read_text(encoding="utf-8"))
        except Exception:
            meta = {}

    raw_cap = ""
    cap_key = "caption_tiktok.txt" if "caption_tiktok.txt" in assets else ("caption.txt" if "caption.txt" in assets else "")
    if cap_key:
        cp = WORK_DIR / f"{tag}_cap.txt"
        _download(assets[cap_key], cp)
        raw_cap = cp.read_text(encoding="utf-8", errors="replace")

    title, description, tags = build_metadata(tag, meta, raw_cap)
    size_mb = mp4_path.stat().st_size / (1024 * 1024)
    print(f"Video pronto (@codigozero14dias): {tag} | {size_mb:.1f} MB | {title}")

    if DRY_RUN:
        print("DRY_RUN_OK: OAuth permanente + canal @codigozero14dias + download release + metadados validados 100% na nuvem.")
        mp4_path.unlink(missing_ok=True)
        sys.exit(0)

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": "22",
            "defaultLanguage": "pt-BR",
            "defaultAudioLanguage": "pt-BR",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(str(mp4_path), chunksize=8 * 1024 * 1024, resumable=True)
    req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    try:
        response = None
        while response is None:
            status, response = req.next_chunk()
            if status:
                print(f"  Progresso upload: {int(status.progress() * 100)}%")
    except HttpError as err:
        err_text = str(err)
        if "quotaExceeded" in err_text or "uploadLimitExceeded" in err_text:
            print(
                "QUOTA_EXCEEDED_TODAY: cota gratuita diaria (10.000u = 6 uploads/dia) ja foi atingida hoje. "
                "Nenhuma perda: o proximo disparo apos o reset diario (08:00 UTC / 05:00 BRT) publicara esta release automaticamente."
            )
            mp4_path.unlink(missing_ok=True)
            sys.exit(0)
        raise

    vid_id = response["id"]
    url = f"https://www.youtube.com/watch?v={vid_id}"
    print(f"YOUTUBE_CLOUD_PUBLISHED {tag} -> {url}")

    history["posted_tags"].append(tag)
    history["history"].append({
        "tag": tag,
        "video_id": vid_id,
        "url": url,
        "title": title,
        "published_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    })
    save_history(history)
    mp4_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()

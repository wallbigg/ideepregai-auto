import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

IG_USER_ID = os.environ.get("IG_USER_ID", "").strip()
IG_ACCESS_TOKEN = os.environ.get("IG_ACCESS_TOKEN", "").strip()
VIDEO_URL = os.environ.get("VIDEO_PUBLIC_URL", "").strip()
BUILD_DIR = Path(__file__).parent / "build"
CAPTION_FILE = BUILD_DIR / "caption.txt"
PUBLISHED_MARKER = BUILD_DIR / ".published"
BASE_URL = (
    "https://graph.instagram.com/v21.0"
    if IG_ACCESS_TOKEN.startswith("IGA")
    else "https://graph.facebook.com/v21.0"
)
TRANSIENT_HTTP_CODES = {408, 429, 500, 502, 503, 504}


def _append_summary(lines: list[str]) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if not summary_path:
        return
    try:
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    except Exception:
        pass


def _is_expired_token(raw_body: str) -> bool:
    lowered = raw_body.lower()
    if "session has expired" in lowered or "error validating access token" in lowered or "invalid oauth" in lowered:
        return True
    try:
        err = json.loads(raw_body).get("error", {})
        if err.get("code") == 190:
            return True
    except Exception:
        pass
    return False


def _is_soft_meta_limit(raw_body: str) -> bool:
    """Identifica bloqueio temporário de conta (5258005) ou limite de cota/rate-limit da Meta."""
    lowered = raw_body.lower()
    if any(tok in lowered for tok in ("5258005", "2207042", "api access blocked", "application request limit", "rate limit", "publishing limit")):
        return True
    try:
        err = json.loads(raw_body).get("error", {})
        if err.get("error_subcode") == 5258005 or err.get("code") in {4, 9, 17, 32, 368, 613}:
            return True
    except Exception:
        pass
    return False


def api_post(endpoint: str, params: dict, retries: int = 3) -> dict:
    data = urllib.parse.urlencode(params).encode("utf-8")
    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        req = urllib.request.Request(f"{BASE_URL}/{endpoint}", data=data)
        try:
            with urllib.request.urlopen(req, timeout=40) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            print(f"Meta API POST error ({endpoint}, tentativa {attempt}/{retries}): {exc.code} {body}")
            if exc.code in TRANSIENT_HTTP_CODES and attempt < retries:
                time.sleep(3 * attempt)
                last_exc = exc
                continue
            raise
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            print(f"Meta API POST rede ({endpoint}, tentativa {attempt}/{retries}): {exc}")
            last_exc = exc
            if attempt < retries:
                time.sleep(3 * attempt)
                continue
            raise
    assert last_exc is not None
    raise last_exc


def api_get(endpoint: str, params: dict, retries: int = 3) -> dict:
    qs = urllib.parse.urlencode(params)
    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(f"{BASE_URL}/{endpoint}?{qs}", timeout=40) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            exc.raw_body = body  # type: ignore[attr-defined]
            print(f"Meta API GET error ({endpoint}, tentativa {attempt}/{retries}): {exc.code} {body}")
            if exc.code in TRANSIENT_HTTP_CODES and attempt < retries:
                time.sleep(3 * attempt)
                last_exc = exc
                continue
            raise
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            print(f"Meta API GET rede ({endpoint}, tentativa {attempt}/{retries}): {exc}")
            last_exc = exc
            if attempt < retries:
                time.sleep(3 * attempt)
                continue
            raise
    assert last_exc is not None
    raise last_exc


def _parse_publishing_limit(limit_resp: dict) -> tuple[int, int] | None:
    """Extrai (quota_usage, quota_total) da resposta GET /content_publishing_limit."""
    rows = limit_resp.get("data") or []
    if not rows:
        return None
    entry = rows[0]
    usage = int(entry.get("quota_usage", 0))
    total = int((entry.get("config") or {}).get("quota_total", 0))
    return usage, total


def _safe_publish_post(endpoint: str, params: dict, retries: int = 3) -> dict | None:
    """Executa POST de publicação com retry em falhas transientes e tolerância a cotas da Meta."""
    data = urllib.parse.urlencode(params).encode("utf-8")
    for attempt in range(1, retries + 1):
        req = urllib.request.Request(f"{BASE_URL}/{endpoint}", data=data)
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raw_body = exc.read().decode("utf-8", errors="replace")
            print(f"Meta API POST error ({endpoint}, tentativa {attempt}/{retries}): {exc.code} {raw_body}")
            if _is_expired_token(raw_body):
                print("::error::IG_TOKEN_EXPIRED — Renove IG_ACCESS_TOKEN (validade 60 dias na Meta) em Settings -> Secrets -> Actions.")
                _append_summary(["### ⚠️ Instagram Reels — Token Expirado", "- Renove `IG_ACCESS_TOKEN` em **Settings → Secrets → Actions**."])
                raise
            if _is_soft_meta_limit(raw_body):
                print("::warning::Limite de cota, rate-limit ou trava temporária da Meta atingida; pulando publicação sem falhar o job.")
                _append_summary(["### ⏸️ Instagram Reels — Cota/Rate-Limit Temporário", "- Vídeo preservado no GitHub Release; próxima janela retomará automaticamente."])
                return None
            if exc.code in TRANSIENT_HTTP_CODES and attempt < retries:
                time.sleep(5 * attempt)
                continue
            raise
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            print(f"Meta API POST rede ({endpoint}, tentativa {attempt}/{retries}): {exc}")
            if attempt < retries:
                time.sleep(5 * attempt)
                continue
            raise
    return None


def _create_and_wait_container(target_id: str, caption: str, max_attempts: int = 2) -> str | None:
    """Cria o container de Reel e aguarda FINISHED, com 1 retry automático se o CDN da Release oscilar."""
    for container_try in range(1, max_attempts + 1):
        container = _safe_publish_post(f"{target_id}/media", {
            "media_type": "REELS",
            "video_url": VIDEO_URL,
            "caption": caption,
            "access_token": IG_ACCESS_TOKEN,
        })
        if not container:
            return None
        creation_id = container["id"]
        print(f"Container criado (tentativa {container_try}/{max_attempts}): {creation_id}")

        status: dict = {}
        code = None
        for _ in range(42):
            status = api_get(creation_id, {"fields": "status_code,status", "access_token": IG_ACCESS_TOKEN})
            code = status.get("status_code")
            print("Status:", code)
            if code == "FINISHED":
                return creation_id
            if code == "ERROR":
                print(f"::warning::Meta retornou ERROR no container {creation_id} (tentativa {container_try}/{max_attempts}): {status}")
                break
            time.sleep(5)
        else:
            print(f"::warning::Timeout aguardando container {creation_id} (tentativa {container_try}/{max_attempts}): {status}")

        if container_try < max_attempts:
            print("Aguardando 12s para propagação CDN da Release e tentando novo container...")
            time.sleep(12)

    raise RuntimeError(f"Falha no processamento do container Meta após {max_attempts} tentativas.")


def main() -> None:
    if PUBLISHED_MARKER.exists():
        PUBLISHED_MARKER.unlink()

    if not (IG_ACCESS_TOKEN and VIDEO_URL) or (
        not IG_ACCESS_TOKEN.startswith("IGA") and not IG_USER_ID
    ):
        print("::error::IG_USER_ID, IG_ACCESS_TOKEN ou VIDEO_PUBLIC_URL ausentes em Settings -> Secrets -> Actions.")
        _append_summary(["### ❌ Instagram Reels — Secrets Ausentes", "- Configure `IG_ACCESS_TOKEN` (e `IG_USER_ID`) em **Settings → Secrets → Actions**."])
        sys.exit(1)

    target_id = IG_USER_ID
    if not target_id and IG_ACCESS_TOKEN.startswith("IGA"):
        me = api_get("me", {"fields": "id,user_id,username", "access_token": IG_ACCESS_TOKEN})
        target_id = str(me.get("user_id") or me.get("id") or "me")

    # Pre-flight check com retry para erros transientes e proteção contra trava temporária (5258005)
    try:
        api_get(target_id, {"fields": "id", "access_token": IG_ACCESS_TOKEN})
    except urllib.error.HTTPError as exc:
        raw_body = getattr(exc, "raw_body", "") or str(exc)
        if _is_expired_token(raw_body):
            print("::error::IG_TOKEN_EXPIRED — Token Meta expirou (ciclo 60 dias). Renove IG_ACCESS_TOKEN em Secrets.")
            _append_summary(["### ⚠️ Instagram Reels — Token Expirado", "- Atualize `IG_ACCESS_TOKEN` em **Settings → Secrets → Actions**."])
            raise
        if _is_soft_meta_limit(raw_body):
            print(
                f"::warning::AVISO META ({exc.code}): {raw_body[:240]} | "
                "Vídeo salvo no GitHub Releases; pulando publicação sem falhar o workflow."
            )
            sys.exit(0)
        raise

    # Consulta cota móvel real de 24h da Meta antes de criar container
    quota_label = "n/d"
    try:
        limit_resp = api_get(f"{target_id}/content_publishing_limit", {"fields": "config,quota_usage", "access_token": IG_ACCESS_TOKEN})
        parsed = _parse_publishing_limit(limit_resp)
        if parsed is not None:
            usage, total = parsed
            quota_label = f"{usage}/{total}"
            print(f"Cota Meta 24h: {quota_label}")
            if total > 0 and usage >= total:
                print(f"::warning::Teto diário da Meta atingido ({quota_label}). Pulando envio para evitar bloqueio.")
                _append_summary([f"### ⏸️ Instagram Reels — Teto 24h ({quota_label})", "- Próxima janela retomará automaticamente."])
                sys.exit(0)
    except Exception as exc:
        print(f"Aviso ao consultar content_publishing_limit: {exc}")

    # Pequena pausa para garantir propagação do asset recém-subido na GitHub Release antes da Meta baixar
    time.sleep(4)

    caption = CAPTION_FILE.read_text(encoding="utf-8")
    creation_id = _create_and_wait_container(target_id, caption, max_attempts=2)
    if not creation_id:
        sys.exit(0)

    pub = _safe_publish_post(f"{target_id}/media_publish", {
        "creation_id": creation_id,
        "access_token": IG_ACCESS_TOKEN,
    })
    if not pub:
        sys.exit(0)
    print("Publicado no Instagram! Media ID:", pub["id"])
    PUBLISHED_MARKER.write_text(str(pub["id"]), encoding="utf-8")
    _append_summary([
        "### ✅ Instagram Reels Publicado (V13 Bean-Stickman PT-BR)",
        f"- **Media ID:** `{pub['id']}`",
        f"- **Cota Meta 24h antes do envio:** `{quota_label}`",
    ])


if __name__ == "__main__":
    main()

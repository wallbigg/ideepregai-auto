"""
Código Zero — Multi-Agent Scene Director & Neuro-Persuasion Engine (v8)
Arquitetura inspirada nos repositórios open-source do GitHub:
  - HITsz-TMG / FilmAgent (ciclo Roteirista -> Diretor de Cena -> Crítico/Revisor)
  - showlab / MovieAgent (planejamento multi-cena Chain-of-Thought com consistência de elenco)
  - HKUDS / ViMax (roteiro -> storyboard -> direção visual pronta para renderização)

Pipeline de 3 Agentes (100% Python stdlib + Gemini 2.5 Flash, zero dependências extras):
  1. AGENTE ROTEIRISTA CINEMATOGRÁFICO: cria histórias originais de alto impacto emocional
     em 24 arquétipos cotidianos (zero clichê repetido) com diálogos vivos para dublagem.
  2. AGENTE DIRETOR DE CENA: dirige cenários (9 mundos 2D), enquadramentos de câmera,
     elenco (protagonista, ex, amigo, mentor, cérebro), animações e balões cena a cena.
  3. AGENTE CRÍTICO DE NEUROPSICOLOGIA DE VENDAS: aplica retenção (Ponte Suspensa,
     Bucket Brigades, Escada do Sim, Contraste Dor→Alívio, Demonstração Orgânica do
     PDF Código Zero + Ancoragem/Identidade/CTA) e reescreve qualquer cena fraca antes
     de liberar para dublagem e renderização.
"""
from __future__ import annotations

import json
import os
import random
import re
import time
import urllib.error
import urllib.request
from typing import Any

WHATSAPP_DISPLAY = "(12) 99659-3222"

VALID_WORLDS = (
    "bedroom_night",
    "cafe_split",
    "phone_trap",
    "twist_void",
    "neuro_lab",
    "golden_rise",
    "rain_car",
    "bar_neon",
    "gym_focus",
)

VALID_CAMS = (
    "hook_mcu",
    "two_shot_debate",
    "standoff_dutch",
    "twist_push",
    "payoff_pull",
)

VALID_ROLES = ("protag_m", "protag_f", "ex_f", "ex_m", "friend", "mentor", "brain")

VALID_ANIMS = (
    "phone_stare",
    "typing_panic",
    "heartbreak",
    "ego_smirk",
    "phone_flip",
    "use_product",
    "hold_product_cta",
    "neuro_explain",
    "walk_away",
    "confident_rise",
    "cta_point",
)

VALID_EXPRS = (
    "neutral",
    "anxious",
    "shock",
    "heartbreak",
    "angry",
    "smug",
    "determined",
    "calm",
    "confident",
    "wink",
)

VALID_FX = (
    "none",
    "sweat",
    "shock",
    "anger",
    "broken_heart",
    "ghost_ticks",
    "red_x",
    "lightbulb",
    "golden_aura",
)

# 24 premissas narrativas distintas (cenários variados do mundo real — ZERO repetição de clichê!)
STORY_PREMISES_V8 = [
    {"premise": "Você entra numa cafeteria e dá de cara com o ex rindo na mesa ao lado — e a mão treme pra mandar mensagem depois", "opening_world": "cafe_split", "hook_type": "choque_real"},
    {"premise": "Dentro do carro estacionado na chuva, gravando um áudio chorando de 4 minutos que quase destruiu sua dignidade", "opening_world": "rain_car", "hook_type": "confissao_visceral"},
    {"premise": "Sexta à noite no bar com amigos te pressionando pra mandar 'oi, sumido' depois de dois copos", "opening_world": "bar_neon", "hook_type": "tentacao_social"},
    {"premise": "Treino interrompido na academia quando você vê que o ex começou a seguir alguém novo há 3 minutos", "opening_world": "gym_focus", "hook_type": "gatilho_ciume"},
    {"premise": "Domingo às 19h40, o silêncio da casa bate e o ex curte uma foto sua de 2 anos atrás só pra testar se você morde a isca", "opening_world": "bedroom_night", "hook_type": "armadilha_dopamina"},
    {"premise": "O ex manda 'esqueci um carregador aí na sua casa' — o clássico pretexto barato pra medir sua reação emocional", "opening_world": "phone_trap", "hook_type": "teste_de_ego"},
    {"premise": "No dia do seu aniversário, você passa 12 horas olhando a tela esperando o parabéns que não chega", "opening_world": "bedroom_night", "hook_type": "dor_silenciosa"},
    {"premise": "O amigo avisa no bar: 'vi seu ex perguntando de você ontem' — e a mente quase sabota 11 dias de contato zero", "opening_world": "bar_neon", "hook_type": "falsa_esperanca"},
    {"premise": "O ex convida para um 'café de despedida pra encerrar bem' — a armadilha emocional que reinicia todo o luto", "opening_world": "cafe_split", "hook_type": "armadilha_encontro"},
    {"premise": "Preso no trânsito sob chuva forte, uma música toca no rádio e dispara uma crise de abstinência afetiva de 90 segundos", "opening_world": "rain_car", "hook_type": "gatilho_sensorial"},
    {"premise": "Depois de 10 dias de silêncio absoluto, o ex posta uma indireta vitimista nos stories pra te puxar pro drama", "opening_world": "phone_trap", "hook_type": "provocacao_indireta"},
    {"premise": "Você descobre o truque psicológico do 'vamos ser amigos' — como o cérebro transforma amizade pós-término em banco de reserva", "opening_world": "cafe_split", "hook_type": "verdade_incoveniente"},
    {"premise": "Às 23h52, a tela acende com 'esta mensagem foi apagada' — o anzol de dopamina intermitente que faz 9 em cada 10 responder", "opening_world": "bedroom_night", "hook_type": "curiosidade_fatal"},
    {"premise": "Na academia, você entende por que cortar o cortisol e sumir do radar gera mais respeito do que 100 declarações", "opening_world": "gym_focus", "hook_type": "virada_postura"},
    {"premise": "O ex aparece no direct elogiando uma conquista sua como se nunca tivesse te ignorado por três semanas", "opening_world": "phone_trap", "hook_type": "migalha_tardia"},
    {"premise": "Estacionado na frente do prédio onde vocês iam, quase apertando 'ligar' às 22h — até lembrar da regra dos 90 segundos", "opening_world": "rain_car", "hook_type": "quase_recaida"},
    {"premise": "Num encontro com amigos no bar, o amigo mostra exatamente por que quem corre atrás perde todo o valor percebido", "opening_world": "bar_neon", "hook_type": "choque_realidade"},
    {"premise": "Dia 9 do Contato Zero: o dia mais perigoso da abstinência afetiva em que 87% das pessoas quebra o silêncio", "opening_world": "bedroom_night", "hook_type": "alerta_cientifico"},
    {"premise": "O ex visualiza seus stories em 1 minuto mas não responde o que importa — o jogo silencioso da validação gratuita", "opening_world": "phone_trap", "hook_type": "micro_manipulacao"},
    {"premise": "Você reencontra sua versão forte treinando no foco total quando o celular toca com o nome que antes te travava", "opening_world": "gym_focus", "hook_type": "prova_transformacao"},
    {"premise": "A diferença neurológica entre amar alguém de verdade e estar viciado na ansiedade de ser aprovado pelo ex", "opening_world": "neuro_lab", "hook_type": "quebra_crenca"},
    {"premise": "Por que mandar um textão explicando o quanto você mudou tem o efeito exatamente oposto no subconsciente do ex", "opening_world": "phone_trap", "hook_type": "contraintuitivo"},
    {"premise": "Um café sozinho que virou a virada de chave: parar de stalkear o perfil do ex muda sua química cerebral em 72 horas", "opening_world": "cafe_split", "hook_type": "libertacao_real"},
    {"premise": "No banco do carro depois de bloquear as notificações: a noite em que a paz voltou a valer mais que qualquer migalha", "opening_world": "rain_car", "hook_type": "identidade_forte"},
]

PERSUASION_FRAMEWORKS = [
    "Contraste Emocional (Dor Visceral -> Mecanismo Científico -> Uso do PDF Código Zero -> Alívio & Identidade) + Aversão à Perda",
    "Efeito Zeigarnik (Loop Aberto nos 2s) + Prova Narrativa (Personagem Aplica Script do PDF) + Autoridade Calma + Oferta Direta",
    "Quebra de Crença (Inimigo Comum: Impulso/Dopamina) + Demonstração Prática do Guia 14 Dias + Future Pacing + CTA de Identidade",
    "Escada do Sim Sensorial (3 verdades imediatas) + Virada com o PDF Código Zero + Reciprocidade + Convite Direto ao Protocolo",
]


def _call_gemini_json(prompt: str, api_key: str, temperature: float = 0.88) -> dict[str, Any] | None:
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": temperature,
        },
    }).encode("utf-8")

    for model in ("gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        for attempt in range(2):
            try:
                req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=50) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                raw = res["candidates"][0]["content"]["parts"][0]["text"].strip()
                raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.I)
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    return parsed
            except Exception as exc:
                print(f"[SceneDirector] Aviso Gemini ({model} #{attempt + 1}): {exc}")
                time.sleep(1.4)
    return None


def _sanitize_actors(raw_actors: Any, protag: str, ex_role: str, scene_idx: int) -> list[dict[str, Any]]:
    if not isinstance(raw_actors, list) or not raw_actors:
        return []
    out: list[dict[str, Any]] = []
    for idx, act in enumerate(raw_actors[:2]):
        if not isinstance(act, dict):
            continue
        role = str(act.get("role") or protag).strip()
        if role not in VALID_ROLES:
            role = protag if idx == 0 else ex_role
        anim = str(act.get("anim") or "phone_stare").strip()
        if anim not in VALID_ANIMS:
            anim = "use_product" if scene_idx == 4 else "hold_product_cta" if scene_idx >= 6 else "phone_stare"
        expr = str(act.get("expr") or "neutral").strip()
        if expr not in VALID_EXPRS:
            expr = "determined" if scene_idx >= 4 else "anxious"
        fx = str(act.get("fx") or "none").strip()
        if fx not in VALID_FX:
            fx = "none"
        facing = int(act.get("facing", 1 if idx == 0 else -1))
        facing = -1 if facing < 0 else (1 if facing > 0 else 0)
        out.append({
            "role": role,
            "anim": anim,
            "expr": expr,
            "fx": fx,
            "facing": facing,
            "talking": bool(act.get("talking", idx == 0)),
        })

    # Enquadramento limpo automático (1 ou 2 personagens sem nunca sobrepor!)
    if len(out) == 1:
        out[0]["x"] = 515 if out[0]["anim"] in ("use_product", "hold_product_cta") else 540
        out[0]["y"] = 1205
        out[0]["scale"] = 1.10
        out[0]["talking"] = True
    elif len(out) == 2:
        out[0]["x"] = 305
        out[0]["y"] = 1205
        out[0]["scale"] = 0.96
        out[0]["facing"] = 1
        out[1]["x"] = 775
        out[1]["y"] = 1205
        out[1]["scale"] = 0.94 if out[1]["role"] != ex_role or scene_idx < 6 else 0.85
        out[1]["facing"] = -1
    return out


def _sanitize_directed_episode(parsed: dict[str, Any], target_audience: str) -> dict[str, Any] | None:
    if not isinstance(parsed, dict):
        return None
    scenes = parsed.get("scenes")
    if not isinstance(scenes, list) or len(scenes) != 8:
        return None
    if not parsed.get("topic") or not parsed.get("caption"):
        return None

    aud = parsed.get("audience")
    if aud not in ("masculino", "feminino", "ambos"):
        aud = target_audience
    parsed["audience"] = aud
    protag = "protag_f" if aud == "feminino" else "protag_m"
    ex_role = "ex_m" if aud == "feminino" else "ex_f"

    if parsed.get("music_bed") not in ("cinema_piano", "cinema_strings", "cinema_ambient", "cinema_epic", "thriller", "arpege"):
        parsed["music_bed"] = random.choice(["cinema_piano", "cinema_strings", "cinema_ambient", "cinema_epic"])
    if not parsed.get("emotion_direction"):
        parsed["emotion_direction"] = "Ritmo envolvente de storytelling animado: tensão real no início, virada firme com o Código Zero e convite confiante no final."

    clean_scenes: list[dict[str, Any]] = []
    valid_overlays = {"hook_cinema", "phone_lockscreen", "whatsapp_draft", "twist_card", "neuro_hud", "ig_dm_cta"}
    default_overlays = ["hook_cinema", "phone_lockscreen", "whatsapp_draft", "whatsapp_draft", "twist_card", "neuro_hud", "twist_card", "ig_dm_cta"]

    for i, sc in enumerate(scenes):
        if not isinstance(sc, dict):
            return None
        spoken = str(sc.get("spoken") or "").strip().replace("—", ",")
        if len(spoken) < 8:
            return None
        sc = dict(sc)
        sc["spoken"] = spoken
        if sc.get("overlay_type") not in valid_overlays:
            sc["overlay_type"] = default_overlays[i]
        if sc.get("world") not in VALID_WORLDS:
            sc["world"] = ["bedroom_night", "cafe_split", "phone_trap", "cafe_split", "twist_void", "neuro_lab", "golden_rise", "golden_rise"][i]
        if sc.get("cam") not in VALID_CAMS:
            sc["cam"] = ["hook_mcu", "two_shot_debate", "standoff_dutch", "two_shot_debate", "twist_push", "two_shot_debate", "payoff_pull", "payoff_pull"][i]
        if sc.get("grade") not in ("night_mood", "warm_gold", "noir_crimson", "cold_petrol"):
            sc["grade"] = "warm_gold" if i >= 6 else "night_mood"
        if sc.get("fx") not in ("none", "dark_drop", "warm_flash"):
            sc["fx"] = "dark_drop" if i == 4 else ("warm_flash" if i == 6 else "none")
        if i == 4:
            sc["sfx"] = "twist"
        elif i == 7:
            sc["sfx"] = "cta_pop"

        actors = _sanitize_actors(sc.get("actors"), protag, ex_role, i)
        if actors:
            # Garante visualmente o prop PDF Código Zero nas cenas 4 e 7!
            if i == 4 and not any(a["anim"] == "use_product" for a in actors):
                actors[0]["anim"] = "use_product"
            if i == 7 and not any(a["anim"] == "hold_product_cta" for a in actors):
                actors[0]["anim"] = "hold_product_cta"
            sc["actors"] = actors

        # Balão cômico limpo e seguro (máximo 36 chars para nunca cortar)
        bub = sc.get("bubble")
        if isinstance(bub, dict) and str(bub.get("text") or "").strip():
            btxt = str(bub["text"]).strip()[:38]
            bstyle = bub.get("style") if bub.get("style") in ("light", "dark", "crimson") else "light"
            if len(actors) == 2 and i in (1, 3):
                bx, tail = 745, "down_right"
            elif len(actors) == 2:
                bx, tail = 365, "down_left"
            else:
                bx, tail = 540, "down"
            sc["bubble"] = {"text": btxt, "x": bx, "y": 575, "tail": tail, "style": bstyle, "delay": 0.25}
        else:
            sc["bubble"] = None

        sc["speaker_idx"] = int(sc.get("speaker_idx", 1 if (i == 1 and len(actors) == 2) else 0))
        if actors and sc["speaker_idx"] >= len(actors):
            sc["speaker_idx"] = 0
        sc.setdefault("broll_id", "16139")
        sc.setdefault("camera", "push_in")
        clean_scenes.append(sc)

    parsed["scenes"] = clean_scenes
    parsed["caption"] = (
        str(parsed["caption"])
        .replace("—", "-")
        .replace("link da bio", "link ou WhatsApp da bio")
    )
    parsed["director_engine"] = "v8-multi-agent-scene-director"
    return parsed


def direct_episode(history: dict[str, Any], target_audience: str, api_key: str) -> dict[str, Any] | None:
    """
    Executa o estúdio multi-agente (Roteirista + Diretor de Cena + Crítico de Neuropsicologia de Vendas)
    inspirado em FilmAgent / MovieAgent / ViMax, gerando um episódio 100% original e persuasivo.
    """
    if not api_key:
        return None

    posted_topics = [str(item.get("topic") or "") for item in history.get("posted", [])][-25:]
    protag = "protag_f" if target_audience == "feminino" else "protag_m"
    ex_role = "ex_m" if target_audience == "feminino" else "ex_f"
    premise_obj = random.choice(STORY_PREMISES_V8)
    framework = random.choice(PERSUASION_FRAMEWORKS)

    aud_guide = {
        "masculino": (
            f"PROTAGONISTA HOMEM (`{protag}`, ex: Caio, Henrique, Felipe, André, Eduardo — mude sempre o nome!) "
            f"lidando com a ex (`{ex_role}`). Tom de respeito próprio, inteligência emocional, postura masculina adulta, zero vitimismo."
        ),
        "feminino": (
            f"PROTAGONISTA MULHER (`{protag}`, ex: Mariana, Sofia, Clara, Lívia, Gabriela — mude sempre o nome!) "
            f"lidando com o ex (`{ex_role}`). Tom de amor-próprio, lucidez, poder emocional e virada real."
        ),
        "ambos": (
            f"PROTAGONISTA EM 2ª PESSOA ('você', visual `{protag}` e `{ex_role}`) vivendo uma situação universal "
            "de psicologia pós-término que serve tanto para homens quanto para mulheres."
        ),
    }[target_audience]

    # ── PASSO 1 + 2: AGENTE ROTEIRISTA + AGENTE DIRETOR DE CENA (MovieAgent CoT) ──
    director_prompt = f"""
Você atua como DOIS agentes integrados (arquitetura FilmAgent / MovieAgent):
1) **AGENTE ROTEIRISTA CINEMATOGRÁFICO** (storytelling viciante de animação 2D estilo OverSimplified/Stickman).
2) **AGENTE DIRETOR DE CENA** (escolhe cenários, elenco, atuação, enquadramento e balões para cada cena).

MISSÃO: Criar um episódio animado INÉDITO de 8 cenas (95 a 130 palavras faladas no total, ~34 a 45 segundos) que PRENDA O ESPECTADOR DO SEGUNDO 0 AO ÚLTIMO e **VENDA O PRODUTO PDF CÓDIGO ZERO** de forma orgânica dentro da própria história!

PRODUTO REAL A VENDER NA HISTÓRIA:
- Nome: **Código Zero** (PDF Protocolo 14 Dias + 16 Scripts Anti-Vácuo + Guia de Bolso SOS Madrugada).
- Oferta/Conversão: Comentar **"ZERO"** para receber o acesso no Direct ou chamar no WhatsApp da bio `{WHATSAPP_DISPLAY}` (também disponível no link da bio).

BRIEFING DESTE EPISÓDIO:
- Público: {aud_guide}
- Premissa inédita obrigatória: **{premise_obj['premise']}**
- Cenário sugerido para abertura: `{premise_obj['opening_world']}`
- Estrutura de Neuropsicologia de Vendas obrigatória: **{framework}**
- NUNCA repita nenhum destes temas já postados: {json.dumps(posted_topics[-15:], ensure_ascii=False)}

DIREÇÃO DE CENA (VOCÊ DECIDE OS CENÁRIOS E ATORES CENA A CENA — VARIE DE VERDADE!):
- Mundos 2D disponíveis (`world`): {list(VALID_WORLDS)}
  - `rain_car` = dentro do carro na chuva noturna
  - `bar_neon` = bar/lounge neon à noite com amigos
  - `gym_focus` = academia/treino focado
  - `cafe_split` = tela dividida / café confronto
  - `bedroom_night` = quarto à noite
  - `phone_trap` = palco psicológico vermelho de impulso no celular
  - `twist_void` = holofote dramático de virada
  - `neuro_lab` = laboratório de neurociência com medidor de Dopamina/Cortisol ao vivo
  - `golden_rise` = amanhecer dourado de vitória emocional
- Personagens disponíveis (`role`): `"{protag}"`, `"{ex_role}"`, `"friend"` (amigo/amiga conselheiro), `"mentor"` (Mentor Código Zero de óculos), `"brain"` (Cérebro cartoon da neurociência).
- Animações disponíveis (`anim`): {list(VALID_ANIMS)}
- Expressões (`expr`): {list(VALID_EXPRS)}
- Reações (`fx`): {list(VALID_FX)}
- Câmeras (`cam`): {list(VALID_CAMS)}

ARCO OBRIGATÓRIO DAS 8 CENAS:
- Cena 0 (`overlay_type`: "hook_cinema"): GANCHO IRRESISTÍVEL (0–2s) com Ponte Suspensa + detalhe concreto que trava o dedo. Use `{premise_obj['opening_world']}`. Campos: `stamp`, `title` (<=34 chars CAPS), `hl` (1-2 palavras contidas em title), `hl_color` ("gold"|"red"), `sub` (<=44 chars).
- Cena 1 (`overlay_type`: "phone_lockscreen" ou "whatsapp_draft"): O GATILHO REAL + **fala curta entre aspas simples no `spoken`** (ex: `'oi, sumido...'`, `'esqueci meu carregador aí'`) para dublagem real em DUAS VOZES! Campos: `clock`, `date`, `sender`, `msg` (<=46 chars).
- Cena 2 (`overlay_type`: "whatsapp_draft"): CONFLITO SENSORIAL + BUCKET BRIGADE ("Mas espera...", "Olha o que quase aconteceu..."). Campos: `sender`, `msg` (<=48 chars), `seen`, `stamp` (<=20 chars CAPS).
- Cena 3 (`overlay_type`: "whatsapp_draft"): O ERRO QUE 90% COMETE (dor, perda de valor, aversão à perda). Campos: `sender`, `msg` (<=48 chars), `seen`, `stamp` (<=20 chars CAPS).
- Cena 4 (`overlay_type`: "twist_card", `fx`: "dark_drop"): **A VIRADA COM O PRODUTO!** O personagem literalmente **abre o PDF do Código Zero (ou aplica um dos 16 Scripts / Guia SOS)** na hora H! Ator principal usa `anim: "use_product"`. Campos: `kicker` ("USOU O PDF CÓDIGO ZERO"), `quote` (<=42 chars), `sub` (<=46 chars).
- Cena 5 (`overlay_type`: "neuro_hud"): **NEUROPSICOLOGIA REAL** (`world: "neuro_lab"`, atores `mentor` + `brain`) explicando por que o método do Código Zero desarma o vício de dopamina/cortisol e inverte o valor percebido! Campos: `tag` (<=30 chars CAPS), `main` (<=62 chars).
- Cena 6 (`overlay_type`: "twist_card", `fx`: "warm_flash", `world`: "golden_rise"): **TRANSFORMAÇÃO + FUTURE PACING** — 14 dias depois de aplicar o PDF Código Zero, o protagonista está calmo, forte e no controle enquanto o ex percebe a postura nova. Campos: `kicker`, `quote` (<=42 chars), `sub` (<=46 chars).
- Cena 7 (`overlay_type`: "ig_dm_cta", `world`: "golden_rise"): **VENDA PERSUASIVA DIRETA (SEM QUEDA DE ENERGIA!)** — ator com `anim: "hold_product_cta"`, unindo escolha de identidade + oferta clara do **PDF Código Zero (Protocolo 14 Dias + 16 Scripts Anti-Vácuo + Guia SOS)** + CTA **"Comenta ZERO agora"** ou link/WhatsApp da bio!

REGRAS DE OURO DE ESCRITA:
- Português brasileiro vivo, natural, falado, ritmo STACCATO (frases curtas com pontos, `?` e `!`).
- ZERO travessões "—", ZERO "olá pessoal", ZERO "pare de rolar", ZERO clichê robótico, ZERO promessa falsa de reconquista mágica garantida.
- Em cada cena, inclua `actors` (lista de 1 ou 2 objetos com `role`, `anim`, `expr`, `fx`, `facing`, `talking`) e opcionalmente `bubble` (`{{"text": "...", "style": "light"|"dark"|"crimson"}}` <=34 chars, ou `null`).

Retorne APENAS JSON válido com: `topic`, `audience`, `music_bed`, `emotion_direction`, `persuasion_angle`, `scenes` (exatamente 8 itens), `caption`.
"""
    draft = _call_gemini_json(director_prompt, api_key, temperature=0.92)
    if not draft:
        return None

    # ── PASSO 3: AGENTE CRÍTICO DE NEUROPSICOLOGIA DE VENDAS (FilmAgent Critique-Correct-Verify) ──
    critic_prompt = f"""
Você é o **AGENTE CRÍTICO DE RETENÇÃO & NEUROPSICOLOGIA DE VENDAS** (nível Hormozi + Kallaway + FilmAgent Critique-Correct).
Sua única missão é AUDITAR e ELEVAR este roteiro animado JSON do **Código Zero** antes de ir para produção.

ROTEIRO RASCUNHO PARA AUDITAR:
{json.dumps(draft, ensure_ascii=False)}

CHECKLIST RIGOROSO (CORRIJA TUDO QUE ESTIVER FRACO!):
1. **Gancho 0–2s (Cena 0):** Trava o dedo imediatamente sem enrolação? Tem imagem mental específica e loop de curiosidade? Se estiver genérico ou clichê, REESCREVA com força brutal!
2. **Ritmo & Humanidade:** As falas (`spoken`) soam como um brasileiro real contando uma história viciante em ritmo staccato (frases curtas, `!`, `?`, sem "—", sem palestra)? Total falado entre 95 e 135 palavras?
3. **Diálogo Dublado na Cena 1:** Existe uma frase curta entre aspas simples `'...'` na Cena 1 para ativar a dublagem multi-voz (Narrador + Ex/Amigo)? Se não houver, adicione naturalmente!
4. **Produto Integrado na História (Cenas 4, 6 e 7):** O protagonista realmente **usa o PDF do Código Zero (Protocolo 14 Dias / 16 Scripts)** na Cena 4 como causa da virada? E a Cena 7 **VENDE** o PDF de forma persuasiva (identidade + clareza + desejo + "Comenta ZERO" / link na bio), sem parecer panfleto robótico?
5. **Variedade Visual de Direção:** Os campos `world`, `actors`, `cam`, `bubble` variam bem entre as 8 cenas (sem repetir o mesmo cenário em 3 cenas seguidas) e respeitam os nomes exatos permitidos (`world` em {list(VALID_WORLDS)}, `anim` em {list(VALID_ANIMS)})?
6. **Legenda (`caption`):** Começa com pergunta provocativa que gera comentários, reforça o valor do PDF Código Zero e fecha com `"Comenta ZERO agora ou chama no WhatsApp da bio: {WHATSAPP_DISPLAY}."` + 5 hashtags?

Devolva APENAS o JSON FINAL REVISADO E APRIMORADO com exatamente as mesmas chaves (`topic`, `audience`, `music_bed`, `emotion_direction`, `persuasion_angle`, `scenes` com 8 cenas, `caption`) mais `critic_score` (0 a 10) e `critic_fixes` (resumo curto das melhorias feitas).
"""
    refined = _call_gemini_json(critic_prompt, api_key, temperature=0.72)
    final_raw = refined if refined else draft
    sanitized = _sanitize_directed_episode(final_raw, target_audience)
    if sanitized:
        score = final_raw.get("critic_score", "N/A")
        fixes = final_raw.get("critic_fixes", "")
        print(f"[SceneDirector v8] Episódio aprovado! Score={score}/10 | Premissa={premise_obj['hook_type']} | Melhorias={str(fixes)[:140]}")
        return sanitized

    # Fallback: tenta sanitizar o draft original se o critic quebrou o JSON
    return _sanitize_directed_episode(draft, target_audience)

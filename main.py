import argparse
import asyncio
import base64
import difflib
import html
import json
import math
import os
import random
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.request
import wave
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
HISTORY_FILE = ROOT / "history.json"
ASSETS_DIR = ROOT / "assets"
BUILD_DIR = ROOT / "build"
BROLL_CACHE_DIR = BUILD_DIR / "broll_cache"
BUILD_DIR.mkdir(exist_ok=True)
BROLL_CACHE_DIR.mkdir(exist_ok=True)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
WHATSAPP_DISPLAY = "(12) 99659-3222"

# Vozes brasileiras nativas de alta naturalidade (Gemini 2.5 Flash TTS + Multi-Speaker Dubbing + Edge Multilingual v2)
VOICE_PROFILES = {
    "masculino": {
        "gemini_voices": ["Orus", "Charon", "Puck"],
        "partner_voices": ["Aoede", "Leda", "Zephyr"],
        "edge_voices": ["pt-BR-MacerioMultilingualNeural", "pt-BR-FabioNeural", "pt-BR-JulioNeural"],
        "edge_rate": "+3%",
        "edge_pitch": "+0Hz",
        "audio_profile": (
            "Fale em português brasileiro nativo (Brasil, sotaque neutro de São Paulo, zero sotaque estrangeiro). "
            "Voz masculina jovem-adulta natural, firme, carismática e expressiva, como narrador profissional de animação viral no YouTube. "
            "Ritmo vivo e envolvente, com emoção verdadeira no conflito, pausa natural antes da virada e clareza confiante no final."
        ),
    },
    "feminino": {
        "gemini_voices": ["Aoede", "Leda", "Zephyr"],
        "partner_voices": ["Puck", "Orus", "Charon"],
        "edge_voices": ["pt-BR-ThalitaMultilingualNeural", "pt-BR-FranciscaNeural", "pt-BR-GiovannaNeural"],
        "edge_rate": "+3%",
        "edge_pitch": "+0Hz",
        "audio_profile": (
            "Fale em português brasileiro nativo (Brasil, sotaque neutro de São Paulo, zero sotaque estrangeiro). "
            "Voz feminina jovem-adulta natural, calorosa, envolvente e expressiva, como narradora profissional de animação viral no YouTube. "
            "Ritmo vivo e próximo, com tensão real no conflito, pausa natural na virada e confiança leve no desfecho."
        ),
    },
}

# Catálogo v6 expandido: 80+ clipes reais Mixkit HD cinema noir/relacionamentos (ZERO academia/corda)
BANNED_BROLL_IDS = {"52079", "4855", "23410", "28897"}

BROLL_CATALOG = {
    "male_night": [
        "35426", "35889", "46448", "35346", "4701", "25896",
        "46449", "49885", "25251", "29956", "5419", "16139",
        "35809", "16145", "34538", "50756", "4808",
    ],
    "male_rise": [
        "34041", "27717", "42038", "40746", "40747", "40654",
        "15169", "4119", "44370", "41865", "236", "4992",
        "6734", "26532", "41859",
    ],
    "female_night": [
        "25589", "47442", "4500", "6104", "42734", "4511",
        "28729", "43270", "51399", "5888", "8739", "25586", "46702",
    ],
    "female_rise": [
        "1214", "40938", "4840", "35992", "46788",
        "4629", "42733", "28899", "15169", "4119", "41865",
    ],
    "phone_night": [
        "4915", "41638", "43270", "14669", "144", "42136",
    ],
    "mood_dark": [
        "49878", "41161", "40640", "41160", "6754", "1585",
        "40689", "50992", "9700", "1148", "17536", "31942",
        "4433", "41375", "18312", "2846", "48004", "22729",
        "9680", "18308", "939", "4664", "4530", "3978",
        "3026", "28893", "28901", "20843", "46741", "17702", "64",
    ],
    "mood_gold": [
        "15169", "4119", "1170", "3983", "4477", "2168",
        "44370", "9294", "7271", "48525", "41865", "41859",
        "6734", "6850", "236", "4992", "26532",
    ],
}

STORY_ANGLES_V6 = [
    "o erro de visualizar o story do ex nos primeiros 5 minutos após postado",
    "a mensagem seca de 'oi, tudo bem?' às 23h de domingo depois de 2 semanas de silêncio",
    "o efeito neuroquímico da dopamina intermitente quando o ex dá migalha e some",
    "a armadilha do 'vamos continuar amigos' logo após o término",
    "o impulso de mandar um textão explicando o quanto você mudou",
    "o ex curtindo foto antiga sua de madrugada pra testar se você ainda tá disponível",
    "a recaída do dia 9 do contato zero quando o cortisol bate no teto",
    "o erro de postar indireta triste nos status achando que vai gerar culpa",
    "quando o ex pede um objeto bobo de volta só pra medir sua reação emocional",
    "o silêncio absoluto como único sinal de alto valor que o cérebro do ex respeita",
    "por que stalkear o novo perfil que o ex seguiu destrói 14 dias de recuperação",
    "a diferença entre saudade real e crise de abstinência afetiva de 90 segundos",
    "o áudio de 4 minutos que quase custou toda a sua dignidade",
    "quando o ex reaparece exatamente no dia em que você para de checar o celular",
    "o perigo do 'encontro de despedida' que só reinicia o luto emocional",
    "como o cérebro interpreta escassez após semanas de disponibilidade total",
]

EMPHASIS_WORDS = {
    "não", "nunca", "jamais", "pare", "silêncio", "zero", "dói", "vergonha",
    "ego", "migalha", "migalhas", "abstinência", "noventa", "segundos", "madrugada",
    "recaída", "bloqueia", "dignidade", "paz", "armadilha", "whatsapp", "sozinho",
    "sozinha", "queimadura", "física", "reservas", "reserva", "amigos", "respeito",
    "controle", "carência", "atração", "tempo", "textão", "vácuo", "sumiu", "virou",
    "apagada", "nada", "sozinha", "direct", "scripts", "protocolo",
}

# 12 Micro-Filmes Narrativos Cinema v5 (5 masculino, 5 feminino, 2 ambos)
# Cada história possui 8 cenas sincronizadas palavra por palavra com arco cinematográfico completo.
CURATED_STORIES = [
    # ── MASCULINO 01 ──────────────────────────────────────────────────────────
    {
        "topic": "A Madrugada das 02:14 do Lucas (História Masculino #01)",
        "audience": "masculino",
        "music_bed": "cinema_piano",
        "emotion_direction": "Comece quase num sussurro tenso de madrugada, ganhe urgência no conflito, dê peso dramático na virada e feche com firmeza de superação.",
        "scenes": [
            {
                "spoken": "Eram duas e catorze da manhã... quando o celular do Lucas brilhou no escuro.",
                "broll_id": "16139", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "hook_cinema",
                "stamp": "02:14 AM • HISTÓRIA REAL",
                "title": "O CELULAR BRILHOU NO ESCURO.",
                "hl": "ESCURO.", "hl_color": "gold",
                "sub": "Trinta dias depois de ela ir embora.",
            },
            {
                "spoken": "Na tela, só duas palavras da ex que tinha sumido há um mês: 'tá acordado?'",
                "broll_id": "4915", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "phone_lockscreen",
                "clock": "02:14", "date": "Quinta-feira, madrugada",
                "sender": "Ex • WhatsApp", "msg": "\"Tá acordado?\"",
            },
            {
                "spoken": "O coração dele disparou na hora. O dedo já tava escrevendo um textão... quase implorando pra ela voltar.",
                "broll_id": "20843", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "Rascunho • 02:15", "msg": "\"Eu ainda penso em você todo dia, me dá só uma chance...\"",
                "seen": "Digitando...", "stamp": "IMPULSO FATAL",
            },
            {
                "spoken": "Noventa por cento dos caras aperta enviar ali... e acorda às nove da manhã olhando dois risquinhos azuis e zero resposta.",
                "broll_id": "34538", "grade": "night_mood", "camera": "pan_right", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "Enviada • 02:16", "msg": "Textão de 25 linhas entregue no impulso.",
                "seen": "✓✓ Visualizado • Sem resposta", "stamp": "90% CAI AQUI",
            },
            {
                "spoken": "Só que dessa vez... o Lucas não respondeu nada. Ele virou o celular pra baixo e foi dormir.",
                "broll_id": "49878", "grade": "night_mood", "camera": "push_in", "fx": "dark_drop", "sfx": "twist",
                "overlay_type": "twist_card",
                "kicker": "A VIRADA",
                "quote": "Dessa vez... ele não mandou nada.",
                "sub": "Virou o celular pra baixo e apagou a luz.",
            },
            {
                "spoken": "Porque aquela mensagem não era saudade. A psicologia chama de teste de ego: ela só queria saber se ele ainda tava no bolso.",
                "broll_id": "40640", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "PSICOLOGIA DO EGO • ESCUDO #01",
                "main": "Esforço zero só testa se você ainda está na reserva.",
            },
            {
                "spoken": "Três dias depois, quem mandou áudio de dois minutos pedindo pra conversar foi ela. Mas o Lucas já tinha voltado pro treino... e pra própria paz.",
                "broll_id": "27717", "grade": "warm_gold", "camera": "push_in", "fx": "warm_flash",
                "overlay_type": "twist_card",
                "kicker": "3 DIAS DEPOIS",
                "quote": "O jogo virou no silêncio.",
                "sub": "Quem recupera o eixo não implora atenção.",
            },
            {
                "spoken": "Não improvisa na próxima madrugada que o aperto bater. Comenta ZERO agora que eu te mando os dezesseis scripts prontos e o protocolo de catorze dias.",
                "broll_id": "6734", "grade": "warm_gold", "camera": "pan_right", "fx": "none", "sfx": "cta_pop",
                "overlay_type": "ig_dm_cta",
            },
        ],
        "caption": (
            "Às 02:14 da manhã, uma única decisão separa o homem que perde o respeito do homem que recupera a própria paz.\n\n"
            "Quando a ex manda 'tá acordado?' depois de sumir, quase nunca é arrependimento: é teste de validação. "
            "No Código Zero você tem os 16 scripts exatos e o protocolo de 14 dias pra nunca mais travar na madrugada.\n\n"
            "Comenta ZERO agora ou chama no WhatsApp da bio: (12) 99659-3222.\n\n"
            "#homens #contatozero #superartermino #posturamasculina #codigozero"
        ),
    },
    # ── FEMININO 01 ───────────────────────────────────────────────────────────
    {
        "topic": "A Mensagem Apagada da Camila às 23:54 (História Feminino #01)",
        "audience": "feminino",
        "music_bed": "cinema_piano",
        "emotion_direction": "Íntima e envolvente no começo, com tensão palpável na curiosidade, pausa emocional na virada e voz leve e segura no final.",
        "scenes": [
            {
                "spoken": "Eram onze e cinquenta e quatro da noite... quando o celular da Camila vibrou do lado do travesseiro.",
                "broll_id": "51399", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "hook_cinema",
                "stamp": "23:54 • QUARTO SILENCIOSO",
                "title": "O CELULAR VIBROU QUASE MEIA-NOITE.",
                "hl": "MEIA-NOITE.", "hl_color": "gold",
                "sub": "Era o nome que ela tentava esquecer há semanas.",
            },
            {
                "spoken": "Quando ela desbloqueou a tela, o estômago gelou. Na conversa dele só aparecia: 'esta mensagem foi apagada'.",
                "broll_id": "43270", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "phone_lockscreen",
                "clock": "23:54", "date": "Domingo, 23:54",
                "sender": "Ex • WhatsApp", "msg": "🚫 Esta mensagem foi apagada",
            },
            {
                "spoken": "A curiosidade quase engoliu ela viva. O dedo já tava digitando 'oi, o que você ia falar?'",
                "broll_id": "46741", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "Rascunho • 23:55", "msg": "\"Oi, tudo bem? O que você ia me mandar?\"",
                "seen": "Quase enviando...", "stamp": "ANZOL PERFEITO",
            },
            {
                "spoken": "É exatamente aí que quase toda mulher cai. Uma pergunta dessas entrega ansiedade na bandeja e infla o ego dele até o teto.",
                "broll_id": "5888", "grade": "night_mood", "camera": "pan_right", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "Erro comum", "msg": "Correr atrás de quem joga migalha de mistério.",
                "seen": "✓✓ Ego dele alimentado", "stamp": "ARMADILHA CLÁSSICA",
            },
            {
                "spoken": "Só que dessa vez... a Camila fechou o aplicativo sem digitar uma letra. E deixou ele falando sozinho com o próprio jogo.",
                "broll_id": "2846", "grade": "night_mood", "camera": "push_in", "fx": "dark_drop", "sfx": "twist",
                "overlay_type": "twist_card",
                "kicker": "A VIRADA",
                "quote": "Ela fechou a tela sem responder nada.",
                "sub": "Quem tem postura adulta fala claro, não faz enigma.",
            },
            {
                "spoken": "Na psicologia, mensagem apagada acende um pico de dopamina pela dúvida. Se você não morde a isca, o poder volta inteiro pra sua mão.",
                "broll_id": "28901", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "ESCUDO #04 • CORTANDO A ISCA",
                "main": "Sem reação sua, o teste de atenção morre na hora.",
            },
            {
                "spoken": "Dois dias depois, ele voltou escrevendo claro e assumindo o erro. Mas a Camila já tava dormindo inteira... e sem depender de notificação nenhuma.",
                "broll_id": "4629", "grade": "warm_gold", "camera": "push_in", "fx": "warm_flash",
                "overlay_type": "twist_card",
                "kicker": "48 HORAS DEPOIS",
                "quote": "A paz dela já valia mais.",
                "sub": "Amor-próprio não responde enigma de madrugada.",
            },
            {
                "spoken": "Se você tá cansada de cair nos testes dele, comenta ZERO agora que eu libero os dezesseis scripts e o protocolo de catorze dias no seu direct.",
                "broll_id": "41859", "grade": "warm_gold", "camera": "pan_right", "fx": "none", "sfx": "cta_pop",
                "overlay_type": "ig_dm_cta",
            },
        ],
        "caption": (
            "Mensagem apagada às 23:54 quase nunca é acidente: é um anzol de curiosidade pra testar se você ainda corre atrás.\n\n"
            "Veja como o Escudo #04 do Código Zero protege seu coração e devolve o controle pra sua mão.\n\n"
            "Comenta ZERO agora ou chama no WhatsApp da bio: (12) 99659-3222.\n\n"
            "#mulheres #contatozero #amorproprio #superartermino #codigozero"
        ),
    },
    # ── MASCULINO 02 ──────────────────────────────────────────────────────────
    {
        "topic": "O Pedido de Tempo que Mudou a Postura do Rafael (História Masculino #02)",
        "audience": "masculino",
        "music_bed": "cinema_epic",
        "emotion_direction": "Forte, cinematográfico, tensão real no começo, impacto cortante na virada e confiança inabalável no final.",
        "scenes": [
            {
                "spoken": "Numa terça-feira à noite, ela olhou pro Rafael e soltou a frase que todo homem teme: 'acho melhor a gente dar um tempo'.",
                "broll_id": "4701", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "hook_cinema",
                "stamp": "TERÇA-FEIRA • 21:30",
                "title": "'ACHO MELHOR DARMOS UM TEMPO.'",
                "hl": "UM TEMPO.", "hl_color": "red",
                "sub": "A frase que derruba 9 em cada 10 homens.",
            },
            {
                "spoken": "Duas horas depois, ele abriu o Instagram... e viu ela online rindo nos stories como se nada tivesse acontecido.",
                "broll_id": "4808", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "phone_lockscreen",
                "clock": "23:41", "date": "Online agora",
                "sender": "Instagram • Stories", "msg": "Ativa há 2 min • Nova publicação",
            },
            {
                "spoken": "A raiva subiu pro pescoço. Ele pegou a chave do carro, quase ligou cobrando explicação e prometendo mudar tudo.",
                "broll_id": "64", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "Impulso às 23:45", "msg": "\"Como assim tempo? Depois de tudo que fiz por você?\"",
                "seen": "Pronto pra ligar...", "stamp": "ARMADILHA DO EGO",
            },
            {
                "spoken": "Mas pensa comigo: quando um homem implora por atenção de quem pediu saída, ele só prova que ela tomou a decisão certa.",
                "broll_id": "50756", "grade": "night_mood", "camera": "pan_right", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "Efeito real", "msg": "Cobrança emocional destrói respeito na mesma hora.",
                "seen": "Atração zerada", "stamp": "NUNCA IMPLORE",
            },
            {
                "spoken": "O Rafael respirou fundo... mandou uma única linha: 'tranquilo, respeito sua escolha'. E desapareceu do mapa.",
                "broll_id": "4433", "grade": "night_mood", "camera": "push_in", "fx": "dark_drop", "sfx": "twist",
                "overlay_type": "twist_card",
                "kicker": "A VIRADA",
                "quote": "'Tranquilo. Respeito sua escolha.'",
                "sub": "Uma linha. Zero drama. Silêncio absoluto.",
            },
            {
                "spoken": "Quando você retira sua presença sem fazer cena, o peso da escolha cai inteiro nas costas de quem quis sair.",
                "broll_id": "41375", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "LEI DA POSTURA • SCRIPT #08",
                "main": "Homem que aceita o fim inteiro nunca vira plano B.",
            },
            {
                "spoken": "Em catorze dias ele secou a mente, voltou a treinar pesado e recuperou o respeito que nenhum discurso compraria.",
                "broll_id": "34041", "grade": "warm_gold", "camera": "push_in", "fx": "warm_flash",
                "overlay_type": "twist_card",
                "kicker": "DIA 14",
                "quote": "Postura vale mais que mil argumentos.",
                "sub": "No controle da rotina, do foco e da própria cabeça.",
            },
            {
                "spoken": "Se ela pediu tempo ou esfriou com você, não chuta no escuro. Comenta ZERO agora que eu envio o Código Zero completo no seu direct.",
                "broll_id": "26532", "grade": "warm_gold", "camera": "pan_right", "fx": "none", "sfx": "cta_pop",
                "overlay_type": "ig_dm_cta",
            },
        ],
        "caption": (
            "'Dar um tempo' raramente é dúvida: quase sempre é uma saída em câmera lenta esperando você implorar.\n\n"
            "A postura de uma única linha salva seu respeito e devolve o eixo em 14 dias.\n\n"
            "Comenta ZERO agora ou chama no WhatsApp da bio: (12) 99659-3222.\n\n"
            "#desenvolvimentomasculino #contatozero #homens #termino #codigozero"
        ),
    },
    # ── AMBOS 01 (NEUROCIÊNCIA CINEMATOGRÁFICA) ───────────────────────────────
    {
        "topic": "A Queimadura Invisível no Peito — Estudo Michigan (História Ambos #01)",
        "audience": "ambos",
        "music_bed": "cinema_strings",
        "emotion_direction": "Profundo, empático, documentário de cinema que acolhe homens e mulheres e vira a chave na revelação científica.",
        "scenes": [
            {
                "spoken": "Você já acordou de madrugada com um aperto tão real no peito... que parecia uma ferida física aberta?",
                "broll_id": "2846", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "hook_cinema",
                "stamp": "NEUROCIÊNCIA • FATO REAL",
                "title": "POR QUE SAUDADE DÓI NO CORPO?",
                "hl": "NO CORPO?", "hl_color": "red",
                "sub": "E não é frescura nem falta de amor-próprio.",
            },
            {
                "spoken": "E aí você olha pro teto se chamando de fraco ou fraca... porque todo mundo diz 'é só seguir em frente'.",
                "broll_id": "4701", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "twist_card",
                "kicker": "A CULPA INJUSTA",
                "quote": "'É só esquecer e seguir em frente.'",
                "sub": "O conselho raso que nunca curou ninguém.",
            },
            {
                "spoken": "Até que pesquisadores da Universidade de Michigan colocaram pessoas recém-separadas dentro de uma máquina de ressonância magnética.",
                "broll_id": "17702", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "KROSS ET AL. (2011) • UNIV. DE MICHIGAN",
                "main": "Exame de fMRI mapeou o cérebro durante a rejeição amorosa.",
            },
            {
                "spoken": "Quando mostraram a foto do ex ou da ex, o exame revelou algo assustador: acendeu exatamente a mesma rede cerebral de uma queimadura quente na pele.",
                "broll_id": "25586", "grade": "night_mood", "camera": "pan_right", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "DESCOBERTA CLÍNICA",
                "main": "Rejeição aciona a mesma rede neural de uma queimadura física.",
            },
            {
                "spoken": "Você não perdeu a cabeça. Seu cérebro só está atravessando um corte químico real de dopamina.",
                "broll_id": "28893", "grade": "night_mood", "camera": "push_in", "fx": "dark_drop", "sfx": "twist",
                "overlay_type": "twist_card",
                "kicker": "A VERDADE",
                "quote": "Não é fraqueza. É abstinência química.",
                "sub": "Homens e mulheres passam pelo mesmo choque biológico.",
            },
            {
                "spoken": "Por isso cada espiada nos stories e cada mensagem enviada reinicia a dor do zero... exatamente como reabrir um corte.",
                "broll_id": "4915", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "Gatilho diário", "msg": "Espiar perfil + checar visto por último.",
                "seen": "Ciclo reiniciado pro Dia 0", "stamp": "DESMAME QUEBRADO",
            },
            {
                "spoken": "Mas quando você segue um protocolo estruturado de catorze dias cortando estímulos e aplicando a trava de noventa segundos... o peito finalmente volta a respirar leve.",
                "broll_id": "6850", "grade": "warm_gold", "camera": "push_in", "fx": "warm_flash",
                "overlay_type": "twist_card",
                "kicker": "14 DIAS DE MÉTODO",
                "quote": "Método vence força bruta.",
                "sub": "Passo a passo diário até a fissura perder força.",
            },
            {
                "spoken": "Pare de lutar sozinho contra a própria biologia. Comenta ZERO agora que eu te mando o Código Zero completo no direct.",
                "broll_id": "6734", "grade": "warm_gold", "camera": "pan_right", "fx": "none", "sfx": "cta_pop",
                "overlay_type": "ig_dm_cta",
            },
        ],
        "caption": (
            "Um estudo da Universidade de Michigan (Kross et al., 2011) mostrou em imagem cerebral que rejeição amorosa ativa a mesma rede da dor física.\n\n"
            "Homens e mulheres passam pela mesma abstinência. Saia da culpa e entre num protocolo estruturado de 14 dias.\n\n"
            "Comenta ZERO agora ou chama no WhatsApp da bio: (12) 99659-3222.\n\n"
            "#neurociencia #superartermino #saudeemocional #contatozero #codigozero"
        ),
    },
    # ── FEMININO 02 ───────────────────────────────────────────────────────────
    {
        "topic": "O Áudio de 4 Minutos que a Marina Não Enviou (História Feminino #02)",
        "audience": "feminino",
        "music_bed": "cinema_strings",
        "emotion_direction": "Emocional, próxima e corajosa, fazendo a espectadora se enxergar na cena e vibrar com a virada.",
        "scenes": [
            {
                "spoken": "Eram uma e quarenta da madrugada... quando a Marina segurou o microfone do WhatsApp chorando.",
                "broll_id": "8739", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "hook_cinema",
                "stamp": "01:40 AM • QUASE RECAÍDA",
                "title": "O ÁUDIO QUE QUASE CUSTOU SUA PAZ.",
                "hl": "SUA PAZ.", "hl_color": "red",
                "sub": "Quatro minutos tentando fazer ele sentir falta.",
            },
            {
                "spoken": "Ele tinha sumido há três semanas... e apareceu do nada mandando só um 'oi, sonhei com você hoje'.",
                "broll_id": "43270", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "phone_lockscreen",
                "clock": "01:40", "date": "Sábado, 01:40",
                "sender": "Ex • WhatsApp", "msg": "\"Oi sumida... sonhei com você hoje.\"",
            },
            {
                "spoken": "No áudio ela explicou tudo: o quanto doeu, o quanto ela ainda amava e por que eles deviam tentar mais uma vez.",
                "broll_id": "46702", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "Gravando áudio • 04:12", "msg": "Tentando convencer quem já escolheu partir...",
                "seen": "Dedo pronto pra soltar", "stamp": "ERRO EMOCIONAL",
            },
            {
                "spoken": "Sabe o que acontece quando você manda um desabafo longo pra quem te jogou migalha? Ele ouve em velocidade dois... e some de novo amanhã.",
                "broll_id": "25586", "grade": "night_mood", "camera": "pan_right", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "Resultado real", "msg": "Áudio longo implorando vira peso, nunca saudade.",
                "seen": "✓✓ Ouvido em 2x • Vácuo", "stamp": "ESFORÇO DESIGUAL",
            },
            {
                "spoken": "No último segundo... a Marina deslizou o dedo pra esquerda e apagou o áudio inteiro.",
                "broll_id": "49878", "grade": "night_mood", "camera": "push_in", "fx": "dark_drop", "sfx": "twist",
                "overlay_type": "twist_card",
                "kicker": "O SEGUNDO DECISIVO",
                "quote": "Ela arrastou pra esquerda e apagou tudo.",
                "sub": "E pela primeira vez, dormiu orgulhosa de si.",
            },
            {
                "spoken": "A regra do Código Zero é clara: responda ao tamanho real da atitude dele, nunca ao tamanho da sua saudade na madrugada.",
                "broll_id": "4433", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "REGRA DE OURO • ESCUDO #01",
                "main": "Esforço mínimo nunca merece acesso máximo ao seu coração.",
            },
            {
                "spoken": "No café da manhã seguinte não tinha ressaca moral, nem vergonha. Só alívio e uma mulher voltando a se respeitar.",
                "broll_id": "28899", "grade": "warm_gold", "camera": "push_in", "fx": "warm_flash",
                "overlay_type": "twist_card",
                "kicker": "09:00 DA MANHÃ",
                "quote": "Zero vergonha. 100% dignidade.",
                "sub": "A escolha difícil à noite vira paz no dia seguinte.",
            },
            {
                "spoken": "Nunca mais improvise quando ele reaparecer do nada. Comenta ZERO agora que eu mando os dezesseis scripts escudo no seu direct.",
                "broll_id": "42733", "grade": "warm_gold", "camera": "pan_right", "fx": "none", "sfx": "cta_pop",
                "overlay_type": "ig_dm_cta",
            },
        ],
        "caption": (
            "Quantas vezes você já gravou um áudio chorando às 2h da manhã e acordou arrependida às 9h?\n\n"
            "Quem saiu da sua vida não precisa de mais uma explicação da sua dor — precisa sentir sua ausência real.\n\n"
            "Comenta ZERO agora ou chama no WhatsApp da bio: (12) 99659-3222.\n\n"
            "#mulheres #superartermino #autoestima #contatozero #codigozero"
        ),
    },
    # ── MASCULINO 03 ──────────────────────────────────────────────────────────
    {
        "topic": "O Dia 14 em que o Bruno Quase Desabou no Espelho (História Masculino #03)",
        "audience": "masculino",
        "music_bed": "cinema_ambient",
        "emotion_direction": "Noir, íntimo, voz grave e verdadeira falando direto com o homem que segura a dor calado.",
        "scenes": [
            {
                "spoken": "Na primeira semana depois do término, o Bruno saiu com os amigos e jurou que já tinha superado.",
                "broll_id": "35889", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "hook_cinema",
                "stamp": "SEMANA 01 • A ILUSÃO",
                "title": "ELE ACHOU QUE JÁ TINHA SUPERADO.",
                "hl": "SUPERADO.", "hl_color": "gold",
                "sub": "Até chegar a segunda semana em silêncio.",
            },
            {
                "spoken": "Mas no dia catorze, voltando pra casa sozinho, a ficha caiu de uma vez só. E doeu como nunca tinha doído.",
                "broll_id": "35426", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "twist_card",
                "kicker": "DIA 14 • O REBOTE",
                "quote": "A anestesia passou. O silêncio pesou.",
                "sub": "E a vontade de mandar mensagem voltou com força.",
            },
            {
                "spoken": "Naquele sábado ela ainda postou um story produzida saindo à noite. O orgulho dele gritou pra responder ou puxar assunto.",
                "broll_id": "4915", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "phone_lockscreen",
                "clock": "22:18", "date": "Sábado à noite",
                "sender": "Stories dela", "msg": "Nova foto • legenda provocativa",
            },
            {
                "spoken": "É nesse rebote tardio que a maioria dos homens quebra duas semanas de postura em trinta segundos de carência.",
                "broll_id": "50756", "grade": "night_mood", "camera": "pan_right", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "Armadilha da semana 2", "msg": "Reagir ao story ou mandar 'como você tá?' no impulso.",
                "seen": "Postura entregue de graça", "stamp": "RECAÍDA TARDIA",
            },
            {
                "spoken": "Só que o Bruno conhecia o relógio emocional. Ele silenciou o perfil dela na hora... e não deu um único clique de validação.",
                "broll_id": "28893", "grade": "night_mood", "camera": "push_in", "fx": "dark_drop", "sfx": "twist",
                "overlay_type": "twist_card",
                "kicker": "CONTROLE ABSOLUTO",
                "quote": "Ele silenciou tudo. Zero audiência.",
                "sub": "Quem domina a semana dois vence o jogo inteiro.",
            },
            {
                "spoken": "O cérebro masculino costuma anestesiar o término nos primeiros dias. Quando a rotina silencia, a abstinência cobra — não é destino, é química.",
                "broll_id": "40640", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "BIOLOGIA MASCULINA • CENTRAL SOS",
                "main": "Vazio na semana 2 é queda química, não sinal pra voltar.",
            },
            {
                "spoken": "Na semana seguinte, o barulho na mente baixou. O foco no trabalho e no treino voltou, e o Bruno recuperou o próprio eixo.",
                "broll_id": "27717", "grade": "warm_gold", "camera": "push_in", "fx": "warm_flash",
                "overlay_type": "twist_card",
                "kicker": "SEMANA 03",
                "quote": "Cabeça fria. Rotina no eixo.",
                "sub": "Sem viver refém do que ela posta ou faz.",
            },
            {
                "spoken": "Se a ficha caiu atrasada pra você, não enfrenta isso no escuro. Comenta ZERO agora que eu te mando o protocolo completo no direct.",
                "broll_id": "6734", "grade": "warm_gold", "camera": "pan_right", "fx": "none", "sfx": "cta_pop",
                "overlay_type": "ig_dm_cta",
            },
        ],
        "caption": (
            "Muitos homens parecem bem nos primeiros 7 dias e levam o golpe mais duro na segunda semana.\n\n"
            "Entender esse rebote impede que você jogue fora sua dignidade por causa de um story sábado à noite.\n\n"
            "Comenta ZERO agora ou chama no WhatsApp da bio: (12) 99659-3222.\n\n"
            "#homens #psicologiamasculina #contatozero #disciplina #codigozero"
        ),
    },
    # ── FEMININO 03 ───────────────────────────────────────────────────────────
    {
        "topic": "A Armadilha do 'Vamos Continuar Amigos' da Larissa (História Feminino #03)",
        "audience": "feminino",
        "music_bed": "cinema_piano",
        "emotion_direction": "Acolhedora e cortante, mostrando a dor silenciosa da amizade falsa e o alívio libertador do limite.",
        "scenes": [
            {
                "spoken": "No dia em que terminou, ele segurou a mão da Larissa e disse: 'você é especial demais... não quero perder sua amizade'.",
                "broll_id": "4664", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "hook_cinema",
                "stamp": "DESPEDIDA PARCELADA",
                "title": "'NÃO QUERO PERDER SUA AMIZADE.'",
                "hl": "AMIZADE.", "hl_color": "red",
                "sub": "A frase mais doce que esconde o maior desgaste.",
            },
            {
                "spoken": "Ela aceitou achando que ficando por perto ele ia perceber o erro e voltar.",
                "broll_id": "46702", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "phone_lockscreen",
                "clock": "20:15", "date": "3 semanas depois",
                "sender": "Ex • WhatsApp", "msg": "\"E aí amiga, como foi seu dia?\"",
            },
            {
                "spoken": "Durante um mês inteiro ela respondia sorrindo... e chorava sozinha toda vez que ele sumia no fim de semana.",
                "broll_id": "5888", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "O preço escondido", "msg": "Você entrega carinho de namorada e recebe lugar de reserva.",
                "seen": "Ele supera em paz • Você sangra", "stamp": "MIGALHA EMOCIONAL",
            },
            {
                "spoken": "Amizade pós-término não segura ninguém: ela só anestesia a culpa dele enquanto ele segue a vida livre.",
                "broll_id": "2846", "grade": "night_mood", "camera": "pan_right", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "REALIDADE SEM FILTRO",
                "main": "Enquanto você continua disponível, ele nunca sente sua perda.",
            },
            {
                "spoken": "Até que numa sexta-feira... a Larissa mandou uma única frase educada e fechou essa porta pra sempre.",
                "broll_id": "28901", "grade": "night_mood", "camera": "push_in", "fx": "dark_drop", "sfx": "twist",
                "overlay_type": "twist_card",
                "kicker": "SCRIPT #11",
                "quote": "'Não faz sentido amizade agora. Se cuida.'",
                "sub": "Sem briga. Sem drama. Apenas limite claro.",
            },
            {
                "spoken": "Naquela hora ele percebeu pela primeira vez que não tinha mais acesso livre ao coração dela.",
                "broll_id": "46741", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "LIMITE DE DIGNIDADE",
                "main": "Quem recusa migalha recupera o próprio valor na hora.",
            },
            {
                "spoken": "Duas semanas depois, o peito da Larissa abriu espaço pro novo... leve, inteira e sem esperar por resto de atenção.",
                "broll_id": "4629", "grade": "warm_gold", "camera": "push_in", "fx": "warm_flash",
                "overlay_type": "twist_card",
                "kicker": "LIBERDADE REAL",
                "quote": "Você merece presença inteira.",
                "sub": "Nunca o banco de reservas de quem já foi.",
            },
            {
                "spoken": "Quer o Script onze exato pra encerrar essa falsa amizade sem cena? Comenta ZERO agora que eu te envio no direct.",
                "broll_id": "6850", "grade": "warm_gold", "camera": "pan_right", "fx": "none", "sfx": "cta_pop",
                "overlay_type": "ig_dm_cta",
            },
        ],
        "caption": (
            "Aceitar ser 'amiga' quando você ainda ama só ajuda ele a te superar sem sentir o peso da perda.\n\n"
            "No Script #11 do Código Zero você fecha essa porta com elegância e protege seu coração.\n\n"
            "Comenta ZERO agora ou chama no WhatsApp da bio: (12) 99659-3222.\n\n"
            "#amizadecomex #mulheres #amorproprio #dependenciaemocional #codigozero"
        ),
    },
    # ── AMBOS 02 (REGRA 90-15 CINEMA) ─────────────────────────────────────────
    {
        "topic": "Os 90 Segundos que Decidem Sua Noite (História Ambos #02)",
        "audience": "ambos",
        "music_bed": "cinema_epic",
        "emotion_direction": "Intenso e protetor, ritmo urgente como quem salva alguém no segundo exato antes da recaída.",
        "scenes": [
            {
                "spoken": "São onze e meia da noite. A casa tá em silêncio... e seu polegar tá parado em cima da foto do seu ex ou da sua ex.",
                "broll_id": "4915", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "hook_cinema",
                "stamp": "23:30 • ZONA DE PERIGO",
                "title": "TRAVA O DEDO POR 90 SEGUNDOS.",
                "hl": "90 SEGUNDOS.", "hl_color": "gold",
                "sub": "A escolha agora define como você acorda amanhã.",
            },
            {
                "spoken": "A sua mente jura que se você não mandar mensagem agora... esse aperto no peito não vai passar nunca.",
                "broll_id": "20843", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "phone_lockscreen",
                "clock": "23:31", "date": "Ansiedade no pico",
                "sender": "Sua mente agora", "msg": "\"Manda só um oi pra aliviar esse aperto...\"",
            },
            {
                "spoken": "E toda vez que você obedece esse pânico, ganha dez segundos de alívio... seguidos de três dias de arrependimento.",
                "broll_id": "41375", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "Ressaca moral às 09:00", "msg": "Por que eu fui mandar aquilo ontem à noite?",
                "seen": "Ciclo repetido outra vez", "stamp": "ALÍVIO FALSO",
            },
            {
                "spoken": "Só que existe um segredo biológico que quase ninguém te contou antes de você apertar enviar.",
                "broll_id": "49878", "grade": "night_mood", "camera": "pan_right", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "FATO QUÍMICO • REGRA 90–15",
                "main": "A onda aguda de adrenalina no sangue dura apenas 90 segundos.",
            },
            {
                "spoken": "A crise dura só um minuto e meio. Ela só destrói sua madrugada inteira porque você continua encarando a tela.",
                "broll_id": "28893", "grade": "night_mood", "camera": "push_in", "fx": "dark_drop", "sfx": "twist",
                "overlay_type": "twist_card",
                "kicker": "A REGRA 90–15",
                "quote": "Largue o celular em outro cômodo.",
                "sub": "Dispare 15 minutos e escreva tudo num papel sem enviar.",
            },
            {
                "spoken": "Quando o cronômetro zera, a química baixa, o córtex acorda e você se faz uma pergunta: amanhã às nove eu quero orgulho ou vergonha?",
                "broll_id": "16139", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "CENTRAL SOS • TRAVA REAL",
                "main": "15 minutos longe da tela devolvem a razão pro volante.",
            },
            {
                "spoken": "Você acorda no dia seguinte inteiro, leve e no comando da própria história.",
                "broll_id": "6734", "grade": "warm_gold", "camera": "push_in", "fx": "warm_flash",
                "overlay_type": "twist_card",
                "kicker": "MANHÃ SEGUINTE",
                "quote": "Orgulho vence carência.",
                "sub": "Uma noite vencida muda toda a sua semana.",
            },
            {
                "spoken": "Quer a Central SOS com cronômetro guiado e os dezesseis scripts direto no celular? Comenta ZERO agora que eu te mando.",
                "broll_id": "41859", "grade": "warm_gold", "camera": "pan_right", "fx": "none", "sfx": "cta_pop",
                "overlay_type": "ig_dm_cta",
            },
        ],
        "caption": (
            "Nenhuma mensagem enviada no pânico às 23:30 já trouxe respeito ou paz na manhã seguinte.\n\n"
            "A Regra 90-15 da Central SOS corta a recaída no momento exato em que o impulso aperta.\n\n"
            "Comenta ZERO agora ou chama no WhatsApp da bio: (12) 99659-3222.\n\n"
            "#contatozero #autocontrole #superartermino #ansiedade #codigozero"
        ),
    },
    # ── MASCULINO 04 ──────────────────────────────────────────────────────────
    {
        "topic": "O Dia em que o Thiago Recusou Ser o Amigo Reserva (História Masculino #04)",
        "audience": "masculino",
        "music_bed": "cinema_strings",
        "emotion_direction": "Sincero, maduro, sem ódio nem vitimismo — respeito masculino sólido.",
        "scenes": [
            {
                "spoken": "Quando ela terminou com o Thiago, pediu pra continuar ligando sempre que tivesse um dia ruim.",
                "broll_id": "939", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "hook_cinema",
                "stamp": "HOMENS • ZONA DE RESERVA",
                "title": "ELA QUERIA APOIO SEM COMPROMISSO.",
                "hl": "RESERVA.", "hl_color": "red",
                "sub": "E ele quase aceitou pra não perder o contato.",
            },
            {
                "spoken": "Por três semanas ele foi o ombro perfeito... enquanto ela saía livre nos sábados sem dar satisfação.",
                "broll_id": "35426", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "phone_lockscreen",
                "clock": "22:48", "date": "Terceira semana",
                "sender": "Ex • WhatsApp", "msg": "\"Posso te ligar? Tô precisando desabafar...\"",
            },
            {
                "spoken": "Cada ligação deixava o Thiago acordado até três da manhã... se sentindo usado e menor a cada dia.",
                "broll_id": "34538", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "Custo invisível", "msg": "Você segura a barra dela enquanto destrói sua autoestima.",
                "seen": "Disponível demais = valor zero", "stamp": "ARMADILHA SILENCIOSA",
            },
            {
                "spoken": "Homem que aceita papel de amigo depois de ser dispensado vira muleta emocional de quem já virou a página.",
                "broll_id": "40640", "grade": "night_mood", "camera": "pan_right", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "REALIDADE • SCRIPT #11",
                "main": "Muleta emocional nunca desperta admiração nem desejo.",
            },
            {
                "spoken": "Na quarta semana... quando o telefone tocou outra vez, o Thiago respirou fundo e encerrou com classe.",
                "broll_id": "49878", "grade": "night_mood", "camera": "push_in", "fx": "dark_drop", "sfx": "twist",
                "overlay_type": "twist_card",
                "kicker": "O CORTE LIMPO",
                "quote": "'Não consigo ser só seu amigo agora. Fica bem.'",
                "sub": "Firme, educado e definitivo.",
            },
            {
                "spoken": "Sem xingar, sem cobrar e sem olhar pra trás. Ele tirou o acesso gratuito que ela tinha à energia dele.",
                "broll_id": "35889", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "RETOMADA DE EIXO",
                "main": "Dignidade volta no instante em que você fecha a porta certa.",
            },
            {
                "spoken": "Em catorze dias o peso saiu das costas dele. Dormiu inteiro, retomou os projetos e voltou a se olhar com respeito no espelho.",
                "broll_id": "34041", "grade": "warm_gold", "camera": "push_in", "fx": "warm_flash",
                "overlay_type": "twist_card",
                "kicker": "RESULTADO",
                "quote": "Respeito próprio não se negocia.",
                "sub": "Quem se retira inteiro vence em qualquer cenário.",
            },
            {
                "spoken": "Se você tá preso nessa amizade que te desgasta, comenta ZERO agora que eu mando os scripts prontos e o protocolo no seu direct.",
                "broll_id": "26532", "grade": "warm_gold", "camera": "pan_right", "fx": "none", "sfx": "cta_pop",
                "overlay_type": "ig_dm_cta",
            },
        ],
        "caption": (
            "Aceitar ser o 'amigo ombro' de quem terminou com você só drena sua energia e impede ela de sentir sua falta.\n\n"
            "Corte com postura e maturidade usando o Script #11 do Código Zero.\n\n"
            "Comenta ZERO agora ou chama no WhatsApp da bio: (12) 99659-3222.\n\n"
            "#homens #postura #amizadecomex #contatozero #codigozero"
        ),
    },
    # ── FEMININO 04 ───────────────────────────────────────────────────────────
    {
        "topic": "A Noite em que a Júlia Saiu do Teatro dos Stories (História Feminino #04)",
        "audience": "feminino",
        "music_bed": "cinema_ambient",
        "emotion_direction": "Envolvente, verdadeira e libertadora, revelando a exaustão secreta de postar pro ex ver.",
        "scenes": [
            {
                "spoken": "Todo sábado à noite a Júlia se arrumava inteira, tirava dez fotos... e ficava atualizando quem viu o story dela a cada dois minutos.",
                "broll_id": "42733", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "hook_cinema",
                "stamp": "SÁBADO • 22:10",
                "title": "ELA POSTAVA PRA ELE VER O QUE PERDEU.",
                "hl": "ELE VER", "hl_color": "gold",
                "sub": "E sofria em dobro cada vez que o nome não aparecia.",
            },
            {
                "spoken": "Quando o nome dele aparecia na lista, o peito disparava. Quando não aparecia, a noite inteira perdia a graça.",
                "broll_id": "43270", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "phone_lockscreen",
                "clock": "22:34", "date": "Visualizado por 42 pessoas",
                "sender": "Instagram • Stories", "msg": "Procurando o nome dele na lista...",
            },
            {
                "spoken": "Por fora parecia superada. Por dentro ela continuava presa num palco esperando aplauso de quem já saiu da plateia.",
                "broll_id": "5888", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "A ilusão da vitrine", "msg": "Sorriso na foto, aperto no peito ao travar o celular.",
                "seen": "Ele ainda comanda sua rotina", "stamp": "PRISÃO INVISÍVEL",
            },
            {
                "spoken": "Enquanto cada foto sua tenta provocar reação nele, você não virou a página — só mudou o jeito de correr atrás.",
                "broll_id": "46702", "grade": "night_mood", "camera": "pan_right", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "VERDADE REAL • CÓDIGO ZERO",
                "main": "Superar de verdade não precisa de plateia nem indireta.",
            },
            {
                "spoken": "Naquele domingo... a Júlia silenciou o perfil dele, parou de olhar visualizações e sumiu do teatro.",
                "broll_id": "2846", "grade": "night_mood", "camera": "push_in", "fx": "dark_drop", "sfx": "twist",
                "overlay_type": "twist_card",
                "kicker": "O PONTO DE VIRADA",
                "quote": "Ela tirou o ex de diretor da própria vida.",
                "sub": "A cura real acontece longe da vitrine.",
            },
            {
                "spoken": "Sem o vício da checagem, a mente acalmou. Em duas semanas ela já vivia momentos bons sem nem lembrar de provar nada pra ninguém.",
                "broll_id": "28899", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "DESMAME DIGITAL • 14 DIAS",
                "main": "Quando você para de atuar, sua paz volta de verdade.",
            },
            {
                "spoken": "Porque a mulher mais irresistível e livre é justamente aquela que não joga mais jogo nenhum.",
                "broll_id": "4629", "grade": "warm_gold", "camera": "push_in", "fx": "warm_flash",
                "overlay_type": "twist_card",
                "kicker": "LIBERDADE",
                "quote": "Paz verdadeira não precisa de visualizações.",
                "sub": "Viva por você, não pela reação de quem partiu.",
            },
            {
                "spoken": "Quer sair desse ciclo em catorze dias com passos reais? Comenta ZERO agora que eu te mando o protocolo completo no direct.",
                "broll_id": "41859", "grade": "warm_gold", "camera": "pan_right", "fx": "none", "sfx": "cta_pop",
                "overlay_type": "ig_dm_cta",
            },
        ],
        "caption": (
            "Se você posta stories torcendo pro nome dele aparecer na lista, ele ainda tá dirigindo o seu fim de semana.\n\n"
            "No protocolo de 14 dias do Código Zero você quebra essa dependência de vez e volta a viver leve.\n\n"
            "Comenta ZERO agora ou chama no WhatsApp da bio: (12) 99659-3222.\n\n"
            "#mulheres #superacao #autoestima #contatozero #codigozero"
        ),
    },
    # ── MASCULINO 05 ──────────────────────────────────────────────────────────
    {
        "topic": "As 23:40 que Quase Custaram 14 Dias do Mateus (História Masculino #05)",
        "audience": "masculino",
        "music_bed": "cinema_ambient",
        "emotion_direction": "Firme, noturno, estilo narração de filme sobre autocontrole masculino.",
        "scenes": [
            {
                "spoken": "O Mateus segurou firme o dia inteiro: trabalhou, treinou pesado e não olhou uma única foto dela.",
                "broll_id": "27717", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "hook_cinema",
                "stamp": "DIA 08 • 23:40",
                "title": "DE DIA ELE ERA UMA ROCHA.",
                "hl": "ROCHA.", "hl_color": "gold",
                "sub": "Mas depois das onze da noite a cabeça trai.",
            },
            {
                "spoken": "Só que às onze e quarenta, deitado no silêncio do quarto, o cansaço desligou o freio... e a vontade bateu como um soco.",
                "broll_id": "16139", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "phone_lockscreen",
                "clock": "23:40", "date": "Silêncio absoluto",
                "sender": "Gatilho noturno", "msg": "'Só vou dar uma olhada rápida no perfil dela...'",
            },
            {
                "spoken": "Ele abriu a busca do Instagram. Um toque ia jogar fora oito dias inteiros de postura e disciplina.",
                "broll_id": "4915", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "A mentira da madrugada", "msg": "Uma olhada de 5 segundos reinicia a abstinência toda.",
                "seen": "Risco de volta ao Dia 0", "stamp": "HORA CRÍTICA",
            },
            {
                "spoken": "Quase toda recaída masculina acontece nessa janela exata: entre onze da noite e duas da manhã, quando o cérebro já tá sem bateria.",
                "broll_id": "41375", "grade": "night_mood", "camera": "pan_right", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "FADIGA DO CÓRTEX • 23H–02H",
                "main": "Força bruta perde fácil quando você está cansado e com o celular na mão.",
            },
            {
                "spoken": "Só que o Mateus lembrou da trava física. Ele levantou da cama, deixou o celular carregando na sala e apagou a luz.",
                "broll_id": "28893", "grade": "night_mood", "camera": "push_in", "fx": "dark_drop", "sfx": "twist",
                "overlay_type": "twist_card",
                "kicker": "TRAVA MECÂNICA",
                "quote": "Celular na sala. Porta fechada.",
                "sub": "Ambiente protege o que a vontade cansada não segura.",
            },
            {
                "spoken": "Em quinze minutos a onda química morreu sozinha. Ele dormiu profundo... sem humilhação e sem recaída.",
                "broll_id": "4433", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "CENTRAL SOS • VITÓRIA NOTURNA",
                "main": "Quem vence a madrugada conquista respeito próprio de ferro.",
            },
            {
                "spoken": "Às sete da manhã ele acordou com o café quente na mão, olhou pro espelho e sorriu: estava no comando outra vez.",
                "broll_id": "236", "grade": "warm_gold", "camera": "push_in", "fx": "warm_flash",
                "overlay_type": "twist_card",
                "kicker": "07:00 DA MANHÃ",
                "quote": "O controle voltou pra sua mão.",
                "sub": "Disciplina noturna muda a vida de um homem.",
            },
            {
                "spoken": "Quer o protocolo noturno e a Central SOS prontos pra quando o aperto bater? Comenta ZERO agora que eu te mando no direct.",
                "broll_id": "6850", "grade": "warm_gold", "camera": "pan_right", "fx": "none", "sfx": "cta_pop",
                "overlay_type": "ig_dm_cta",
            },
        ],
        "caption": (
            "Você aguenta firme o dia todo e quase cai às 23:40? Não é fraqueza — é fadiga mental somada ao celular do lado da cama.\n\n"
            "Mude o ambiente e ative a Central SOS do Código Zero antes da noite chegar.\n\n"
            "Comenta ZERO agora ou chama no WhatsApp da bio: (12) 99659-3222.\n\n"
            "#disciplina #homens #madrugada #contatozero #codigozero"
        ),
    },
    # ── FEMININO 05 ───────────────────────────────────────────────────────────
    {
        "topic": "Os 3 Dias no Vácuo que Acordaram a Beatriz (História Feminino #05)",
        "audience": "feminino",
        "music_bed": "cinema_piano",
        "emotion_direction": "Delicada no início e inabalável na virada, tirando o peso da dúvida e devolvendo a clareza.",
        "scenes": [
            {
                "spoken": "Faziam setenta e duas horas que a última mensagem da Beatriz tava lá... sem resposta, enquanto ele postava normal.",
                "broll_id": "51399", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "hook_cinema",
                "stamp": "72 HORAS DE VÁCUO",
                "title": "ELE SUMIU, MAS CONTINUAVA ONLINE.",
                "hl": "ONLINE.", "hl_color": "red",
                "sub": "E ela ainda procurava desculpas pra defender ele.",
            },
            {
                "spoken": "Ela pensava: 'será que aconteceu algo no trabalho? Vou mandar só um oi pra saber se ele tá bem'.",
                "broll_id": "43270", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "phone_lockscreen",
                "clock": "19:50", "date": "3 dias sem retorno",
                "sender": "Última mensagem sua", "msg": "✓✓ Visualizado há 3 dias",
            },
            {
                "spoken": "Mas toda mulher sabe lá no fundo a verdade que dói admitir: ninguém passa três dias ocupado demais pra quem realmente importa.",
                "broll_id": "8739", "grade": "night_mood", "camera": "push_in", "fx": "none",
                "overlay_type": "whatsapp_draft",
                "sender": "A verdade silenciosa", "msg": "Quem quer falar encontra 15 segundos no dia mais corrido.",
                "seen": "Desinteresse disfarçado de pressa", "stamp": "ACORDE AGORA",
            },
            {
                "spoken": "Mandar cobrança pra quem te deixa no vácuo nunca traz carinho de volta — só faz você se sentir ainda menor.",
                "broll_id": "25586", "grade": "night_mood", "camera": "pan_right", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "CLAREZA RADICAL",
                "main": "O silêncio dele já é a resposta que faltou coragem de dizer.",
            },
            {
                "spoken": "Naquela noite... a Beatriz parou de justificar o injustificável. Arquivou a conversa e apagou o número do topo.",
                "broll_id": "2846", "grade": "night_mood", "camera": "push_in", "fx": "dark_drop", "sfx": "twist",
                "overlay_type": "twist_card",
                "kicker": "DECISÃO DE RESPEITO",
                "quote": "Ela leu o vácuo como um não definitivo.",
                "sub": "Sem textão de despedida. Sem implorar atenção.",
            },
            {
                "spoken": "Quando você aceita a mensagem oculta sem brigar, economiza meses de espera ansiosa olhando o celular.",
                "broll_id": "28901", "grade": "night_mood", "camera": "pan_left", "fx": "none",
                "overlay_type": "neuro_hud",
                "tag": "AUTORESPEITO • PROTOCOLO 14D",
                "main": "Você merece presença inteira, nunca resto de tempo.",
            },
            {
                "spoken": "Em duas semanas, a ansiedade soltou o peito dela. A Beatriz voltou a sorrir leve e aberta pra quem realmente escolhe ficar.",
                "broll_id": "4629", "grade": "warm_gold", "camera": "push_in", "fx": "warm_flash",
                "overlay_type": "twist_card",
                "kicker": "NOVA FASE",
                "quote": "Quem se escolhe nunca fica esperando resto.",
                "sub": "Leve, inteira e em paz outra vez.",
            },
            {
                "spoken": "Chega de sofrer esperando quem sumiu. Comenta ZERO agora que eu te envio o protocolo completo de catorze dias no direct.",
                "broll_id": "6734", "grade": "warm_gold", "camera": "pan_right", "fx": "none", "sfx": "cta_pop",
                "overlay_type": "ig_dm_cta",
            },
        ],
        "caption": (
            "Ninguém fica ocupado 72 horas sem conseguir mandar duas palavras pra quem realmente valoriza.\n\n"
            "Pare de criar desculpas pro vácuo e resgate a sua paz em 14 dias com o Código Zero.\n\n"
            "Comenta ZERO agora ou chama no WhatsApp da bio: (12) 99659-3222.\n\n"
            "#ghosting #mulheres #valor #superartermino #codigozero"
        ),
    },
]


def load_history() -> dict:
    if HISTORY_FILE.exists():
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    return {"posted": []}


def save_history(data: dict) -> None:
    HISTORY_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def choose_next_audience(history: dict, forced: str = "auto") -> str:
    if forced in ("masculino", "feminino", "ambos"):
        return forced
    posted = history.get("posted", [])
    audiences = [p.get("audience") for p in posted[-6:] if p.get("audience")]
    if not audiences:
        return "masculino"
    last = audiences[-1]
    m_cnt = audiences.count("masculino")
    f_cnt = audiences.count("feminino")
    if last == "feminino":
        return "masculino"
    if last == "masculino":
        return "feminino" if f_cnt <= m_cnt else "ambos"
    return "masculino" if m_cnt <= f_cnt else "feminino"


def resolve_voice_gender(story: dict, history: dict) -> str:
    aud = story.get("audience", "ambos")
    if aud in ("masculino", "feminino"):
        return aud
    last_vg = next((p.get("voice_gender") for p in reversed(history.get("posted", [])) if p.get("voice_gender")), "feminino")
    return "masculino" if last_vg == "feminino" else "feminino"


def _pick_category_for_scene(idx: int, sc: dict, audience: str) -> list[str]:
    ov = (sc.get("overlay_type") or "").lower()
    grade = (sc.get("grade") or "night_mood").lower()
    if ov in ("phone_lockscreen", "whatsapp_draft"):
        return ["phone_night", "male_night" if audience == "masculino" else "female_night", "mood_dark"]
    if grade == "warm_gold" or idx >= 6:
        if audience == "masculino":
            return ["male_rise", "mood_gold"]
        if audience == "feminino":
            return ["female_rise", "mood_gold"]
        return ["mood_gold", "male_rise", "female_rise"]
    if idx in (0, 3):
        if audience == "masculino":
            return ["male_night", "mood_dark"]
        if audience == "feminino":
            return ["female_night", "mood_dark"]
        return ["mood_dark", "male_night", "female_night"]
    return ["mood_dark", "male_night" if audience == "masculino" else "female_night"]


def assign_fresh_broll(story: dict, history: dict) -> dict:
    """Garante 8 clipes 100% únicos sem repetir os últimos 6 vídeos e bloqueia clipes banidos (ex: 52079 corda)."""
    posted = history.get("posted", [])
    recent_used: set[str] = set()
    for item in posted[-6:]:
        for cid in (item.get("broll_used") or []):
            recent_used.add(str(cid))
    very_recent: set[str] = set()
    for item in posted[-2:]:
        for cid in (item.get("broll_used") or []):
            very_recent.add(str(cid))

    audience = story.get("audience", "ambos")
    all_valid = [cid for lst in BROLL_CATALOG.values() for cid in lst if cid not in BANNED_BROLL_IDS]
    chosen_in_video: set[str] = set()
    scenes_copy = []
    for idx, sc in enumerate(story.get("scenes", [])):
        sc_new = dict(sc)
        cur_id = str(sc_new.get("broll_id") or "").strip()
        # Keep only if valid, not banned, not used in this video, AND not used in last 6 videos
        if cur_id and cur_id in all_valid and cur_id not in BANNED_BROLL_IDS and cur_id not in chosen_in_video and cur_id not in recent_used:
            picked = cur_id
        else:
            cats = _pick_category_for_scene(idx, sc_new, audience)
            pool = []
            for c in cats:
                for cid in BROLL_CATALOG.get(c, []):
                    if cid not in BANNED_BROLL_IDS and cid not in pool:
                        pool.append(cid)
            fresh_pool = [cid for cid in pool if cid not in chosen_in_video and cid not in recent_used]
            if not fresh_pool:
                fresh_pool = [cid for cid in all_valid if cid not in chosen_in_video and cid not in recent_used]
            if not fresh_pool:
                fresh_pool = [cid for cid in pool if cid not in chosen_in_video and cid not in very_recent]
            if not fresh_pool:
                fresh_pool = [cid for cid in all_valid if cid not in chosen_in_video]
            picked = random.choice(fresh_pool)
        sc_new["broll_id"] = picked
        # Rotate varied Netflix noir color grades on dark scenes for visual freshness
        if sc_new.get("grade") == "night_mood" and idx in (2, 4, 5):
            sc_new["grade"] = random.choice(["night_mood", "noir_crimson", "cold_petrol"])
        chosen_in_video.add(picked)
        scenes_copy.append(sc_new)

    out = dict(story)
    out["scenes"] = scenes_copy
    return out


def _validate_v5_story(parsed: dict) -> tuple[bool, str]:
    if not isinstance(parsed, dict):
        return False, "payload nao e dict"
    for k in ("topic", "audience", "scenes", "caption"):
        if not parsed.get(k):
            return False, f"campo obrigatorio ausente: {k}"
    if parsed.get("audience") not in ("masculino", "feminino", "ambos"):
        parsed["audience"] = "ambos"
    if parsed.get("music_bed") not in ("cinema_piano", "cinema_strings", "cinema_ambient", "cinema_epic"):
        parsed["music_bed"] = random.choice(["cinema_piano", "cinema_strings", "cinema_ambient", "cinema_epic"])
    if not parsed.get("emotion_direction"):
        parsed["emotion_direction"] = "Comece tenso e intimista, ganhe peso na virada e feche com firmeza."
    scenes = parsed.get("scenes")
    if not isinstance(scenes, list) or not (7 <= len(scenes) <= 9):
        return False, f"scenes count invalido: {len(scenes) if isinstance(scenes, list) else type(scenes)}"
    valid_ids = {cid for lst in BROLL_CATALOG.values() for cid in lst if cid not in BANNED_BROLL_IDS}
    default_pool = sorted(valid_ids)
    for idx, sc in enumerate(scenes):
        if not isinstance(sc, dict) or not str(sc.get("spoken") or "").strip():
            return False, f"cena {idx} sem spoken"
        if not sc.get("overlay_type"):
            sc["overlay_type"] = "twist_card"
        # Auto-coerce int/str broll_id and repair invalid/banned IDs instead of discarding a good Gemini story!
        cid = str(sc.get("broll_id") or "").strip()
        if cid not in valid_ids:
            sc["broll_id"] = random.choice(default_pool)
        else:
            sc["broll_id"] = cid
        if sc.get("camera") not in ("push_in", "pan_left", "pan_right"):
            sc["camera"] = ["push_in", "pan_left", "pan_right"][idx % 3]
        if not sc.get("grade"):
            sc["grade"] = "warm_gold" if idx >= 6 else "night_mood"
    return True, "ok"


def _ensure_product_in_story(story: dict) -> dict:
    """Garante que 100% das histórias (Gemini ou curadas) mostrem o personagem usando o PDF Código Zero na virada."""
    out = dict(story)
    scenes = [dict(s) for s in out.get("scenes", [])]
    if len(scenes) >= 5:
        s4 = scenes[4]
        sp4 = str(s4.get("spoken") or "").strip()
        if not re.search(r"c[óo]digo\s*zero|pdf|protocolo|script", sp4, re.I):
            is_f = out.get("audience") == "feminino"
            action = (
                "Na hora do aperto, ela abriu o PDF do Código Zero no celular e aplicou o script exato."
                if is_f
                else "Na hora do aperto, ele abriu o PDF do Código Zero no celular e aplicou o script exato."
            )
            cleaned = re.sub(r"^(S[óo]\s+que\s+dessa\s+vez[.,\s]*)", "", sp4, flags=re.I).strip()
            if cleaned:
                cleaned = cleaned[0].upper() + cleaned[1:]
                s4["spoken"] = f"Só que dessa vez... {action} {cleaned}"
            else:
                s4["spoken"] = f"Só que dessa vez... {action}"
            s4["kicker"] = "USOU O PDF CÓDIGO ZERO"
            scenes[4] = s4
    out["scenes"] = scenes
    return out


def generate_story(history: dict, forced_audience: str = "auto") -> dict:
    """
    Orquestrador v8: aciona PRIMEIRO o Estúdio Multi-Agente (scene_director.py —
    Roteirista + Diretor de Cena + Crítico de Neuropsicologia de Vendas estilo FilmAgent/MovieAgent)
    para criar histórias 100% originais vendendo o PDF Código Zero sem repetir clichês antigos!
    """
    target_audience = choose_next_audience(history, forced_audience)
    posted_topics = [item.get("topic") or item.get("verse", "") for item in history.get("posted", [])]

    if GEMINI_API_KEY and os.environ.get("USE_CURATED_ONLY") != "1":
        try:
            import scene_director

            directed = scene_director.direct_episode(history, target_audience, GEMINI_API_KEY)
            if directed:
                return _ensure_product_in_story(directed)
        except Exception as exc:
            print(f"Aviso SceneDirector v8 (seguindo para fallback Gemini simples): {exc}")

    # Fallback local/offline caso não haja GEMINI_API_KEY: histórias curadas com beat do PDF
    unseen_curated = [s for s in CURATED_STORIES if s["audience"] == target_audience and s["topic"] not in posted_topics]
    if unseen_curated and not GEMINI_API_KEY:
        chosen = unseen_curated[0]
        print(f"Selecionada história offline curada ({target_audience}): {chosen['topic']}")
        return _ensure_product_in_story(assign_fresh_broll(chosen, history))

    if GEMINI_API_KEY and os.environ.get("USE_CURATED_ONLY") != "1":
        recent = posted_topics[-25:]
        aud_guide = {
            "masculino": "PROTAGONISTA HOMEM (ex: Lucas, Bruno, Diego, Felipe) vivendo uma história real tensa pós-término com ex-namorada/esposa. Postura, respeito, zero vitimismo.",
            "feminino": "PROTAGONISTA MULHER (ex: Camila, Marina, Sofia, Helena) vivendo uma história real tensa pós-término com ex-namorado/marido. Amor-próprio, lucidez e virada forte.",
            "ambos": "NARRATIVA UNIVERSAL EM 2ª PESSOA ('você') aplicando neurociência/psicologia real tanto para homens quanto para mulheres.",
        }[target_audience]
        prompt = f"""
Você é um Diretor de Roteiro Viral (metodologia Vyral Viral Hooks + Diretor de Roteiro Viral) criando uma ANIMAÇÃO 2D BEAN-HEAD/STICKMAN de retenção 80%+ para o CÓDIGO ZERO (Protocolo 14 Dias, Central SOS e 16 Scripts; WhatsApp na bio: {WHATSAPP_DISPLAY}).
Público desta história: {aud_guide}
Ângulo obrigatório inédito desta edição: **{random.choice(STORY_ANGLES_V6)}**.
Crie um EPISÓDIO ANIMADO DE EXATAMENTE 8 CENAS (90 a 120 palavras no total, 30 a 38 segundos falados), 100% INÉDITO e DIFERENTE destes temas: {recent}.

LEIS OBRIGATÓRIAS DE VIRALIZAÇÃO, RETENÇÃO E CONVERSÃO (aplicar em TODAS as cenas):
1. GANCHO EM 3 CAMADAS (Cena 0 — primeiros 2s): frase curta, específica (número/horário/situação concreta) e urgente que abre uma PONTE SUSPENSA (loop de curiosidade impossível de fechar antes da Cena 4). ZERO "olá", ZERO contexto lento, ZERO "você não vai acreditar".
2. ESCADA DO SIM + LINGUAGEM SENSORIAL (Cenas 1–3): fale o que o corpo sente ("o estômago gela", "o dedo coça às 23:47") em ritmo STACCATO (frases curtas com pontos finais, `?` e `!` para ativar entonação viva na dublagem neural).
3. BUCKET BRIGADES (pontes magnéticas nas Cenas 2, 3 e 4): use micro-gatilhos de continuidade ("Mas espera...", "Só que olha o erro que 90% comete...", "E é exatamente aqui que o jogo vira!").
4. **PRODUTO DENTRO DA HISTÓRIA (OBRIGATÓRIO nas Cenas 4, 6 e 7!):** o ponto de virada do protagonista acontece **PORQUE ele abriu e usou o PDF do CÓDIGO ZERO** (Protocolo 14 Dias + 16 Scripts Anti-Vácuo + Guia de Bolso SOS) bem na hora do aperto! Mostre o personagem aplicando um passo/script do PDF Código Zero dentro da narrativa (natural e orgânico, sem soar comercial chato), fazendo o espectador querer ter o mesmo guia!
5. PICO MOTIVACIONAL + FUTURE PACING (Cena 6): mostre o protagonista 14 dias depois de aplicar o **PDF Código Zero** — calmo, forte, no controle, enquanto o ex percebe a postura nova.
6. FECHAMENTO DE IDENTIDADE + CTA FORTE (Cena 7): sem queda de energia, convidando quem quer usar o mesmo **PDF Código Zero (Protocolo 14 Dias + 16 Scripts)** a comentar `"ZERO"` ou chamar no link/WhatsApp da bio.

Estrutura obrigatória das 8 cenas em `scenes`:
- Cena 0: Gancho scroll-stopper com Ponte Suspensa (`overlay_type`: "hook_cinema", chaves `stamp`, `title` <=36 chars CAPS, `hl` 1-2 palavras contidas em title, `hl_color` "gold"|"red", `sub` <=46 chars, `grade`: "night_mood").
- Cena 1: O gatilho do ex — INCLUA fala curta do ex entre aspas simples no `spoken` (ex: 'tá acordado?', 'oi, sumido...') para dublagem real em DUAS VOZES! (`overlay_type`: "phone_lockscreen", chaves `clock`, `date`, `sender`, `msg` <=48 chars, `grade`: "night_mood").
- Cena 2: Conflito visceral sensorial + Bucket Brigade (`overlay_type`: "whatsapp_draft", chaves `sender`, `msg` <=52 chars, `seen`, `stamp` <=20 chars CAPS, `grade`: "night_mood").
- Cena 3: O erro fatal que 90% comete + tensão máxima (`overlay_type`: "whatsapp_draft", chaves `sender`, `msg` <=52 chars, `seen`, `stamp` <=20 chars CAPS, `grade`: "night_mood").
- Cena 4: A GRANDE VIRADA COM O PRODUTO — o personagem **abre o PDF Código Zero (ou usa um dos 16 Scripts / Guia SOS)** na hora H e vence o impulso! (`overlay_type`: "twist_card", `fx`: "dark_drop", `sfx`: "twist", chaves `kicker`: "USOU O CÓDIGO ZERO", `quote` <=44 chars, `sub` <=48 chars, `grade`: "night_mood").
- Cena 5: A explicação psicológica/neurocientífica real (dopamina/cortisol/ego) que fundamenta o método do Código Zero (`overlay_type`: "neuro_hud", chaves `tag`, `main` <=64 chars, `grade`: "night_mood").
- Cena 6: Transformação após seguir o PDF Código Zero + Future Pacing motivacional (`overlay_type`: "twist_card", `fx`: "warm_flash", `grade`: "warm_gold", chaves `kicker`, `quote` <=42 chars, `sub` <=48 chars).
- Cena 7: Fechamento de alta energia oferecendo o mesmo PDF Código Zero + CTA "Comenta ZERO" (`overlay_type`: "ig_dm_cta", `sfx`: "cta_pop", `grade`: "warm_gold").

Regras rígidas:
- Português brasileiro falado, natural, vivo e staccato ("tá", "pra", pausas naturais com "...", `!` e `?`). ZERO travessões "—", ZERO tom de palestra chata, ZERO "pare de rolar", ZERO promessa falsa de reconquista garantida.
- `music_bed`: um de ["cinema_piano", "cinema_strings", "cinema_ambient", "cinema_epic"].
- `caption`: primeira linha = pergunta provocativa que gera comentários + 2 frases de alto valor para salvamentos + CTA "Comenta ZERO agora ou chama no WhatsApp da bio: {WHATSAPP_DISPLAY}." + 5 hashtags.

Retorne APENAS JSON válido com: topic, audience, music_bed, emotion_direction, scenes, caption.
"""
        body = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.92},
        }).encode("utf-8")
        for model in ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"]:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
            for attempt in range(2):
                try:
                    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
                    with urllib.request.urlopen(req, timeout=45) as resp:
                        res = json.loads(resp.read().decode("utf-8"))
                    raw = res["candidates"][0]["content"]["parts"][0]["text"].strip()
                    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.I)
                    parsed = json.loads(raw)
                    ok_val, reason_val = _validate_v5_story(parsed)
                    if not ok_val:
                        print(f"Aviso validacao Gemini ({model}): {reason_val}")
                    if ok_val:
                        parsed["caption"] = parsed["caption"].replace("—", "-").replace("link da bio", "WhatsApp da bio")
                        for sc in parsed["scenes"]:
                            sc["spoken"] = sc["spoken"].replace("—", ",")
                        print(f"História animada v7 ({target_audience}) criada via Gemini ({model})!")
                        return _ensure_product_in_story(assign_fresh_broll(parsed, history))
                except Exception as exc:
                    print(f"Aviso Gemini história v5 ({model}, #{attempt+1}): {exc}")
                    time.sleep(1.5)

    pool = [s for s in CURATED_STORIES if s["audience"] == target_audience] or CURATED_STORIES
    recent_set = set(posted_topics[-8:])
    fresh = [s for s in pool if s["topic"] not in recent_set] or pool
    return _ensure_product_in_story(assign_fresh_broll(random.choice(fresh), history))


def _postprocess_voice(raw_audio: Path, out_wav: Path) -> float:
    """Limpeza de estúdio SEM distorção atempo e SEM cortar respirações/finais de sílaba (48kHz WAV lossless)."""
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_audio),
        "-af", (
            "silenceremove=start_periods=1:start_duration=0.04:start_threshold=-54dB,"
            "highpass=f=70,lowpass=f=15000"
        ),
        "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(out_wav),
    ])
    return float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(out_wav),
    ]).decode().strip())


def extract_voice_envelope(wav_path: Path, total_dur: float, fps: int = 30, delay: float = 0.15) -> list[float]:
    """Extrai envelope RMS normalizado a 30fps do WAV de voz para lip-sync exato dos personagens Bean-Head."""
    import numpy as np

    n_frames = max(30, int(math.ceil(total_dur * fps)) + 4)
    env = np.zeros(n_frames, dtype=np.float32)
    try:
        with wave.open(str(wav_path), "rb") as wf:
            sr = wf.getframerate()
            n_ch = wf.getnchannels()
            raw = wf.readframes(wf.getnframes())
        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        if n_ch > 1:
            samples = samples.reshape(-1, n_ch).mean(axis=1)
        hop = max(1, int(round(sr / fps)))
        delay_frames = int(round(delay * fps))
        vals = []
        for start in range(0, len(samples), hop):
            seg = samples[start:start + hop]
            if seg.size == 0:
                break
            rms = float(np.sqrt(np.mean(seg * seg)))
            vals.append(rms)
        if vals:
            arr = np.array(vals, dtype=np.float32)
            p95 = float(np.percentile(arr, 95)) or 0.1
            norm = np.clip(arr / max(0.03, p95), 0.0, 1.0)
            # Suavização leve estilo animação (ataque rápido, decaimento orgânico)
            smooth = np.zeros_like(norm)
            cur = 0.0
            for i, v in enumerate(norm):
                cur = (0.68 * v + 0.32 * cur) if v > cur else (0.38 * v + 0.62 * cur)
                smooth[i] = cur
            for i, v in enumerate(smooth):
                dst = i + delay_frames
                if 0 <= dst < n_frames:
                    env[dst] = v
    except Exception as exc:
        print(f"Aviso extract_voice_envelope: {exc}")
    return [round(float(x), 3) for x in env]


def _write_stereo_wav(path: Path, mono_samples, sr: int = 48000) -> Path:
    import numpy as np

    clipped = np.clip(mono_samples, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype(np.int16)
    stereo = np.column_stack([pcm, pcm]).ravel()
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(stereo.tobytes())
    return path


def generate_cartoon_sfx(build_dir: Path) -> dict[str, Path]:
    """Gera SFX limpos de estúdio (48kHz WAV) para notificação, transição whoosh e pop cômico."""
    import numpy as np

    sr = 48000
    out: dict[str, Path] = {}

    # 1. Notificação moderna estilo iPhone/WhatsApp (double crystal chime)
    t1 = np.linspace(0, 0.48, int(sr * 0.48), endpoint=False)
    n1 = np.sin(2 * np.pi * 1174.66 * t1) * np.exp(-t1 * 14.0)
    t1b = np.maximum(0.0, t1 - 0.11)
    n2 = (t1 >= 0.11) * (np.sin(2 * np.pi * 1567.98 * t1b) + 0.35 * np.sin(2 * np.pi * 3135.96 * t1b)) * np.exp(-t1b * 10.5)
    out["notif"] = _write_stereo_wav(build_dir / "sfx_notif.wav", 0.55 * n1 + 0.60 * n2, sr)

    # 2. Snappy cartoon whip-pan whoosh (bandpassed soft noise swell)
    t2 = np.linspace(0, 0.34, int(sr * 0.34), endpoint=False)
    rng = np.random.default_rng(42)
    noise = rng.normal(0, 1, t2.size)
    # Moving average low-pass + swept sine air core
    kernel = np.ones(24) / 24.0
    air = np.convolve(noise, kernel, mode="same")
    env2 = np.sin(np.pi * (t2 / 0.34)) ** 1.6
    sweep = np.sin(2 * np.pi * (240 + 420 * (t2 / 0.34)) * t2) * 0.25
    out["whoosh"] = _write_stereo_wav(build_dir / "sfx_whoosh.wav", (air * 0.65 + sweep) * env2, sr)

    # 3. Bubble pop limpo para reações e CTA
    t3 = np.linspace(0, 0.16, int(sr * 0.16), endpoint=False)
    f3 = 380.0 + 760.0 * (t3 / 0.16)
    pop = np.sin(2 * np.pi * f3 * t3) * np.exp(-t3 * 24.0)
    out["pop"] = _write_stereo_wav(build_dir / "sfx_pop.wav", 0.72 * pop, sr)

    return out


def _build_multispeaker_script(scenes: list[dict]) -> tuple[str | None, str]:
    """
    Detecta fala curta entre aspas do Ex na Cena 1 para dublagem real em 2 vozes (Narrador + Ex),
    mantendo exatamente a mesma sequência de palavras de full_narration para sync 0.00s.
    """
    lines: list[str] = []
    has_ex_line = False
    for idx, sc in enumerate(scenes):
        txt = sc["spoken"].strip()
        if idx == 1 and not has_ex_line:
            m = re.search(r"['\"]([^'\"]{3,48})['\"]", txt)
            if m:
                before = txt[:m.start()].strip()
                quote = m.group(1).strip()
                after = txt[m.end():].strip()
                if before:
                    lines.append(f"Narrador: {before}")
                lines.append(f"Ex: {quote}")
                if after:
                    lines.append(f"Narrador: {after}")
                has_ex_line = True
                continue
        lines.append(f"Narrador: {txt}")
    if not has_ex_line:
        return None, ""
    return "\n".join(lines), "multi-speaker"


def synthesize_cinematic_voice(
    narration: str,
    emotion: str,
    voice_gender: str,
    out_wav: Path,
    local_voice: str = "",
    scenes: list[dict] | None = None,
) -> tuple[float, list[dict], dict]:
    """
    Dublagem brasileira nativa de estúdio:
      1) Gemini 2.5 Flash TTS Multi-Speaker (Narrador + Voz do Ex!)
      2) Gemini 2.5 Flash TTS Single-Speaker (Orus/Charon/Puck ou Aoede/Leda/Zephyr)
      3) Edge-TTS Multilingual v2 PT-BR (MacerioMultilingualNeural / ThalitaMultilingualNeural)
      4) Fallback offline local Windows SAPI5 (apenas para QA offline sem internet)
    Saída lossless 48kHz WAV sem atempo e sem cortar sílabas.
    """
    profile = VOICE_PROFILES.get(voice_gender, VOICE_PROFILES["feminino"])
    tts_info = {"tts_engine": "", "tts_voice": "", "tts_gender": voice_gender, "tts_error": None}
    raw_wav = BUILD_DIR / "voz_raw.wav"
    raw_mp3 = BUILD_DIR / "voz_raw.mp3"

    if local_voice and Path(local_voice).exists():
        dur = _postprocess_voice(Path(local_voice), out_wav)
        tts_info.update({"tts_engine": "local-override", "tts_voice": Path(local_voice).name})
        return dur, [], tts_info

    pcm_path = BUILD_DIR / "voz_raw.pcm"

    if GEMINI_API_KEY:
        models = ["gemini-2.5-flash-preview-tts", "gemini-2.5-flash-tts"]
        voices = list(profile["gemini_voices"])
        partners = list(profile.get("partner_voices", ["Aoede"]))
        random.shuffle(voices)
        random.shuffle(partners)

        # ── Tentativa 1: Dublagem Multi-Speaker (Narrador + Ex) ──
        ms_script, _ = _build_multispeaker_script(scenes or [])
        if ms_script:
            ms_prompt = (
                f"Duble em português brasileiro nativo (Brasil, sotaque neutro, natural e expressivo, zero sotaque estrangeiro). "
                f"Narrador: {profile['audio_profile']} "
                f"Ex: voz natural e convincente de mensagem na madrugada.\n"
                f"Direção da história: {emotion}\n\n{ms_script}"
            )
            narr_v = voices[0]
            ex_v = partners[0]
            for model in models:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
                payload = json.dumps({
                    "contents": [{"parts": [{"text": ms_prompt}]}],
                    "generationConfig": {
                        "responseModalities": ["AUDIO"],
                        "speechConfig": {
                            "multiSpeakerVoiceConfig": {
                                "speakerVoiceConfigs": [
                                    {"speaker": "Narrador", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": narr_v}}},
                                    {"speaker": "Ex", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": ex_v}}},
                                ]
                            }
                        },
                    },
                }).encode("utf-8")
                try:
                    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
                    with urllib.request.urlopen(req, timeout=55) as resp:
                        res = json.loads(resp.read().decode("utf-8"))
                    parts = res["candidates"][0]["content"]["parts"]
                    inline = next((p.get("inlineData") or p.get("inline_data") for p in parts if p.get("inlineData") or p.get("inline_data")), None)
                    if not inline or not inline.get("data"):
                        raise RuntimeError("Resposta multi-speaker sem inlineData")
                    audio_bytes = base64.b64decode(inline["data"])
                    if len(audio_bytes) < 12_000:
                        raise RuntimeError("Áudio multi-speaker curto demais")
                    mime = inline.get("mimeType") or inline.get("mime_type") or "audio/L16;rate=24000"
                    rate_m = re.search(r"rate=(\d+)", mime)
                    sample_rate = int(rate_m.group(1)) if rate_m else 24000
                    pcm_path.write_bytes(audio_bytes)
                    subprocess.check_call([
                        "ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(sample_rate), "-ac", "1",
                        "-i", str(pcm_path), "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(raw_wav),
                    ])
                    dur = _postprocess_voice(raw_wav, out_wav)
                    if dur < 10.0 or dur > 115.0:
                        raise RuntimeError(f"Duração multi-speaker anômala: {dur:.2f}s")
                    tts_info.update({"tts_engine": f"gemini-dub:{model}", "tts_voice": f"{narr_v}+{ex_v}", "tts_error": None})
                    print(f"TTS_ENGINE=gemini-multi-dub ({model}, voices={narr_v}+{ex_v}, dur={dur:.2f}s)")
                    return dur, [], tts_info
                except urllib.error.HTTPError as err:
                    err_body = err.read().decode("utf-8", errors="ignore")[:220]
                    tts_info["tts_error"] = f"multi:{model} HTTP {err.code}: {err_body}"
                    print(f"Aviso Gemini Multi-Dub: {tts_info['tts_error']}")
                    if err.code in (429, 500, 503):
                        time.sleep(2)
                except Exception as exc:
                    tts_info["tts_error"] = f"multi:{model}: {exc}"
                    print(f"Aviso Gemini Multi-Dub: {tts_info['tts_error']}")

        # ── Tentativa 2: Single-Speaker Studio PT-BR (Gemini 2.5 Flash TTS) ──
        tts_prompt = f"{profile['audio_profile']} Direção: {emotion}\n\n{narration}"
        for model in models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
            for vname in voices:
                payload = json.dumps({
                    "contents": [{"parts": [{"text": tts_prompt}]}],
                    "generationConfig": {
                        "responseModalities": ["AUDIO"],
                        "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": vname}}},
                    },
                }).encode("utf-8")
                try:
                    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
                    with urllib.request.urlopen(req, timeout=50) as resp:
                        res = json.loads(resp.read().decode("utf-8"))
                    parts = res["candidates"][0]["content"]["parts"]
                    inline = next((p.get("inlineData") or p.get("inline_data") for p in parts if p.get("inlineData") or p.get("inline_data")), None)
                    if not inline or not inline.get("data"):
                        raise RuntimeError("Resposta sem inlineData")
                    audio_bytes = base64.b64decode(inline["data"])
                    if len(audio_bytes) < 10_000:
                        raise RuntimeError("Áudio curto demais")
                    mime = inline.get("mimeType") or inline.get("mime_type") or "audio/L16;rate=24000"
                    rate_m = re.search(r"rate=(\d+)", mime)
                    sample_rate = int(rate_m.group(1)) if rate_m else 24000
                    pcm_path.write_bytes(audio_bytes)
                    subprocess.check_call([
                        "ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(sample_rate), "-ac", "1",
                        "-i", str(pcm_path), "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(raw_wav),
                    ])
                    dur = _postprocess_voice(raw_wav, out_wav)
                    if dur < 10.0 or dur > 115.0:
                        raise RuntimeError(f"Duração anômala: {dur:.2f}s")
                    tts_info.update({"tts_engine": f"gemini:{model}", "tts_voice": vname, "tts_error": None})
                    print(f"TTS_ENGINE=gemini ({model}, gender={voice_gender}, voice={vname}, dur={dur:.2f}s)")
                    return dur, [], tts_info
                except urllib.error.HTTPError as err:
                    err_body = err.read().decode("utf-8", errors="ignore")[:220]
                    tts_info["tts_error"] = f"{model}/{vname} HTTP {err.code}: {err_body}"
                    print(f"Aviso Gemini TTS: {tts_info['tts_error']}")
                    if err.code in (429, 500, 503):
                        time.sleep(2)
                except Exception as exc:
                    tts_info["tts_error"] = f"{model}/{vname}: {exc}"
                    print(f"Aviso Gemini TTS: {tts_info['tts_error']}")

    # ── Tentativa 3: Edge-TTS Multilingual v2 PT-BR (sem pitch shift, sem atempo!) ──
    tts_text = narration.replace("...", ",")
    chosen_edge = profile["edge_voices"][0]
    if raw_mp3.exists():
        raw_mp3.unlink(missing_ok=True)
    for ev in profile["edge_voices"]:
        try:
            import edge_tts

            async def _run(v=ev) -> None:
                comm = edge_tts.Communicate(text=tts_text, voice=v, rate=profile["edge_rate"], pitch=profile["edge_pitch"])
                await comm.save(str(raw_mp3))

            asyncio.run(_run())
            chosen_edge = ev
            if raw_mp3.exists() and raw_mp3.stat().st_size > 8_000:
                break
        except Exception as exc:
            print(f"Aviso edge_tts ({ev}): {exc}")

    if raw_mp3.exists() and raw_mp3.stat().st_size >= 4_000:
        dur = _postprocess_voice(raw_mp3, out_wav)
        tts_info.update({"tts_engine": "edge-tts-multilingual", "tts_voice": chosen_edge})
        print(f"TTS_ENGINE=edge-tts ({chosen_edge}, dur={dur:.2f}s)")
        return dur, [], tts_info

    # ── Tentativa 4 (offline Windows QA fallback apenas se rede bloqueada) ──
    if os.name == "nt":
        ps_txt = tts_text.replace("'", "''")
        ps_cmd = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -like 'pt*' } | Select-Object -First 1; "
            "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }; "
            "$s.Rate = 3; "
            f"$s.SetOutputToWaveFile('{raw_wav}'); "
            f"$s.Speak('{ps_txt}'); $s.Dispose()"
        )
        subprocess.check_call(["powershell", "-NoProfile", "-Command", ps_cmd])
        dur = _postprocess_voice(raw_wav, out_wav)
        tts_info.update({"tts_engine": "windows-sapi5-offline", "tts_voice": "pt-BR-SAPI5"})
        print(f"TTS_ENGINE=windows-sapi5-offline (dur={dur:.2f}s)")
        return dur, [], tts_info

    tts_prefix = ["edge-tts"] if shutil.which("edge-tts") else ["uvx", "edge-tts"]
    subprocess.check_call(tts_prefix + [
        "--voice", chosen_edge, f"--rate={profile['edge_rate']}", "--text", tts_text, "--write-media", str(raw_mp3),
    ])
    dur = _postprocess_voice(raw_mp3, out_wav)
    tts_info.update({"tts_engine": "edge-tts-cli", "tts_voice": chosen_edge})
    print(f"TTS_ENGINE=edge-tts-cli ({chosen_edge}, dur={dur:.2f}s)")
    return dur, [], tts_info


def _normalize_tok(t: str) -> str:
    return re.sub(r"[^\wà-ÿ]", "", t.lower())


def align_words_to_audio(narration: str, mp3_path: Path, dur: float) -> tuple[list[dict], str, str]:
    """Alinha cada palavra da história ao áudio processado com precisão de milissegundos."""
    script_tokens = re.findall(r"\S+", narration)
    if not script_tokens:
        return [], "empty", ""

    try:
        import numpy as np
        from faster_whisper import WhisperModel

        raw16k = BUILD_DIR / "voz16k.raw"
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-i", str(mp3_path),
            "-ar", "16000", "-ac", "1", "-f", "f32le", str(raw16k),
        ])
        audio_np = np.fromfile(str(raw16k), dtype=np.float32)
        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        segments, _ = model.transcribe(audio_np, language="pt", word_timestamps=True, vad_filter=True)
        raw_words: list[dict] = []
        for seg in segments:
            for w in getattr(seg, "words", []) or []:
                txt = (w.word or "").strip()
                if txt:
                    raw_words.append({"text": txt, "norm": _normalize_tok(txt), "start": float(w.start), "end": float(w.end)})

        if len(raw_words) >= max(8, len(script_tokens) // 3):
            s_norms = [_normalize_tok(t) for t in script_tokens]
            w_norms = [w["norm"] for w in raw_words]
            matcher = difflib.SequenceMatcher(None, s_norms, w_norms, autojunk=False)
            timings: list[tuple[float, float] | None] = [None] * len(script_tokens)

            for tag, i1, i2, j1, j2 in matcher.get_opcodes():
                if tag == "equal":
                    for k in range(i2 - i1):
                        rw = raw_words[j1 + k]
                        timings[i1 + k] = (rw["start"], max(rw["start"] + 0.08, rw["end"]))
                elif tag == "replace" and (i2 - i1) > 0 and (j2 - j1) > 0:
                    span_s = raw_words[j1]["start"]
                    span_e = max(span_s + 0.12, raw_words[j2 - 1]["end"])
                    weights = [max(1, len(s_norms[idx])) for idx in range(i1, i2)]
                    tot_w = sum(weights)
                    cur_t = span_s
                    for idx, wt in zip(range(i1, i2), weights):
                        part = (span_e - span_s) * (wt / tot_w)
                        timings[idx] = (cur_t, cur_t + max(0.08, part))
                        cur_t += part

            idx = 0
            while idx < len(timings):
                if timings[idx] is not None:
                    idx += 1
                    continue
                end_gap = idx
                while end_gap < len(timings) and timings[end_gap] is None:
                    end_gap += 1
                prev_end = timings[idx - 1][1] if idx > 0 and timings[idx - 1] else raw_words[0]["start"]
                next_start = timings[end_gap][0] if end_gap < len(timings) and timings[end_gap] else raw_words[-1]["end"]
                if next_start <= prev_end:
                    next_start = prev_end + 0.22 * (end_gap - idx)
                weights = [max(1, len(s_norms[k])) for k in range(idx, end_gap)]
                tot_w = sum(weights)
                cur_t = prev_end
                for k, wt in zip(range(idx, end_gap), weights):
                    part = (next_start - prev_end) * (wt / tot_w)
                    timings[k] = (cur_t, cur_t + max(0.07, part))
                    cur_t += part
                idx = end_gap

            aligned = [
                {"text": tok, "start": round(st, 3), "end": round(max(st + 0.08, en), 3)}
                for tok, (st, en) in zip(script_tokens, timings)  # type: ignore[misc]
            ]
            return aligned, "faster-whisper-tiny", " ".join(w["text"] for w in raw_words[:18])
    except Exception as exc:
        print(f"Aviso faster-whisper fallback ({exc}); usando ponderação proporcional...")

    weights = [max(2, len(_normalize_tok(t)) + (2 if re.search(r"[.!?,]$", t) else 0)) for t in script_tokens]
    tot_w = sum(weights)
    aligned = []
    cur_t = 0.05
    usable = max(2.0, dur - 0.1)
    for tok, wt in zip(script_tokens, weights):
        part = usable * (wt / tot_w)
        aligned.append({"text": tok, "start": round(cur_t, 3), "end": round(cur_t + max(0.08, part), 3)})
        cur_t += part
    return aligned, "weighted-char-fallback", ""


def align_scenes_exact(scenes: list[dict], words: list[dict], voice_dur: float, delay: float = 0.15) -> tuple[list[dict], float, float]:
    """
    Mapeia 100% deterministicamente os limites [start, end] de CADA cena
    pelo índice exato de palavras da fala (ZERO drift visual!).
    """
    poster_at = round(voice_dur + delay + 0.2, 2)
    total_dur = round(poster_at + 2.2, 1)

    word_cursor = 0
    raw_starts: list[float] = []
    for idx, sc in enumerate(scenes):
        sc_toks = re.findall(r"\S+", sc["spoken"])
        if idx == 0:
            raw_starts.append(0.0)
        elif word_cursor < len(words):
            raw_starts.append(round(words[word_cursor]["start"] + delay, 2))
        else:
            raw_starts.append(round((idx / len(scenes)) * voice_dur + delay, 2))
        word_cursor += len(sc_toks)

    # Garante monotonia estrita sem nunca esmagar a última cena
    timed: list[dict] = []
    for idx, sc in enumerate(scenes):
        st = raw_starts[idx]
        if idx > 0 and st < timed[-1]["start"] + 1.0:
            st = round(timed[-1]["start"] + 1.0, 2)
        timed.append({
            "idx": idx,
            "start": st,
            "end": poster_at,
            "fx": sc.get("fx", "none"),
            "sfx": sc.get("sfx", ""),
            "overlay_type": sc["overlay_type"],
            "broll_id": sc["broll_id"],
            "grade": sc.get("grade", "night_mood"),
            "camera": sc.get("camera", "push_in"),
        })
    for idx in range(len(timed) - 1):
        timed[idx]["end"] = timed[idx + 1]["start"]

    # Assegura que a última cena (CTA) tenha pelo menos 2.4s antes do pôster final
    if timed[-1]["end"] - timed[-1]["start"] < 2.4:
        poster_at = round(timed[-1]["start"] + 2.4, 2)
        timed[-1]["end"] = poster_at
        total_dur = round(poster_at + 2.2, 1)

    return timed, poster_at, total_dur


def build_caption_chunks(words: list[dict], delay_offset: float = 0.15) -> tuple[list[dict], str]:
    """Legendas flutuantes limpas de cinema (2–3 palavras, leitura instantânea no celular)."""
    chunks: list[dict] = []
    cur: list[dict] = []
    cur_len = 0

    for w in words:
        raw_txt = w["text"].strip()
        if not raw_txt:
            continue
        clean = _normalize_tok(raw_txt)
        item = {
            "text": raw_txt,
            "start": round(w["start"] + delay_offset, 3),
            "end": round(w["end"] + delay_offset, 3),
            "emphasis": clean in EMPHASIS_WORDS,
        }
        prev_gap = (item["start"] - cur[-1]["end"]) if cur else 0.0
        starts_new_sentence = (
            bool(cur)
            and raw_txt[0].isupper()
            and clean not in {"zero", "whatsapp", "instagram", "sos", "michigan", "lucas", "camila", "rafael", "marina", "bruno", "larissa", "thiago", "júlia", "julia", "mateus", "beatriz"}
            and prev_gap >= 0.14
        )
        ends_sentence = bool(re.search(r"[.!?]$", raw_txt))
        if cur and (len(cur) >= 3 or cur_len + len(raw_txt) > 19 or prev_gap >= 0.24 or starts_new_sentence):
            chunks.append({"start": cur[0]["start"], "end": cur[-1]["end"], "words": cur})
            cur = []
            cur_len = 0
        cur.append(item)
        cur_len += len(raw_txt) + 1
        if ends_sentence and len(cur) >= 2:
            chunks.append({"start": cur[0]["start"], "end": cur[-1]["end"], "words": cur})
            cur = []
            cur_len = 0

    if cur:
        chunks.append({"start": cur[0]["start"], "end": cur[-1]["end"], "words": cur})

    for i in range(len(chunks) - 1):
        next_start = chunks[i + 1]["start"]
        # Garante 0.09s de folga para fade-out de 0.07s sem sobrepor duas legendas!
        chunks[i]["end"] = min(chunks[i]["end"], round(max(chunks[i]["start"] + 0.14, next_start - 0.09), 3))

    html_parts: list[str] = []
    for ci, ch in enumerate(chunks):
        spans = " ".join(f'<span class="w" id="w-{ci}-{wi}">{html.escape(w["text"])}</span>' for wi, w in enumerate(ch["words"]))
        html_parts.append(f'<div class="cap-chunk" id="chunk-{ci}">{spans}</div>')
    return chunks, "\n".join(html_parts)


def _is_valid_mp4(path: Path) -> bool:
    if not path.exists() or path.stat().st_size < 150_000:
        return False
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            stderr=subprocess.STDOUT,
            text=True,
        ).strip()
        return float(out) > 1.5
    except Exception:
        return False


def prep_cinema_shot(clip_id: str, dur_needed: float, grade: str, camera: str, out_mp4: Path, fallback_ids: list[str]) -> str:
    """
    Baixa clipe HD real do Mixkit (com cache), aplica LUT cinema luminosa (night_mood ou warm_gold),
    movimento vivo de câmera (pan suave) e GOP curto (-g 10) para seek perfeito no HyperFrames.
    """
    curl_bin = shutil.which("curl.exe") or shutil.which("curl") or "curl"
    candidates = [clip_id] + [x for x in fallback_ids if x != clip_id]
    raw_file = None
    used_id = clip_id

    for cid in candidates:
        cached = BROLL_CACHE_DIR / f"{cid}-720.mp4"
        if _is_valid_mp4(cached):
            raw_file = cached
            used_id = cid
            break
        if cached.exists():
            cached.unlink(missing_ok=True)
        url = f"https://assets.mixkit.co/videos/{cid}/{cid}-720.mp4"
        try:
            subprocess.check_call([curl_bin, "-fsSL", "--retry", "2", "--max-time", "28", "-A", "Mozilla/5.0", "-o", str(cached), url])
            if _is_valid_mp4(cached):
                raw_file = cached
                used_id = cid
                print(f"B-roll cinema baixado: {cid}")
                break
            cached.unlink(missing_ok=True)
        except Exception as exc:
            cached.unlink(missing_ok=True)
            print(f"Aviso B-roll {cid}: {exc}")

    clip_dur = round(max(2.2, dur_needed + 0.3), 2)
    if grade == "warm_gold":
        lut = "eq=contrast=1.08:saturation=1.10:gamma=1.06,colorbalance=rs=0.05:gs=0.02:bs=-0.04,vignette=PI/7"
    elif grade == "noir_crimson":
        lut = "eq=contrast=1.14:saturation=0.88:gamma=1.02,colorbalance=rs=0.06:gs=-0.02:bs=0.02,vignette=PI/5"
    elif grade == "cold_petrol":
        lut = "eq=contrast=1.12:saturation=0.84:gamma=1.04,colorbalance=rs=-0.04:gs=0.01:bs=0.07,vignette=PI/5"
    else:
        lut = "eq=contrast=1.10:saturation=0.88:gamma=1.06,colorbalance=rs=-0.02:bs=0.05,vignette=PI/6"

    # Movimento suave e rápido de câmera em crop vertical 1080x1920
    if camera == "pan_left":
        cam_vf = f"scale=1180:2098:force_original_aspect_ratio=increase,crop=1080:1920:x='(iw-1080)*0.65 - (iw-1080)*0.30*min(1,t/{clip_dur})':y='(ih-1920)/2'"
    elif camera == "pan_right":
        cam_vf = f"scale=1180:2098:force_original_aspect_ratio=increase,crop=1080:1920:x='(iw-1080)*0.35 + (iw-1080)*0.30*min(1,t/{clip_dur})':y='(ih-1920)/2'"
    else:
        cam_vf = f"scale=1160:2062:force_original_aspect_ratio=increase,crop=1080:1920:x='(iw-1080)/2':y='(ih-1920)*0.55 - (ih-1920)*0.18*min(1,t/{clip_dur})'"

    if raw_file and raw_file.exists():
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error",
            "-stream_loop", "-1", "-i", str(raw_file),
            "-t", str(clip_dur),
            "-vf", f"fps=30,{cam_vf},{lut}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-g", "10",
            "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", str(out_mp4),
        ])
        return used_id

    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-f", "lavfi",
        "-i", f"color=c=#14161e:s=1080x1920:r=30:d={clip_dur}",
        "-vf", "noise=alls=6:allf=t+u,vignette=PI/4",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-g", "10", "-pix_fmt", "yuv420p", str(out_mp4),
    ])
    return "fallback-dark"


def resolve_cinema_score(bed_name: str) -> Path:
    local_bed = ASSETS_DIR / "music" / f"{bed_name}.mp3"
    if local_bed.exists() and local_bed.stat().st_size > 25_000:
        return local_bed
    fallback = ASSETS_DIR / "music" / "cinema_piano.mp3"
    if fallback.exists():
        return fallback
    out = BUILD_DIR / "score_fallback.mp3"
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-f", "lavfi",
        "-i", "aevalsrc=0.10*sin(2*PI*146.83*t)+0.06*sin(2*PI*220*t):s=44100:d=50",
        "-af", "lowpass=f=420", str(out),
    ])
    return out


def _extract_short_quote(sc: dict, fallback: str = "") -> str:
    msg = str(sc.get("msg") or "").strip().strip('"').strip("'")
    if msg and len(msg) <= 44:
        return msg
    m = re.search(r"['\"]([^'\"]{3,42})['\"]", str(sc.get("spoken") or ""))
    if m:
        return m.group(1).strip()
    return fallback


def attach_bean_choreography(story: dict, timed_scenes: list[dict]) -> list[dict]:
    """
    Mapeia as 8 cenas para coreografia completa 2D Bean-Head / Stickman:
    cenários paralaxe, 1 ou 2 personagens atuando, expressões, poses, câmera virtual e balões.
    """
    audience = story.get("audience", "ambos")
    protag = "protag_f" if audience == "feminino" else "protag_m"
    ex_role = "ex_m" if audience == "feminino" else "ex_f"
    scenes_src = story.get("scenes", [])
    # Extrai o horário real da história (ex: 21:30, 23:54, 02:14) para o relógio do quarto
    clock_hint = "02:14"
    for s0 in scenes_src[:2]:
        m_clk = re.search(r"\b(\d{2}:\d{2})\b", f"{s0.get('clock', '')} {s0.get('stamp', '')}")
        if m_clk:
            clock_hint = m_clk.group(1)
            break
    enriched: list[dict] = []

    for i, tsc in enumerate(timed_scenes):
        sc = scenes_src[i] if i < len(scenes_src) else {}
        otype = tsc.get("overlay_type", "twist_card")
        row = dict(tsc)
        row["clock_hint"] = clock_hint

        # Se o Agente Diretor de Cena v8 já dirigiu esta cena (world + actors), respeita 100% a direção dele!
        if sc.get("world") and isinstance(sc.get("actors"), list) and sc["actors"]:
            row.update({
                "world": sc["world"],
                "cam": sc.get("cam", "hook_mcu"),
                "speaker_idx": sc.get("speaker_idx", 0),
                "actors": sc["actors"],
                "bubble": sc.get("bubble"),
            })
            enriched.append(row)
            continue

        if i == 0 or otype == "hook_cinema":
            row.update({
                "world": "bedroom_night",
                "cam": "hook_mcu",
                "speaker_idx": 0,
                "actors": [
                    {"role": protag, "x": 510, "y": 1205, "scale": 1.10, "anim": "phone_stare", "expr": "anxious", "facing": 1, "fx": "sweat", "talking": True},
                ],
                "bubble": None,
            })
        elif i == 1 or otype == "phone_lockscreen":
            ex_quote = _extract_short_quote(sc, "Tá acordado?")
            row.update({
                "world": "cafe_split",
                "cam": "two_shot_debate",
                "speaker_idx": 1,
                "actors": [
                    {"role": protag, "x": 300, "y": 1205, "scale": 0.98, "anim": "phone_stare", "expr": "shock", "facing": 1, "fx": "shock", "talking": False},
                    {"role": ex_role, "x": 780, "y": 1205, "scale": 0.98, "anim": "ego_smirk", "expr": "smug", "facing": -1, "fx": "none", "talking": True},
                ],
                "bubble": {"text": f"\"{ex_quote}\"", "x": 740, "y": 595, "tail": "down_right", "style": "light", "delay": 0.25},
            })
        elif i == 2:
            row.update({
                "world": "phone_trap",
                "cam": "standoff_dutch",
                "speaker_idx": 0,
                "actors": [
                    {"role": protag, "x": 540, "y": 1205, "scale": 1.10, "anim": "typing_panic", "expr": "anxious", "facing": 1, "fx": "sweat", "talking": True},
                ],
                "bubble": {"text": "Digitando textão...", "x": 560, "y": 575, "tail": "down", "style": "crimson", "delay": 0.35},
            })
        elif i == 3:
            row.update({
                "world": "cafe_split",
                "cam": "two_shot_debate",
                "speaker_idx": 0,
                "actors": [
                    {"role": protag, "x": 300, "y": 1205, "scale": 0.98, "anim": "heartbreak", "expr": "heartbreak", "facing": 1, "fx": "broken_heart", "talking": True},
                    {"role": ex_role, "x": 780, "y": 1205, "scale": 0.98, "anim": "ego_smirk", "expr": "smug", "facing": -1, "fx": "ghost_ticks", "talking": False},
                ],
                "bubble": {"text": "Visualizado ✓✓", "x": 755, "y": 595, "tail": "down_right", "style": "dark", "delay": 0.30},
            })
        elif i == 4 or sc.get("sfx") == "twist":
            row.update({
                "world": "twist_void",
                "cam": "twist_push",
                "speaker_idx": 0,
                "actors": [
                    {"role": protag, "x": 490, "y": 1205, "scale": 1.12, "anim": "use_product", "expr": "determined", "facing": 1, "fx": "lightbulb", "talking": True},
                ],
                "bubble": {"text": "Abri o PDF Código Zero!", "x": 540, "y": 570, "tail": "down", "style": "dark", "delay": 0.28},
            })
        elif i == 5 or otype == "neuro_hud":
            row.update({
                "world": "neuro_lab",
                "cam": "two_shot_debate",
                "speaker_idx": 0,
                "actors": [
                    {"role": "mentor", "x": 310, "y": 1205, "scale": 0.92, "anim": "neuro_explain", "expr": "determined", "facing": 1, "fx": "lightbulb", "talking": True},
                    {"role": "brain", "x": 770, "y": 1205, "scale": 0.92, "anim": "neuro_explain", "expr": "shock", "facing": -1, "fx": "none", "talking": True},
                ],
                "bubble": None,
            })
        elif i == 6:
            row.update({
                "world": "golden_rise",
                "cam": "payoff_pull",
                "speaker_idx": 0,
                "actors": [
                    {"role": protag, "x": 355, "y": 1205, "scale": 1.06, "anim": "hold_product_cta", "expr": "confident", "facing": 1, "fx": "golden_aura", "talking": True},
                    {"role": ex_role, "x": 825, "y": 1205, "scale": 0.84, "anim": "phone_stare", "expr": "shock", "facing": -1, "fx": "sweat", "talking": False},
                ],
                "bubble": {"text": "14 dias no Código Zero!", "x": 385, "y": 565, "tail": "down_left", "style": "light", "delay": 0.30},
            })
        else:
            row.update({
                "world": "golden_rise",
                "cam": "payoff_pull",
                "speaker_idx": 0,
                "actors": [
                    {"role": "mentor", "x": 310, "y": 1208, "scale": 0.96, "anim": "hold_product_cta", "expr": "wink", "facing": 1, "fx": "golden_aura", "talking": True},
                    {"role": protag, "x": 765, "y": 1208, "scale": 0.96, "anim": "confident_rise", "expr": "calm", "facing": -1, "fx": "none", "talking": False},
                ],
                "bubble": None,
            })

        enriched.append(row)
    return enriched


def build_scene_overlay_html(idx: int, sc: dict) -> str:
    otype = sc["overlay_type"]
    if otype == "hook_cinema":
        title = sc.get("title", "")
        hl = sc.get("hl", "")
        cls = "hl-red" if sc.get("hl_color") == "red" else "hl-gold"
        if hl and hl in title:
            pos = title.index(hl)
            title_html = (
                html.escape(title[:pos])
                + f'<span class="{cls}">{html.escape(hl)}</span>'
                + html.escape(title[pos + len(hl):])
            )
        else:
            title_html = html.escape(title)
        return f"""
          <div class="sc-layer" id="sc-{idx}">
            <div class="story-stamp">{html.escape(sc.get("stamp", "HISTÓRIA REAL"))}</div>
            <div class="hook-cinema-title">{title_html}</div>
            <div class="hook-cinema-sub">{html.escape(sc.get("sub", ""))}</div>
          </div>
        """

    if otype == "phone_lockscreen":
        return f"""
          <div class="sc-layer" id="sc-{idx}">
            <div class="lock-wrap">
              <div class="lock-meta-bar">
                <div class="lock-clock">{html.escape(sc.get("clock", "02:14"))}</div>
                <div class="lock-date">{html.escape(sc.get("date", "Madrugada"))}</div>
              </div>
              <div class="ios-glass-card">
                <div class="ios-top" data-layout-ignore="true"><span>● NOTIFICAÇÃO</span><span>AGORA</span></div>
                <div class="ios-sender">{html.escape(sc.get("sender", "Ex"))}</div>
                <div class="ios-body">{html.escape(sc.get("msg", ""))}</div>
              </div>
            </div>
          </div>
        """

    if otype == "whatsapp_draft":
        stamp_html = f'<div class="drama-stamp">{html.escape(sc["stamp"])}</div>' if sc.get("stamp") else ""
        return f"""
          <div class="sc-layer" id="sc-{idx}">
            <div class="ios-glass-card">
              <div class="ios-top" data-layout-ignore="true"><span>CHAT • WHATSAPP</span><span>AO VIVO</span></div>
              <div class="ios-sender">{html.escape(sc.get("sender", ""))}</div>
              <div class="ios-body">{html.escape(sc.get("msg", ""))}</div>
              <div class="ios-seen-row"><span>{html.escape(sc.get("seen", ""))}</span></div>
              {stamp_html}
            </div>
          </div>
        """

    if otype == "twist_card":
        return f"""
          <div class="sc-layer" id="sc-{idx}">
            <div class="twist-wrap">
              <div class="twist-kicker">{html.escape(sc.get("kicker", "A VIRADA"))}</div>
              <div class="twist-serif">{html.escape(sc.get("quote", ""))}</div>
              <div class="twist-rule"></div>
              <div class="twist-sub">{html.escape(sc.get("sub", ""))}</div>
            </div>
          </div>
        """

    if otype == "neuro_hud":
        return f"""
          <div class="sc-layer" id="sc-{idx}">
            <div class="neuro-hud">
              <div class="neuro-tag">{html.escape(sc.get("tag", "NEUROCIÊNCIA"))}</div>
              <div class="neuro-main">{html.escape(sc.get("main", ""))}</div>
            </div>
          </div>
        """

    # ig_dm_cta
    return f"""
      <div class="sc-layer" id="sc-{idx}">
        <div class="cta-cinema-wrap">
          <div class="dm-pill">
            <div class="dm-badge">CZ</div>
            <div>
              <div style="font-size:22px;font-weight:900;">@protocolocodigozero • agora</div>
              <div style="font-size:20px;font-weight:700;color:#3d4049;">Protocolo 14 Dias + 16 Scripts no DM</div>
            </div>
          </div>
          <div class="ig-drawer">
            <div class="ig-drawer-head">Comentários</div>
            <div class="ig-row ig-new" style="opacity:0;">
              <div class="ig-av">V</div>
              <div>
                <div style="font-size:19px;font-weight:800;">@voce • agora</div>
                <div style="font-size:24px;font-weight:900;">ZERO</div>
              </div>
            </div>
            <div class="ig-row" style="opacity:0.78;">
              <div class="ig-av" style="background:#ff3b5c;">L</div>
              <div>
                <div style="font-size:19px;font-weight:700;">@lucas_m • 2 min</div>
                <div style="font-size:23px;font-weight:800;">ZERO</div>
              </div>
            </div>
            <div class="ig-bar">
              <div class="ig-ph" style="font-family:'JetBrains Mono',monospace;font-size:23px;font-weight:800;color:#6d707a;">Comente ZERO...</div>
              <div class="ig-zero" style="position:absolute;left:18px;opacity:0;font-family:'JetBrains Mono',monospace;font-size:25px;font-weight:900;color:#111216;">ZERO</div>
              <div class="ig-btn">Publicar</div>
            </div>
          </div>
        </div>
      </div>
    """


def main() -> None:
    parser = argparse.ArgumentParser(description="Código Zero Studio 2D Bean-Head Animation v7")
    parser.add_argument("--audience", default="auto", choices=["auto", "masculino", "feminino", "ambos"])
    parser.add_argument("--local-voice", default="", help="Áudio local opcional para teste offline")
    parser.add_argument("--render-only", action="store_true", help="Não grava history.json (modo QA)")
    args = parser.parse_args()

    history = load_history()
    print("1. Selecionando/criando roteiro animado Bean-Head v7...")
    story = generate_story(history, forced_audience=args.audience)
    voice_gender = resolve_voice_gender(story, history)
    scenes = story["scenes"]
    full_narration = " ".join(sc["spoken"].strip() for sc in scenes)
    print(f"História: {story['topic']} | Público={story['audience']} | Voz={voice_gender} | Cenas={len(scenes)}")

    print("2. Gravando dublagem brasileira nativa de estúdio (Multi-Speaker + 48kHz WAV lossless)...")
    voz_path = BUILD_DIR / "voz.wav"
    voice_dur, _, tts_info = synthesize_cinematic_voice(
        full_narration, story.get("emotion_direction", "Emocional, natural e envolvente"),
        voice_gender, voz_path, local_voice=args.local_voice, scenes=scenes,
    )

    print("3. Alinhando palavras, cenas e envelope 30fps para lip-sync exato...")
    words, sync_engine, preview = align_words_to_audio(full_narration, voz_path, voice_dur)
    timed_scenes, poster_at, total_dur = align_scenes_exact(scenes, words, voice_dur, delay=0.15)
    cartoon_scenes = attach_bean_choreography(story, timed_scenes)
    voice_env = extract_voice_envelope(voz_path, total_dur, fps=30, delay=0.15)
    print(f"Duração={total_dur}s | Poster={poster_at}s | Cenas={[s['start'] for s in cartoon_scenes]} | Sync={sync_engine} | EnvFrames={len(voice_env)}")

    print("4. Montando palco 2D Bean-Head / Stickman (zero downloads externos, 100% vetorial)...")
    hf_dir = BUILD_DIR / "hf_proj"
    assets_hf = hf_dir / "assets"
    assets_hf.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ASSETS_DIR / "bean_stage.js", assets_hf / "bean_stage.js")

    overlays_html = [build_scene_overlay_html(i, scenes[i]) for i in range(len(cartoon_scenes))]
    chunks, captions_html = build_caption_chunks(words, delay_offset=0.15)

    tpl = (ROOT / "template.html").read_text(encoding="utf-8")
    replacements = {
        "__DURATION__": str(total_dur),
        "__POSTER_AT__": str(poster_at),
        "__SCENES_HTML__": "\n        ".join(overlays_html),
        "__SCENES_META_JSON__": json.dumps(cartoon_scenes, ensure_ascii=False),
        "__CAPTIONS_HTML__": captions_html,
        "__CHUNKS_JSON__": json.dumps(chunks, ensure_ascii=False),
        "__VOICE_ENV_JSON__": json.dumps(voice_env),
    }
    for k, v in replacements.items():
        tpl = tpl.replace(k, v)
    (hf_dir / "index.html").write_text(tpl, encoding="utf-8")

    print("5. Renderizando animação 2D Bean-Head 1080x1920 30fps via HyperFrames...")
    video_no_audio = BUILD_DIR / "video_v7.mp4"
    hf_cmd = (
        ["cmd", "/c", "npx", "--yes", "hyperframes", "render", ".", "--output", str(video_no_audio)]
        if os.name == "nt"
        else ["npx", "--yes", "hyperframes", "render", ".", "--output", str(video_no_audio)]
    )
    subprocess.check_call(hf_cmd, cwd=str(hf_dir))

    print("6. Masterizando dublagem de estúdio + SFX cartoon/cinema + ducking (-14 LUFS)...")
    score_path = resolve_cinema_score(story.get("music_bed", "cinema_piano"))
    cartoon_sfx = generate_cartoon_sfx(BUILD_DIR)
    sfx_riser = ASSETS_DIR / "sfx" / "riser.mp3"
    sfx_boom = ASSETS_DIR / "sfx" / "impact-boom.mp3"
    sfx_pop = ASSETS_DIR / "sfx" / "pop-back.mp3"

    twist_sc = next((s for s in cartoon_scenes if s.get("sfx") == "twist"), cartoon_scenes[len(cartoon_scenes) // 2])
    cta_sc = next((s for s in cartoon_scenes if s.get("sfx") == "cta_pop"), cartoon_scenes[-1])
    sc1_t = cartoon_scenes[1]["start"] if len(cartoon_scenes) > 1 else 3.0
    sc2_t = cartoon_scenes[2]["start"] if len(cartoon_scenes) > 2 else 6.0
    sc5_t = cartoon_scenes[5]["start"] if len(cartoon_scenes) > 5 else max(10.0, twist_sc["end"])
    sc6_t = cartoon_scenes[6]["start"] if len(cartoon_scenes) > 6 else max(14.0, sc5_t + 3.0)
    twist_t = twist_sc["start"]
    cta_t = cta_sc["start"]

    drop_s = round(max(1.5, twist_t - 0.28), 2)
    drop_e = round(min(total_dur - 1.5, twist_t + 0.36), 2)
    fade_out_start = round(max(1.5, total_dur - 2.2), 2)

    final_path = BUILD_DIR / "reel_final.mp4"
    cmd_mix = ["ffmpeg", "-y", "-v", "error", "-i", str(video_no_audio), "-i", str(voz_path), "-i", str(score_path)]
    extra_inputs: list[tuple[Path, int, float]] = [
        (cartoon_sfx["notif"], max(100, int((sc1_t + 0.05) * 1000)), 0.32),
        (cartoon_sfx["whoosh"], max(100, int((sc2_t - 0.06) * 1000)), 0.22),
        (cartoon_sfx["pop"], max(100, int((sc5_t + 0.15) * 1000)), 0.26),
        (cartoon_sfx["whoosh"], max(100, int((sc6_t - 0.06) * 1000)), 0.24),
    ]
    if sfx_riser.exists():
        extra_inputs.append((sfx_riser, max(100, int((twist_t - 2.3) * 1000)), 0.14))
    if sfx_boom.exists():
        extra_inputs.append((sfx_boom, max(200, int((twist_t + 0.08) * 1000)), 0.26))
    if sfx_pop.exists():
        extra_inputs.append((sfx_pop, max(200, int((cta_t + 0.50) * 1000)), 0.26))

    for p, _, _ in extra_inputs:
        cmd_mix.extend(["-i", str(p)])

    # Cadeia limpa de dublagem de estúdio: grave quente, sem pico sibilante em 3.2kHz, sem clipping pré-mix!
    filters = [
        f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay=150|150,"
        f"highpass=f=75,"
        f"equalizer=f=170:t=q:w=1.2:g=1.4,"
        f"equalizer=f=2800:t=q:w=1.5:g=-1.2,"
        f"equalizer=f=6500:t=q:w=1.8:g=1.2,"
        f"acompressor=threshold=-20dB:ratio=2.3:attack=10:release=110:makeup=1.0,"
        f"loudnorm=I=-15:TP=-2.0:LRA=6,"
        f"apad=whole_dur={total_dur},asplit=2[vmain][vsc]",
        f"[2:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{total_dur},asetpts=PTS-STARTPTS,"
        f"volume='if(between(t,{drop_s},{drop_e}),0.04,1)':eval=frame,"
        f"afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_start}:d=2.2,volume=0.26[bgmraw]",
        "[bgmraw][vsc]sidechaincompress=threshold=0.018:ratio=5.5:attack=16:release=260[bgmduck]",
    ]
    mix_labels = ["[vmain]", "[bgmduck]"]
    for idx, (_, ms, vol) in enumerate(extra_inputs, start=3):
        lbl = f"[sfx{idx}]"
        filters.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={vol},adelay={ms}|{ms}{lbl}")
        mix_labels.append(lbl)

    filters.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:dropout_transition=2:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=6.5,alimiter=limit=0.95[aout]"
    )

    cmd_mix.extend([
        "-filter_complex", ";".join(filters),
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.1", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
        "-t", str(total_dur), str(final_path),
    ])
    subprocess.check_call(cmd_mix)

    (BUILD_DIR / "caption.txt").write_text(story["caption"], encoding="utf-8")
    tt_base = re.sub(r"\(?\d{2}\)?\s*\d{4,5}-?\d{4}", "link do perfil", story["caption"])
    tt_base = re.sub(r"#\S+", "", tt_base).strip()
    tt_question = (
        "Você responderia essa mensagem ou manteria o silêncio? 👇"
        if story["audience"] != "ambos"
        else "Qual parte dói mais na abstinência: a madrugada ou acordar? 👇"
    )
    tt_tags = (
        "#relacionamento #termino #contatozero #superacao #psicologia #animacao #codigozero #paravoce #fyp"
        if story["audience"] == "masculino"
        else "#relacionamento #termino #contatozero #amorproprio #superacao #psicologia #animacao #codigozero #paravoce #fyp"
    )
    tiktok_caption = (
        f"{tt_question}\n\n{tt_base}\n\n"
        f"Acesse o protocolo completo no link da bio ou comenta ZERO aqui embaixo 👇\n\n{tt_tags}"
    )
    (BUILD_DIR / "caption_tiktok.txt").write_text(tiktok_caption[:2150], encoding="utf-8")
    meta = {
        "engine_version": "v8-scene-director-bean-head",
        "director_engine": story.get("director_engine", "curated-fallback"),
        "persuasion_angle": story.get("persuasion_angle", ""),
        "date_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "topic": story["topic"],
        "audience": story["audience"],
        "voice_gender": voice_gender,
        "tts_engine": tts_info["tts_engine"],
        "tts_voice": tts_info["tts_voice"],
        "tts_error": tts_info["tts_error"],
        "sync_engine": sync_engine,
        "music_bed": score_path.name,
        "worlds_used": [s["world"] for s in cartoon_scenes],
        "duration": total_dur,
        "poster_at": poster_at,
        "twist_silence_drop": [drop_s, drop_e],
        "scenes_timing": [{"idx": s["idx"], "start": s["start"], "end": s["end"], "type": s["overlay_type"], "world": s["world"]} for s in cartoon_scenes],
        "transcribed_preview": preview,
    }
    (BUILD_DIR / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    if not args.render_only:
        history["posted"].append({
            "date": meta["date_utc"],
            "topic": story["topic"],
            "audience": story["audience"],
            "voice_gender": voice_gender,
            "music_bed": score_path.name,
            "engine_version": "v7-bean-head-dubbing",
            "tts_engine": tts_info["tts_engine"],
            "tts_voice": tts_info["tts_voice"],
        })
        save_history(history)
    print(f"Animação 2D Bean-Head v7 gerada com sucesso: {final_path}")


if __name__ == "__main__":
    main()

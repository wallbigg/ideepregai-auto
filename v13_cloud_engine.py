#!/usr/bin/env python3
"""
Codigo Zero V13.5 — Motor Cloud + Local 100% Bean-Stickman Cinema (Instagram Reels 3x/dia + YouTube Shorts)
- 100% Personagens Oficiais do Perfil (protag_m, ex_f, brain de assets/bean_stage.js)
- ZERO pessoas reais, ZERO 3D, ZERO stickman branco, ZERO texto/faixas na metade superior da tela!
- Roteiros com Neuro-Copywriting e Persuasao de Vendas Etica (Ponte Suspensa + Bucket Brigades +
  Linguagem Sensorial + Future Pacing + CTA de Micro-Compromisso pro Diagnostico Gratis -> Protocolo 14 Dias)
- Dublagem 100% Portugues do Brasil (ZERO Portugal, ZERO cortes de palavra!):
    1) --local-voice (WAV/MP3 local)
    2) Banco de Vozes Studio PT-BR pre-gravado no repo (assets/voices_ptbr/<ep_id>.mp3 — Chatterbox-PT RTX 5060!)
    3) Edge-TTS nativo 100% brasileiro com Direcao Vocal Dinamica por Beat + 5x retry (pt-BR-AntonioNeural / pt-BR-ThalitaMultilingualNeural)
- Alinhamento milissegundo faster-whisper + legendas Montserrat-Black 78px na Safe Zone
- SFX reais (heartbeat, shutter, whoosh, riser, sub_boom) + musica sidechain -14 LUFS + Loop Infinito!
"""
import argparse
import asyncio
import json
import math
import os
import re
import shutil
import subprocess
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
STAGE_HTML = ASSETS / "bean_cinema_v13.html"
FONTS_DIR = ASSETS / "fonts"
SFX_DIR = ASSETS / "sfx"
VOICES_DIR = ASSETS / "voices_ptbr"
MUSIC_PATH = ASSETS / "music" / "cinema_piano.mp3"
BUILD = ROOT / "build"
HISTORY_V13 = ROOT / "v13_history.json"

CYAN_WORDS = {
    "ressonancia", "cerebro", "abstinencia", "quimica", "silencio", "dopamina",
    "loop", "duvida", "madrugada", "manha", "diagnostico", "fissura", "neurociencia",
    "cortisol", "zeigarnik", "escassez", "stories", "visto", "online", "metodo",
    "protocolo", "roteiro", "scripts", "codigo", "zero",
}
GOLD_WORDS = {
    "ex", "esqueceu", "errado", "alivio", "certeza", "validacao", "saudade",
    "celular", "baixo", "quatorze", "sete", "onze", "explode", "paz", "respeito",
    "link", "bio", "poder", "textao", "sessenta", "dispara", "salva", "lembra",
    "migalha", "coroa", "jogo", "vira", "valor", "controle", "silencioso", "gratis",
    "gratuito", "agora", "hoje", "plano", "passo",
}

# Direcao Vocal Dinamica por Beat (quando usa Edge-TTS PT-BR nativo na nuvem — zero voz monotona!)
BEAT_VOCAL_STYLE = [
    ("+10%", "+3Hz", "+6%"),   # 0: Hook urgente
    ("+6%", "+1Hz", "+2%"),    # 1: Quebra de crenca / dor
    ("+8%", "+2Hz", "+4%"),    # 2: Escada do sim / gatilho mental
    ("+9%", "+3Hz", "+5%"),    # 3: Mecanismo unico / bucket brigade
    ("+8%", "+5Hz", "+8%"),    # 4: A Virada (Gear Shift)
    ("+9%", "+4Hz", "+7%"),    # 5: Metodo Protocolo 14 Dias
    ("+10%", "+5Hz", "+9%"),   # 6: Future Pacing / Climax
    ("+9%", "+4Hz", "+8%"),    # 7: CTA Persuasivo + Loop Infinito
]

# 30 roteiros virais PT-BR com Neuro-Copywriting + Persuasao de Vendas (Diagnostico Gratis -> Protocolo Codigo Zero 14 Dias)
CATALOG = [
    {
        "id": "v13_01_dia11",
        "topic": "Por que seu ex volta no Dia 11 do silêncio",
        "yt_title": "Por que seu EX volta no Dia 11 do silêncio #shorts",
        "cta_keyword": "ZERO",
        "beats": [
            {"idx": 0, "text": "Escuta bem! Você acha que o seu ex sumiu porque te esqueceu?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Errado. Nos três primeiros dias ele sente alívio, porque tem certeza absoluta de que você ainda tá na palma da mão.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "E toda vez que o peito aperta às duas da manhã e você manda um oi...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "você entrega a dose exata de validação que mata a saudade antes dela nascer.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Agora presta atenção, porque é aqui que o jogo vira: quatorze dias de método limpo.", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "No dia sete o silêncio destrói a certeza dele. No dia onze a dúvida explode do lado de lá.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Imagina você dormindo em paz, cabeça erguida e com os scripts certos na mão quando ele reaparecer!", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer o passo a passo exato dia por dia? Faz o diagnóstico gratuito no link da bio e entra pro Código Zero... antes de cair nisso de novo:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_02_cerebro_2h",
        "topic": "Por que a saudade ataca às 2h da manhã",
        "yt_title": "Por que a saudade ataca às 2h da manhã (Neurociência) #shorts",
        "cta_keyword": "CONTROLE",
        "beats": [
            {"idx": 0, "text": "Já percebeu por que a saudade quase sempre te ataca às duas da manhã?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Não é amor nem destino. É o seu cérebro em crise real de abstinência química.", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 2, "text": "A neurociência provou: a rejeição ativa o mesmo circuito da falta de dopamina.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 3, "text": "E tentar segurar no improviso faz você mandar um textão e devolver todo o poder pro seu ex.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 4, "text": "Mas existe um protocolo simples pra travar essa recaída em sessenta segundos!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Com um plano estruturado de quatorze dias, a fissura despenca e o respeito por você dispara.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Você para de chorar olhando o teto e volta a mandar na sua própria paz.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer o protocolo completo com o plano antirrecaída? Toca agora no link da bio, faz o teste grátis e lembra sempre:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_03_migalha_3s",
        "topic": "Nunca responda uma migalha do seu ex em 3 segundos",
        "yt_title": "NUNCA responda a migalha do ex em 3 segundos #shorts",
        "cta_keyword": "RESPEITO",
        "beats": [
            {"idx": 0, "text": "Sabe aquele 'oi, tudo bem?' que o seu ex manda do nada depois de sumir?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Aquilo quase nunca é saudade real. É um teste rápido de ego pra ver se você responde correndo.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "Quando o coração dispara e você responde em três segundos...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "ele recebe alívio imediato e some de novo no dia seguinte, deixando você destruído.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Presta atenção: quem tem método nunca cai nessa armadilha de novo!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Quando você sabe exatamente o que responder — ou quando silenciar — a coroa do ego dele cai na hora.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Em quatorze dias o jogo vira e quem precisa provar valor é quem foi embora.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer os scripts prontos de resposta do Código Zero? Faz o diagnóstico gratuito no link da bio agora... e nunca mais esquece:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_04_stories_armadilha",
        "topic": "O erro de postar indireta nos Stories pro ex ver",
        "yt_title": "O erro nos Stories que faz seu EX perder o respeito #shorts",
        "cta_keyword": "ZERO",
        "beats": [
            {"idx": 0, "text": "Você posta um Story e fica atualizando a lista pra ver se o nome do seu ex apareceu?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Cuidado! Toda indireta ou superação forçada entrega de graça que você ainda gira em torno dele.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "A sua ansiedade te convence de que isso vai gerar ciúme...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "mas na psicologia isso só confirma que a sua porta continua escancarada.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Agora olha o que acontece quando você aplica o Protocolo Código Zero por quatorze dias!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Você some do radar sem drama e reconstrói sua postura com um plano diário claro.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Sem pistas sobre a sua vida, a indiferença dele vira curiosidade obsessiva.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Descubra em dois minutos em qual fase o seu ex está hoje — toca no link azul da bio e pega o método antes de errar de novo:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_05_textao_encerramento",
        "topic": "Por que mandar textão de encerramento zera seu valor",
        "yt_title": "Por que mandar TEXTÃO de despedida destrói seu valor #shorts",
        "cta_keyword": "SILENCIO",
        "beats": [
            {"idx": 0, "text": "Pensando em mandar aquele textão bonito de despedida pra encerrar o ciclo?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Para agora! Você acha que parece maturidade, mas o cérebro do seu ex lê desespero puro.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "A sua mente em pânico só quer uma última reação pra acalmar o aperto no peito...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "e cada linha longa que você envia alimenta o ego de quem escolheu ir embora.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Apaga esse rascunho agora! A resposta mais forte que existe é o silêncio estratégico.", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Sem briga e sem implorar, você ativa o Efeito Zeigarnik e deixa a história em aberto na mente dele.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Em duas semanas de método limpo, é você quem dorme leve enquanto a dúvida muda de lado.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer o guia completo de quatorze dias pra não recair no improviso? Toca no link da bio, faz o diagnóstico grátis e lembra:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_06_vamos_ser_amigos",
        "topic": "A armadilha real do 'vamos continuar amigos'",
        "yt_title": "O que 'vamos ser amigos' realmente significa (Psicologia) #shorts",
        "cta_keyword": "VALOR",
        "beats": [
            {"idx": 0, "text": "Seu ex terminou e soltou aquela frase clássica: não quero perder sua amizade?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Acorda! Na psicologia emocional, isso quase sempre significa uma coisa: te prender no banco de reserva.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "Ele ganha a liberdade de solteiro enquanto o seu peito sangra esperando migalha...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "e aceitar amizade amando é entregar conforto de graça pra quem não te escolheu.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Mas presta atenção agora, porque é aqui que você recupera todo o seu respeito!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Com o posicionamento certo do Código Zero, você recusa o prêmio de consolação sem briga e sem drama.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Só quem sente a perda real de verdade consegue enxergar o tamanho do seu valor.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer a frase exata pra responder e o plano completo de quatorze dias? Faz o diagnóstico gratuito no link da bio agora... e nunca mais aceite isso:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_07_curtida_madrugada",
        "topic": "Por que o ex curte foto antiga sua de madrugada",
        "yt_title": "Por que seu EX curte foto antiga sua de madrugada #shorts",
        "cta_keyword": "ZERO",
        "beats": [
            {"idx": 0, "text": "O seu ex sumiu há semanas e de repente curtiu uma foto antiga sua à uma da manhã?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Não se engana! Curtida de madrugada não é pedido de volta — é isca de baixo esforço.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "Ele joga o anzol pra testar se o seu coração ainda acelera e se você chama primeiro...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "porque atenção grátis mantém o controle na mão dele sem compromisso nenhum.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "E olha como o Protocolo Código Zero vira esse jogo sem você mover um dedo!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Você não reage, não curte de volta e segue o plano diário com a mente blindada.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Quando a isca falha, o ego despenca — e quem quer de verdade precisa vir falar direito.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer descobrir agora a fase exata do seu ex e pegar o protocolo de quatorze dias? Toca no link da bio pro diagnóstico grátis... e lembra disso:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_08_efeito_zeigarnik",
        "topic": "O Efeito Zeigarnik: por que o silêncio vicia a mente do ex",
        "yt_title": "Efeito Zeigarnik: por que o silêncio vicia a mente do EX #shorts",
        "cta_keyword": "SILENCIO",
        "beats": [
            {"idx": 0, "text": "Você sabe por que o silêncio dói mais na mente do seu ex do que qualquer discussão?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Enquanto você briga, cobra explicação ou chora, ele se sente o centro absoluto da sua vida.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "Mas existe uma brecha na neurociência chamada Efeito Zeigarnik...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "o cérebro humano fica obcecado por tudo que termina sem briga e sem fechamento emocional.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "É exatamente esse gatilho que nós estruturamos dia por dia no Protocolo Código Zero!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Quando você aceita o término com calma e desaparece em paz, vira a única pergunta na cabeça dele.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Em quatorze dias, a certeza vira dúvida, o respeito renasce e você retoma o controle da sua vida.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer aplicar esse método passo a passo sem improvisar? Faz o diagnóstico gratuito no link azul da bio agora... e nunca esquece:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_09_recaida_dia9",
        "topic": "Por que quase todo mundo quebra o Contato Zero no Dia 9",
        "yt_title": "Por que 80% quebram o Contato Zero no Dia 9 #shorts",
        "cta_keyword": "DIA14",
        "beats": [
            {"idx": 0, "text": "Você aguenta firme uma semana inteira e no dia nove quase surta pra mandar mensagem?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Isso não é fraqueza sua! É o pico biológico de cortisol quando o cérebro percebe que o corte é real.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 2, "text": "Aí a sua mente inventa qualquer desculpa boba pra abrir o chat só uma vez...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "e ceder no improviso devolve toda a vantagem pro seu ex bem na hora que ele ia sentir falta!", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 4, "text": "É por isso que tentar sozinho falha — e quem segue um protocolo atravessa a tempestade!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Depois do dia dez, a neblina limpa, o peito alivia e você volta a dormir em paz.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "E é exatamente quando você se escolhe de verdade que a notificação aparece na tela.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Não enfrente o dia nove no escuro! Toca no link da bio, faz o diagnóstico grátis e pega o plano do Código Zero... antes da próxima crise:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_10_stalkear_perfil",
        "topic": "O que acontece no seu cérebro quando você stalkeia seu ex",
        "yt_title": "O que STALKEAR seu ex faz no seu cérebro #shorts",
        "cta_keyword": "PAZ",
        "beats": [
            {"idx": 0, "text": "Você jura que só vai dar uma olhadinha rápida no perfil do seu ex antes de dormir?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Cada vez que você abre aquela foto, seu cérebro reinicia a dor do zero como se o término fosse hoje.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 2, "text": "É igual abrir uma ferida toda noite esperando que ela cicatrize sozinha...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "enquanto você perde o sono vigiando, quem foi embora segue dormindo tranquilo.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 4, "text": "Chega de sofrer de graça! Hoje é o dia de cortar esse ciclo pela raiz.", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Com o plano antirrecaída de quatorze dias, sua dopamina equilibra e sua autoestima volta inteira.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Imagina você daqui a duas semanas: leve, confiante e com o magnetismo natural lá no alto!", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer o passo a passo completo do Código Zero pra virar essa chave? Faz o diagnóstico gratuito no link da bio agora... e não cai mais nisso:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_11_silencio_alto_valor",
        "topic": "Por que o silêncio é o único sinal de alto valor após um término",
        "yt_title": "Por que o SILÊNCIO é o único sinal de alto valor #shorts",
        "cta_keyword": "VALOR",
        "beats": [
            {"idx": 0, "text": "Quer saber o que separa quem é esquecido de quem vira inesquecível depois do término?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Quem implora mostra que aceita qualquer resto — e o cérebro humano nunca valoriza o que sobra.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "A dor grita pra você tentar provar seu valor falando mais alto...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "mas pela lei da escassez, quanto mais você corre atrás, mais o outro recua.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Presta atenção nisso: pessoas de alto valor não convencem ninguém a ficar!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Elas seguem um método firme: retiram a presença em silêncio e reconstroem a própria rotina.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "É esse contraste brutal que faz o seu ex enxergar o tamanho do que perdeu.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer o protocolo completo de quatorze dias pra retomar seu valor hoje? Toca no link da bio pro diagnóstico grátis... e lembra sempre:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_12_desculpa_objeto",
        "topic": "Quando o ex inventa desculpa boba pra mandar mensagem",
        "yt_title": "Quando seu EX inventa desculpa boba pra te chamar #shorts",
        "cta_keyword": "SCRIPT",
        "beats": [
            {"idx": 0, "text": "Depois de dias calado, seu ex mandou mensagem perguntando de um objeto bobo que ficou com você?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Ele não tá ligando pro objeto! Ele tá medindo a temperatura pra ver se você ainda tá rendido.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "Se a ansiedade falar mais alto e você puxar assunto longo perguntando como ele tá...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "você entrega segurança de graça e zera toda a curiosidade que construiu no silêncio.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Agora guarda a regra de ouro do Código Zero pra responder sem perder poder!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Resposta curta, educada e você encerra a conversa primeiro — sem frieza infantil e sem carência.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "É nessa postura calma que o cérebro dele trava e percebe que o controle mudou de mãos.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer todos os scripts prontos de resposta pro WhatsApp no Protocolo 14 Dias? Toca no link da bio, faz o teste grátis e nunca mais erre nisso:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_13_ex_novo_alguem",
        "topic": "Quando o ex aparece com outra pessoa em menos de 1 mês",
        "yt_title": "Por que seu EX assume outra pessoa em 2 semanas (Psicologia) #shorts",
        "cta_keyword": "CONTROLE",
        "beats": [
            {"idx": 0, "text": "Seu ex terminou agora pouco e já tá postando foto sorrindo com outra pessoa?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Respira fundo! Na psicologia isso quase nunca é amor real — é relacionamento rebote pra fugir do vazio.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "Quando o desespero bate e você manda mensagem cobrando explicação...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "você valida a fuga emocional dele e prova que ele ainda manda no seu humor.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Quer virar o tabuleiro inteiro? Aplica o silêncio absoluto do Protocolo Código Zero!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Sem bloqueio dramático, sem indireta e sem assistir um único Story do casal.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Quando a novidade do rebote esfria, a comparação bate forte — e é na sua paz que ele pensa.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Não enfrente isso no improviso! Faz o diagnóstico gratuito no link da bio e entra pro método de quatorze dias... antes de cometer esse erro:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_14_ex_bloqueou_voce",
        "topic": "Por que o ex te bloqueia do nada quando você fica em silêncio",
        "yt_title": "Por que seu EX te bloqueou mesmo você sem mandar nada #shorts",
        "cta_keyword": "ZERO",
        "beats": [
            {"idx": 0, "text": "Você não mandou uma única mensagem e do nada descobriu que o seu ex te bloqueou?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Calma! A maioria entra em pânico achando que acabou de vez, mas bloqueio súbito não é indiferença.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "Quem realmente não sente nada nem lembra de abrir seu perfil pra apertar bloquear...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "ele bloqueia porque perdeu o controle com o seu silêncio e tenta provocar uma reação sua.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "O erro fatal agora seria criar conta fake ou mandar recado por amigo!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "No Protocolo Código Zero você aceita o bloqueio com calma inabalável e foca na sua evolução.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Quando ele vê que o golpe não te tirou do eixo, a curiosidade explode do outro lado.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Descubra exatamente o que fazer em cada fase do bloqueio — toca no link da bio, faz o diagnóstico grátis e lembra sempre:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_15_visto_por_ultimo",
        "topic": "Por que ficar vigiando o 'online' destrói sua paz mental",
        "yt_title": "O veneno invisível de vigiar o 'online' do seu EX #shorts",
        "cta_keyword": "PAZ",
        "beats": [
            {"idx": 0, "text": "Quantas vezes hoje você abriu a conversa do seu ex só pra olhar o 'online'?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Cada olhada dessas dispara um pico real de cortisol que destrói a sua paz o dia inteiro.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 2, "text": "Em segundos sua mente cria filmes inteiros de com quem ele tá falando...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "e você vira refém de uma tela que só alimenta a sua ansiedade.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 4, "text": "Faz o corte hoje mesmo: arquiva o chat, desativa o visto e siga um método de verdade!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Em setenta e duas horas dentro do Protocolo Código Zero, o ruído mental cai pela metade.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Você volta a respirar leve, recupera sua postura e quebra o vício emocional pela raiz.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer o passo a passo de quatorze dias pra recuperar sua mente? Faz o diagnóstico gratuito no link azul da bio... e lembra disso:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_16_domingo_noite",
        "topic": "Por que o domingo à noite é o horário mais perigoso após o término",
        "yt_title": "Por que DOMINGO à noite quase todo mundo recai no EX #shorts",
        "cta_keyword": "CONTROLE",
        "beats": [
            {"idx": 0, "text": "Você segura firme a semana inteira e no domingo à noite quase manda mensagem pro seu ex?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Não é coincidência! No domingo o silêncio aumenta e a dopamina da rotina despenca de uma vez.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 2, "text": "O cérebro em abstinência grita por alívio rápido e empurra o seu dedo pro WhatsApp...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "e uma única mensagem carente no domingo apaga dez dias inteiros de postura firme.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 4, "text": "Presta atenção: quem tem um roteiro pronto blinda o domingo antes da noite cair!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "No Protocolo Código Zero você tem o checklist exato pra vencer essas três horas críticas em paz.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Na segunda-feira de manhã você acorda forte, orgulhoso e com o respeito intacto.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Pega o plano de quatorze dias antes do próximo domingo! Toca no link da bio, faz o diagnóstico grátis e não cai mais nisso:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_17_ex_pede_tempo",
        "topic": "O que realmente significa quando o ex diz 'preciso de um tempo'",
        "yt_title": "A verdade brutal por trás do 'preciso de um tempo' #shorts",
        "cta_keyword": "RESPEITO",
        "beats": [
            {"idx": 0, "text": "Escutou aquela frase famosa: eu gosto de você, mas preciso de um tempo pra pensar?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Tradução direta da psicologia: ele quer testar a vida sem você sabendo que você espera na porta.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "Se você corre atrás implorando pra não dar tempo e promete mudar tudo...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "você destrói a atração na hora e empurra a pessoa ainda mais pra longe.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Quer a única resposta que devolve todo o seu valor em dez segundos? Dê todo o tempo do mundo!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Responda com calma, retire a sua presença e ative o Protocolo Código Zero no mesmo dia.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Quando o tempo vira perda real, a dúvida vira medo sincero de te perder pra sempre.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer a resposta pronta e o plano completo de quatorze dias? Faz o diagnóstico gratuito no link da bio agora... e lembra disso:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_18_sonhar_com_ex",
        "topic": "Por que você sonha com seu ex bem quando começa a melhorar",
        "yt_title": "Por que você sonha com seu EX justo quando tá melhorando #shorts",
        "cta_keyword": "PAZ",
        "beats": [
            {"idx": 0, "text": "Você passa dias bem e de repente acorda destruído porque sonhou com o seu ex?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Isso não é sinal do universo pra mandar mensagem! É o seu cérebro arquivando memórias antigas.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 2, "text": "Durante o sono, a mente limpa conexões que pararam de receber estímulo durante o dia...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "mas se você acorda e corre pro perfil dele, você reativa toda a abstinência de novo.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 4, "text": "Entende o recado certo: sonhar com o ex é prova de que a desintoxicação tá funcionando!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Levanta, segue o seu ritual da manhã e não transforma um sonho em recaída.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Cada manhã que você vence dentro do método, a sua mente fica mais livre e poderosa.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer o mapa completo dos quatorze dias no Protocolo Código Zero? Toca no link azul da bio, faz o teste grátis e lembra sempre:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_19_status_indireta",
        "topic": "Por que mandar música triste no Status afasta seu ex",
        "yt_title": "Por que postar música triste no Status afasta seu EX #shorts",
        "cta_keyword": "VALOR",
        "beats": [
            {"idx": 0, "text": "Já postou uma frase triste ou música de saudade torcendo pro seu ex sentir culpa?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Sinto te dizer: na prática, isso produz exatamente o efeito contrário do que você quer.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "Em vez de saudade, dor exposta gera culpa pesada e vontade de fugir ainda mais rápido...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "além de confirmar pro ego dele que você continua parado esperando no mesmo lugar.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Corta todas as indiretas hoje! Dignidade silenciosa chama dez vezes mais atenção.", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Quando você segue o Protocolo Código Zero, sua postura calma fala muito mais alto que qualquer Status.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "É quando ele vê que você não precisa implorar atenção que o jogo vira inteiro.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Faz o diagnóstico gratuito de dois minutos no link da bio e entra pro plano de quatorze dias... antes de cair nisso de novo:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_20_ex_olhando_stories",
        "topic": "O que significa quando o ex vê todos os seus Stories sem falar nada",
        "yt_title": "Seu EX vê todos os Stories mas não fala nada? Veja por quê #shorts",
        "cta_keyword": "ZERO",
        "beats": [
            {"idx": 0, "text": "O seu ex não te manda um oi, mas é sempre um dos primeiros a ver seus Stories?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Ele tá te assistindo da arquibancada pra checar se você ainda sofre ou já seguiu em frente.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "Se você vê o nome dele lá e corre pra mandar mensagem ou postar mais dez Stories...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "você entrega o controle de bandeja e mata o mistério no mesmo segundo.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Quer o movimento de mestre do Código Zero? Não bloqueia, não chama e fecha a vitrine!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Visualização de Story não é atitude — atitude é mandar mensagem de verdade.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Quando ele perde o acesso fácil à sua vida, o seu silêncio obriga ele a se mexer.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Descubra o que cada sinal do seu ex significa no diagnóstico grátis do link da bio... e pega o protocolo completo hoje:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_21_culpa_pos_termino",
        "topic": "Por que se culpar por tudo impede você de superar",
        "yt_title": "O erro de assumir 100% da culpa depois do término #shorts",
        "cta_keyword": "PAZ",
        "beats": [
            {"idx": 0, "text": "Você fica repassando cada conversa antiga pensando no que poderia ter feito diferente?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "O cérebro odeia perder o controle — então ele inventa que a culpa foi toda sua só pra tentar consertar.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 2, "text": "Nesse loop de culpa você idealiza quem foi embora e esquece todas as vezes que se diminuiu...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "e quanto mais você pede desculpa pelo que não fez, menos respeito recebe de volta.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 4, "text": "Para de carregar sozinho um relacionamento que era de duas pessoas!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Em quatorze dias de Protocolo Código Zero, a neblina emocional sai e você volta a enxergar claro.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Quando você sai do papel de culpado, sua força e seu respeito próprio voltam inteiros.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Comece sua virada hoje: toca no link da bio, faz o diagnóstico gratuito e pega o plano de quatorze dias... e nunca mais esquece:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_22_mensagem_apagada",
        "topic": "O que fazer quando o ex manda mensagem e apaga antes de você ler",
        "yt_title": "Seu EX mandou mensagem e apagou? NUNCA faça isso #shorts",
        "cta_keyword": "SCRIPT",
        "beats": [
            {"idx": 0, "text": "Apareceu a notificação do seu ex e quando você abriu estava escrito 'mensagem apagada'?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Segura a mão! A sua ansiedade vai gritar pra você perguntar na hora o que ele escreveu.", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 2, "text": "Muitas vezes isso é um teste cirúrgico pra ver se você ainda vigia o celular o dia todo...", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 3, "text": "e perguntar 'o que você apagou?' entrega toda a sua carência de graça.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "A regra de ouro do Código Zero: ignore cem por cento como se nunca tivesse chegado nada!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Quem tem algo sério pra dizer de verdade tem coragem de deixar escrito na tela.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "O seu silêncio depois de uma mensagem apagada deixa a mente dele em curto-circuito.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer o guia completo com todos os testes que o ex faz e como reagir? Toca no link da bio pro diagnóstico grátis... e lembra sempre:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_23_aniversario_ex",
        "topic": "Devo dar parabéns pro meu ex durante o Contato Zero?",
        "yt_title": "Devo dar PARABÉNS pro meu EX no Contato Zero? #shorts",
        "cta_keyword": "SILENCIO",
        "beats": [
            {"idx": 0, "text": "O aniversário do seu ex tá chegando e você tá em dúvida se manda parabéns ou fica calado?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Escuta a verdade: ele já tem certeza absoluta de que sua mensagem vai chegar antes do meio-dia.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "O seu cérebro inventa que é falta de educação não mandar nada...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "mas dar parabéns pra quem escolheu sair da sua vida só alimenta o ego dele.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Falta de educação não é respeitar o término que a outra pessoa pediu!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Quando o dia acaba e a sua mensagem é a única que não chegou, o silêncio grita mais alto.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "É nessa noite que a ficha cai de verdade e a ausência dói pela primeira vez.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer saber exatamente como agir em datas difíceis sem perder o controle? Faz o diagnóstico grátis no link da bio e entra pro Código Zero:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_24_ciclo_dopamina",
        "topic": "Por que relacionamentos instáveis viciam mais que os saudáveis",
        "yt_title": "Por que quem te trata mal vicia seu cérebro (Dopamina) #shorts",
        "cta_keyword": "CONTROLE",
        "beats": [
            {"idx": 0, "text": "Já se perguntou por que você sofre mais por quem te dava migalha do que por quem te tratava bem?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Na neurociência isso se chama reforço intermitente — o mesmo mecanismo que vicia em caça-níquel.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 2, "text": "Um dia frio, outro dia carinhoso: a incerteza dispara picos absurdos de dopamina...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "você confunde ansiedade extrema com paixão profunda e fica preso nesse ciclo.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 4, "text": "Só existe uma saída química real: cortar o estímulo com método por quatorze dias seguidos!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Sem migalha, sem recaída na madrugada e com um plano diário que desliga a fissura.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Quando o cérebro limpa a abstinência, você enxerga que não era amor — era vício.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer quebrar esse ciclo de vez com o Protocolo Código Zero? Toca no link da bio, faz o diagnóstico gratuito agora... e lembra sempre:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_25_ex_arrependido_sinais",
        "topic": "3 sinais silenciosos de que o seu ex já começou a se arrepender",
        "yt_title": "3 sinais silenciosos de que seu EX já se arrependeu #shorts",
        "cta_keyword": "ZERO",
        "beats": [
            {"idx": 0, "text": "Quer saber os três sinais silenciosos de que o seu ex já começou a se arrepender?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Primeiro: ele volta a rondar suas redes ou perguntar da sua vida pra amigos em comum.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "Segundo: manda mensagens vagas testando se o seu tom ainda é carente...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "terceiro — e mais forte: passa a postar pra provocar reação depois de dias sumido.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Mas atenção! É nessa hora que a maioria se emociona e estraga tudo no improviso!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Quem segue o Protocolo Código Zero mantém a postura firme e não corre pro abraço na primeira isca.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Quem sente medo real de te perder para de jogar isca e vem falar olho no olho.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Descubra em dois minutos a fase exata do seu ex e pegue os scripts prontos no link da bio... e lembra disso:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_26_primeiras_72h",
        "topic": "O que fazer nas primeiras 72 horas depois do término",
        "yt_title": "As primeiras 72 HORAS após o término definem tudo #shorts",
        "cta_keyword": "DIA14",
        "beats": [
            {"idx": 0, "text": "Acabou de passar por um término? As próximas setenta e duas horas definem como ele vai lembrar de você!", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Noventa por cento das pessoas choram, imploram e mandam dez áudios tentando convencer.", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 2, "text": "Mas na hora da decisão, o cérebro do outro só quer fugir da pressão emocional...", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 3, "text": "então cada súplica só convence ainda mais de que ir embora foi a escolha certa.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Faz o que quase ninguém tem coragem: respira fundo, aceita e ativa o Código Zero hoje!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Sem briga, sem xingamento e sem última conversa desesperada de madrugada.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Essa calma inesperada quebra o roteiro na mente dele e blinda o seu respeito inteiro.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Não passe pelas próximas horas no escuro! Toca no link da bio, faz o diagnóstico gratuito e pega o protocolo completo:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_27_nao_mendigar_atencao",
        "topic": "Por que implorar o mínimo destrói a atração",
        "yt_title": "Por que implorar o mínimo destrói a atração #shorts",
        "cta_keyword": "RESPEITO",
        "beats": [
            {"idx": 0, "text": "Você já teve que explicar pra quem ama como você gostaria de ser tratado com o mínimo de respeito?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Guarda essa verdade: ninguém esquece de responder alguém que tem medo real de perder.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 2, "text": "Quando você cobra atenção toda semana e continua aceitando frieza...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "o cérebro do outro aprende que pode entregar cada vez menos sem consequência nenhuma.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Para de cobrar com palavras! Comece a responder com a retirada calma da sua presença.", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "No Protocolo Código Zero você aprende a impor limite em silêncio sem brigar nem se humilhar.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Ou a pessoa acorda e sobe de nível, ou você se liberta pra viver o que realmente merece.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Decidiu se escolher hoje? Toca no link da bio pro diagnóstico gratuito e entra pro Código Zero... e lembra sempre disso:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_28_fotos_antigas",
        "topic": "Por que olhar fotos antigas sabota sua cura em segundos",
        "yt_title": "O erro de abrir a galeria antiga às 23h #shorts",
        "cta_keyword": "PAZ",
        "beats": [
            {"idx": 0, "text": "Você tava tendo um dia ótimo até abrir a galeria às onze da noite e ver uma foto do seu ex?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "A foto só mostra o melhor segundo da história e apaga todas as noites em que você chorou sozinho.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 2, "text": "Em cinco segundos o cérebro cai na nostalgia falsa e empurra você pro WhatsApp...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "devolvendo toda a dor por uma versão idealizada que nem existe mais.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 4, "text": "Você não precisa apagar num surto — só precisa blindar o seu ambiente hoje!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "No passo um do Protocolo Código Zero você limpa os gatilhos visuais e desarma a recaída.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "Sem gatilho toda noite, a sua paz emocional volta muito mais rápido do que você imagina.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer o plano estruturado de quatorze dias pra recuperar sua paz? Faz o diagnóstico grátis no link da bio... e não cai mais nisso:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_29_ex_frio_mensagens",
        "topic": "Quando o ex responde seco e monossilábico no WhatsApp",
        "yt_title": "Seu EX responde seco com 'ok' e 'uhum'? Faça isso #shorts",
        "cta_keyword": "SCRIPT",
        "beats": [
            {"idx": 0, "text": "Você mandou uma mensagem animada e o seu ex respondeu seco com um simples 'tá bom'?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "O pior erro nessa hora é mandar mais três mensagens tentando puxar assunto e salvar o clima.", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 2, "text": "Resposta fria é sinal claro de desequilíbrio: você tá investindo muito onde não há retorno...", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 3, "text": "e insistir só aumenta o tédio e infla o ego de quem tá do outro lado.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 4, "text": "Espelha a energia e encerra ali mesmo! Curte a mensagem ou simplesmente não responde.", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Guarda o celular e aplica o silêncio calmo do Protocolo Código Zero pelos próximos dias.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "É quando você para de carregar a conversa nas costas que o outro sente o peso da sua falta.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "Quer saber exatamente o que responder em cada mensagem fria? Toca no link da bio, faz o diagnóstico grátis e lembra sempre:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
    {
        "id": "v13_30_dia14_virada",
        "topic": "O que muda na sua mente quando você completa 14 dias limpos",
        "yt_title": "O que acontece no DIA 14 do Código Zero (A Virada) #shorts",
        "cta_keyword": "DIA14",
        "beats": [
            {"idx": 0, "text": "Já imaginou acordar de manhã e perceber que o nome do seu ex não foi o seu primeiro pensamento?", "scene": "ecu_eyes_night", "sfx": "heartbeat"},
            {"idx": 1, "text": "Nos primeiros dias parece impossível — o corpo pede uma mensagem como quem pede ar.", "scene": "neuro_slot_trap", "sfx": "whoosh"},
            {"idx": 2, "text": "Mas cada vez que você vence a vontade às duas da manhã com método em vez de improviso...", "scene": "pov_phone_brain", "sfx": "shutter"},
            {"idx": 3, "text": "o seu cérebro desliga o circuito da carência e reconstrói a sua autoconfiança.", "scene": "ex_crown_ego", "sfx": "whoosh"},
            {"idx": 4, "text": "No dia quatorze do Protocolo Código Zero, você não implora mais por ninguém!", "scene": "chain_snap_hero", "sfx": "gear_boom"},
            {"idx": 5, "text": "Você volta a dormir em paz, focar na própria vida e escolher quem merece ficar perto.", "scene": "split_day7", "sfx": "whoosh"},
            {"idx": 6, "text": "E ironicamente é exatamente nessa sua versão forte e inabalável que todo ex tenta voltar.", "scene": "crown_fly_ex_shock", "sfx": "shutter"},
            {"idx": 7, "text": "A escolha hoje é sua: continuar nessa dor ou virar a chave em quatorze dias. Toca agora no link azul da bio pro diagnóstico grátis... e lembra:", "scene": "golden_loop_cta", "sfx": "whoosh"},
        ],
    },
]


def norm_tok(w: str) -> str:
    s = unicodedata.normalize("NFKD", w.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9]", "", s)
    if s in {"es", "eis", "ex"}:
        return "ex"
    return s


def soft_pad_trim(wav: np.ndarray, sr: int, thresh_db: float = -54.0, pad_ms: int = 175) -> np.ndarray:
    """NUNCA corta inicio/fim de palavras: threshold -54dB + 175ms padding + fade suave 15ms."""
    if wav.ndim > 1:
        wav = wav.mean(axis=1)
    wav = wav.astype(np.float32)
    peak = float(np.max(np.abs(wav))) + 1e-8
    thr = peak * (10.0 ** (thresh_db / 20.0))
    idx = np.where(np.abs(wav) > thr)[0]
    if len(idx) == 0:
        return wav
    pad = int(sr * pad_ms / 1000.0)
    s = max(0, int(idx[0]) - pad)
    e = min(len(wav), int(idx[-1]) + pad)
    out = wav[s:e].copy()
    f = min(int(sr * 0.015), len(out) // 4)
    if f > 1:
        out[:f] *= np.linspace(0.0, 1.0, f, dtype=np.float32)
        out[-f:] *= np.linspace(1.0, 0.0, f, dtype=np.float32)
    return out


def load_history() -> dict:
    if HISTORY_V13.exists():
        try:
            d = json.loads(HISTORY_V13.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                d.setdefault("used_ids", [])
                d.setdefault("runs", [])
                return d
        except Exception:
            pass
    return {"used_ids": [], "runs": []}


def pick_episode(ep_id: str | None) -> dict:
    if ep_id:
        for item in CATALOG:
            if item["id"] == ep_id:
                return item
    hist = load_history()
    used = set(hist.get("used_ids") or [])
    for item in CATALOG:
        if item["id"] not in used:
            return item
    idx = len(hist.get("runs") or []) % len(CATALOG)
    return CATALOG[idx]


def decode_audio_to_24k_mono(src_path: Path, out_wav: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(src_path), "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav)],
        check=True,
    )


def synthesize_voice_ptbr(ep: dict, out_wav: Path, local_voice: str = "") -> str:
    """
    Narracao 100% PORTUGUES DO BRASIL (ZERO Portugal, ZERO cortes de palavra!):
    1) --local-voice explicito
    2) Banco Studio pre-gravado Chatterbox-PT RTX 5060 (assets/voices_ptbr/<ep_id>.mp3)
    3) Edge-TTS nativo PT-BR com Direcao Vocal Dinamica por Beat + 5x retry (AntonioNeural -> ThalitaMultilingualNeural)
    """
    # 1) Override local explicito
    if local_voice and Path(local_voice).exists():
        tmp = BUILD / "local_decoded.wav"
        decode_audio_to_24k_mono(Path(local_voice), tmp)
        data, sr = sf.read(str(tmp), dtype="float32")
        sf.write(str(out_wav), soft_pad_trim(data, sr), sr)
        return f"local:{Path(local_voice).name}"

    # 2) Banco Studio PT-BR pre-gravado (Chatterbox-PT calibrado, 100% Brasil com emocao real!)
    for ext in (".mp3", ".wav"):
        studio_voice = VOICES_DIR / f"{ep['id']}{ext}"
        if studio_voice.exists() and studio_voice.stat().st_size > 16000:
            tmp = BUILD / "studio_ptbr_decoded.wav"
            decode_audio_to_24k_mono(studio_voice, tmp)
            data, sr = sf.read(str(tmp), dtype="float32")
            clean = soft_pad_trim(data, sr)
            sf.write(str(out_wav), clean, sr)
            print(f"[TTS] Studio Chatterbox-PT Brasil ({studio_voice.name}) OK: {len(clean)/sr:.2f}s", flush=True)
            return f"studio-chatterbox-ptbr:{studio_voice.name}"

    # 3) Edge-TTS 100% nativo PT-BR com Direcao Vocal Dinamica por Beat + 5x retry (ZERO risco de Portugal!)
    import edge_tts

    for voice_name in ("pt-BR-AntonioNeural", "pt-BR-ThalitaMultilingualNeural", "pt-BR-FranciscaNeural"):
        try:
            parts = []
            sr_out = 24000
            for bi, beat in enumerate(ep["beats"]):
                rate, pitch, vol = BEAT_VOCAL_STYLE[min(bi, len(BEAT_VOCAL_STYLE) - 1)]
                tmp_mp3 = BUILD / f"edge_b{bi}.mp3"
                tmp_wav = BUILD / f"edge_b{bi}.wav"
                ok = False
                last_err = None
                for attempt in range(5):
                    try:
                        async def _gen(txt=beat["text"], vn=voice_name, rt=rate, pt=pitch, vl=vol, dst=str(tmp_mp3)):
                            comm = edge_tts.Communicate(txt, vn, rate=rt, pitch=pt, volume=vl)
                            await comm.save(dst)
                        asyncio.run(_gen())
                        if tmp_mp3.exists() and tmp_mp3.stat().st_size > 1000:
                            ok = True
                            break
                    except Exception as exc:
                        last_err = exc
                        time.sleep(1.2 * (attempt + 1))
                if not ok:
                    raise RuntimeError(f"Edge-TTS falhou no beat {bi} ({voice_name}): {last_err}")
                decode_audio_to_24k_mono(tmp_mp3, tmp_wav)
                y, sr_out = sf.read(str(tmp_wav), dtype="float32")
                parts.append(soft_pad_trim(y, sr_out, thresh_db=-52.0, pad_ms=85))
                if bi < len(ep["beats"]) - 1:
                    gap = 0.24 if bi == 3 else 0.14  # respiro dramatico antes da virada!
                    parts.append(np.zeros(int(sr_out * gap), dtype=np.float32))
            full = np.concatenate(parts)
            sf.write(str(out_wav), soft_pad_trim(full, sr_out), sr_out)
            print(f"[TTS] Edge-TTS Dinamico PT-BR ({voice_name}) OK: {len(full)/sr_out:.2f}s", flush=True)
            return f"edge-dynamic:{voice_name}"
        except Exception as exc:
            print(f"[TTS] Aviso {voice_name}: {str(exc)[:180]}", flush=True)

    raise RuntimeError("Nenhum motor TTS PT-BR respondeu (verifique rede ou assets/voices_ptbr/).")


def align_script_words(voice_wav: Path, ep: dict, whisper_size: str = "tiny") -> tuple[list[dict], list[dict]]:
    from faster_whisper import WhisperModel
    # Decodifica direto via ffmpeg para float32 16kHz -> contorna bug PyAV av.open(metadata_errors)
    raw_16k = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(voice_wav),
        "-ar", "16000", "-ac", "1", "-f", "f32le", "pipe:1",
    ])
    audio_16k = np.frombuffer(raw_16k, dtype=np.float32).copy()
    wm = WhisperModel(whisper_size, device="cpu", compute_type="int8")
    segs, _ = wm.transcribe(audio_16k, language="pt", word_timestamps=True, vad_filter=False)
    asr = []
    for seg in segs:
        for w in (seg.words or []):
            t = (w.word or "").strip()
            if t:
                asr.append({"word": t, "norm": norm_tok(t), "start": float(w.start), "end": float(w.end)})

    all_script = []
    for b in ep["beats"]:
        for tok in b["text"].split():
            if tok in {"—", "-", "..."}:
                continue
            all_script.append({"word": tok, "norm": norm_tok(tok), "beat": b["idx"]})

    info = sf.info(str(voice_wav))
    dur = info.frames / float(info.samplerate)

    matched = [None] * len(all_script)
    ai = 0
    for si, st in enumerate(all_script):
        best = None
        for look in range(ai, min(len(asr), ai + 6)):
            an, sn = asr[look]["norm"], st["norm"]
            if an == sn or (len(sn) >= 4 and (sn in an or an in sn)):
                best = look
                break
        if best is not None:
            matched[si] = (asr[best]["start"], asr[best]["end"])
            ai = best + 1

    anchors = [(i, m[0], m[1]) for i, m in enumerate(matched) if m is not None]
    words_out = []
    for si, st in enumerate(all_script):
        if matched[si] is not None:
            ws, we = matched[si]
        else:
            prev_a = [a for a in anchors if a[0] < si]
            next_a = [a for a in anchors if a[0] > si]
            p_idx, p_t = (prev_a[-1][0], prev_a[-1][2]) if prev_a else (-1, 0.04)
            n_idx, n_t = (next_a[0][0], next_a[0][1]) if next_a else (len(all_script), dur - 0.04)
            span_n = max(1, n_idx - p_idx)
            ws = p_t + max(0.0, (si - p_idx - 0.5) / span_n) * max(0.05, n_t - p_t)
            we = p_t + min(1.0, (si - p_idx + 0.5) / span_n) * max(0.05, n_t - p_t)
        words_out.append({
            "word": st["word"],
            "start": round(ws, 4),
            "end": round(max(we, ws + 0.07), 4),
            "beat": st["beat"],
        })

    beats_out = []
    for bi, b in enumerate(ep["beats"]):
        bw = [w for w in words_out if w["beat"] == b["idx"]]
        bs = 0.0 if bi == 0 else bw[0]["start"]
        be = dur if bi == len(ep["beats"]) - 1 else [w for w in words_out if w["beat"] == ep["beats"][bi + 1]["idx"]][0]["start"]
        beats_out.append({
            "index": b["idx"],
            "start": round(bs, 4),
            "end": round(max(be, bs + 0.8), 4),
            "duration": round(max(be, bs + 0.8) - bs, 4),
            "caption_text": b["text"],
            "scene": b["scene"],
            "sfx_in": b["sfx"],
        })
    return beats_out, words_out


def fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h, m, s = int(sec // 3600), int((sec % 3600) // 60), int(sec % 60)
    cs = min(99, int(round((sec - int(sec)) * 100)))
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_safe_ass(words: list[dict], out_ass: Path) -> None:
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: IGPop,Montserrat Black,78,&H00F8FAFC,&H005CD1FF,&H00080A10,&H80000000,-1,0,0,0,100,100,-0.4,0,1,7.0,5.5,2,88,128,485,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    chunks, buf = [], []
    for w in words:
        if buf and buf[-1]["beat"] != w["beat"]:
            chunks.append(buf)
            buf = []
        buf.append(w)
        if len(buf) >= 3 or sum(len(x["word"]) for x in buf) >= 15 or (len(buf) >= 2 and w["word"].endswith((".", "!", "?", ":", ",", "…"))):
            chunks.append(buf)
            buf = []
    if buf:
        if chunks and len(buf) == 1 and chunks[-1][-1]["beat"] == buf[0]["beat"] and len(chunks[-1]) < 3:
            chunks[-1].extend(buf)
        else:
            chunks.append(buf)

    lines = [header]
    for ci, ch in enumerate(chunks):
        limit = chunks[ci + 1][0]["start"] if ci + 1 < len(chunks) else ch[-1]["end"] + 0.08
        for wi, active in enumerate(ch):
            ev_s = active["start"]
            ev_e = ch[wi + 1]["start"] if wi + 1 < len(ch) else min(limit, active["end"] + 0.06)
            if ev_e <= ev_s + 0.02:
                ev_e = ev_s + 0.05
            parts = []
            for j, tok in enumerate(ch):
                raw = tok["word"].rstrip(",;:.").upper()
                if tok["word"].endswith("!"):
                    raw += "!"
                elif tok["word"].endswith("?"):
                    raw += "?"
                nw = norm_tok(tok["word"])
                if j == wi:
                    col = r"&H00FFE648&" if nw in CYAN_WORDS else (r"&H0045C4F6&" if nw in GOLD_WORDS else r"&H0055D6FF&")
                    parts.append(r"{\rIGPop\c" + col + r"\fscx96\fscy96\t(0,60,\fscx112\fscy112)\t(60,130,\fscx103\fscy103)}" + raw + r"{\rIGPop}")
                else:
                    parts.append(r"{\c&H00F4F6FA&\alpha&H18&}" + raw + r"{\rIGPop}")
            prefix = r"{\move(520,1452,520,1435,0,70)}" if wi == 0 else r"{\pos(520,1435)}"
            lines.append(f"Dialogue: 0,{fmt_ass_time(ev_s)},{fmt_ass_time(ev_e)},IGPop,,0,0,0,,{prefix}" + " ".join(parts))
    out_ass.write_text("\n".join(lines) + "\n", encoding="utf-8")


def load_sfx_48k(name: str, sr: int = 48000) -> np.ndarray:
    for ext in (".mp3", ".wav"):
        p = SFX_DIR / f"{name}{ext}"
        if p.exists():
            raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(sr), "-f", "f32le", "pipe:1"])
            return np.frombuffer(raw, dtype=np.float32).copy()
    return np.zeros(1024, dtype=np.float32)


def build_master_audio(voice_wav: Path, beats: list[dict], total_dur: float, out_master: Path) -> None:
    sr = 48000
    n = int(math.ceil(total_dur * sr))
    sfx = np.zeros(n, dtype=np.float32)

    def mix_at(sample: np.ndarray, t_sec: float, gain: float):
        s0 = int(round(t_sec * sr))
        if s0 < 0:
            sample = sample[-s0:]
            s0 = 0
        e0 = min(n, s0 + len(sample))
        if e0 > s0:
            sfx[s0:e0] += sample[: e0 - s0] * gain

    hb = load_sfx_48k("heartbeat", sr)
    whoosh = load_sfx_48k("whoosh", sr)
    riser = load_sfx_48k("riser", sr)
    sub_boom = load_sfx_48k("sub_boom", sr)
    shutter = load_sfx_48k("shutter_click", sr)

    gear_time = float(beats[4]["start"]) if len(beats) > 4 else total_dur * 0.5
    t_hb = 0.08
    while t_hb < gear_time - 0.75:
        mix_at(hb, t_hb, 0.12)
        t_hb += 1.15

    for b in beats:
        t = float(b["start"])
        k = b.get("sfx_in", "none")
        if k == "shutter":
            mix_at(shutter, max(0.0, t - 0.04), 0.28)
            mix_at(whoosh, max(0.0, t - 0.12), 0.20)
        elif k == "whoosh":
            mix_at(whoosh, max(0.0, t - 0.10), 0.24)
        elif k == "gear_boom":
            r_len = min(len(riser), int(0.65 * sr))
            mix_at(riser[-r_len:] * np.linspace(0, 1, r_len, dtype=np.float32), max(0.0, t - r_len / sr - 0.04), 0.34)
            mix_at(sub_boom, max(0.0, t - 0.02), 0.60)

    sfx_wav = BUILD / "sfx_v13_cloud.wav"
    sfx = np.tanh(sfx * 1.1) * 0.88
    sf.write(str(sfx_wav), np.stack([sfx, np.roll(sfx, 16)], axis=1), sr)

    m_drop0 = max(0.1, gear_time - 0.22)
    m_drop1 = max(m_drop0 + 0.05, gear_time - 0.02)
    fade_out_start = max(0.06, total_dur - 0.08)

    fc = (
        f"[0:a]aresample=48000,highpass=f=68,"
        f"equalizer=f=165:width_type=o:width=1.3:g=2.0,"
        f"equalizer=f=360:width_type=o:width=1.0:g=-1.5,"
        f"equalizer=f=3100:width_type=o:width=1.2:g=2.2,"
        f"treble=g=1.2:f=9000,"
        f"acompressor=threshold=-18dB:ratio=2.6:attack=8:release=85:makeup=2.8,"
        f"apad=whole_dur={total_dur:.4f},atrim=0:{total_dur:.4f},asplit=2[v_mix][v_sc];"
        f"[1:a]aresample=48000,atrim=0:{total_dur:.4f},"
        f"volume='if(between(t,{m_drop0:.3f},{m_drop1:.3f}),0.02,0.19)':eval=frame,"
        f"afade=t=in:st=0:d=0.06,afade=t=out:st={fade_out_start:.4f}:d=0.07[m_raw];"
        f"[m_raw][v_sc]sidechaincompress=threshold=0.020:ratio=7.5:attack=10:release=180:makeup=1.0[m_duck];"
        f"[2:a]aresample=48000,atrim=0:{total_dur:.4f},volume=0.84[sfx];"
        f"[v_mix][m_duck][sfx]amix=inputs=3:duration=first:normalize=0,"
        f"loudnorm=I=-14:TP=-1.0:LRA=6[outa]"
    )
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(voice_wav),
        "-stream_loop", "-1", "-i", str(MUSIC_PATH),
        "-i", str(sfx_wav),
        "-filter_complex", fc, "-map", "[outa]",
        "-c:a", "pcm_s24le", "-ar", "48000", str(out_master),
    ], check=True)


def extract_voice_envelope(wav_path: Path, fps: int = 30) -> list[float]:
    data, sr = sf.read(str(wav_path), dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)
    hop = max(1, int(sr / fps))
    env = [float(np.sqrt(np.mean(data[i * hop : (i + 1) * hop] ** 2) + 1e-12)) for i in range(int(np.ceil(len(data) / hop)))]
    peak = max(env) if env else 1.0
    return [round(min(1.0, (v / max(peak, 1e-5)) * 1.45), 3) for v in env]


def has_nvenc() -> bool:
    try:
        r = subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=0.1", "-c:v", "h264_nvenc", "-f", "null", "-"],
            capture_output=True, timeout=10,
        )
        return r.returncode == 0
    except Exception:
        return False


def launch_browser(p):
    for kw in ({}, {"channel": "chrome"}, {"channel": "msedge"}):
        try:
            return p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"], **kw)
        except Exception:
            continue
    raise RuntimeError("Nenhum navegador Chromium/Chrome/Edge disponivel.")


def build_sales_caption(ep: dict) -> str:
    kw = ep.get("cta_keyword", "ZERO")
    return (
        f"{ep['topic']} 🧠⚡\n\n"
        f"Tentar superar ou reconquistar no improviso faz 8 em cada 10 pessoas recaírem na madrugada e entregarem o controle pro ex.\n\n"
        f"Por isso criamos o Protocolo Código Zero (14 Dias):\n"
        f"✅ Plano diário antirrecaída (o que fazer quando bater a crise)\n"
        f"✅ Scripts prontos do que responder quando o ex testar seu silêncio\n"
        f"✅ Postura de alto valor pra retomar sua paz e virar o jogo\n\n"
        f"🎯 Comece pelo Diagnóstico Gratuito de 2 min → toque no link azul da bio (@protocolocodigozero) 👇\n\n"
        f"🔖 SALVE este Reel pra ver hoje à noite e comente \"{kw}\" se você decidiu se escolher.\n\n"
        f"#contatozero #neurociencia #mentedoex #psicologia #termino #dependenciaemocional #protocolocodigozero #codigozero #reels"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", default="", help="ID especifico do catalogo (opcional)")
    ap.add_argument("--res", choices=["1080p", "4k"], default="1080p")
    ap.add_argument("--local-voice", default="", help="WAV/MP3 local (ex: Chatterbox-PT GPU)")
    ap.add_argument("--whisper", default="tiny", help="Modelo faster-whisper (tiny/small)")
    ap.add_argument("--align-only", action="store_true", help="Gera apenas beat/word timings JSON")
    ap.add_argument("--reuse-timings", action="store_true", help="Reaproveita beat/word timings ja alinhados em build/")
    args = ap.parse_args()

    t0 = time.time()
    BUILD.mkdir(parents=True, exist_ok=True)
    ep = pick_episode(args.ep or None)
    print(f"[V13.5 Cloud Engine] Episodio: {ep['id']} | {ep['topic']}", flush=True)

    voice_wav = BUILD / "voice_v13_ptbr.wav"
    beats_json = BUILD / "beat_timings_v13.json"
    words_json = BUILD / "word_timings_v13.json"
    if args.reuse_timings and beats_json.exists() and words_json.exists() and voice_wav.exists():
        beats = json.loads(beats_json.read_text(encoding="utf-8"))
        words = json.loads(words_json.read_text(encoding="utf-8"))
        tts_engine = f"local:{Path(args.local_voice).name}" if args.local_voice else "reused"
    else:
        tts_engine = synthesize_voice_ptbr(ep, voice_wav, local_voice=args.local_voice)
        beats, words = align_script_words(voice_wav, ep, whisper_size=args.whisper)
        beats_json.write_text(json.dumps(beats, ensure_ascii=False, indent=2), encoding="utf-8")
        words_json.write_text(json.dumps(words, ensure_ascii=False, indent=2), encoding="utf-8")
        if args.align_only:
            print(f"[ALIGN ONLY OK] {ep['id']} | {beats[-1]['end']:.2f}s | {len(words)} palavras", flush=True)
            return

    from playwright.sync_api import sync_playwright
    total_dur = float(beats[-1]["end"])

    ass_path = BUILD / "captions_v13.ass"
    build_safe_ass(words, ass_path)

    master_audio = BUILD / "audio_master_v13.wav"
    build_master_audio(voice_wav, beats, total_dur, master_audio)

    fps = 30
    total_frames = int(round(total_dur * fps))
    voice_env = extract_voice_envelope(voice_wav, fps=fps)
    raw_mp4 = BUILD / "raw_v13.mp4"

    use_gpu = has_nvenc()
    vcodec_raw = ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "18"] if use_gpu else ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18"]
    proc = subprocess.Popen([
        "ffmpeg", "-y", "-v", "error",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
        *vcodec_raw, "-pix_fmt", "yuv420p", str(raw_mp4),
    ], stdin=subprocess.PIPE)

    with sync_playwright() as p:
        browser = launch_browser(p)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(STAGE_HTML.as_uri(), wait_until="load")
        page.evaluate("(cfg) => window.setConfig(cfg)", {"beats": beats, "totalDur": total_dur, "voiceEnv": voice_env})
        loc = page.locator("#stage")
        for fi in range(total_frames):
            page.evaluate("(t) => window.renderAt(t)", fi / float(fps))
            proc.stdin.write(loc.screenshot(type="jpeg", quality=92))
            if fi % 200 == 0:
                print(f"  [render] {fi}/{total_frames}", flush=True)
        browser.close()

    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("FFmpeg raw encode falhou")

    ass_esc = str(ass_path).replace("\\", "/").replace(":", r"\:")
    fdir_esc = str(FONTS_DIR).replace("\\", "/").replace(":", r"\:")

    # 1) Instagram Reels Master (1080x1920 crisp faststart ~22-30MB)
    ig_mp4 = BUILD / "reel_final.mp4"
    vcodec_ig = (
        ["-c:v", "h264_nvenc", "-preset", "p6", "-profile:v", "high", "-rc", "vbr", "-cq", "20", "-b:v", "7.5M", "-maxrate", "9M"]
        if use_gpu
        else ["-c:v", "libx264", "-preset", "medium", "-profile:v", "high", "-crf", "20", "-maxrate", "8M", "-bufsize", "16M"]
    )
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(raw_mp4), "-i", str(master_audio),
        "-vf", f"ass='{ass_esc}':fontsdir='{fdir_esc}'",
        "-map", "0:v:0", "-map", "1:a:0",
        *vcodec_ig, "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", str(ig_mp4),
    ], check=True)

    # 2) YouTube 4K Master
    yt_mp4 = BUILD / "reel_youtube_4k.mp4"
    if args.res == "4k":
        vcodec_4k = (
            ["-c:v", "h264_nvenc", "-preset", "p6", "-profile:v", "high", "-rc", "vbr", "-cq", "18", "-b:v", "18M", "-maxrate", "24M"]
            if use_gpu
            else ["-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high", "-crf", "19"]
        )
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-i", str(raw_mp4), "-i", str(master_audio),
            "-vf", f"ass='{ass_esc}':fontsdir='{fdir_esc}',scale=2160:3840:flags=lanczos",
            "-map", "0:v:0", "-map", "1:a:0",
            *vcodec_4k, "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", str(yt_mp4),
        ], check=True)
    else:
        shutil.copy2(ig_mp4, yt_mp4)

    # Legenda AIDA persuasiva Instagram (@protocolocodigozero) + meta.json
    ig_caption = build_sales_caption(ep)
    (BUILD / "caption.txt").write_text(ig_caption, encoding="utf-8")
    (BUILD / "caption_tiktok.txt").write_text(ig_caption.replace("@protocolocodigozero", "link da bio"), encoding="utf-8")
    meta = {
        "engine": "v13.5-bean-stickman-sales-ptbr",
        "episode_id": ep["id"],
        "topic": ep["topic"],
        "yt_title": ep["yt_title"],
        "tts_engine": tts_engine,
        "duration_sec": round(total_dur, 2),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    (BUILD / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    hist = load_history()
    if ep["id"] not in hist["used_ids"]:
        hist["used_ids"].append(ep["id"])
    hist["runs"].append({"id": ep["id"], "at": meta["generated_at"], "tts": tts_engine, "dur": meta["duration_sec"]})
    hist["runs"] = hist["runs"][-200:]
    HISTORY_V13.write_text(json.dumps(hist, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"[DONE V13.5] {ep['id']} | {total_dur:.2f}s | {tts_engine} | IG={ig_mp4.stat().st_size/1e6:.1f}MB | {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()

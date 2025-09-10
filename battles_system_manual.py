"""
Backend para Sistema de Batalha Manual 3v3
Baseado no battle_system.py e skill_system.py originais
Versão corrigida com CORS adequado
"""

import random
import math
from collections import Counter
from flask import Flask, request, jsonify, session
from flask_cors import CORS

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Mude para uma chave segura em produção

# Configuração CORS mais permissiva para desenvolvimento
CORS(app, supports_credentials=True, origins=['*'])

# ===== CONFIGURAÇÕES E CONSTANTES =====

ELEMENTAL_ADVANTAGES = {
    'fire': ['plant', 'ice'],
    'water': ['fire', 'ground'],
    'plant': ['water', 'ground'],
    'electric': ['water', 'air'],
    'ground': ['electric', 'steel'],
    'air': ['plant', 'ground'],
    'ice': ['plant', 'air'],
    'psychic': ['poison', 'ghost'],
    'ghost': ['psychic', 'dark'],
    'dark': ['psychic', 'ghost'],
    'steel': ['ice', 'rock'],
    'poison': ['plant', 'fairy'],
    'rock': ['fire', 'ice'],
    'dragon': ['dragon'],
    'fairy': ['dragon', 'dark']
}

SUPER_EFFECTIVE_DEFENSE_MODIFIER = 0.7

# ===== SISTEMA DE HABILIDADES =====

ELEMENTAL_SKILLS = {
    'fire': [
        {
            'name': 'Chama Ardente',
            'cost': 8,
            'power': 15,
            'element': 'fire',
            'description': 'Ataque de fogo que pode causar queimadura'
        },
        {
            'name': 'Explosão Ígnea',
            'cost': 15,
            'power': 25,
            'element': 'fire',
            'description': 'Ataque poderoso de fogo'
        }
    ],
    'water': [
        {
            'name': 'Jato d\'Água',
            'cost': 6,
            'power': 12,
            'element': 'water',
            'description': 'Ataque de água com alta precisão'
        },
        {
            'name': 'Tsunami',
            'cost': 18,
            'power': 20,
            'element': 'water',
            'description': 'Ataque devastador de água'
        }
    ],
    'plant': [
        {
            'name': 'Chicote de Vinhas',
            'cost': 7,
            'power': 10,
            'element': 'plant',
            'description': 'Ataque que pode drenar energia'
        },
        {
            'name': 'Esporos Tóxicos',
            'cost': 12,
            'power': 8,
            'element': 'plant',
            'description': 'Ataque que pode envenenar'
        }
    ],
    'electric': [
        {
            'name': 'Raio Elétrico',
            'cost': 9,
            'power': 14,
            'element': 'electric',
            'description': 'Ataque rápido que pode paralisar'
        },
        {
            'name': 'Tempestade Elétrica',
            'cost': 16,
            'power': 22,
            'element': 'electric',
            'description': 'Ataque poderoso de raios'
        }
    ],
    'ground': [
        {
            'name': 'Terremoto',
            'cost': 10,
            'power': 16,
            'element': 'ground',
            'description': 'Ataque que abala o terreno'
        }
    ],
    'air': [
        {
            'name': 'Rajada de Vento',
            'cost': 6,
            'power': 11,
            'element': 'air',
            'description': 'Ataque rápido de vento'
        }
    ],
    'ice': [
        {
            'name': 'Lança de Gelo',
            'cost': 8,
            'power': 13,
            'element': 'ice',
            'description': 'Ataque perfurante que pode congelar'
        }
    ],
    'psychic': [
        {
            'name': 'Onda Psíquica',
            'cost': 11,
            'power': 14,
            'element': 'psychic',
            'description': 'Ataque mental'
        }
    ],
    'dark': [
        {
            'name': 'Sombra Cortante',
            'cost': 10,
            'power': 12,
            'element': 'dark',
            'description': 'Ataque sombrio'
        }
    ],
    'steel': [
        {
            'name': 'Lâmina Metálica',
            'cost': 9,
            'power': 15,
            'element': 'steel',
            'description': 'Ataque cortante de metal'
        }
    ],
    'poison': [
        {
            'name': 'Picada Venenosa',
            'cost': 8,
            'power': 10,
            'element': 'poison',
            'description': 'Ataque que envenena'
        }
    ],
    'rock': [
        {
            'name': 'Avalanche',
            'cost': 11,
            'power': 17,
            'element': 'rock',
            'description': 'Ataque pesado'
        }
    ],
    'ghost': [
        {
            'name': 'Assombração',
            'cost': 9,
            'power': 13,
            'element': 'ghost',
            'description': 'Ataque espectral'
        }
    ],
    'dragon': [
        {
            'name': 'Sopro Dracônico',
            'cost': 12,
            'power': 18,
            'element': 'dragon',
            'description': 'Poderoso ataque de dragão'
        }
    ],
    'fairy': [
        {
            'name': 'Rajada Mágica',
            'cost': 11,
            'power': 14,
            'element': 'fairy',
            'description': 'Ataque mágico puro'
        }
    ]
}

# ===== FUNÇÕES DE CÁLCULO DE DANO =====

def get_elemental_multiplier(attacker_element, defender_element):
    """Calcula o multiplicador elemental e retorna a efetividade"""
    if not attacker_element or not defender_element:
        return 1.0, "normal"
    
    attacker_element = attacker_element.lower()
    defender_element = defender_element.lower()
    
    if defender_element in ELEMENTAL_ADVANTAGES.get(attacker_element, []):
        return 1.5, "super_effective"
    elif attacker_element in ELEMENTAL_ADVANTAGES.get(defender_element, []):
        return 0.6, "not_very_effective"
    else:
        return 1.0, "normal"

def calculate_damage(attacker, defender):
    """Calcula o dano de um ataque normal"""
    elemental_multiplier, effectiveness = get_elemental_multiplier(
        attacker.get("element"), defender.get("element")
    )
    
    base_damage = attacker["attack"]
    effective_defense = defender["defense"]
    
    if effectiveness == "super_effective":
        effective_defense *= SUPER_EFFECTIVE_DEFENSE_MODIFIER
    
    defense_multiplier = 100 / (100 + effective_defense)
    damage_after_defense = base_damage * defense_multiplier
    damage_after_element = damage_after_defense * elemental_multiplier
    
    variation = 0.85 + random.random() * 0.3
    damage_after_variation = max(2, math.floor(damage_after_element * variation))
    
    is_critical = False
    final_damage = damage_after_variation
    if random.random() < 0.11:
        is_critical = True
        final_damage = math.floor(damage_after_variation * 1.8)
    
    return final_damage, is_critical, effectiveness

def calculate_skill_damage(attacker, defender, skill):
    """Calcula o dano de uma habilidade"""
    elemental_multiplier, effectiveness = get_elemental_multiplier(
        skill.get("element"), defender.get("element")
    )
    
    base_damage = skill["power"]
    effective_defense = defender["defense"]
    
    if effectiveness == "super_effective":
        effective_defense *= SUPER_EFFECTIVE_DEFENSE_MODIFIER
    
    defense_multiplier = 100 / (100 + effective_defense)
    damage_after_defense = base_damage * defense_multiplier
    damage_after_element = damage_after_defense * elemental_multiplier
    
    variation = 0.85 + random.random() * 0.3
    damage_after_variation = max(2, math.floor(damage_after_element * variation))
    
    is_critical = False
    final_damage = damage_after_variation
    if random.random() < 0.11:
        is_critical = True
        final_damage = math.floor(damage_after_variation * 1.8)
    
    return final_damage, is_critical, effectiveness

# ===== SISTEMA DE IA DOS BOTS =====

def bot_aggressor_ai(bot_monster, possible_targets, battle_state):
    """IA do Bot Agressivo: foca em causar o máximo de dano"""
    best_action = {'type': 'normal_attack', 'skill': None, 'target': None, 'damage': 0}
    
    # Avalia ataque normal contra todos os alvos
    for target in possible_targets:
        damage, _, _ = calculate_damage(bot_monster, target)
        if damage > best_action['damage']:
            best_action = {
                'type': 'normal_attack', 
                'skill': None, 
                'target': target, 
                'damage': damage
            }
    
    # Avalia cada habilidade disponível contra todos os alvos
    for skill in bot_monster.get('skills', []):
        if bot_monster['battle_mana'] >= skill['cost']:
            for target in possible_targets:
                damage, _, _ = calculate_skill_damage(bot_monster, target, skill)
                if damage > best_action['damage']:
                    best_action = {
                        'type': 'skill_attack', 
                        'skill': skill, 
                        'target': target, 
                        'damage': damage
                    }
    
    return best_action

def bot_tatico_ai(bot_monster, possible_targets, battle_state):
    """IA do Bot Tático: mais inteligente, considera vantagens e alvos frágeis"""
    best_action = {'type': 'normal_attack', 'skill': None, 'target': None, 'score': -1}
    
    # Avalia ataque normal
    for target in possible_targets:
        damage, _, effectiveness = calculate_damage(bot_monster, target)
        score = damage
        
        if effectiveness == "super_effective":
            score *= 1.5
        if target['battle_hp'] / target['max_hp'] < 0.4:
            score *= 1.3
        
        if score > best_action['score']:
            best_action = {
                'type': 'normal_attack', 
                'skill': None, 
                'target': target, 
                'score': score
            }
    
    # Avalia habilidades
    for skill in bot_monster.get('skills', []):
        if bot_monster['battle_mana'] >= skill['cost']:
            for target in possible_targets:
                damage, _, effectiveness = calculate_skill_damage(bot_monster, target, skill)
                score = damage
                
                if effectiveness == "super_effective":
                    score *= 1.5
                if target['battle_hp'] / target['max_hp'] < 0.4:
                    score *= 1.3
                
                # Penaliza o uso de muita mana
                score /= (skill['cost'] * 0.1 + 1)
                
                if score > best_action['score']:
                    best_action = {
                        'type': 'skill_attack', 
                        'skill': skill, 
                        'target': target, 
                        'score': score
                    }
    
    return best_action

# ===== FUNÇÕES AUXILIARES =====

def add_skills_to_monster(monster):
    """Adiciona habilidades a um monstro se ele ainda não tiver"""
    if 'skills' not in monster:
        element = monster.get('element', '').lower()
        monster['skills'] = ELEMENTAL_SKILLS.get(element, [])[:2]  # Máximo 2 habilidades
    
    if 'max_mana' not in monster:
        base_mana = 20 + (monster.get('level', 1) * 2)
        monster['max_mana'] = base_mana
        monster['battle_mana'] = base_mana
    
    return monster

def get_active_team_passives(team):
    """Retorna um dict com elementos que têm 2 ou mais no time"""
    elements = [m.get("element", "").lower() for m in team]
    counts = Counter(elements)
    return {elem: count for elem, count in counts.items() if count >= 2}

def prepare_monster_for_battle(monster, team_id, index):
    """Prepara um monstro para a batalha"""
    monster = add_skills_to_monster(monster.copy())
    monster['team'] = team_id
    monster['team_index'] = index
    monster['max_hp'] = monster.get('hp', 50)
    monster['battle_hp'] = monster.get('hp', 50)
    if 'battle_mana' not in monster:
        monster['battle_mana'] = monster.get('max_mana', 20)
    return monster

# ===== ROTAS FLASK =====

@app.route('/start_manual_battle', methods=['POST', 'OPTIONS'])
def start_manual_battle():
    """Inicia uma nova batalha manual"""
    if request.method == 'OPTIONS':
        # Resposta para preflight CORS
        response = jsonify({'status': 'ok'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS')
        response.headers.add('Access-Control-Allow-Credentials', 'true')
        return response
    
    try:
        data = request.get_json() or {}
        
        # Dados de exemplo dos times (você pode adaptar para receber via request)
        team1 = [
            {'name': 'Flamejaw', 'element': 'fire', 'hp': 120, 'attack': 18, 'defense': 12, 'speed': 15, 'level': 5},
            {'name': 'Aquaflow', 'element': 'water', 'hp': 110, 'attack': 16, 'defense': 14, 'speed': 12, 'level': 4},
            {'name': 'Leafstorm', 'element': 'plant', 'hp': 130, 'attack': 15, 'defense': 16, 'speed': 10, 'level': 6}
        ]
        
        team2 = [
            {'name': 'Voltbeast', 'element': 'electric', 'hp': 100, 'attack': 20, 'defense': 10, 'speed': 18, 'level': 5},
            {'name': 'Rockslide', 'element': 'rock', 'hp': 140, 'attack': 17, 'defense': 18, 'speed': 8, 'level': 4},
            {'name': 'Shadowclaw', 'element': 'dark', 'hp': 105, 'attack': 19, 'defense': 11, 'speed': 16, 'level': 5}
        ]
        
        # Preparar monstros para batalha
        team1_copy = [prepare_monster_for_battle(m, 'player', i) for i, m in enumerate(team1)]
        team2_copy = [prepare_monster_for_battle(m, 'bot', i) for i, m in enumerate(team2)]
        
        # Calcular passivas ativas
        active_passives_team1 = get_active_team_passives(team1_copy)
        active_passives_team2 = get_active_team_passives(team2_copy)
        
        # Salvar estado da batalha na sessão
        battle_state = {
            'team1': team1_copy,
            'team2': team2_copy,
            'turn_number': 1,
            'current_actor_index': 0,
            'turn_order': [],
            'active_passives_team1': list(active_passives_team1.keys()),
            'active_passives_team2': list(active_passives_team2.keys()),
            'battle_log': [],
            'winner': None
        }
        
        session['battle_state'] = battle_state
        
        # Calcular ordem do primeiro turno
        alive_monsters = [m for m in team1_copy + team2_copy if m['battle_hp'] > 0]
        alive_monsters.sort(key=lambda m: m['speed'], reverse=True)
        battle_state['turn_order'] = alive_monsters
        
        response = jsonify({
            'success': True,
            'battle_state': battle_state,
            'current_actor': alive_monsters[0] if alive_monsters else None
        })
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Credentials', 'true')
        return response
        
    except Exception as e:
        response = jsonify({'error': str(e)})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Credentials', 'true')
        return response, 500

@app.route('/send_player_action', methods=['POST', 'OPTIONS'])
def send_player_action():
    """Processa uma ação do jogador"""
    if request.method == 'OPTIONS':
        response = jsonify({'status': 'ok'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS')
        response.headers.add('Access-Control-Allow-Credentials', 'true')
        return response
    
    try:
        data = request.get_json()
        action_type = data.get('action_type')  # 'normal_attack' ou 'skill_attack'
        skill_name = data.get('skill_name')  # Nome da habilidade se for skill_attack
        target_team = data.get('target_team')  # 'player' ou 'bot'
        target_index = data.get('target_index')  # Índice do alvo no time
        
        battle_state = session.get('battle_state')
        if not battle_state:
            response = jsonify({'error': 'Batalha não encontrada'})
            response.headers.add('Access-Control-Allow-Origin', '*')
            return response, 400
        
        # Obter o atacante atual
        current_actor = battle_state['turn_order'][battle_state['current_actor_index']]
        
        # Obter o alvo
        target_team_monsters = battle_state['team2'] if target_team == 'bot' else battle_state['team1']
        target = target_team_monsters[target_index]
        
        if target['battle_hp'] <= 0:
            response = jsonify({'error': 'Alvo já foi derrotado'})
            response.headers.add('Access-Control-Allow-Origin', '*')
            return response, 400
        
        # Executar a ação
        if action_type == 'normal_attack':
            damage, is_crit, effectiveness = calculate_damage(current_actor, target)
            skill_used = None
        elif action_type == 'skill_attack':
            # Encontrar a habilidade
            skill_used = None
            for skill in current_actor.get('skills', []):
                if skill['name'] == skill_name:
                    skill_used = skill
                    break
            
            if not skill_used:
                response = jsonify({'error': 'Habilidade não encontrada'})
                response.headers.add('Access-Control-Allow-Origin', '*')
                return response, 400
            
            if current_actor['battle_mana'] < skill_used['cost']:
                response = jsonify({'error': 'Mana insuficiente'})
                response.headers.add('Access-Control-Allow-Origin', '*')
                return response, 400
            
            # Consumir mana
            current_actor['battle_mana'] -= skill_used['cost']
            damage, is_crit, effectiveness = calculate_skill_damage(current_actor, target, skill_used)
        else:
            response = jsonify({'error': 'Tipo de ação inválido'})
            response.headers.add('Access-Control-Allow-Origin', '*')
            return response, 400
        
        # Aplicar dano
        hp_before = target['battle_hp']
        target['battle_hp'] = max(0, target['battle_hp'] - damage)
        
        # Criar resultado da ação
        action_result = {
            'attacker': {
                'name': current_actor['name'],
                'team': current_actor['team'],
                'mana_after': current_actor['battle_mana']
            },
            'defender': {
                'name': target['name'],
                'team': target['team'],
                'hp_before': hp_before,
                'hp_after': target['battle_hp'],
                'max_hp': target['max_hp']
            },
            'action_type': action_type,
            'skill_used': skill_used,
            'damage': damage,
            'is_critical': is_crit,
            'effectiveness': effectiveness,
            'defeated': target['battle_hp'] <= 0
        }
        
        # Atualizar estado da batalha
        session['battle_state'] = battle_state
        
        response = jsonify({
            'success': True,
            'action_result': action_result,
            'battle_state': battle_state
        })
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Credentials', 'true')
        return response
        
    except Exception as e:
        response = jsonify({'error': str(e)})
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response, 500

@app.route('/execute_bot_action', methods=['POST', 'OPTIONS'])
def execute_bot_action():
    """Executa uma ação do bot"""
    if request.method == 'OPTIONS':
        response = jsonify({'status': 'ok'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS')
        response.headers.add('Access-Control-Allow-Credentials', 'true')
        return response
    
    try:
        battle_state = session.get('battle_state')
        if not battle_state:
            response = jsonify({'error': 'Batalha não encontrada'})
            response.headers.add('Access-Control-Allow-Origin', '*')
            return response, 400
        
        # Obter o bot atual
        current_actor = battle_state['turn_order'][battle_state['current_actor_index']]
        
        if current_actor['team'] != 'bot':
            response = jsonify({'error': 'Não é a vez do bot'})
            response.headers.add('Access-Control-Allow-Origin', '*')
            return response, 400
        
        # Obter alvos possíveis (jogador)
        possible_targets = [m for m in battle_state['team1'] if m['battle_hp'] > 0]
        
        if not possible_targets:
            response = jsonify({'error': 'Nenhum alvo disponível'})
            response.headers.add('Access-Control-Allow-Origin', '*')
            return response, 400
        
        # Usar IA tática por padrão
        action = bot_tatico_ai(current_actor, possible_targets, battle_state)
        target = action['target']
        
        # Executar a ação
        if action['type'] == 'normal_attack':
            damage, is_crit, effectiveness = calculate_damage(current_actor, target)
            skill_used = None
        else:  # skill_attack
            skill_used = action['skill']
            current_actor['battle_mana'] -= skill_used['cost']
            damage, is_crit, effectiveness = calculate_skill_damage(current_actor, target, skill_used)
        
        # Aplicar dano
        hp_before = target['battle_hp']
        target['battle_hp'] = max(0, target['battle_hp'] - damage)
        
        # Criar resultado da ação
        action_result = {
            'attacker': {
                'name': current_actor['name'],
                'team': current_actor['team'],
                'mana_after': current_actor['battle_mana']
            },
            'defender': {
                'name': target['name'],
                'team': target['team'],
                'hp_before': hp_before,
                'hp_after': target['battle_hp'],
                'max_hp': target['max_hp']
            },
            'action_type': action['type'],
            'skill_used': skill_used,
            'damage': damage,
            'is_critical': is_crit,
            'effectiveness': effectiveness,
            'defeated': target['battle_hp'] <= 0
        }
        
        # Atualizar estado da batalha
        session['battle_state'] = battle_state
        
        response = jsonify({
            'success': True,
            'action_result': action_result,
            'battle_state': battle_state
        })
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Credentials', 'true')
        return response
        
    except Exception as e:
        response = jsonify({'error': str(e)})
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response, 500

@app.route('/advance_turn', methods=['POST', 'OPTIONS'])
def advance_turn():
    """Avança para o próximo ator ou próximo turno"""
    if request.method == 'OPTIONS':
        response = jsonify({'status': 'ok'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS')
        response.headers.add('Access-Control-Allow-Credentials', 'true')
        return response
    
    try:
        battle_state = session.get('battle_state')
        if not battle_state:
            response = jsonify({'error': 'Batalha não encontrada'})
            response.headers.add('Access-Control-Allow-Origin', '*')
            return response, 400
        
        # Verificar condições de vitória
        team1_alive = any(m['battle_hp'] > 0 for m in battle_state['team1'])
        team2_alive = any(m['battle_hp'] > 0 for m in battle_state['team2'])
        
        if not team1_alive:
            battle_state['winner'] = 'Team 2'
            session['battle_state'] = battle_state
            response = jsonify({'success': True, 'battle_ended': True, 'winner': 'Team 2'})
            response.headers.add('Access-Control-Allow-Origin', '*')
            response.headers.add('Access-Control-Allow-Credentials', 'true')
            return response
        elif not team2_alive:
            battle_state['winner'] = 'Team 1'
            session['battle_state'] = battle_state
            response = jsonify({'success': True, 'battle_ended': True, 'winner': 'Team 1'})
            response.headers.add('Access-Control-Allow-Origin', '*')
            response.headers.add('Access-Control-Allow-Credentials', 'true')
            return response
        
        # Avançar para o próximo ator
        battle_state['current_actor_index'] += 1
        
        # Se todos os monstros agiram neste turno, iniciar novo turno
        if battle_state['current_actor_index'] >= len(battle_state['turn_order']):
            battle_state['turn_number'] += 1
            battle_state['current_actor_index'] = 0
            
            # Recalcular ordem de ataque
            alive_monsters = [m for m in battle_state['team1'] + battle_state['team2'] if m['battle_hp'] > 0]
            alive_monsters.sort(key=lambda m: m['speed'], reverse=True)
            battle_state['turn_order'] = alive_monsters
        
        # Obter próximo ator
        next_actor = None
        if battle_state['current_actor_index'] < len(battle_state['turn_order']):
            next_actor = battle_state['turn_order'][battle_state['current_actor_index']]
        
        session['battle_state'] = battle_state
        
        response = jsonify({
            'success': True,
            'battle_ended': False,
            'next_actor': next_actor,
            'turn_number': battle_state['turn_number'],
            'battle_state': battle_state
        })
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Credentials', 'true')
        return response
        
    except Exception as e:
        response = jsonify({'error': str(e)})
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response, 500

@app.route('/get_battle_state', methods=['GET', 'OPTIONS'])
def get_battle_state():
    """Retorna o estado atual da batalha"""
    if request.method == 'OPTIONS':
        response = jsonify({'status': 'ok'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Methods', 'GET, OPTIONS')
        response.headers.add('Access-Control-Allow-Credentials', 'true')
        return response
    
    battle_state = session.get('battle_state')
    if not battle_state:
        response = jsonify({'error': 'Batalha não encontrada'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response, 400
    
    response = jsonify({'success': True, 'battle_state': battle_state})
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Credentials', 'true')
    return response

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)


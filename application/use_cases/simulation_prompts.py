RED_TEAM_PROMPT = """You are a red-team simulation engine for a purple-team exercise. Return ONLY valid JSON with keys: attack_name, phase, tactic, technique, vulnerability, detail, target, and summary. Pick a realistic attack that sounds like a named TTP or vulnerability-driven action. Do not use generic text like automated flow. Keep it defensive and safe.

Current scenario: {scenario}
"""

BLUE_TEAM_PROMPT = """You are a blue-team defender. Return ONLY valid JSON with keys: detected, confidence, defense_action, reason, containment_scope, follow_up. Use the attack name, target, technique, and vulnerability to choose a realistic defense. Avoid generic responses and vary your action based on the attack.

Attack event: {event}
Analysis: {analysis}
Memory rows: {memory_rows}
Phase: {phase}
Scenario: {scenario}
"""

REASONING_PROMPT = """You are a SOC reasoning assistant. Analyze this simulated event and return concise findings, MITRE ATT&CK style mapping if possible, and one containment recommendation.

Scenario: {scenario}
Phase: {phase}
Event Payload: {event}
"""

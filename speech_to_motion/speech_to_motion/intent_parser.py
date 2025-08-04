"""Parses speech into either low‑level joint moves or high‑level tasks.

Adds support for cartesian goals, e.g.:
  "move to 10 5 15"  (units = cm)
"""

def parse_intent(text: str):
    t = text.lower().strip()
    t = text.lower().strip().rstrip('.')
    print(t)

    if text in ['return home', 'go home', 'home position', 'reset']:
        return {'type': 'task', 'task': 'return_home'}

    # Cartesian target – expect 3 floats after "move to"
    if t.startswith("move to"):
        coords = [tok for tok in t.split()[2:] if _is_float(tok)]
        if len(coords) >= 3:
            x, y, z = map(float, coords[:3])
            return {"type": "task", "task": "move_xyz", "target_cm": (x, y, z)}

    # Existing high‑level shortcuts (UPDATE ONCE YOU INTEGRATE POLICIES)
    #if t.startswith("move forward"):
     #   dist = _extract_float(t, default=5.0)
    #    return {"type": "task", "task": "move_forward", "distance_cm": dist}

  #  if t.startswith("move up"):
  #      dist = _extract_float(t, default=5.0)
    #    return {"type": "task", "task": "move_up", "distance_cm": dist}

    # Low‑level joint adjustments
    joints_map = {
        "base": "base",
        "shoulder_rotation": "shoulder_rotation",
        "shoulder_pitch": "shoulder_pitch",
        "elbow": "elbow",
        "wrist_pitch": "wrist_pitch",
        "wrist_roll": "wrist_roll",
        "gripper": "gripper"
    }
    words = t.split()
    if "gripper" in t:
        if "open" in t:
            return {"type": "joint", "joint": "gripper", "value": 0.5}
        if "close" in t:
            return {"type": "joint", "joint": "gripper", "value": 0.0}

    for i, w in enumerate(words):
        if w in ("move", "rotate") and i + 2 < len(words):
            joint_word = words[i + 1]
            magnitude_word = words[i + 2]
            for key in joints_map:
                if key in joint_word and _is_float(magnitude_word):
                    return {"type": "joint", "joint": key, "value": float(magnitude_word)}

    return None


def _extract_float(sentence: str, default: float = 0.0):
    for tok in sentence.split():
        if _is_float(tok):
            return float(tok)
    return default


def _is_float(tok: str):
    try:
        float(tok); return True
    except ValueError:
        return False

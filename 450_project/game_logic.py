import random

SIDES = ("left", "right")
LANES = (1, 2, 3, 4)
SLOTS = ("A", "B")
HAND_LIMIT = 5
START_HP = 5

CARD_TYPES = {
    "Dude": {"role": "attack", "hp": 5, "ap": 3, "count": 5},
    "Fat Kid": {"role": "attack", "hp": 5, "ap": 3, "count": 3},
    "Karen": {"role": "attack", "hp": 2, "ap": 2, "count": 2},
    "Gymrat": {"role": "defense", "hp": 10, "ap": 2, "count": 2},
    "Security Guard": {"role": "defense", "hp": 7, "ap": 1, "count": 3},
    "Innocent Bystander": {"role": "defense", "hp": 5, "ap": 0, "count": 3},
    "Marco": {"role": "support", "hp": 3, "ap": 0, "count": 1, "special": "column_shield"},
    "Manager": {"role": "support", "hp": 3, "ap": 0, "count": 2, "special": "row_buff"},
    "Baker": {"role": "support", "hp": 3, "ap": 0, "count": 2, "special": "row_heal"},
    "Quiet Kid": {"role": "wild", "hp": 4, "ap": 7, "count": 2, "special": "quiet"},
    "Clown": {"role": "wild", "hp": 2, "ap": 0, "count": 1, "special": "clown"},
    "Kamala": {"role": "wild", "hp": 5, "ap": 0, "count": 1, "special": "kamala"},
}

def other(side):
    return "right" if side == "left" else "left"

def mate_slot(slot):
    return "B" if slot == "A" else "A"

class Game:
    def __init__(self):
        self.deck = []
        for name, info in CARD_TYPES.items():
            self.deck += [name] * info["count"]
        self.next_id = 1
        self.hands = {"left": [], "right": []}
        self.board = {"left": {}, "right": {}}
        self.hp = {"left": START_HP, "right": START_HP}
        self.round = 1
        self.first = "left"
        self.turn = "left"
        self.winner = None

    def make_card(self, name):
        info = CARD_TYPES[name]
        card = {
            "id": self.next_id,
            "type": name,
            "role": info["role"],
            "hp": info["hp"],
            "max_hp": info["hp"],
            "ap": info["ap"],
            "shield": 0,
            "age": 0,
            "buffed": False,
        }
        self.next_id += 1
        return card

    def take_from_deck(self, role = None):
        options = [i for i, name in enumerate(self.deck) if role is None or CARD_TYPES[name]["role"] == role]
        if not options:
            return None
        name = self.deck.pop(random.choice(options))
        return self.make_card(name)

    def starting_hand(self):
        while True:
            roles = ["attack", "attack", "defense"] + random.choices(["defense", "support", "wild"], k = 2)
            if roles.count("defense") <= 2:
                break
        hand = []
        for role in roles:
            card = self.take_from_deck(role)
            if card:
                hand.append(card)
        return hand

    def start(self):
        for side in SIDES:
            self.hands[side] = self.starting_hand()

    def play_card(self, side, card_id, lane, slot):
        if self.winner:
            return "game_over"
        if side != self.turn:
            return "not_your_turn"
        if lane not in LANES or slot not in SLOTS:
            return "bad_position"
        card = next((c for c in self.hands[side] if c["id"] == card_id), None)
        if card is None:
            return "not_in_hand"
        if (lane, slot) in self.board[side]:
            return "slot_taken"
        self.hands[side].remove(card)
        card["age"] = 0
        self.board[side][(lane, slot)] = card
        return None

    def done(self, side):
        if self.winner:
            return "game_over", None
        if side != self.turn:
            return "not_your_turn", None
        if side == self.first:
            self.turn = other(side)
            return None, None
        events = self.resolve()
        if not self.winner:
            self.new_round()
        return None, events

    def new_round(self):
        self.round += 1
        self.first = other(self.first)
        self.turn = self.first
        for side in (self.first, other(self.first)):
            if len(self.hands[side]) < HAND_LIMIT:
                card = self.take_from_deck()
                if card:
                    self.hands[side].append(card)

    def cards_on(self, side):
        return sorted(self.board[side].items(), key = lambda item: (item[0][0], item[0][1]))

    def resolve(self):
        events = []
        order = (self.first, other(self.first))
        for side in SIDES:
            for pos, card in self.cards_on(side):
                card["shield"] = 0
                card["age"] += 1
        for side in order:
            self.run_support(side, events)
        for side in order:
            self.run_attacks(side, events)
            if self.winner:
                break
        return events

    def run_support(self, side, events):
        for pos, card in self.cards_on(side):
            lane, slot = pos
            special = CARD_TYPES[card["type"]].get("special")
            if special == "column_shield" or (special == "kamala" and random.random() < 1 / 3):
                for other_pos, other_card in self.cards_on(side):
                    if other_pos[1] == slot and other_card is not card:
                        other_card["shield"] += 1
                        events.append({"event": "shield", "side": side, "by_type": card["type"],
                                       "target": other_card["id"], "target_type": other_card["type"], "amount": 1})
            elif special == "kamala":
                events.append({"event": "idle", "side": side, "card": card["id"], "type": card["type"]})
            elif special == "row_buff" and not card["buffed"] and card["age"] >= 2:
                neighbor = self.board[side].get((lane, mate_slot(slot)))
                if neighbor:
                    neighbor["ap"] += 1
                    card["buffed"] = True
                    events.append({"event": "buff", "side": side, "by_type": card["type"],
                                   "target": neighbor["id"], "target_type": neighbor["type"], "amount": 1})
            elif special == "row_heal":
                neighbor = self.board[side].get((lane, mate_slot(slot)))
                if neighbor and neighbor["hp"] < neighbor["max_hp"]:
                    amount = min(2, neighbor["max_hp"] - neighbor["hp"])
                    neighbor["hp"] += amount
                    events.append({"event": "heal", "side": side, "by_type": card["type"],
                                   "target": neighbor["id"], "target_type": neighbor["type"], "amount": amount})

    def run_attacks(self, side, events):
        for pos, card in self.cards_on(side):
            if self.board[side].get(pos) is not card:
                continue
            special = CARD_TYPES[card["type"]].get("special")
            damage = card["ap"]
            if special == "quiet":
                if random.random() >= 1 / 3:
                    events.append({"event": "idle", "side": side, "card": card["id"], "type": card["type"]})
                    continue
            elif special == "clown":
                if card["age"] != 1:
                    continue
                damage = random.choice([1, 3, 0])
                if damage == 0:
                    events.append({"event": "idle", "side": side, "card": card["id"], "type": card["type"]})
                    continue
            if damage <= 0:
                continue
            self.strike(side, pos, card, damage, events)
            if self.winner:
                return
            if special == "quiet":
                self.remove_card(side, pos, events, "spent")

    def strike(self, side, pos, card, damage, events):
        foe = other(side)
        lane = pos[0]
        target_pos = (lane, "A")
        target = self.board[foe].get(target_pos)
        if target is None:
            target_pos = (lane, "B")
            target = self.board[foe].get(target_pos)
        if target is None:
            self.hp[foe] -= damage
            events.append({"event": "direct_hit", "side": side, "lane": lane, "attacker": card["id"],
                           "attacker_type": card["type"], "player": foe, "damage": damage, "hp": self.hp[foe]})
            if self.hp[foe] <= 0:
                self.winner = side
            return
        absorbed = min(target["shield"], damage)
        target["shield"] -= absorbed
        dealt = damage - absorbed
        target["hp"] -= dealt
        events.append({"event": "attack", "side": side, "lane": lane, "attacker": card["id"],
                       "attacker_type": card["type"], "target": target["id"], "target_type": target["type"],
                       "damage": dealt, "absorbed": absorbed})
        if target["hp"] <= 0:
            self.remove_card(foe, target_pos, events, "died")

    def remove_card(self, side, pos, events, reason):
        card = self.board[side].pop(pos)
        self.deck.append(card["type"])
        events.append({"event": "card_died", "side": side, "id": card["id"], "type": card["type"], "reason": reason})

    def board_list(self, side):
        return [{"lane": lane, "slot": slot, **card} for (lane, slot), card in self.cards_on(side)]

    def view_for(self, side):
        return {
            "type": "board",
            "you": side,
            "round": self.round,
            "turn": self.turn,
            "first": self.first,
            "hp": dict(self.hp),
            "hand": self.hands[side],
            "left": self.board_list("left"),
            "right": self.board_list("right"),
        }
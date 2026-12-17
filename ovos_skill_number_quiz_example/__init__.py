# A quiz – made with Emkay Blocks (https://blocks.emkay.ai).
# The blocks are in blocks.json in the repository; open it in Emkay Blocks to change them.
from numbers import Number
from ovos_workshop.decorators import intent_handler
from ovos_workshop.skills import OVOSSkill


def _answer_is(skill, answer, right):
    """True when an answer is close enough to the right one: the same number, or almost the same words."""
    from difflib import SequenceMatcher
    from ovos_number_parser import extract_number
    words = lambda s: " ".join("".join(c if c.isalnum() else " " for c in str(s or "").lower()).split())
    said, want = words(answer), words(right)
    if not said or not want:
        return False
    try:
        number = float(str(right).strip().replace(",", "."))
    except ValueError:
        number = None
    if number is not None:
        got = extract_number(str(answer), lang=skill.lang)
        return got is not False and got is not None and float(got) == number
    return f" {want} " in f" {said} " or SequenceMatcher(None, said, want).ratio() >= 0.8


def _face_expression(skill, name, seconds):
    """An expression on Emkay's face for a moment – happy, laughing, a wink … (ovos.face.expression). Inside *Emkay does these expressions* it is one of the steps."""
    from ovos_bus_client.message import Message
    step = {"name": name, "seconds": max(0.3, min(30.0, float(seconds or 2)))}
    building = getattr(skill, "_face_steps_building", None)
    if building is not None:
        building.append(step)
    else:
        skill.bus.emit(Message("ovos.face.expression", step))


def _page_add(skill, node):
    """Put a part on the page being made – or, outside *show a page*, show it on a page of its own."""
    stack = getattr(skill, "_page_stack", None)
    if stack:
        stack[-1].append(node)
    else:
        _page_show(skill, [node])


def _page_begin(skill):
    """Start a page (or a row on it): the parts after this go on it."""
    if getattr(skill, "_page_stack", None) is None:
        skill._page_stack = []
    skill._page_stack.append([])


def _page_end(skill):
    """The parts put on the page (or the row) since _page_begin."""
    stack = getattr(skill, "_page_stack", None)
    return stack.pop() if stack else []


def _page_show(skill, nodes):
    """Show a page made of blocks on the screen (ovos-page/1, as SYSTEM_page). A tap on one of its buttons is as if its words were said."""
    import time
    from ovos_bus_client.message import Message

    def tidy(parts):
        out = []
        for n in parts:
            if n.get("type") == "row":
                n = {**n, "children": tidy(n.get("children") or [])}
            if n.get("type") == "button":
                if out and out[-1].get("type") == "buttons":
                    out[-1]["children"].append(n)
                    continue
                n = {"type": "buttons", "children": [n]}
            out.append(n)
        return out

    flat = []
    for n in nodes:
        flat += (n.get("children") or []) if n.get("type") == "row" else [n]
    skill.gui["page"] = {"format": "ovos-page/1", "align": "top", "children": tidy(nodes)}
    # for a screen that doesn't know pages: the heading and the texts
    skill.gui["title"] = next((n["text"] for n in flat if n.get("type") == "heading"), "")
    skill.gui["text"] = "\n".join(n["text"] for n in flat if n.get("type") in ("text", "big", "markdown"))
    if not getattr(skill, "_page_taps", None):
        skill._page_taps = {"words": "", "at": 0.0}

        def tapped(message):
            if message.msg_type == "gui.interaction":
                if message.data.get("namespace") != skill.skill_id or message.data.get("event") != "say":
                    return
                data = message.data.get("data") or {}
            else:
                data = message.data or {}
            words = str(data.get("utterance") or "").strip()
            last = skill._page_taps
            # the same tap can come both ways (ovos-gui and GUI-1): once is enough
            if not words or (words == last["words"] and time.monotonic() - last["at"] < 1.5):
                return
            last["words"], last["at"] = words, time.monotonic()
            skill.bus.emit(Message("recognizer_loop:utterance", {"utterances": [words], "lang": skill.lang}))

        skill.add_event(f"{skill.skill_id}.say", tapped)
        skill.add_event("gui.interaction", tapped)
    skill.gui.show_page("SYSTEM_page")


class AQuizSkill(OVOSSkill):
    def initialize(self):
        # the skill's variables: there between sentences while the skill runs
        self.points = None
        self.answer = None

    @intent_handler("let_s_have_a_quiz.intent")
    def handle_let_s_have_a_quiz(self, message):
        self.points = 0
        self.speak_dialog("say_1")
        self.answer = self.get_response("ask_1") or ""
        if _answer_is(self, self.answer, '7'):
            self.speak_dialog("say_2")
            _face_expression(self, "happy", 1.5)
            self.points = (self.points if isinstance(self.points, Number) else 0) + 1
        else:
            self.speak_dialog("say_3")
            _face_expression(self, "almost", 1.5)
        self.answer = self.get_response("ask_2") or ""
        if _answer_is(self, self.answer, '8'):
            self.speak_dialog("say_4")
            _face_expression(self, "happy", 1.5)
            self.points = (self.points if isinstance(self.points, Number) else 0) + 1
        else:
            self.speak_dialog("say_5")
            _face_expression(self, "almost", 1.5)
        self.answer = self.get_response("ask_3") or ""
        if _answer_is(self, self.answer, '7'):
            self.speak_dialog("say_6")
            _face_expression(self, "happy", 1.5)
            self.points = (self.points if isinstance(self.points, Number) else 0) + 1
        else:
            self.speak_dialog("say_7")
            _face_expression(self, "almost", 1.5)
        self.speak_dialog("say_8", {"points": self.points})
        _face_expression(self, "proud", 3)
        _page_begin(self)
        try:
            _page_add(self, {"type": "heading", "text": self.load_lang(lang=self.lang).render_dialog("page_1", None)})
            _page_add(self, {"type": "big", "text": self.load_lang(lang=self.lang).render_dialog("page_2", {"points": self.points})})
            _page_words = self.load_lang(lang=self.lang).render_dialog("page_3", None)
            _page_add(self, {"type": "button", "label": _page_words, "event": "say", "data": {"utterance": _page_words}})
        finally:
            _page_parts = _page_end(self)
        _page_show(self, _page_parts)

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
            self.points = (self.points if isinstance(self.points, Number) else 0) + 1
        else:
            self.speak_dialog("say_3")
        self.answer = self.get_response("ask_2") or ""
        if _answer_is(self, self.answer, '8'):
            self.speak_dialog("say_4")
            self.points = (self.points if isinstance(self.points, Number) else 0) + 1
        else:
            self.speak_dialog("say_5")
        self.answer = self.get_response("ask_3") or ""
        if _answer_is(self, self.answer, '7'):
            self.speak_dialog("say_6")
            self.points = (self.points if isinstance(self.points, Number) else 0) + 1
        else:
            self.speak_dialog("say_7")
        self.speak_dialog("say_8", {"points": self.points})

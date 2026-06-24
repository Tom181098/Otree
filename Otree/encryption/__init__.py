from otree.api import *
from . import words
import time
import random

doc = """
encryption_notrandom test
"""

def correct_answer(word, table):
    numbers = []
    for letter in word:
        numbers.append(str(table[letter]))
    return ' '.join(numbers)

class C(BaseConstants):
    NAME_IN_URL = 'encryption'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 50
    PAYMENT_PER_WORD = cu(0.10)
    TIME_LIMIT_SECONDS = 300



class Subsession(BaseSubsession):
    pass


class Group(BaseGroup):
    pass


class Player(BasePlayer):
    word = models.StringField()
    practice_answer = models.StringField(label="Enter the encoded number sequence:", blank=True)
    answer = models.StringField(label="Enter the encoded number sequence:", blank=True)
    is_correct = models.BooleanField(initial=False)
    skipped = models.BooleanField(initial=False)
    spaces_format = models.StringField(
        label="The word RED should be encoded as 9, 22, 23. How should you type your answer?",
        choices=['9 22 23', '92223', '9-22-23'],
        widget=widgets.RadioSelect,
    )

def creating_session(subsession: Subsession):
    if C.NUM_ROUNDS > len(words.word_list):
        raise Exception("NUM_ROUNDS cannot be larger than the number of words in words.word_list.")

    for player in subsession.get_players():
        randomized_words = words.word_list.copy()

        seed = f'{subsession.session.code}-{player.participant.id_in_session}'
        rng = random.Random(seed)
        rng.shuffle(randomized_words)

        player.word = randomized_words[player.round_number - 1]


# PAGES
class Introduction(Page):
    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1

class SpaceCheck(Page):
    form_model = 'player'
    form_fields = ['spaces_format']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1

    @staticmethod
    def error_message(player: Player, values):
        if values['spaces_format'] != '9 22 23':
            return "Not quite. Each number must be separated by a space"

class Comprehension(Page):
    form_model = 'player'
    form_fields = ['practice_answer']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1

    @staticmethod
    def vars_for_template(player: Player):
        word = 'CHAIR'
        table = {
            'A': 26, 'B': 25, 'C': 24, 'D': 23, 'E': 22, 'F': 21, 'G': 20,
            'H': 19, 'I': 18, 'J': 17, 'K': 16, 'L': 15, 'M': 14, 'N': 13,
            'O': 12, 'P': 11, 'Q': 10, 'R': 9, 'S': 8, 'T': 7, 'U': 6,
            'V': 5, 'W': 4, 'X': 3, 'Y': 2, 'Z': 1,
        }
        pairs = list(table.items())
        top_row = pairs[:13]
        bottom_row = pairs[13:]
        return dict(word=word, top_row=top_row, bottom_row=bottom_row)

    @staticmethod
    def error_message(player: Player, values):
        word = 'CHAIR'
        table = {
            'A': 26, 'B': 25, 'C': 24, 'D': 23, 'E': 22, 'F': 21, 'G': 20,
            'H': 19, 'I': 18, 'J': 17, 'K': 16, 'L': 15, 'M': 14, 'N': 13,
            'O': 12, 'P': 11, 'Q': 10, 'R': 9, 'S': 8, 'T': 7, 'U': 6,
            'V': 5, 'W': 4, 'X': 3, 'Y': 2, 'Z': 1,
        }
        correct = correct_answer(word, table)
        submitted = ' '.join(values['practice_answer'].split())
        if submitted != correct:
            return "That's not quite right. Look up each letter in the table and try again."

class Ready(Page):
    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1

class Decision(Page):
    form_model = 'player'
    form_fields = ['answer']

    @staticmethod
    def get_timeout_seconds(player: Player):
        participant = player.participant
        # On the very first round, record when the task started.
        if player.round_number == 1 and 'task_start_time' not in participant.vars:
            participant.vars['task_start_time'] = time.time()
        start = participant.vars['task_start_time']
        elapsed = time.time() - start
        remaining = C.TIME_LIMIT_SECONDS - elapsed
        return remaining

    @staticmethod
    def is_displayed(player: Player):
        participant = player.participant
        # Always show round 1 (also sets the start time via get_timeout_seconds).
        if player.round_number == 1:
            return True
        # Otherwise, only show if time remains.
        start = participant.vars.get('task_start_time')
        if start is None:
            return True
        elapsed = time.time() - start
        return elapsed < C.TIME_LIMIT_SECONDS

    @staticmethod
    def vars_for_template(player: Player):
        word = player.word
        pairs = list(words.TABLE.items())
        top_row = pairs[:13]
        bottom_row = pairs[13:]
        return dict(word=word, top_row=top_row, bottom_row=bottom_row)

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        word = player.word
        correct = correct_answer(word, words.TABLE)
        submitted = ' '.join((player.answer or '').split())
        if submitted == '':
            player.skipped = True
            player.is_correct = False
        else:
            player.skipped = False
            player.is_correct = (submitted == correct)
        if player.is_correct:
            player.payoff = C.PAYMENT_PER_WORD

class TimeUp(Page):
    @staticmethod
    def is_displayed(player: Player):
        # Show once, on the last round the participant actually reaches.
        return player.round_number == C.NUM_ROUNDS

class MyPage(Page):
    pass


class ResultsWaitPage(WaitPage):
    pass


class Results(Page):
    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == C.NUM_ROUNDS

    @staticmethod
    def vars_for_template(player: Player):
        all_rounds = player.in_all_rounds()
        total_correct = sum(1 for p in all_rounds if p.is_correct)
        total_skipped = sum(1 for p in all_rounds if p.skipped)
        total_earned = total_correct * C.PAYMENT_PER_WORD
        return dict(
            total_correct=total_correct,
            total_skipped=total_skipped,
            total_earned=total_earned,
        )


page_sequence = [Introduction, SpaceCheck, Comprehension, Ready, Decision, TimeUp, Results]
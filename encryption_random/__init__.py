from otree.api import *
import random
import string
import time

random.seed(42)

TABLE = {letter: 26 - i for i, letter in enumerate(string.ascii_uppercase)}

WORD_LIST = [
    ''.join(random.choices(string.ascii_uppercase, k=5))
    for _ in range(50)
]

doc = """
encryption_random test
"""

def correct_answer(word, table):
    numbers = []
    for letter in word:
        numbers.append(str(table[letter]))
    return ' '.join(numbers)

class C(BaseConstants):
    NAME_IN_URL = 'encryption_random'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = len(WORD_LIST)
    PAYMENT_PER_WORD = cu(0.10)
    TIME_LIMIT_SECONDS = 300

class Subsession(BaseSubsession):
    pass

class Group(BaseGroup):
    pass

class Player(BasePlayer):
    answer = models.StringField(label="Enter the encoded number sequence:", blank=True)
    word = models.StringField()

    is_correct = models.BooleanField(initial=False)
    is_incorrect = models.BooleanField(initial=False)
    skipped = models.BooleanField(initial=False)
    skip_clicked = models.BooleanField(initial=False)

    spaces_format = models.StringField(
        label="The word RED should be encoded as 9, 22, 23. How should you type your answer?",
        choices=['9 22 23', '92223', '9-22-23'],
        widget=widgets.RadioSelect,
    )

def creating_session(subsession: Subsession):
    if C.NUM_ROUNDS > len(WORD_LIST):
        raise Exception("NUM_ROUNDS cannot be larger than the number of words in WORD_LIST.")

    for player in subsession.get_players():
        if 'word_order' not in player.participant.vars:
            randomized_words = WORD_LIST.copy()

            seed = f'{subsession.session.code}-{player.participant.id_in_session}'
            rng = random.Random(seed)
            rng.shuffle(randomized_words)

            player.participant.vars['word_order'] = randomized_words

        player.word = player.participant.vars['word_order'][player.round_number - 1]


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
    form_fields = ['answer']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1

    @staticmethod
    def vars_for_template(player: Player):
        word = 'CHAIR'
        #table = {letter: 26 - i for i, letter in enumerate(string.ascii_uppercase)}
        pairs = list(TABLE.items())
        top_row = pairs[:13]
        bottom_row = pairs[13:]
        return dict(word=word, top_row=top_row, bottom_row=bottom_row)

    @staticmethod
    def error_message(player: Player, values):
        word = 'CHAIR'
        #table = {letter: 26 - i for i, letter in enumerate(string.ascii_uppercase)}
        correct = correct_answer(word, TABLE)
        submitted = ' '.join(values['answer'].split())
        if submitted != correct:
            return "That's not quite right. Look up each letter in the table and try again."

class Ready(Page):
    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1

class Decision(Page):
    form_model = 'player'
    form_fields = ['answer', 'skip_clicked']

    @staticmethod
    def get_timeout_seconds(player: Player):
        participant = player.participant

        if player.round_number == 1 and 'task_start_time' not in participant.vars:
            participant.vars['task_start_time'] = time.time()

        start = participant.vars['task_start_time']
        elapsed = time.time() - start
        remaining = C.TIME_LIMIT_SECONDS - elapsed
        return max(1, int(remaining))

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
        pairs = list(TABLE.items())
        top_row = pairs[:13]
        bottom_row = pairs[13:]
        return dict(word=word, top_row=top_row, bottom_row=bottom_row)

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        word = player.word
        correct = correct_answer(word, TABLE)
        submitted = ' '.join((player.answer or '').split())

        clicked_skip = player.skip_clicked

        player.skipped = False
        player.is_correct = False
        player.is_incorrect = False
        player.payoff = cu(0)

        if clicked_skip or submitted == '':
            player.skipped = True
            player.answer = ''

        elif submitted == correct:
            player.is_correct = True
            player.payoff = C.PAYMENT_PER_WORD

        else:
            player.is_incorrect = True

class TimeUp(Page):
    @staticmethod
    def is_displayed(player: Player):
        participant = player.participant
        start = participant.vars.get('task_start_time')

        if start is None:
            return False

        elapsed = time.time() - start
        return player.round_number == C.NUM_ROUNDS and elapsed >= C.TIME_LIMIT_SECONDS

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
        total_incorrect = sum(1 for p in all_rounds if p.is_incorrect)
        total_skipped = sum(1 for p in all_rounds if p.skipped) - 2

        total_earned = total_correct * C.PAYMENT_PER_WORD

        return dict(
            total_correct=total_correct,
            total_skipped=total_skipped,
            total_incorrect=total_incorrect,
            total_earned=total_earned,
        )


#page_sequence = [Introduction, Decision, TimeUp, Results]
page_sequence = [Introduction, SpaceCheck, Comprehension, Ready, Decision, TimeUp, Results]
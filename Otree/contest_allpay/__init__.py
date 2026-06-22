from otree.api import *
import random

doc = """
Chosen-effort contest (all-pay variant). Pairs of 2 players buy tickets;
the player who buys the most tickets wins the whole prize. Ties split equally.
"""


class C(BaseConstants):
    NAME_IN_URL = 'contest_allpay'
    PLAYERS_PER_GROUP = 2
    NUM_ROUNDS = 3
    ENDOWMENT = cu(10)
    TICKET_COST = cu(0.50)
    PRIZE = cu(8)


class Subsession(BaseSubsession):
    pass

class Group(BaseGroup):
    total_tickets = models.IntegerField(initial=0)

    def set_payoffs(self):
        p1, p2 = self.get_players()
        self.total_tickets = p1.tickets + p2.tickets
        if p1.tickets == p2.tickets:
            p1.prize = C.PRIZE / 2
            p2.prize = C.PRIZE / 2
        elif p1.tickets > p2.tickets:
            p1.prize = C.PRIZE
            p2.prize = cu(0)
        else:
            p1.prize = cu(0)
            p2.prize = C.PRIZE
        for p in [p1, p2]:
            p.payoff = C.ENDOWMENT - C.TICKET_COST * p.tickets + p.prize

class Player(BasePlayer):
    tickets = models.IntegerField(
        min=0, max=20, label="How many tickets do you want to purchase?"
    )
    prize = models.CurrencyField(initial=0)

    q_neither = models.StringField(
        label="If neither you nor your partner buys any tickets, what happens to the £8 prize?",
        choices=[
            'You each receive £4 (the prize is split equally)',
            'One of you is chosen at random to receive the full £8',
            'Nobody receives anything',
        ],
        widget=widgets.RadioSelect,
    )
    q_more = models.StringField(
        label="If you buy more tickets than your partner, what happens?",
        choices=[
            'You receive the full £8 (the higher buyer wins the whole prize)',
            'You receive a larger share of the £8',
            'You each receive £4',
        ],
        widget=widgets.RadioSelect,
    )
    q_equal = models.StringField(
        label="If you and your partner buy the same (non-zero) number of tickets, what happens?",
        choices=[
            'You each receive £4 (an equal share)',
            'Each of you has a 50% chance of winning the full £8',
            'The person who chose first wins',
        ],
        widget=widgets.RadioSelect,
    )


def creating_session(subsession: Subsession):
    subsession.group_randomly()


# PAGES
class Introduction(Page):
    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1

class Decision(Page):
    form_model = 'player'
    form_fields = ['tickets']


class ResultsWaitPage(WaitPage):
    @staticmethod
    def after_all_players_arrive(group: Group):
        group.set_payoffs()

class LotteryCheck(Page):
    form_model = 'player'
    form_fields = ['q_neither', 'q_more', 'q_equal']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1

    @staticmethod
    def error_message(player: Player, values):
        correct = {
            'q_neither': 'You each receive £4 (the prize is split equally)',
            'q_more': 'You receive the full £8 (the higher buyer wins the whole prize)',
            'q_equal': 'You each receive £4 (an equal share)',
        }
        for field, right_answer in correct.items():
            if values[field] != right_answer:
                return "One or more answers is incorrect. Please re-read the instructions and try again."

class Results(Page):
    pass

class FinalResults(Page):
    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == C.NUM_ROUNDS

    @staticmethod
    def vars_for_template(player: Player):
        participant = player.participant

        # Randomly choose one paid round only once
        if 'contest_paid_round' not in participant.vars:
            participant.vars['contest_paid_round'] = random.randint(1, C.NUM_ROUNDS)

        paid_round = participant.vars['contest_paid_round']
        paid_player = player.in_round(paid_round)

        return dict(
            all_rounds=player.in_all_rounds(),
            paid_round=paid_round,
            paid_payoff=paid_player.payoff,
        )

page_sequence = [Introduction, LotteryCheck ,Decision, ResultsWaitPage, Results, FinalResults]
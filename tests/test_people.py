from conftest import FakeGame

from overwinter import facts, flags, people
from overwinter.state import AKSEL_STATION, STORM_DAYS


def questions(npc):
    return [option["question"] for option in npc.get_dialogue_options()]


def ask(npc, question):
    """Ask the first available line that starts with the question, the way
    a front-end would: by its index among the lines on offer."""
    for index, asked in enumerate(questions(npc)):
        if asked.startswith(question):
            return npc.get_dialogue_response(index)
    raise AssertionError("%r is not on offer: %r" % (question, questions(npc)))


def afterTheStormNight(game):
    game.state.day = STORM_DAYS[0] + 1


def test_marit_answers_the_count_until_the_manifest_and_the_manifest_until_aksel():
    game = FakeGame()
    marit = people.marit(game)
    assert "I've counted the store. Fifteen days." not in questions(marit)

    game.learn(facts.THE_STORE)
    assert "Count it again on the fifth day" in ask(marit, "I've counted the store")

    game.learn(facts.THE_MANIFEST)
    assert "I've counted the store. Fifteen days." not in questions(marit)
    assert "Nothing on this island is lost" in ask(marit, "Four crates")

    game.learn(facts.THE_FIFTH)
    assert not any(q.startswith("Four crates") for q in questions(marit))
    # Neither line teaches anything; the sum is the player's to do.
    assert not game.state.knows(facts.MARITS_ARITHMETIC)


def test_marit_is_told_the_days_on_the_shelf_not_the_days_that_were_landed():
    game = FakeGame()
    game.learn(facts.THE_STORE)
    game.state.day = 7
    game.state.food = 36
    marit = people.marit(game)
    assert "I've counted the store. 9 days." in questions(marit)

    answer = ask(marit, "I've counted the store")
    assert answer.startswith("9 days. (She does not look up")
    # The ice has held by now: she does not send you to a day already gone.
    assert "Count it again now the ice holds" in answer
    assert "fifth day" not in answer


def test_a_store_with_one_day_left_is_one_day():
    game = FakeGame()
    game.learn(facts.THE_STORE)
    game.state.food = 4
    marit = people.marit(game)
    assert "I've counted the store. 1 day." in questions(marit)
    assert ask(marit, "I've counted the store").startswith("1 day. (She")


def test_refusing_to_keep_marits_secret_is_remembered_and_closes_the_choice():
    game = FakeGame()
    marit = people.marit(game)
    game.learn(facts.THE_FIFTH)
    ask(marit, "I've been across the bay")
    assert "I'll keep it." in questions(marit)

    assert "I will not ask you again" in ask(marit, "I won't keep it")
    assert game.state.flags[flags.KEPT_MARITS_SECRET] is False
    assert "I'll keep it." not in questions(marit)
    assert "I won't keep it. Dov has to know." not in questions(marit)
    assert people.REMEMBERED[flags.KEPT_MARITS_SECRET] == "Marit"


def test_marit_refuses_half_rations_until_the_sum_is_hers_too():
    game = FakeGame()
    marit = people.marit(game)
    game.learn(facts.THE_STORE)
    assert "Count it again" in ask(marit, "I want to put the station on half")
    assert flags.MARIT_APPROVED_HALF not in game.state.flags
    # A refusal is not a decision; the line stays on offer.
    assert "I want to put the station on half rations." in questions(marit)


def test_marit_refuses_half_rations_in_words_that_hold_on_any_day():
    game = FakeGame()
    marit = people.marit(game)
    game.learn(facts.THE_STORE)
    for day in (1, 8, 15, 19):
        game.state.day = day
        answer = ask(marit, "I want to put the station on half")
        assert "second week" not in answer


def test_marit_stops_forecasting_the_storm_once_it_has_come():
    game = FakeGame()
    marit = people.marit(game)
    game.state.day = STORM_DAYS[0] - 1
    assert "there will be weather" in ask(marit, "How is the station looking?")

    # The first of these is the storm's first day, its night still to come.
    for day in (STORM_DAYS[0], STORM_DAYS[-1], STORM_DAYS[-1] + 1):
        game.state.day = day
        answer = ask(marit, "How is the station looking?")
        assert "there will be weather" not in answer
        assert "The glass said weather" in answer


def test_marits_arithmetic_says_the_storm_is_coming_only_before_it_comes():
    def herSum(day):
        game = FakeGame()
        game.state.day = day
        game.learn(facts.THE_FIFTH)
        return ask(people.marit(game), "I've been across the bay")

    assert "there is a storm coming" in herSum(STORM_DAYS[0] - 1)
    for day in (STORM_DAYS[0], STORM_DAYS[-1] + 1, 15):
        answer = herSum(day)
        assert "there is a storm coming" not in answer
        assert "then the storm came" in answer


def test_after_the_walk_in_marit_is_not_told_you_crossed_the_bay():
    game = FakeGame()
    game.learn(facts.THE_FIFTH)
    game.state.akselAt = AKSEL_STATION
    game.state.flags[flags.AKSEL_WALKED_IN] = True
    marit = people.marit(game)
    assert "I've been across the bay. I've met Aksel." not in questions(marit)

    answer = ask(marit, "Aksel walked in out of the dark")
    assert game.state.knows(facts.MARITS_ARITHMETIC)
    # The store has been emptied once; she does not say the sum closes.
    assert "The sum still closes" not in answer
    assert "It did not, and he came in out of the dark" in answer


def test_marit_says_the_sum_closes_while_aksel_is_across_the_bay():
    game = FakeGame()
    game.learn(facts.THE_FIFTH)
    answer = ask(people.marit(game), "I've been across the bay")
    assert "The sum still closes" in answer


def test_marits_arithmetic_and_teos_nights_hold_after_the_walk_in_and_the_key():
    # Fixed texts, read on any day: neither claims the sum or the nights
    # still stand.
    assert "sum still closes" not in facts.FACTS[facts.MARITS_ARITHMETIC]["text"]
    assert "has since the plane left" not in facts.FACTS[facts.TEOS_NIGHTS]["text"]


def test_marit_and_dov_speak_about_the_storm_night_only_if_the_tank_ran_dry():
    game = FakeGame()
    marit, dov = people.marit(game), people.dov(game)
    afterTheStormNight(game)
    assert "About the storm night." not in questions(marit)
    assert "You missed your schedule in the storm." not in questions(dov)

    game.state.flags[flags.GENERATOR_RAN_DRY] = True
    assert "Minus twenty in the bunkroom" in ask(marit, "About the storm night")
    assert "First time in three winters" in ask(dov, "You missed your schedule")


def test_dov_talks_about_the_chess_once_the_game_is_known_and_teaches_nothing():
    game = FakeGame()
    dov = people.dov(game)
    assert "About the chess." not in questions(dov)

    game.learn(facts.DOVS_GAME)
    known = set(game.state.facts)
    assert "Her name is Sunniva" in ask(dov, "About the chess")
    assert set(game.state.facts) == known
    # Asking again is allowed; it is not a choice.
    assert "About the chess." in questions(dov)


def test_dov_answers_when_the_plane_is_coming_only_after_the_report():
    game = FakeGame()
    dov = people.dov(game)
    assert "When is the plane coming?" not in questions(dov)

    game.state.flags[flags.DOV_REPORTED] = True
    # Names the twelfth whatever the day; see issue #18.
    assert ask(dov, "When is the plane coming?").startswith("The twelfth")


def test_teo_speaks_about_the_storm_night_by_what_was_done_about_his_nights():
    def teoAfterTheStorm(flag=None):
        game = FakeGame()
        if flag is not None:
            game.state.flags[flag] = True
        afterTheStormNight(game)
        return ask(people.teo(game), "About the storm night")

    assert "You told her" in teoAfterTheStorm(flags.TOLD_MARIT_ABOUT_TEO)
    assert "you let me have the lights" in teoAfterTheStorm(flags.COVERED_FOR_TEO)
    assert "Don't ask me why" in teoAfterTheStorm()


def test_teo_does_not_hold_back_why_once_he_has_told_you():
    game = FakeGame()
    afterTheStormNight(game)
    game.state.flags[flags.MET_TEO] = True
    teo = people.teo(game)
    ask(teo, "Let's go over the fuel together")

    answer = ask(teo, "About the storm night")
    assert "Don't ask me why" not in answer
    assert "You know why; I told you" in answer


def test_teo_warns_of_the_tank_until_the_storm_night_and_owns_it_after():
    def theFuel(day):
        game = FakeGame()
        game.state.day = day
        game.state.flags[flags.MET_TEO] = True
        return game, ask(people.teo(game), "Let's go over the fuel together")

    game, answer = theFuel(STORM_DAYS[0])
    assert "it runs dry" in answer
    assert game.state.knows(facts.TEOS_NIGHTS)

    game, answer = theFuel(STORM_DAYS[0] + 1)
    assert "it runs dry" not in answer
    assert "That's what ran dry at three" in answer
    assert game.state.knows(facts.TEOS_NIGHTS)


def test_teo_has_nothing_to_say_about_the_storm_night_before_it_passes():
    game = FakeGame()
    game.state.day = STORM_DAYS[0]
    assert "About the storm night." not in questions(people.teo(game))


def test_the_choice_about_teos_nights_closes_once_the_storm_night_has_passed():
    game = FakeGame()
    teo, marit = people.teo(game), people.marit(game)
    game.learn(facts.TEOS_NIGHTS)
    assert "I'll say nothing to Marit. Keep your lights." in questions(teo)
    assert any(q.startswith("Teo's been running") for q in questions(marit))

    afterTheStormNight(game)
    assert "I'll say nothing to Marit. Keep your lights." not in questions(teo)
    assert not any(q.startswith("Teo's been running") for q in questions(marit))


def test_aksel_sends_you_to_marit_until_she_has_told_you_herself():
    game = FakeGame()
    aksel = people.aksel(game)
    assert "Marit signed you off the ship." not in questions(aksel)

    game.learn(facts.AKSELS_WINTER)
    assert "Ask her the rest" in ask(aksel, "Marit signed you off the ship")
    assert not game.state.knows(facts.MARITS_ARITHMETIC)

    game.learn(facts.MARITS_ARITHMETIC)
    assert "Marit signed you off the ship." not in questions(aksel)


def test_aksel_at_the_table_does_not_talk_as_if_he_were_in_the_hut():
    game = FakeGame()
    aksel = people.aksel(game)
    assert "the three of you across there" in ask(aksel, "How are you keeping?")
    assert "He has a stove" in aksel.introduce()

    game.state.akselAt = AKSEL_STATION
    aksel = people.aksel(game)
    assert "across there" not in ask(aksel, "How are you keeping?")
    assert "a chair at your table" in aksel.introduce()
    assert "than that hut" in ask(aksel, "Why were you out there?")


def test_aksel_asked_in_is_still_in_the_hut_until_you_have_crossed():
    game = FakeGame()
    aksel = people.aksel(game)
    assert "than this hut" in ask(aksel, "Why are you out here?")
    ask(aksel, "Come back to the station with me")
    assert "the three of you across there" in ask(aksel, "How are you keeping?")


def test_aksel_at_the_table_remembers_whether_he_walked_in():
    game = FakeGame()
    aksel = people.aksel(game)
    assert "How are you finding the galley?" not in questions(aksel)

    game.state.akselAt = AKSEL_STATION
    assert "Your galley" in ask(aksel, "How are you finding the galley")

    game.state.flags[flags.AKSEL_WALKED_IN] = True
    assert "I had counted too" in ask(aksel, "How are you finding the galley")

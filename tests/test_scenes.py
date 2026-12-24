"""The rows on each place's menu that no playthrough takes: looking around,
sitting up, going back on full rations, the epilogue. One run() each, against
FakeGame, so the time they cost and what they say are pinned down."""

from conftest import FakeGame, ScriptedUI

from overwinter import facts, flags, premise, progression
from overwinter.scenes.bunks import Bunks
from overwinter.scenes.epilogue import Epilogue
from overwinter.scenes.galley import (
    AKSEL_AT_THE_TABLE,
    NOBODY_TALKS_ABOUT_THE_BAY,
    TABLE_TALK,
    Galley,
)
from overwinter.scenes.hut import Hut
from overwinter.scenes.office import Office
from overwinter.scenes.radio import Radio
from overwinter.scenes.shed import Shed
from overwinter.state import (
    AKSEL_HUT,
    AKSEL_STATION,
    EVENING,
    ICE_SAFE_DAY,
    MORNING,
    START_FOOD,
    STATION_MOUTHS,
    State,
)
from overwinter.winter import DAY_LINES
from test_game import SLEEP, TURN_IN


def scene(sceneClass, script, location):
    game = FakeGame(ScriptedUI(list(script)))
    game.state.location = location
    return game, sceneClass(game)


def reasonFor(ui, label):
    _, options, reasons, _ = ui.menus[-1]
    return reasons[options.index(label)]


def test_teo_is_only_there_to_sit_up_with_in_the_evening():
    game, bunks = scene(Bunks, ["Quit"], "bunks")
    assert bunks.run() == "quit"
    assert reasonFor(game.ui, "Sit up with Teo") == "he's out at the shed till evening"


def test_the_journal_is_greyed_until_there_is_something_to_write():
    game, bunks = scene(Bunks, ["Quit", "Quit"], "bunks")
    assert bunks.run() == "quit"
    assert reasonFor(game.ui, "Open your journal") == "nothing to write yet"

    game.state.learn(facts.THE_STORE)
    progression.catchUp(game.state)
    assert bunks.run() == "quit"
    assert reasonFor(game.ui, "Open your journal") is None


def test_opening_the_journal_from_the_bunkroom_goes_there_for_free():
    game, bunks = scene(Bunks, ["Open your journal"], "bunks")
    game.state.learn(facts.THE_STORE)
    progression.catchUp(game.state)
    assert bunks.run() == "journal"
    assert game.state.location == "journal"
    assert game.state.watch == MORNING
    assert game.state.day == 1


def test_the_schedule_is_only_there_to_sit_in_on_in_the_evening():
    game, radio = scene(Radio, ["Quit"], "radio")
    assert radio.run() == "quit"
    assert (
        reasonFor(game.ui, "Sit in on the evening schedule")
        == "the schedule goes out on the evening watch"
    )


def test_sitting_in_on_the_schedule_twice_learns_dovs_game_once():
    game, radio = scene(
        Radio,
        ["Sit in on the evening schedule", "Sit in on the evening schedule"],
        "radio",
    )
    game.state.watch = EVENING
    assert radio.run() == "radio"
    assert game.state.knows(facts.DOVS_GAME)
    assert game.ui.saw("It is not chess.")
    # The evening was the last watch: the night came and the day turned.
    assert game.state.day == 2
    assert game.state.watch == MORNING

    game.state.watch = EVENING
    assert radio.run() == "radio"
    assert game.ui.dialogues[-1].startswith("The weather at twenty hundred")
    assert game.ui.saw("You do not ask. He does not offer.")
    assert game.state.facts == [facts.DOVS_GAME]
    assert game.state.learnedOn(facts.DOVS_GAME) == 1
    assert game.state.day == 3


def test_sitting_up_with_teo_meets_him_and_spends_the_evening():
    game, bunks = scene(Bunks, ["Sit up with Teo"], "bunks")
    game.state.watch = EVENING
    assert bunks.run() == "bunks"
    assert game.state.flags[flags.MET_TEO] is True
    assert game.ui.saw("'I'll just check the generator,'")
    # The evening was the last watch: the night came and the day turned.
    assert game.state.day == 2
    assert game.state.watch == MORNING


def test_looking_over_the_snowmobile_points_at_teos_book_and_costs_a_watch():
    game, shed = scene(Shed, ["Look over the snowmobile"], "shed")
    assert shed.run() == "shed"
    assert game.ui.saw("a maintenance book in Teo's careful hand")
    assert game.state.watch == MORNING + 1
    assert not game.state.facts


def test_quitting_from_the_shed_costs_nothing():
    game, shed = scene(Shed, ["Quit"], "shed")
    assert shed.run() == "quit"
    assert game.state.location == "shed"
    assert game.state.watch == MORNING
    assert not game.state.facts


def test_full_rations_undo_half_rations_and_the_row_turns_back():
    game, galley = scene(
        Galley, ["Put the station back on full rations", "Quit"], "galley"
    )
    game.state.learn(facts.THE_STORE)
    game.state.flags[flags.HALF_RATIONS] = True
    game.state.flags[flags.MARIT_APPROVED_HALF] = True
    assert game.state.dailyRations == 2
    assert galley.run() == "galley"
    assert game.state.flags[flags.HALF_RATIONS] is False
    assert game.ui.saw("Full rations again.")
    assert game.state.watch == MORNING + 1
    assert game.state.dailyRations == 4

    assert galley.run() == "quit"
    assert reasonFor(game.ui, "Put the station on half rations") is None


def test_the_first_morning_count_is_the_store_as_landed():
    game, galley = scene(Galley, ["Count the store"], "galley")
    assert galley.run() == "galley"
    assert game.ui.saw("60 rations. Fifteen days at four")
    assert game.ui.saw("You check the shelf twice. Fifteen.")


def test_a_first_count_put_off_a_week_says_what_is_left(scripted):
    script = (
        ["Start a new game"]
        + TURN_IN
        + SLEEP * 5
        + ["Go to the galley", "Count the store", "Quit"]
    )
    game, ui = scripted(script)
    game.play()
    assert game.state.day == 7
    assert game.state.food == 36
    assert ui.saw("36 rations left, at 4 a day")
    assert ui.saw("You check the shelf twice. 9 days.")
    assert not ui.saw("Fifteen")


def test_a_first_count_with_aksel_at_the_table_divides_by_five():
    game, galley = scene(Galley, ["Count the store"], "galley")
    game.state.akselAt = AKSEL_STATION
    assert galley.run() == "galley"
    assert game.ui.saw("60 rations left, at 5 a day")
    assert game.ui.saw("You check the shelf twice. 12 days.")
    assert not game.ui.saw("Fifteen")


def supperWith(akselAt):
    game, galley = scene(Galley, ["Cook the meal"], "galley")
    game.state.watch = EVENING
    game.state.akselAt = akselAt
    # Pin the draw to the one line that is only true without him.
    drawn = []

    def draw(choices):
        drawn.append(choices)
        return NOBODY_TALKS_ABOUT_THE_BAY

    game.state.draw = draw
    galley.run()
    assert drawn == [TABLE_TALK]
    return game.ui


def test_nobody_keeps_quiet_about_the_bay_with_aksel_at_the_table():
    ui = supperWith(AKSEL_HUT)
    assert ui.saw("Nobody talks about the far side of the bay")

    ui = supperWith(AKSEL_STATION)
    assert not ui.saw("Nobody talks about the far side of the bay")
    assert ui.saw(AKSEL_AT_THE_TABLE)
    # The line is replaced after the draw, so the sequence keeps its shape.
    assert NOBODY_TALKS_ABOUT_THE_BAY in TABLE_TALK


def test_aksel_is_only_at_the_galley_table_once_he_is_at_the_station():
    game, galley = scene(Galley, ["Quit"], "galley")
    assert galley.run() == "quit"
    assert "Talk to Aksel" not in game.ui.menus[-1][1]


def test_talking_to_aksel_at_the_galley_table_costs_no_watch():
    game, galley = scene(
        Galley, ["Talk to Aksel", "How are you finding the galley", "[Back]"], "galley"
    )
    game.state.akselAt = AKSEL_STATION
    assert galley.run() == "galley"
    assert game.ui.saw("Your galley. I am not going to tell you how to run it.")
    # Talking is free, at the table as everywhere else.
    assert game.state.watch == MORNING
    assert game.state.day == 1
    assert not game.ui.script


def test_an_evening_spent_in_the_galley_shows_what_the_night_brought():
    game, galley = scene(Galley, ["Cook the meal"], "galley")
    game.state.day = ICE_SAFE_DAY - 1
    game.state.watch = EVENING
    assert galley.run() == "galley"
    # The night came in the galley, not the bunkroom: the day still turns,
    # the store is still eaten, and the morning's line is still shown.
    assert game.state.day == ICE_SAFE_DAY
    assert game.state.watch == MORNING
    assert game.state.food == START_FOOD - STATION_MOUTHS
    assert game.ui.dialogues[-1] == DAY_LINES[ICE_SAFE_DAY]
    assert game.state.location == "galley"


def test_the_stores_journal_line_stays_true_after_the_store_is_eaten_into():
    assert "started the winter at fifteen days" in facts.text(facts.THE_STORE)
    state = State()
    state.learn(facts.THE_STORE)
    assert "started at fifteen days" in premise.text(state)


def test_looking_around_the_hut_with_aksel_in_it_finds_the_crates():
    game, hut = scene(Hut, ["Look around the hut"], "hut")
    assert game.state.akselAt == AKSEL_HUT
    assert hut.run() == "hut"
    assert game.state.knows(facts.THE_FIFTH)
    assert game.ui.saw("the station's stencil, four of them, one open")
    assert game.state.watch == MORNING + 1
    assert game.state.location == "hut"


def test_the_hut_after_aksel_has_come_in_is_cold_and_has_nobody_to_talk_to():
    game, hut = scene(Hut, ["Look around the hut"], "hut")
    game.state.akselAt = AKSEL_STATION
    assert hut.run() == "hut"
    assert not game.state.knows(facts.THE_FIFTH)
    assert "Talk to Aksel" not in game.ui.menus[-1][1]
    assert "the crates are gone" in game.ui.menus[-1][0]
    assert game.ui.saw("Nothing left in it that was not here in 1961.")


def test_quitting_from_the_hut_keeps_what_the_door_showed_and_costs_nothing():
    game, hut = scene(Hut, ["Quit"], "hut")
    assert hut.run() == "quit"
    # Finding him is the walk in, not the menu: quitting does not undo it.
    assert game.state.knows(facts.THE_FIFTH)
    assert game.state.location == "hut"
    assert game.state.watch == MORNING
    assert game.state.day == 1


def test_opening_the_station_log_and_closing_it_unread_costs_nothing():
    game, office = scene(Office, ["Read the station log", "Close the log"], "office")
    assert office.run() == "office"
    assert "Close the log" in game.ui.menus[-1][1]
    assert game.state.facts == []
    assert game.state.watch == MORNING
    assert game.state.day == 1


def test_the_epilogue_rereads_the_last_page_and_opens_the_journal_for_free():
    game, epilogue = scene(
        Epilogue,
        ["Read the last page again", "Open your journal", "Quit"],
        "epilogue",
    )
    game.state.ending = facts.FIVE_OUT
    assert epilogue.run() == "epilogue"
    assert game.ui.saw("WHAT HAPPENED.")
    assert "five on the plane" in game.ui.menus[-1][0]
    assert epilogue.run() == "journal"
    assert game.state.location == "journal"
    assert epilogue.run() == "quit"
    # Nothing after the ending costs time.
    assert game.state.watch == MORNING
    assert game.state.day == 1

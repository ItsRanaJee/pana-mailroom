from datetime import date

from mailroom.reader import load_subscribers
from mailroom.schedule import next_send
from mailroom.subscribers import Subscriber, count_by_group, count_joined_since

SUBSCRIBERS = "data/subscribers.csv"


def test_counts_24_subscribers_in_total() -> None:
    assert len(load_subscribers(SUBSCRIBERS)[0]) == 24


def test_learners_group_has_8_subscribers() -> None:
    assert count_by_group(load_subscribers(SUBSCRIBERS)[0])["learners"] == 8


def test_builders_group_has_8_subscribers() -> None:
    assert count_by_group(load_subscribers(SUBSCRIBERS)[0])["builders"] == 8


def test_leaders_group_has_8_subscribers() -> None:
    assert count_by_group(load_subscribers(SUBSCRIBERS)[0])["leaders"] == 8


def test_three_joined_in_the_30_days_to_20_november_2026() -> None:
    # Noah, Yuki and Sara.
    assert count_joined_since(load_subscribers(SUBSCRIBERS)[0], date(2026, 11, 20), 30) == 3


def test_next_send_after_20_november_2026_is_7_december() -> None:
    assert next_send(date(2026, 11, 20)) == date(2026, 12, 7)


def test_next_send_after_a_first_monday_is_the_next_months_first_monday() -> None:
    assert next_send(date(2026, 12, 7)) == date(2027, 1, 4)


def test_the_30_day_count_takes_the_run_date_as_a_date() -> None:
    assert count_joined_since(load_subscribers(SUBSCRIBERS)[0], date(2026, 11, 20), 30) == 3


def test_full_name_joins_first_and_last_name() -> None:
    ayesha = Subscriber(
        first_name="Ayesha", last_name="Khan", email="ayesha.khan@example.com",
        group="learners", joined_on=date(2026, 9, 10), consent="form",
    )
    assert ayesha.full_name == "Ayesha Khan"

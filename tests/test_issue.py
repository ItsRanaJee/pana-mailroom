from mailroom.issue import Issue


def test_issue_01_has_one_link_to_the_steep_club() -> None:
    issue = Issue.from_file("issues/issue-01.md")
    assert issue.links == ["https://kettlebird.example/steep-club"]


def test_personalize_greets_by_name_and_leaves_other_placeholders() -> None:
    text = Issue.from_file("issues/issue-01.md").personalize("Ayesha")
    assert "Hi Ayesha," in text
    assert "{{first_name}}" not in text
    assert "{{unsubscribe_url}}" in text

from extract_text import _normalise


def test_normalise_collapses_spaces_and_excess_newlines():
    assert _normalise(" one   two\n\n\n\nthree ") == "one two\n\nthree"

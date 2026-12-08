from cronplain.cli import main


def test_cli_explain(capsys):
    assert main(["0", "9", "*", "*", "*"]) == 0
    assert capsys.readouterr().out.strip() == "At 09:00."


def test_cli_quoted_expression(capsys):
    assert main(["*/15 9-17 * * 1-5"]) == 0
    out = capsys.readouterr().out
    assert "Every 15 minutes" in out


def test_cli_next(capsys):
    assert main(["0 9 * * *", "--next", "2", "--from", "2026-12-09 08:00"]) == 0
    out = capsys.readouterr().out
    assert "2026-12-09 09:00 (Wednesday)" in out
    assert "2026-12-10 09:00 (Thursday)" in out


def test_cli_indonesian(capsys):
    assert main(["0 9 * * *", "--lang", "id"]) == 0
    assert capsys.readouterr().out.strip() == "Pukul 09.00."


def test_cli_invalid(capsys):
    assert main(["99 * * * *"]) == 2
    assert "error:" in capsys.readouterr().err


def test_cli_special(capsys):
    assert main(["@daily"]) == 0
    assert capsys.readouterr().out.strip() == "At 00:00."

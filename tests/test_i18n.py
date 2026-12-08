from app import i18n


def test_translates_with_parameters():
    assert i18n.to_en("Zu viele Fehlversuche. Bitte in 42 s erneut versuchen.") == "Too many failed attempts. Try again in 42 s."
    assert i18n.to_en("Container sonarr nicht gefunden") == "Container sonarr not found"


def test_specific_rule_wins_over_generic():
    assert i18n.to_en("Senden fehlgeschlagen: kein Kanal hat die Nachricht angenommen.") == "Sending failed: no channel accepted the message."
    assert i18n.to_en("Senden fehlgeschlagen: boom") == "Sending failed: boom"


def test_unknown_text_passes_through():
    assert i18n.to_en("something else") == "something else"
    assert i18n.to_en({"x": 1}) == {"x": 1}


def test_language_detection():
    assert i18n.wants_en({"x-lang": "en"})
    assert not i18n.wants_en({"x-lang": "de", "accept-language": "en-US"})
    assert i18n.wants_en({"accept-language": "en-US,en;q=0.9"})

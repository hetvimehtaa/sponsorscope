"""PII redaction tests. Synthetic strings only."""

from sponsorscope.guardrails.pii import redact


def test_redacts_email_phone_and_contact_name():
    text = "Contact Jane Smith on 020 7946 0958 or +44 7700 900123, jane.smith@agency.co.uk"
    out = redact(text)
    assert "jane.smith@agency.co.uk" not in out and "[EMAIL]" in out
    assert "7946" not in out and "900123" not in out
    assert "Jane Smith" not in out and "Contact [NAME]" in out


def test_keeps_salary_numbers():
    assert redact("Salary £28,000 - £32,000, 37.5 hours") == "Salary £28,000 - £32,000, 37.5 hours"


def test_empty():
    assert redact(None) == ""

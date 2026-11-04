from gedbench.validation.rules import (
    amounts_consistent,
    luhn_complete,
    luhn_valid,
    siret_valid,
    vat_from_siren,
    vat_valid,
)


def test_luhn_known_siren():
    assert luhn_valid("732829320")  # SIREN publié (exemple INSEE)
    assert not luhn_valid("732829321")


def test_luhn_complete_roundtrip():
    for prefix in ["12345678", "98765432", "00000001"]:
        assert luhn_valid(luhn_complete(prefix))


def test_siret():
    siren = luhn_complete("40483304")
    siret = luhn_complete(siren + "0001")
    assert siret_valid(siret)
    assert not siret_valid(siret[:-1] + str((int(siret[-1]) + 1) % 10))
    assert not siret_valid("123")


def test_vat_known_value():
    # Exemple officiel : SIREN 404833048 -> FR83404833048
    assert vat_from_siren("404833048") == "FR83404833048"
    assert vat_valid("FR 83 404833048", siren="40483304800010")
    assert not vat_valid("FR84404833048")
    assert not vat_valid("FR83404833048", siren="123456789")


def test_amounts():
    assert amounts_consistent(100.0, 20.0, 120.0)
    assert not amounts_consistent(100.0, 20.0, 121.0)
    assert not amounts_consistent(None, 20.0, 120.0)


def test_repair_invoice_number():
    from gedbench.validation.rules import repair_invoice_number

    assert repair_invoice_number("INVO046490") == "INV0046490"
    assert repair_invoice_number("|2024/009760") == "2024/009760"
    assert repair_invoice_number("FAC-2024-93955") == "FAC-2024-93955"
    assert repair_invoice_number(None) is None

"""CEDA name matching (no network)."""
from app import data
from scripts import fetch_ceda_arrivals as ceda


def test_market_names_match_across_sources():
    assert data._norm_market("Pune(Pimpri) APMC") == data._norm_market("Pune(Pimpri)")
    assert data._norm_market("Pune(Pimpri)") != data._norm_market("Pune(Manjri)")
    assert data._norm_market("Kolar ") == data._norm_market("KOLAR")


def test_district_names_match_across_sources():
    assert ceda.norm("Bangalore Urban") == ceda.norm("Bangalore")
    assert ceda.norm("Kolar") == "kolar"

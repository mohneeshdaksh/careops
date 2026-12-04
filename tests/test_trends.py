from pathways.ivf.models import LabResult
from pathways.ivf.trends import get_lab_trend


def test_trend_shows_values_and_change():
    labs = [
        LabResult("estradiol", 850, "pg/mL"),
        LabResult("progesterone", 1, "pg/mL"),
        LabResult("estradiol", 2100, "pg/mL"),
        LabResult("estradiol", 5000, "pg/mL"),
    ]
    assert get_lab_trend(labs, "estradiol") == "estradiol: 850 -> 2100 -> 5000 pg/mL (change since previous: +2900)"


def test_single_result_has_no_trend():
    labs = [LabResult("estradiol", 850, "pg/mL")]
    assert get_lab_trend(labs, "estradiol") == "estradiol: only one result, 850 pg/mL"


def test_missing_test():
    assert get_lab_trend([], "estradiol") == "No results for estradiol"


def test_mixed_units_are_not_compared():
    labs = [
        LabResult("estradiol", 850, "pg/mL"),
        LabResult("estradiol", 3000, "pmol/L")
        ]
    assert "Cannot compare" in get_lab_trend(labs, "estradiol")

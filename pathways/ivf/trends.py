from pathways.ivf.models import LabResult


def get_lab_trend(labs: list[LabResult], test_name: str) -> str:
    matching = [lab for lab in labs if lab.test_name.lower() == test_name.lower()]

    if not matching:
        return f"No results for {test_name}"
    if len({lab.unit for lab in matching}) > 1:
        return f"Cannot compare {test_name}: results use different units"

    unit = matching[0].unit
    if len(matching) == 1:
        return f"{test_name}: only one result, {matching[0].value} {unit}"

    change = matching[-1].value - matching[-2].value
    values = " -> ".join(str(lab.value) for lab in matching)
    return f"{test_name}: {values} {unit} (change since previous: {change:+g})"

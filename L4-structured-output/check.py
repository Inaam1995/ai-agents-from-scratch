"""What both programs do with a filled form: check it in code, and write its lines to a CSV.

A schema guarantees the shape of a form. It says nothing about whether the values are true.
"""
import csv


def adds_up(form):
    """Do the lines of the invoice come to its total? Code can check that. A model need not."""
    lines = sum(item["quantity"] * item["unit_price"] for item in form["items"])
    return abs(lines - form["total"]) < 0.005


def differs(form, truth):
    """The fields that are not what the invoice says. The wording of a description is not compared."""
    amounts = lambda f: [(item["quantity"], item["unit_price"]) for item in f["items"]]
    wrong = [name for name in ("supplier", "invoice_number", "date") if form[name].lower() != truth[name].lower()]
    # Numbers are compared as numbers: 288 and 288.0 are the same total.
    return wrong + (["total"] if form["total"] != truth["total"] else []) + (["items"] if amounts(form) != amounts(truth) else [])


if __name__ == "__main__":  # python check.py: the check, checked
    read = {"supplier": "A", "invoice_number": "1", "date": "2026-01-01", "items": [{"description": "x", "quantity": 2, "unit_price": 1.5}], "total": 3}
    assert adds_up(read) and not adds_up({**read, "total": 4})
    assert differs(read, {**read, "supplier": "a", "total": 3.0}) == []
    assert differs(read, {**read, "date": "2026-01-02", "total": 4}) == ["date", "total"]
    print("check.py: ok")


def write_rows(forms, path):
    """One row for each line of each invoice, as a spreadsheet wants it."""
    with open(path, "w", newline="") as file:
        rows = csv.writer(file)
        rows.writerow(["supplier", "invoice_number", "date", "description", "quantity", "unit_price", "adds_up"])
        for form in forms:
            for item in form["items"]:
                rows.writerow([form["supplier"], form["invoice_number"], form["date"], item["description"], item["quantity"], item["unit_price"], adds_up(form)])

"""Episode 3: the rules at the door, written with GX Core. They come from October, the price list and the clinics' agreement to send one day per file."""
import great_expectations.expectations as gxe
from great_expectations.expectations.row_conditions import Column

COLUMNS = ["claim_id", "member_no", "clinic_code", "visit_date", "visit_type", "medicine_code", "quantity", "amount_ksh"]
# The highest and lowest amount October saw for each kind of visit, with a little room
LIMITS = {"consultation": (500, 4000), "lab": (300, 7000), "dental": (1000, 18000), "optical": (1500, 21000)}

def file_rules(day):
    """If one of these fails, the whole file goes back."""
    return [gxe.ExpectTableColumnsToMatchSet(column_set=COLUMNS),
            gxe.ExpectTableRowCountToBeBetween(min_value=1),
            gxe.ExpectColumnValuesToBeInSet(column="visit_date", value_set=[day])]

def row_rules():
    """If one of these fails, those rows are set aside."""
    out = [gxe.ExpectColumnValuesToNotBeNull(column="amount_ksh"),
           gxe.ExpectColumnValuesToMatchRegex(column="member_no", regex=r"^\d{7}$"),
           gxe.ExpectColumnPairValuesToBeEqual(column_A="amount_ksh", column_B="list_price", row_condition=Column("visit_type") == "pharmacy")]
    return out + [gxe.ExpectColumnValuesToBeBetween(column="amount_ksh", min_value=a, max_value=b, row_condition=Column("visit_type") == k) for k, (a, b) in LIMITS.items()]

def payment_rules(day):
    return [gxe.ExpectTableRowCountToBeBetween(min_value=1), gxe.ExpectColumnValuesToBeInSet(column="paid_date", value_set=[day])]

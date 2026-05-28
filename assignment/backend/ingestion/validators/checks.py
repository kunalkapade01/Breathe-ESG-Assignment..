from decimal import Decimal
from django.utils import timezone
from records.models import ValidationFlag

def run_validation_checks(record, batch):
    """
    Validates a parsed EmissionRecord, generating ValidationFlags where necessary.
    Returns a list of created ValidationFlag instances.
    """
    flags = []

    # Check 1: Negative Quantities
    if record.raw_quantity < 0:
        flags.append(ValidationFlag(
            record=record,
            batch=batch,
            field_name='raw_quantity',
            flag_type=ValidationFlag.FlagType.NEGATIVE_QUANTITY,
            severity=ValidationFlag.Severity.INFO,
            message="Negative quantity detected. This represents a return, reversal, or negative adjustment."
        ))

    # Check 2: Missing Core Values
    if not record.activity_date:
        flags.append(ValidationFlag(
            record=record,
            batch=batch,
            field_name='activity_date',
            flag_type=ValidationFlag.FlagType.MISSING_VALUE,
            severity=ValidationFlag.Severity.ERROR,
            message="Activity date is missing or could not be parsed."
        ))

    # Check 3: Date out of range (future date or very old date)
    if record.activity_date:
        if record.activity_date > timezone.now().date():
            flags.append(ValidationFlag(
                record=record,
                batch=batch,
                field_name='activity_date',
                flag_type=ValidationFlag.FlagType.DATE_OUT_OF_RANGE,
                severity=ValidationFlag.Severity.ERROR,
                message=f"Activity date {record.activity_date} is in the future."
            ))
        elif record.activity_date.year < 2015:
            flags.append(ValidationFlag(
                record=record,
                batch=batch,
                field_name='activity_date',
                flag_type=ValidationFlag.FlagType.DATE_OUT_OF_RANGE,
                severity=ValidationFlag.Severity.WARNING,
                message=f"Activity date {record.activity_date} is older than expected reporting window."
            ))

    # Check 4: Suspicious large values (statistical outlier check helper)
    if record.normalized_quantity > Decimal('500000'):
        flags.append(ValidationFlag(
            record=record,
            batch=batch,
            field_name='normalized_quantity',
            flag_type=ValidationFlag.FlagType.SUSPICIOUS_VALUE,
            severity=ValidationFlag.Severity.WARNING,
            message=f"Extremely high quantity ({record.normalized_quantity} {record.normalized_unit}) detected. Please verify scale."
        ))

    # Check 5: Missing emission factor or calculation failure
    if not record.co2e_kg or record.co2e_kg == 0:
        flags.append(ValidationFlag(
            record=record,
            batch=batch,
            field_name='co2e_kg',
            flag_type=ValidationFlag.FlagType.MISSING_VALUE,
            severity=ValidationFlag.Severity.ERROR,
            message="CO2e calculation failed or returned zero. Missing matching emission factors."
        ))

    return flags

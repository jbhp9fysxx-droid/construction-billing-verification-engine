from pathlib import Path
from datetime import datetime


def write_verification_report(paths, config_param, metrics_summary):
    """
    Writes a business-facing Contractor RA Bill Verification Report.

    This report does not approve/reject the bill.
    It presents verification evidence for QS / PMC / Owner review.
    """

    # --------------------------------------------------
    # Setup
    # --------------------------------------------------
    report_path = Path(paths["output_dir"]) / "verification_report.txt"

    findings = metrics_summary.get("findings", [])
    warnings = metrics_summary.get("warnings", [])

    rule_pack = config_param.get("rule_pack", {})
    version = rule_pack.get("version", "unknown")

    now = datetime.now().strftime("%d-%b-%Y %I:%M %p")

    # --------------------------------------------------
    # Overall Verification Result
    # --------------------------------------------------
    # The engine never approves or rejects a bill.
    # It only determines whether further review is required.
    # --------------------------------------------------

    verification_status = (
        "ISSUES IDENTIFIED"
        if findings
        else "NO ISSUES IDENTIFIED"
    )

    overall_result = (
        "REVIEW REQUIRED"
        if findings
        else "VERIFIED"
    )

    # --------------------------------------------------
    # Count findings by severity
    # --------------------------------------------------
    severity_counts = {
        "Critical": 0,
        "Major": 0,
        "Minor": 0
    }

    for finding in findings:
        severity = finding.get("severity", "Minor")

        if severity in severity_counts:
            severity_counts[severity] += 1
        else:
            severity_counts["Minor"] += 1

    # --------------------------------------------------
    # Build report lines
    # --------------------------------------------------
    lines = []

    lines.append("=" * 90)
    lines.append("CONTRACTOR RA BILL VERIFICATION REPORT")
    lines.append("=" * 90)
    lines.append("")

    # --------------------------------------------------
    # Verification Summary
    # --------------------------------------------------
    lines.append("VERIFICATION SUMMARY")
    lines.append("-" * 90)
    lines.append(f"Project                  : {Path(paths['project_dir']).name}")
    lines.append(f"RA Bill                  : {metrics_summary.get('ra_bill_no', 'N/A')}")
    lines.append(f"Billing Month            : {metrics_summary.get('billing_month', 'N/A')}")
    lines.append(f"Verification Status      : {verification_status}")
    lines.append(f"Overall Result           : {overall_result}")
    lines.append("")
    lines.append(f"Rows Verified            : {metrics_summary['total_records']}")
    lines.append(f"Rows Passed              : {metrics_summary['rows_loaded']}")
    lines.append(f"Rows Requiring Review    : {metrics_summary['rows_rejected']}")
    lines.append("")

    lines.append("FINDINGS SUMMARY")
    lines.append("-" * 90)
    lines.append(f"Critical Findings        : {severity_counts.get('Critical', 0)}")
    lines.append(f"Major Findings           : {severity_counts.get('Major', 0)}")
    lines.append(f"Minor Findings           : {severity_counts.get('Minor', 0)}")
    lines.append(f"Warnings                 : {len(warnings)}")
    lines.append("")

    # --------------------------------------------------
    # Verification Findings
    # --------------------------------------------------
    lines.append(f"VERIFICATION FINDINGS ({len(findings)})")
    lines.append("-" * 90)

    if findings:
        header = (
            f"{'Row':<6}"
            f"{'Item Code':<15}"
            f"{'Description':<25}"
            f"{'Severity':<12}"
            f"{'Finding':<30}"
            f"{'Details'}"
        )

        lines.append(header)
        lines.append("-" * 130)

        for finding in findings:
            # --------------------------------------------------
            # Print the main finding row
            # --------------------------------------------------
            lines.append(
                f"{str(finding.get('row_number', '')):<6}"
                f"{finding.get('item_code', ''):<15}"
                f"{finding.get('description', '')[:24]:<25}"
                f"{finding.get('severity', ''):<12}"
                f"{finding.get('title', ''):<30}"
            )

            # --------------------------------------------------
            # Print Details underneath for better readability
            # --------------------------------------------------
            details = finding.get("details", "")

            detail_parts = [
                part.strip()
                for part in details.split(",")
            ]

            for part in detail_parts:
                lines.append(f"{'':<58}{part}")

            lines.append("")
    else:
        lines.append("No verification findings detected.")

    lines.append("")

    # --------------------------------------------------
    # Verification Warnings
    # --------------------------------------------------
    lines.append(f"VERIFICATION WARNINGS ({len(warnings)})")
    lines.append("-" * 90)

    if warnings:
        for idx, warning in enumerate(warnings, start=1):
            lines.append(f"{idx}. Warning                : {warning.get('title', '')}")
            lines.append(f"   Severity               : {warning.get('severity', 'Warning')}")
            lines.append(f"   Details                : {warning.get('details', '')}")
            lines.append("")
    else:
        lines.append("No warnings detected.")
        lines.append("")

    # --------------------------------------------------
    # Verification Checklist
    # --------------------------------------------------
    lines.append("VERIFICATION CHECKLIST")
    lines.append("-" * 90)
    lines.append("File Validation              : ✓ Passed")
    lines.append("Header Validation            : ✓ Passed")

    lines.append(
        f"Arithmetic Verification      : "
        f"{'⚠ Findings Identified' if metrics_summary['arith_fail'] else '✓ Passed'}"
    )

    lines.append(
        f"BOQ Item Verification        : "
        f"{'⚠ Findings Identified' if metrics_summary['missing_item_fail'] else '✓ Passed'}"
    )

    lines.append(
        f"Rate Verification            : "
        f"{'⚠ Findings Identified' if metrics_summary['rate_fail'] else '✓ Passed'}"
    )

    lines.append(
        f"Quantity Verification        : "
        f"{'⚠ Findings Identified' if metrics_summary['qty_fail'] else '✓ Passed'}"
    )

    lines.append(
        f"Submission Timeline Check    : "
        f"{'⚠ Warning' if warnings else '✓ Passed'}"
    )

    lines.append("")

    # --------------------------------------------------
    # Audit Information
    # --------------------------------------------------
    lines.append("AUDIT INFORMATION")
    lines.append("-" * 90)
    lines.append(f"Validation Timestamp         : {now}")
    lines.append(f"Verification Engine Version  : {version}")
    lines.append(f"Processed By                 : System")
    lines.append("=" * 90)
    lines.append("END OF REPORT")
    lines.append("=" * 90)

    # --------------------------------------------------
    # Write Report
    # --------------------------------------------------
    report_path.write_text("\n".join(lines))

    return str(report_path)
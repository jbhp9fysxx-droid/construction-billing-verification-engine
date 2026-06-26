# Construction Billing Verification Engine

A configurable Python-based verification engine for validating contractor RA Bills against approved BOQs and cumulative ledgers.

The engine is designed to support independent RA Bill verification before approval by developers, owners, PMCs, and QS teams.

## Purpose

Contractor RA Bills often require manual verification against:

* Approved BOQ items
* Contract rates
* Claimed quantities
* Previous cumulative claims
* Arithmetic calculations
* Backdated or revised submissions

This project automates those checks and generates an audit-ready verification report highlighting rows that require review.

## Key Features

* BOQ-based item validation
* Contract rate verification
* Arithmetic verification
* Cumulative quantity validation
* Out-of-order RA Bill handling
* Same-month resubmission handling using upsert logic
* Backdated submission warning
* Structured verification findings
* Severity classification
* Professional verification report
* Audit information and processing summary
* Config-driven validation rules
* Modular Python architecture

## Product Positioning

Independent RA Bill Verification before Approval.

The engine does not approve or reject bills.
It presents evidence, findings, and warnings so QS / PMC / owner-side reviewers can make informed decisions.

## Verification Report Output

The generated report includes:

* Verification Summary
* Findings Summary
* Verification Findings
* Verification Warnings
* Verification Checklist
* Audit Information

Example findings include:

* BOQ Quantity Exceeded
* Item Not Found in BOQ
* Rate Mismatch
* Arithmetic Mismatch
* Invalid Numeric Value
* Backdated Submission Warning

## Folder Structure

```text
construction-billing-verification-engine/

├── config/
│   └── pipeline_config_pwd_v0.json
│
├── core/
│   ├── config_loader.py
│   ├── file_validations.py
│   ├── logging_factory.py
│   ├── path_builder.py
│   ├── project_selector.py
│   ├── reader.py
│   ├── schema_validations.py
│   ├── upsert_writer.py
│   └── writer.py
│
├── industries/
│   └── pwd/
│       ├── loaders/
│       ├── reporting/
│       ├── updaters/
│       └── validators/
│
├── scripts/
│   ├── create_client.py
│   ├── create_project.py
│   ├── main.py
│   └── main_v2.py
│
└── README.md
```

## Current Version

```text
v1.0.0
Construction Billing Verification Engine
```

## How to Run

From the project root:

```bash
python -m scripts.main_v2
```

## Runtime Data

Runtime files are excluded from Git using `.gitignore`.

The `runtime/` folder is used for:

* Client folders
* Project folders
* BOQ master files
* RA Bill inbound files
* Generated outputs
* Archives
* Logs

This prevents customer or test data from being committed to the repository.

## Validation Rules

| Rule                  | Description                                                                |
| --------------------- | -------------------------------------------------------------------------- |
| BOQ Item Check        | Verifies that each RA Bill item exists in the approved BOQ                 |
| Rate Check            | Verifies claimed rate against approved BOQ contract rate                   |
| Arithmetic Check      | Verifies quantity × rate = claimed amount                                  |
| Quantity Check        | Verifies cumulative claimed quantity does not exceed approved BOQ quantity |
| Resubmission Handling | Replaces same-month item values and recalculates cumulative quantities     |
| Out-of-Order Handling | Supports older RA Bills submitted after newer months                       |
| Backdated Warning     | Flags when incoming billing month is older than the latest processed month |

## Future Roadmap

This engine is intended to become the backend validation component of a web-based Construction Billing Verification Platform.

Planned next phase:

* FastAPI backend
* React frontend
* PostgreSQL database
* User authentication
* Project management
* BOQ upload
* RA Bill upload
* Web-based verification report
* Project history
* Dashboard and analytics

## Status

CLI verification engine is feature-complete for v1.0.0.

Future changes to this repository should primarily be:

* Bug fixes
* Customer-requested validation rules
* Performance improvements
* Integration work for the web platform


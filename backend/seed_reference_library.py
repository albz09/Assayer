import os
from datetime import datetime, timezone

from app.database import SessionLocal
from app.models.legal import LegalDocument

LIBRARY_DIR = "/storage/legal-library"

DOCUMENTS = [
    {
        "title": "Employment Contract Reference Checklist",
        "category": "Employment",
        "filename": "employment-contract-reference-checklist.md",
        "content": """# Employment Contract Reference Checklist

This is general reference material only. Obtain advice from a qualified Australian employment lawyer before using or signing an employment contract.

## Core details to confirm

- Full legal name of employer and employee
- Position title and reporting line
- Employment type: full-time, part-time, casual or fixed-term
- Commencement date
- Place of work and whether remote work is permitted
- Probation period and review process

## Pay and conditions

- Annual salary or hourly rate
- Payment frequency and method
- Superannuation arrangements
- Allowances, bonuses, commissions or incentives
- Ordinary hours, overtime, penalties and break entitlements
- Applicable modern award or enterprise agreement

## Leave entitlements

- Annual leave
- Personal, carer's and compassionate leave
- Long service leave
- Parental leave
- Public holidays
- Notice periods and redundancy entitlements

## Role expectations

- Key duties and responsibilities
- Performance expectations and review process
- Confidentiality obligations
- Conflict-of-interest requirements
- Use of company property, systems and data

## Ending employment

- Notice required by employee
- Notice required by employer
- Grounds for summary dismissal
- Return of property and access revocation
- Final pay, unused leave and superannuation

## Review before signing

- Award or enterprise agreement coverage
- Minimum wage and National Employment Standards compliance
- Restrictive covenants, if any
- Intellectual property ownership
- Dispute resolution process
"""
    },
    {
        "title": "Residential Tenancy Agreement Reference Checklist",
        "category": "Real Estate",
        "filename": "residential-tenancy-reference-checklist.md",
        "content": """# Residential Tenancy Agreement Reference Checklist

This is general reference material only. Residential tenancy law differs by Australian state and territory. Use the relevant state authority-approved form where required.

## Parties and property

- Full names of landlord and tenant
- Property address
- Start date and end date, if fixed-term
- Rent amount, payment frequency and payment method
- Rental bond amount and lodgement details

## Occupancy terms

- Number of approved occupants
- Whether pets are permitted and any conditions
- Whether subletting is permitted
- Access and inspection notice requirements
- Repairs and maintenance responsibilities

## Money and costs

- Rent in advance
- Bond and where it must be lodged
- Utility responsibility: electricity, gas, water, internet
- Council rates and strata levies
- Cost of damage beyond fair wear and tear

## Ending the tenancy

- Notice period required by tenant
- Notice period required by landlord
- Grounds for ending a tenancy
- Final inspection process
- Bond refund process

## Important checks

- Use the correct state or territory tenancy agreement
- Ensure the agreement complies with local residential tenancy legislation
- Provide required disclosure documents
- Record property condition at commencement and end
- Keep receipts and written communication
"""
    },
    {
        "title": "Real Estate Sale Contract Reference Checklist",
        "category": "Real Estate",
        "filename": "real-estate-sale-contract-reference-checklist.md",
        "content": """# Real Estate Sale Contract Reference Checklist

This is general reference material only. Property sale contracts are jurisdiction-specific and should be reviewed by a qualified conveyancer or property lawyer.

## Property details

- Full property address and title reference
- Included fixtures and fittings
- Excluded items
- Boundaries, easements, covenants and encumbrances
- Zoning and permitted use

## Price and payment

- Purchase price
- Deposit amount and holder of deposit
- Balance due at settlement
- Adjustments for rates, water, strata levies and rent

## Conditions

- Finance approval deadline
- Building and pest inspection deadline
- Due diligence period
- Sale of another property condition, if applicable
- Settlement date and location

## Risk and completion

- Insurance responsibility before settlement
- Access for final inspection
- Default and termination rights
- Penalty interest provisions
- Possession at settlement

## Documents to review

- Contract of sale
- Vendor disclosure documents
- Title search
- Planning certificates
- Strata report, if applicable
- Building inspection report
- Pest inspection report
"""
    },
    {
        "title": "Independent Contractor Agreement Reference Checklist",
        "category": "Commercial",
        "filename": "independent-contractor-reference-checklist.md",
        "content": """# Independent Contractor Agreement Reference Checklist

This is general reference material only. Contractor arrangements can be reclassified as employment depending on the real working relationship. Obtain legal and tax advice before use.

## Parties and services

- Legal names and ABNs, where applicable
- Clear description of services
- Deliverables, milestones and deadlines
- Location and method of work

## Payment

- Fixed fee, hourly rate, day rate or milestone payment
- Invoice requirements and payment terms
- GST treatment
- Expenses and reimbursement rules
- Late-payment interest, if any

## Independent contractor status

- Contractor controls how work is performed
- Contractor may work for other clients, unless restricted
- Contractor supplies own tools or equipment, where appropriate
- No employee entitlements such as annual leave or superannuation, unless legally required

## Intellectual property

- Ownership of pre-existing materials
- Ownership of work created under the agreement
- Licence rights needed by each party
- Moral rights considerations

## Confidentiality and termination

- Confidential information definition
- Non-disclosure obligations
- Termination notice
- Payment for completed work
- Return or deletion of confidential material
"""
    },
    {
        "title": "Mutual Non-Disclosure Agreement Reference Checklist",
        "category": "Commercial",
        "filename": "mutual-nda-reference-checklist.md",
        "content": """# Mutual Non-Disclosure Agreement Reference Checklist

This is general reference material only. Have an NDA reviewed before sharing commercially sensitive information.

## Parties

- Full legal names
- ABN or ACN, where applicable
- Contact details for notices

## Confidential information

- Clear definition of confidential information
- Information disclosed in writing, verbally or electronically
- Marking requirements, if any
- Exclusions such as public information or independently developed information

## Obligations

- Use information only for the stated purpose
- Limit access to need-to-know personnel
- Apply reasonable security measures
- Return or destroy information on request

## Duration

- Confidentiality period
- Survival of obligations after termination
- Whether some obligations continue indefinitely

## Other terms

- Permitted disclosures, such as legal or professional advisers
- Intellectual property ownership
- No licence granted by disclosure
- Governing law and dispute resolution
"""
    },
    {
        "title": "Service Agreement Reference Checklist",
        "category": "Commercial",
        "filename": "service-agreement-reference-checklist.md",
        "content": """# Service Agreement Reference Checklist

This is general reference material only. Tailor service agreements to the actual services, risks and regulatory requirements.

## Services

- Detailed scope of services
- Deliverables and acceptance criteria
- Timelines and milestones
- Service levels, if relevant
- Change-request process

## Fees

- Fees, rates or retainer
- Invoicing schedule
- Payment terms
- Expenses
- Taxes and GST

## Responsibilities

- Client responsibilities
- Provider responsibilities
- Dependencies and delays
- Access to systems, data and personnel

## Risk allocation

- Limitation of liability
- Indemnities
- Insurance requirements
- Confidentiality
- Data protection and privacy

## Term and termination

- Commencement date
- Initial term
- Renewal process
- Termination for convenience
- Termination for breach
- Transition and handover obligations
"""
    },
    {
        "title": "Privacy and Data Handling Reference Checklist",
        "category": "Compliance",
        "filename": "privacy-data-handling-reference-checklist.md",
        "content": """# Privacy and Data Handling Reference Checklist

This is general reference material only. Australian privacy obligations depend on the organisation, data type and applicable legislation.

## Data collection

- What personal information is collected
- Why it is collected
- Legal basis or consent basis
- Whether sensitive information is involved
- Direct collection notice

## Data use and disclosure

- Primary purpose of use
- Secondary use or disclosure
- Third-party processors
- Overseas disclosure
- Marketing and opt-out processes

## Security

- Access controls
- Multi-factor authentication
- Encryption at rest and in transit
- Logging and monitoring
- Vendor security review

## Retention and access

- Retention periods
- Secure deletion process
- Data subject access process
- Correction process
- Complaint-handling process

## Incident response

- Detection and escalation process
- Containment steps
- Notification assessment
- Record of incidents
- Lessons learned review
"""
    },
]

def main():
    os.makedirs(LIBRARY_DIR, exist_ok=True)
    db = SessionLocal()

    created = 0
    skipped = 0

    for item in DOCUMENTS:
        existing = (
            db.query(LegalDocument)
            .filter(LegalDocument.title == item["title"])
            .first()
        )

        if existing:
            skipped += 1
            continue

        path = os.path.join(LIBRARY_DIR, item["filename"])

        with open(path, "w", encoding="utf-8") as output:
            output.write(item["content"])

        document = LegalDocument(
            title=item["title"],
            filename=item["filename"],
            category=item["category"],
            uploaded_by="system",
        )

        db.add(document)
        created += 1

    db.commit()
    db.close()

    print(f"Reference library complete. Created: {created}. Skipped: {skipped}.")

if __name__ == "__main__":
    main()

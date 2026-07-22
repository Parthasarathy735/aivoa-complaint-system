"""
Seeds the database with realistic (fabricated) pharmaceutical complaint
records so the frontend has data to demo against immediately.

Run with:  python -m app.seed_data
"""
from datetime import datetime, timedelta

from app.database import SessionLocal, Base, engine
from app import models

SAMPLE_COMPLAINTS = [
    dict(
        complaint_number="CMP-2026-0001",
        raw_text=(
            "Hello, I am writing regarding batch B-2245 of Amoxicillin 500mg "
            "capsules. Several capsules in the bottle appear to have a yellowish "
            "discoloration compared to the rest. Patient has not consumed the "
            "affected capsules. Please advise. Regards, Pharmacy Care Ltd, "
            "contact: pharmacycare@example.com"
        ),
        source_channel="EMAIL",
        customer_name="Pharmacy Care Ltd",
        customer_contact="pharmacycare@example.com",
        product_name="Amoxicillin 500mg Capsules",
        product_type=models.ProductType.FDF,
        batch_number="B-2245",
        description="Discoloration observed in a subset of capsules within a single bottle from batch B-2245.",
        status=models.ComplaintStatus.UNDER_REVIEW,
        risk_level=models.RiskLevel.MAJOR,
    ),
    dict(
        complaint_number="CMP-2026-0002",
        raw_text=(
            "Complaint intake (phone transcript): Customer reports that the "
            "outer carton of Paracetamol 650mg tablets, batch B-3110, arrived "
            "crushed and the tamper-evident seal on two strips was broken. "
            "Tablets appear physically intact. No adverse reaction reported."
        ),
        source_channel="MANUAL",
        customer_name="MedSupply Distributors",
        customer_contact="+91-9876543210",
        product_name="Paracetamol 650mg Tablets",
        product_type=models.ProductType.FDF,
        batch_number="B-3110",
        description="Carton damage and broken tamper-evident seal reported on delivery; tablets intact.",
        status=models.ComplaintStatus.CAPA_ASSIGNED,
        risk_level=models.RiskLevel.MINOR,
    ),
    dict(
        complaint_number="CMP-2026-0003",
        raw_text=(
            "Subject: Urgent - Sterility concern, Batch API-7781\n\n"
            "Our lab received API-7781 (Ciprofloxacin HCl) and observed visible "
            "particulate matter in two of the drums during incoming QC sampling. "
            "Requesting immediate investigation and CoA re-verification."
        ),
        source_channel="EMAIL",
        customer_name="Zenith Formulations Pvt Ltd",
        customer_contact="qc@zenithformulations.example",
        product_name="Ciprofloxacin HCl",
        product_type=models.ProductType.API,
        batch_number="API-7781",
        description="Visible particulate matter found in incoming API drums during QC sampling; potential sterility/contamination concern.",
        status=models.ComplaintStatus.INVESTIGATION,
        risk_level=models.RiskLevel.CRITICAL,
    ),
]


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(models.Complaint).count() > 0:
            print("Complaints already seeded, skipping.")
            return
        for i, row in enumerate(SAMPLE_COMPLAINTS):
            complaint = models.Complaint(
                date_of_complaint=datetime.utcnow() - timedelta(days=10 - i),
                **row,
            )
            db.add(complaint)
        db.commit()
        print(f"Seeded {len(SAMPLE_COMPLAINTS)} sample complaints.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()

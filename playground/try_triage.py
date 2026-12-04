import asyncio

from dotenv import load_dotenv

load_dotenv()

from pathways.ivf.models import LabResult
from pathways.ivf.triage import triage_labs

labs = [
    LabResult("estradiol", 850, "pg/mL"),
    LabResult("estradiol", 2100, "pg/mL"),
    LabResult("estradiol", 5000, "pg/mL"),
    LabResult("progesterone", 0.8, "ng/mL"),
]

print(asyncio.run(triage_labs(labs)))

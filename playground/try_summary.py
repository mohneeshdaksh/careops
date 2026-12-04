import asyncio

from dotenv import load_dotenv

load_dotenv()

from pathways.ivf.activities import summarize_labs
from pathways.ivf.models import LabResult

labs = [
    LabResult("estradiol", 5000, "pg/mL"),
    LabResult("progesterone", 3, "ng/mL"),
]

print(asyncio.run(summarize_labs(labs)))

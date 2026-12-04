from anthropic import AsyncAnthropic
from temporalio import activity
from langfuse import get_client

from pathways.ivf.models import LabResult, LabSummary

MODEL = "claude-haiku-5-5"

SYSTEM_PROMPT = (
    "You summarize synthetic IVF lab results for a fertility doctor. "
    "State only the test names, values and units you were given, briefly. "
    "Do not interpret them: never call a value high, low, normal, elevated or abnormal, "
    "and never compare it to reference ranges or cycle phases. "
    "Never add medical facts that are not in the input. "
    "Never recommend doses, treatment changes, or diagnoses. "
    "A separate rule-based system flags risky values, and the doctor makes all clinical decisions."
)


@activity.defn
async def summarize_labs(labs: list[LabResult]) -> LabSummary:
    lab_lines = "\n".join(f"- {lab.test_name}: {lab.value} {lab.unit}" for lab in labs)
    user_message = f"Summarize these lab results:\n{lab_lines}"

    langfuse = get_client()
    with langfuse.start_as_current_observation(
        as_type="span",
        name="summarize-labs",
    ) as span:
        span.update(
            input={"system": SYSTEM_PROMPT, "user": user_message}
        )

        client = AsyncAnthropic(max_retries=0)
        response = await client.messages.parse(
            model=MODEL,
            max_tokens=4000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
            output_format=LabSummary,
        )

        span.update(
            output=response.parsed_output,
            metadata={"stop_reason": response.stop_reason},
        )

    if response.parsed_output is None:
        raise ValueError(f"No valid summary returned (stop_reason: {response.stop_reason})")
    return response.parsed_output
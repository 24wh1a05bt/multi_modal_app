import os
import time
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.environ["OPENROUTER_API_KEY"],
    base_url="https://openrouter.ai/api/v1",
)

QUESTION = "What is the capital of France, and why is it historically significant?"
TIMEOUT = 30  # seconds before giving up on a model

MODELS = [
    "openai/gpt-oss-120b:free",
    "deepseek/deepseek-r1:free",
    "qwen/qwen3-next-80b-a3b-instruct:free",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
]

# Price per million tokens (input, output) in USD. Free models are $0.
PRICES = {
    "openai/gpt-oss-120b:free":                    (0.0, 0.0),
    "deepseek/deepseek-r1:free":                    (0.0, 0.0),
    "qwen/qwen3-next-80b-a3b-instruct:free":             (0.0, 0.0),
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free": (0.0, 0.0),
}


def ask(question, model):
    start = time.perf_counter()

    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": question}],
        max_tokens=300,
        timeout=TIMEOUT,
    )

    latency = time.perf_counter() - start

    answer = response.choices[0].message.content or "[No response]"

    usage = response.usage
    in_tokens = getattr(usage, "prompt_tokens", 0)
    out_tokens = getattr(usage, "completion_tokens", 0)

    in_price, out_price = PRICES.get(model, (0.0, 0.0))
    cost = (in_tokens * in_price + out_tokens * out_price) / 1_000_000

    return answer, latency, in_tokens, out_tokens, cost


if __name__ == "__main__":
    print(f"\nQuestion: {QUESTION}\n")

    # Collect results from all models before printing
    results = []
    for model in MODELS:
        try:
            answer, latency, in_tok, out_tok, cost = ask(QUESTION, model)
            results.append((model, answer, latency, in_tok, out_tok, cost, None))
        except Exception as e:
            results.append((model, None, None, None, None, None, str(e)))

    # Column widths
    COL_MODEL   = 48
    COL_PREVIEW = 45
    COL_LATENCY = 9
    COL_TOKENS  = 14
    COL_COST    = 12

    header = (
        f"{'MODEL':<{COL_MODEL}} "
        f"{'ANSWER PREVIEW':<{COL_PREVIEW}} "
        f"{'LATENCY':>{COL_LATENCY}} "
        f"{'TOKENS':>{COL_TOKENS}} "
        f"{'COST':>{COL_COST}}"
    )
    divider = "-" * len(header)

    print(divider)
    print(header)
    print(divider)

    for model, answer, latency, in_tok, out_tok, cost, error in results:
        if error:
            preview  = f"[ERROR] {error[:COL_PREVIEW - 8]}"
            lat_str  = "—"
            tok_str  = "—"
            cost_str = "—"
        else:
            preview  = (answer[:COL_PREVIEW - 1] + "…") if len(answer) > COL_PREVIEW else answer
            lat_str  = f"{latency:.2f}s"
            tok_str  = f"{in_tok}in/{out_tok}out"
            cost_str = f"${cost:.6f}"

        preview = preview.replace("\n", " ")

        print(
            f"{model:<{COL_MODEL}} "
            f"{preview:<{COL_PREVIEW}} "
            f"{lat_str:>{COL_LATENCY}} "
            f"{tok_str:>{COL_TOKENS}} "
            f"{cost_str:>{COL_COST}}"
        )

    print(divider)

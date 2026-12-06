"""Chapter 14: what post-training costs: supervised fine-tuning, direct preference optimisation (DPO) and a
PPO-style loop with a reward model, priced as preference data plus accelerator time. FLOP counts use the
2N forward / 6N forward-and-backward approximation; generation is priced at a low achieved utilisation because
decoding is memory-bound. Every count, price and utilisation is ASSUMED and passed in."""


def hours(flops, peak_tflops, mfu):
    return flops / (peak_tflops * 1e12 * mfu) / 3600


def sft(n, examples, tokens, epochs, factor=6.0):
    return dict(train=factor * n * examples * tokens * epochs, gen=0.0)


def dpo(n, pairs, tokens, epochs, factor=6.0):
    """Policy trained on chosen and rejected sequences; reference log-probabilities computed once (2N)."""
    seq = 2 * pairs * tokens
    return dict(train=factor * n * seq * epochs + 2 * n * seq, gen=0.0)


def reward_model(n_rm, pairs, tokens, epochs):
    return dict(train=6 * n_rm * 2 * pairs * tokens * epochs, gen=0.0)


def ppo(n, n_rm, prompts, prompt_tokens, response_tokens, iterations):
    """Per prompt and iteration: generate the response with the policy (gen, 2N a token), score with the
    reference and the reward model (2N each over prompt and response), train policy and a value model of the
    reward model's size (6N each over prompt and response)."""
    seq = prompts * (prompt_tokens + response_tokens) * iterations
    gen = 2 * n * prompts * response_tokens * iterations
    train = (2 * n + 2 * n_rm + 2 * n_rm) * seq + (6 * n + 6 * n_rm) * seq
    return dict(train=train, gen=gen)


def compute_usd(f, peak_tflops, rate, mfu_train=0.35, mfu_gen=0.05):
    h = hours(f["train"], peak_tflops, mfu_train) + hours(f["gen"], peak_tflops, mfu_gen)
    return h, h * rate


def labels_usd(comparisons, human_usd=None, judge_usd=None, audit_share=0.0):
    if human_usd is not None:
        return comparisons * human_usd
    return comparisons * judge_usd + comparisons * audit_share * 1.20

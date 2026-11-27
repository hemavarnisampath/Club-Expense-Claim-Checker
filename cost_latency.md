# Cost and Latency Note

## API call estimate
The program makes one Gemini API request for each claim. For 20 claims, one complete run makes approximately 20 API calls, assuming no retries.

## Latency
Measure the time for several calls on your own internet connection. Record the observed average and range below. Do not invent timings.

- Number of claims tested: ______
- Total elapsed time: ______ seconds
- Average per claim: total seconds / number of calls = ______ seconds

## Cost
The actual cost depends on the selected Gemini model, current free-tier limits, input/output tokens, and account pricing. Check Google AI Studio usage and the current Gemini API pricing page. If all calls are within the applicable free tier, record the observed charge as Rs. 0 for that test period; do not assume all usage is always free.

- Model used: ______
- Input claims: ______
- Calls made: ______
- Usage shown in AI Studio: ______
- Estimated cost for this run: ______

Formula if pricing is metered:
(input tokens / 1,000,000 × input price per million) +
(output tokens / 1,000,000 × output price per million).

Source for SDK usage: https://googleapis.github.io/python-genai/

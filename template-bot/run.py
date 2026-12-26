"""Run a bot built on metac-bot-template against the sandbox with a fake LLM. Used by ../test-bot.sh."""
import asyncio, json, logging, re, sys, datetime as dt
sys.path.insert(0, "/tpl")
logging.basicConfig(level=logging.WARNING)
from forecasting_tools import ForecastBot, GeneralLlm

CALLS = []

async def fake_invoke(self, prompt):
    p = str(prompt)
    CALLS.append(p)
    if "schema" in p.lower():  # parser call: answer with JSON
        if "prediction_in_decimal" in p:
            return '{"prediction_in_decimal": 0.3}'
        if "predicted_options" in p:
            names = re.findall(r"'([ABC])'", p) or ["A", "B", "C"]
            return json.dumps({"predicted_options": [{"option_name": n, "probability": pr} for n, pr in zip("ABC", (0.5, 0.3, 0.2))]})
        vals = re.findall(r"Percentile (\d+): (\S+)", p)
        out = []
        for pct, v in vals:
            out.append({"percentile": int(pct) / 100, "value": v if "-" in v[1:] else float(v)})
        return json.dumps(out)
    if "Probability: ZZ%" in p:
        return "Reasoning.\nProbability: 30%"
    if "Option_A: Probability_A" in p:
        return "A: 50%\nB: 30%\nC: 20%"
    if "Percentile 10: YYYY" in p:
        now = dt.date.today()
        return "\n".join(f"Percentile {k}: {now + dt.timedelta(days=30 + k)}" for k in (10, 20, 40, 60, 80, 90))
    if "Percentile 10: XX" in p:
        lo, hi = (1.0, 4.0) if "discrete" in p else (10.0, 80.0)
        return "\n".join(f"Percentile {k}: {round(lo + (hi - lo) * k / 100, 3)}" for k in (10, 20, 40, 60, 80, 90))
    return "Research: nothing new."

GeneralLlm.invoke = fake_invoke
import main

def bot_class():
    found = [c for c in vars(main).values() if isinstance(c, type) and issubclass(c, ForecastBot)
             and c is not ForecastBot and c.__module__ == main.__name__]
    if not found:
        sys.exit("no ForecastBot subclass defined in main.py")
    return found[-1]  # the last one defined: a subclass of the template class wins

async def run():
    print("BOT", bot_class().__name__)
    bot = bot_class()(
        research_reports_per_question=1, predictions_per_research_report=1,
        publish_reports_to_metaculus=True, skip_previously_forecasted_questions=True,
        extra_metadata_in_explanation=True,
        llms={"default": GeneralLlm(model="openai/fake"), "parser": GeneralLlm(model="openai/fake"),
              "summarizer": GeneralLlm(model="openai/fake"), "researcher": "no_research"})
    reports = await bot.forecast_on_tournament("local-test", return_exceptions=True)
    ok = [r for r in reports if not isinstance(r, BaseException)]
    print(f"RESULT reports={len(reports)} ok={len(ok)} llm_calls={len(CALLS)}")
    for r in ok:
        print("  OK", r.question.question_text, "errors:", [e[:200] for e in r.errors])
    for r in reports:
        if isinstance(r, BaseException):
            print("  FAIL", type(r).__name__, str(r)[:700])
    if len(ok) != len(reports) or not reports:
        sys.exit(1)

asyncio.run(run())
